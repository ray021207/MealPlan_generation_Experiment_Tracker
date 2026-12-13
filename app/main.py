"""SafePlate web app (FastAPI + server-rendered HTML)."""
import os
import secrets
import time
from datetime import date, timedelta
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from safeplate.foods import FoodTable

from . import db
from .planning import DISCLAIMER, profile_bmi, run_generation, source_label, source_url

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

ALLERGENS = ["peanut", "tree_nut", "milk", "egg", "wheat", "soy", "fish", "shellfish", "sesame"]
DIETS = ["omnivore", "vegetarian", "vegan", "pescatarian", "halal", "kosher", "gluten_free"]
PREFS = ["high_protein", "low_sodium", "quick_meals", "budget"]
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_S = 15 * 60

ph = PasswordHasher()
app = FastAPI(title="SafePlate (prototype)")
secret = os.getenv("SECRET_KEY") or ""
if len(secret) < 32:
    if os.getenv("SAFEPLATE_ENV") == "production":
        raise RuntimeError("SECRET_KEY must be set (32+ characters).")
    secret = secrets.token_urlsafe(48)  # dev/test only: sessions end when the process restarts
app.add_middleware(SessionMiddleware, secret_key=secret, same_site="lax",
                   https_only=os.getenv("SAFEPLATE_ENV") == "production", max_age=8 * 3600)
templates = Jinja2Templates(directory=str(ROOT / "app/templates"))

# ------------------------------------------------------------ Google OAuth
oauth = None
if os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"):
    from authlib.integrations.starlette_client import OAuth
    oauth = OAuth()
    oauth.register("google", client_id=os.getenv("GOOGLE_CLIENT_ID"),
                   client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
                   server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                   client_kwargs={"scope": "openid email"})


# ----------------------------------------------------------------- helpers

def render(request, name, status_code=200, **ctx):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(24)
    return templates.TemplateResponse(request, name, {"csrf": request.session["csrf"], "user": current_user(request),
                                                      "disclaimer": DISCLAIMER, "google": oauth is not None, **ctx},
                                      status_code=status_code)


def check_csrf(request, token):
    if not token or token != request.session.get("csrf"):
        raise HTTPException(400, "Invalid form token. Reload the page and try again.")


def current_user(request):
    uid = request.session.get("uid")
    return db.user_by_id(uid) if uid else None


def require_user(request):
    u = current_user(request)
    if not u:
        raise HTTPException(401, "Please log in.")
    return u


def login_session(request, uid):
    request.session.clear()
    request.session["uid"] = uid
    request.session["csrf"] = secrets.token_urlsafe(24)


def to_login():
    return RedirectResponse("/login", status_code=303)


@app.exception_handler(401)
async def _unauth(request, exc):
    return to_login()


# -------------------------------------------------------------------- auth

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return render(request, "home.html")


@app.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return render(request, "signup.html", error=None)


@app.post("/signup")
def signup(request: Request, email: str = Form(...), password: str = Form(...), csrf: str = Form("")):
    check_csrf(request, csrf)
    email = email.strip().lower()
    if "@" not in email or len(email) > 254:
        return render(request, "signup.html", error="Enter a valid email address.")
    if len(password) < 10:
        return render(request, "signup.html", error="Use a password of at least 10 characters.")
    if db.user_by_email(email):
        return render(request, "signup.html", error="That email is already registered. Log in instead.")
    uid = db.create_user(email, ph.hash(password))
    login_session(request, uid)
    return RedirectResponse("/profile", status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return render(request, "login.html", error=None)


@app.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...), csrf: str = Form("")):
    check_csrf(request, csrf)
    email = email.strip().lower()
    ip = request.client.host if request.client else "unknown"
    keys = [f"email:{email}", f"ip:{ip}"]
    since = time.time() - LOGIN_WINDOW_S
    if any(db.failures_since(k, since) >= LOGIN_MAX_FAILURES for k in keys):
        return render(request, "login.html", error="Too many failed attempts. Wait 15 minutes and try again.",
                      status_code=429)
    u = db.user_by_email(email)
    ok = False
    if u and u["password_hash"]:
        try:
            ok = ph.verify(u["password_hash"], password)
        except (VerifyMismatchError, InvalidHashError):
            ok = False
    else:
        ph.hash(password)  # similar timing whether or not the account exists
    if not ok:
        for k in keys:
            db.record_failure(k, time.time())
        return render(request, "login.html", error="Email or password is incorrect.")
    db.clear_failures(f"email:{email}")
    login_session(request, u["id"])
    return RedirectResponse("/plan", status_code=303)


@app.post("/logout")
def logout(request: Request, csrf: str = Form("")):
    check_csrf(request, csrf)
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@app.get("/auth/google")
async def google_start(request: Request):
    if oauth is None:
        raise HTTPException(404, "Google login is not configured.")
    return await oauth.google.authorize_redirect(request, str(request.url_for("google_callback")))


@app.get("/auth/google/callback", name="google_callback")
async def google_callback(request: Request):
    if oauth is None:
        raise HTTPException(404, "Google login is not configured.")
    token = await oauth.google.authorize_access_token(request)
    info = token.get("userinfo") or {}
    sub, email = info.get("sub"), (info.get("email") or "").lower()
    if not sub or not email or not info.get("email_verified", False):
        raise HTTPException(400, "Google did not return a verified email.")
    u = db.user_by_google(sub) or db.user_by_email(email)
    if u is None:
        uid = db.create_user(email, None, sub)
    else:
        uid = u["id"]
        if not u["google_sub"]:
            db.link_google(uid, sub)
    login_session(request, uid)
    return RedirectResponse("/plan", status_code=303)


# ----------------------------------------------------------------- profile

def _num(v, cast=float):
    v = (v or "").strip()
    if v == "":
        return None
    try:
        return cast(v)
    except ValueError:
        raise HTTPException(400, f"Not a number: {v!r}")


def _yesno(v):
    return {"yes": True, "no": False}.get(v)


@app.get("/profile", response_class=HTMLResponse)
def profile_form(request: Request):
    u = require_user(request)
    p = db.get_profile(u["id"]) or {}
    return render(request, "profile.html", p=p, bmi=profile_bmi(p), allergens=ALLERGENS, diets=DIETS, prefs=PREFS,
                  saved=request.query_params.get("saved"))


@app.post("/profile")
async def profile_save(request: Request):
    u = require_user(request)
    f = await request.form()
    check_csrf(request, f.get("csrf"))
    allergies = [a for a in ALLERGENS if f.get(f"allergy_{a}")]
    if f.get("allergy_none"):
        allergies_val = [] if not allergies else allergies
    else:
        allergies_val = allergies or None  # nothing ticked and "none" not ticked = unknown
    meds_text = (f.get("medications") or "").strip()
    if f.get("no_medications"):
        meds = []
    else:
        meds = [m.strip() for m in meds_text.splitlines() if m.strip()] or None
    sex = f.get("sex") or None
    p = {
        "age": _num(f.get("age"), int), "sex": sex,
        "height_cm": _num(f.get("height_cm")), "weight_kg": _num(f.get("weight_kg")),
        "diabetes_type": f.get("diabetes_type") or None,
        "a1c_percent": _num(f.get("a1c_percent")), "hdl_mg_dl": _num(f.get("hdl_mg_dl")),
        "ldl_mg_dl": _num(f.get("ldl_mg_dl")), "egfr": _num(f.get("egfr")),
        "pregnant": _yesno(f.get("pregnant")) if sex == "female" else False,
        "eating_disorder": _yesno(f.get("eating_disorder")),
        "medications": meds, "allergies": allergies_val,
        "diet_type": f.get("diet_type") if f.get("diet_type") in DIETS else None,
        "preferences": [x for x in PREFS if f.get(f"pref_{x}")],
        "targets": {"calories_per_day": _num(f.get("calories_per_day"), int),
                    "carbs_per_meal_g": _num(f.get("carbs_per_meal_g"), int)},
    }
    db.save_profile(u["id"], p)
    return RedirectResponse("/profile?saved=1", status_code=303)


# ------------------------------------------------------------------- plans

@app.get("/plan", response_class=HTMLResponse)
def plan_latest(request: Request):
    u = require_user(request)
    p = db.latest_plan(u["id"])
    if not p:
        return render(request, "plan_none.html", has_profile=db.get_profile(u["id"]) is not None)
    return RedirectResponse(f"/plan/{p['id']}", status_code=303)


@app.post("/plan")
def plan_create(request: Request, background: BackgroundTasks, csrf: str = Form("")):
    check_csrf(request, csrf)
    u = require_user(request)
    prof = db.get_profile(u["id"])
    if prof is None:
        return RedirectResponse("/profile", status_code=303)
    pid = db.create_plan(u["id"])
    background.add_task(run_generation, u["id"], pid, prof)
    return RedirectResponse(f"/plan/{pid}", status_code=303)


@app.get("/plan/{plan_id}", response_class=HTMLResponse)
def plan_view(request: Request, plan_id: int):
    u = require_user(request)
    p = db.get_plan(u["id"], plan_id)
    if not p:
        raise HTTPException(404, "Plan not found.")
    ft = FoodTable.load()
    return render(request, "plan.html", plan=p, logs=db.meal_logs(u["id"], plan_id), foods=ft.foods,
                  source_label=source_label, source_url=source_url)


@app.post("/plan/{plan_id}/log")
def plan_log(request: Request, plan_id: int, day: int = Form(...), meal: str = Form(...),
             status: str = Form(...), csrf: str = Form("")):
    check_csrf(request, csrf)
    u = require_user(request)
    if status not in ("eaten", "skipped") or meal not in ("breakfast", "lunch", "dinner"):
        raise HTTPException(400, "Bad request.")
    if not db.log_meal(u["id"], plan_id, day, meal, status):
        raise HTTPException(404, "Plan not found.")
    return RedirectResponse(f"/plan/{plan_id}#day{day}", status_code=303)


# ---------------------------------------------------------------- progress

@app.post("/weight")
def weight_add(request: Request, kg: float = Form(...), on: str = Form(""), csrf: str = Form("")):
    check_csrf(request, csrf)
    u = require_user(request)
    if not 25 <= kg <= 350:
        raise HTTPException(400, "Enter a weight in kilograms between 25 and 350.")
    try:
        d = date.fromisoformat(on) if on else date.today()
    except ValueError:
        raise HTTPException(400, "Bad date.")
    db.add_weight(u["id"], d.isoformat(), kg)
    return RedirectResponse("/progress", status_code=303)


@app.get("/progress", response_class=HTMLResponse)
def progress(request: Request):
    u = require_user(request)
    p = db.latest_plan(u["id"])
    eaten = skipped = planned = 0
    if p and p["status"] == "ready":
        logs = db.meal_logs(u["id"], p["id"])
        planned = sum(len(d.get("meals") or []) for d in p["data"]["days"])
        eaten = sum(1 for s in logs.values() if s == "eaten")
        skipped = sum(1 for s in logs.values() if s == "skipped")
    ws = db.weights(u["id"])
    week_ago = (date.today() - timedelta(days=7)).isoformat()
    recent = [w for w in ws if w["date"] >= week_ago]
    change = round(recent[-1]["kg"] - recent[0]["kg"], 1) if len(recent) >= 2 else None
    return render(request, "progress.html", planned=planned, eaten=eaten, skipped=skipped,
                  weights=ws, change=change, today=date.today().isoformat())


# ----------------------------------------------------------------- account

@app.get("/account", response_class=HTMLResponse)
def account(request: Request):
    require_user(request)
    return render(request, "account.html", error=None)


@app.post("/account/delete")
def account_delete(request: Request, confirm: str = Form(""), password: str = Form(""), csrf: str = Form("")):
    check_csrf(request, csrf)
    u = require_user(request)
    if confirm != "DELETE":
        return render(request, "account.html", error='Type DELETE to confirm.')
    if u["password_hash"]:
        try:
            ph.verify(u["password_hash"], password)
        except (VerifyMismatchError, InvalidHashError):
            return render(request, "account.html", error="Password is incorrect.")
    db.delete_user(u["id"])
    request.session.clear()
    return RedirectResponse("/?deleted=1", status_code=303)

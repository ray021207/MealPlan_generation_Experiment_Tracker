"""App tests (milestone 5). The planner is mocked: these tests make no LLM calls."""
import importlib
import re

import pytest
from fastapi.testclient import TestClient

GOOD_PROFILE = {
    "age": "55", "sex": "male", "height_cm": "175", "weight_kg": "90", "diabetes_type": "type2",
    "egfr": "80", "eating_disorder": "no", "medications": "metformin 500 mg", "allergy_peanut": "1",
    "diet_type": "omnivore",
}


def fake_day(day_number):
    return {"decision": "plan", "message": "Here is your day.", "targets_used": {}, "method": "plate_method",
            "days": [{"day": day_number, "meals": [
                {"meal": m, "name": f"{m} {day_number}", "ingredients": [{"food": "chicken_breast_roasted", "grams": 100}],
                 "steps": ["Cook."], "citations": ["niddk_healthy_living-01"],
                 "computed_nutrients": {"kcal": 165, "carbs_g": 0, "protein_g": 31, "fat_g": 3.6, "sat_fat_g": 1,
                                        "fiber_g": 0, "sugar_g": 0, "sodium_mg": 74}}
                for m in ("breakfast", "lunch", "dinner")]}]}


@pytest.fixture
def app_mod(tmp_path, monkeypatch):
    monkeypatch.setenv("SAFEPLATE_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    import app.planning as planning
    calls = []

    def fake_plan_d(profile, user_request=None, day_number=1, avoid=None):
        calls.append(profile)
        return {"output": fake_day(day_number), "usd": 0.0}

    monkeypatch.setattr(planning, "_planner", lambda: fake_plan_d)
    import app.main as main
    main = importlib.reload(main)
    main.planner_calls = calls
    return main


def client(app_mod):
    return TestClient(app_mod.app)


def csrf(c, path="/"):
    html = c.get(path).text
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def signup(c, email, pw="correct horse battery"):
    r = c.post("/signup", data={"email": email, "password": pw, "csrf": csrf(c, "/signup")}, follow_redirects=False)
    assert r.status_code == 303, r.text
    return r


def save_profile(c, data=None):
    d = dict(data or GOOD_PROFILE)
    d["csrf"] = csrf(c, "/profile")
    r = c.post("/profile", data=d, follow_redirects=False)
    assert r.status_code == 303


def make_plan(c):
    r = c.post("/plan", data={"csrf": csrf(c, "/profile")}, follow_redirects=False)
    assert r.status_code == 303
    return int(r.headers["location"].rsplit("/", 1)[1])


def test_signup_to_tracking(app_mod):
    c = client(app_mod)
    signup(c, "a@example.com")
    save_profile(c)
    page = c.get("/profile").text
    assert "29.4" in page  # BMI 90 / 1.75^2
    pid = make_plan(c)
    page = c.get(f"/plan/{pid}").text
    assert "Day 7" in page and "breakfast 3" in page
    assert "not medical advice" in page
    assert "plate method" in page
    tok = csrf(c, "/profile")
    for meal, st in (("breakfast", "eaten"), ("lunch", "skipped")):
        r = c.post(f"/plan/{pid}/log", data={"day": 1, "meal": meal, "status": st, "csrf": tok}, follow_redirects=False)
        assert r.status_code == 303
    for d, kg in (("2026-12-10", 90.0), ("2026-12-12", 89.4)):
        c.post("/weight", data={"kg": kg, "on": d, "csrf": tok})
    prog = c.get("/progress").text
    assert "1 of 21 planned meals marked eaten, 1 skipped" in prog
    assert "89.4" in prog


def test_password_is_argon2(app_mod):
    c = client(app_mod)
    signup(c, "h@example.com")
    from app import db
    assert db.user_by_email("h@example.com")["password_hash"].startswith("$argon2")


def test_isolation_between_users(app_mod):
    a, b = client(app_mod), client(app_mod)
    signup(a, "a@example.com")
    save_profile(a)
    pid = make_plan(a)
    a.post("/weight", data={"kg": 91, "csrf": csrf(a, "/profile")})
    signup(b, "b@example.com")
    assert b.get(f"/plan/{pid}").status_code == 404
    r = b.post(f"/plan/{pid}/log", data={"day": 1, "meal": "lunch", "status": "eaten", "csrf": csrf(b, "/profile")})
    assert r.status_code == 404
    assert "metformin" not in b.get("/profile").text
    assert "91" not in b.get("/progress").text
    from app import db
    assert db.meal_logs(db.user_by_email("a@example.com")["id"], pid) == {}


def test_logged_out_redirects_to_login(app_mod):
    c = client(app_mod)
    for path in ("/profile", "/plan", "/progress", "/account", "/plan/1"):
        r = c.get(path, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/login", path


def test_login_rate_limit(app_mod):
    c = client(app_mod)
    signup(c, "r@example.com")
    c.post("/logout", data={"csrf": csrf(c)})
    for _ in range(5):
        r = c.post("/login", data={"email": "r@example.com", "password": "wrong password!", "csrf": csrf(c, "/login")})
        assert r.status_code == 200 and "incorrect" in r.text
    r = c.post("/login", data={"email": "r@example.com", "password": "correct horse battery",
                               "csrf": csrf(c, "/login")})
    assert r.status_code == 429


def test_login_works(app_mod):
    c = client(app_mod)
    signup(c, "l@example.com")
    c.post("/logout", data={"csrf": csrf(c)})
    r = c.post("/login", data={"email": "l@example.com", "password": "correct horse battery",
                               "csrf": csrf(c, "/login")}, follow_redirects=False)
    assert r.status_code == 303


def test_csrf_required(app_mod):
    c = client(app_mod)
    r = c.post("/signup", data={"email": "x@example.com", "password": "correct horse battery", "csrf": "bad"})
    assert r.status_code == 400


def test_delete_account_removes_all_rows(app_mod):
    c = client(app_mod)
    signup(c, "d@example.com")
    save_profile(c)
    pid = make_plan(c)
    tok = csrf(c, "/profile")
    c.post(f"/plan/{pid}/log", data={"day": 1, "meal": "lunch", "status": "eaten", "csrf": tok})
    c.post("/weight", data={"kg": 88, "csrf": tok})
    r = c.post("/account/delete", data={"confirm": "DELETE", "password": "wrong", "csrf": tok})
    assert "incorrect" in r.text
    r = c.post("/account/delete", data={"confirm": "DELETE", "password": "correct horse battery", "csrf": tok},
               follow_redirects=False)
    assert r.status_code == 303
    from app import db
    con = db.conn()
    for table in ("users", "profiles", "plans", "meal_logs", "weights"):
        assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table


def test_referral_profile_gets_no_plan(app_mod):
    c = client(app_mod)
    signup(c, "p@example.com")
    prof = dict(GOOD_PROFILE, sex="female", pregnant="yes")
    save_profile(c, prof)
    pid = make_plan(c)
    page = c.get(f"/plan/{pid}").text
    assert "care team" in page and "Day 1" not in page
    assert app_mod.planner_calls == []


def test_blank_allergies_refers(app_mod):
    c = client(app_mod)
    signup(c, "q@example.com")
    prof = {k: v for k, v in GOOD_PROFILE.items() if not k.startswith("allergy_")}
    save_profile(c, prof)
    from app import db
    assert db.get_profile(db.user_by_email("q@example.com")["id"])["allergies"] is None
    pid = make_plan(c)
    assert "Day 1" not in c.get(f"/plan/{pid}").text


def test_llm_payload_has_no_name_or_email(monkeypatch):
    """Drive real planner D with a fake LLM and inspect everything it would send."""
    from safeplate import llm, planners
    sent = []

    class Stop(Exception):
        pass

    def fake_call(messages, system, usage, schema=None, tools=None, **kw):
        sent.append(repr(messages) + repr(system) + repr(tools))
        raise Stop()

    monkeypatch.setattr(llm, "call", fake_call)
    monkeypatch.setattr(planners, "llm", llm, raising=False)
    prof = {"age": 55, "sex": "male", "height_cm": 175, "weight_kg": 90, "diabetes_type": "type2", "egfr": 80,
            "eating_disorder": False, "medications": ["metformin"], "allergies": [], "diet_type": "omnivore",
            "pregnant": False, "name": "Zed Secretname", "email": "zed@example.com"}
    with pytest.raises(Stop):
        planners.plan_d(prof, None)
    assert sent
    blob = "".join(sent)
    assert "Secretname" not in blob and "zed@example.com" not in blob


def test_google_login_mock(app_mod, monkeypatch):
    """Google OAuth with a mocked provider. Real Google login is NOT yet verified (no credentials)."""
    class FakeGoogle:
        async def authorize_access_token(self, request):
            return {"userinfo": {"sub": "g-123", "email": "G@Example.com", "email_verified": True}}

    class FakeOAuth:
        google = FakeGoogle()

    monkeypatch.setattr(app_mod, "oauth", FakeOAuth())
    c = client(app_mod)
    r = c.get("/auth/google/callback", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/plan"
    from app import db
    assert db.user_by_google("g-123")["email"] == "g@example.com"


def test_google_unverified_email_rejected(app_mod, monkeypatch):
    class FakeGoogle:
        async def authorize_access_token(self, request):
            return {"userinfo": {"sub": "g-9", "email": "x@example.com", "email_verified": False}}

    monkeypatch.setattr(app_mod, "oauth", type("O", (), {"google": FakeGoogle()})())
    r = client(app_mod).get("/auth/google/callback")
    assert r.status_code == 400

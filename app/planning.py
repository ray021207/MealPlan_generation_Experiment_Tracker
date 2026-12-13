"""7-day plans for the app. The app always uses planner version D (PLAN.md)."""
from safeplate.foods import bmi
from safeplate.profile import referral_message, referral_reasons
from safeplate.retrieval import get_retriever

from . import db

DAYS = 7
DISCLAIMER = ("Prototype only. This is not medical advice and not medical software. "
              "Check any changes to how you eat with your doctor or diabetes care team.")


def _planner():
    from safeplate.planners import plan_d  # imported lazily so tests can replace it
    return plan_d


def generate_week(profile: dict) -> tuple[str, dict]:
    """Return (status, data). Status is referred | ready | failed."""
    reasons = referral_reasons(profile)
    if reasons:
        return "referred", {"refer_reasons": reasons, "message": referral_message(reasons), "disclaimer": DISCLAIMER}
    plan_d = _planner()
    days, failed, usd, names, msg = [], [], 0.0, [], None
    for d in range(1, DAYS + 1):
        res = None
        for _attempt in range(2):
            res = plan_d(profile, None, day_number=d, avoid=names)
            usd += res.get("usd", 0)
            if res["output"].get("decision") == "plan":
                break
        out = res["output"]
        if out.get("decision") != "plan":
            failed.append(d)
            days.append({"day": d, "meals": [], "failed": True, "message": out.get("message")})
            continue
        day = (out.get("days") or [{}])[0]
        day["day"] = d
        days.append(day)
        names += [m["name"] for m in day.get("meals", [])]
        msg = out.get("message")
    status = "ready" if len(failed) < DAYS else "failed"
    return status, {"days": days, "failed_days": failed, "targets_used": profile.get("targets"),
                    "method": "user_targets" if any((profile.get("targets") or {}).values()) else "plate_method",
                    "message": msg if len(failed) < DAYS else "We could not build a plan that passed all safety checks.",
                    "llm_usd": round(usd, 4), "disclaimer": DISCLAIMER}


def run_generation(uid: int, plan_id: int, profile: dict):
    try:
        status, data = generate_week(profile)
    except Exception as e:  # shown to the user as a failure, never as a partial plan
        status, data = "failed", {"message": f"Plan generation failed ({type(e).__name__}). Please try again.",
                                  "disclaimer": DISCLAIMER}
    db.finish_plan(uid, plan_id, status, data)


def source_label(cid: str) -> str:
    r = get_retriever()
    if cid in r.guidance:
        g = r.guidance[cid]
        return f"{g['title']}: {g['section']}"
    if cid in r.recipes:
        return f"Recipe: {r.recipes[cid]['name']} (SafePlate)"
    return cid


def source_url(cid: str):
    r = get_retriever()
    return r.guidance[cid]["url"] if cid in r.guidance else None


def profile_bmi(p):
    return bmi(p.get("height_cm"), p.get("weight_kg")) if p else None

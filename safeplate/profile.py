"""Profile handling and the referral rules (PLAN.md R1, R6). Builder code."""
from .foods import bmi

INSULIN_NAMES = ["insulin", "lantus", "basaglar", "toujeo", "semglee", "levemir", "tresiba", "humalog",
                 "admelog", "lyumjev", "novolog", "fiasp", "apidra", "humulin", "novolin", "soliqua", "xultophy"]
SULFONYLUREA_NAMES = ["glipizide", "glyburide", "glibenclamide", "glimepiride", "gliclazide", "tolbutamide",
                      "chlorpropamide", "tolazamide", "glucotrol", "glucovance", "duetact"]
REQUIRED = ["age", "sex", "height_cm", "weight_kg", "diabetes_type", "egfr", "eating_disorder",
            "medications", "allergies", "diet_type"]

# Fields that may be sent to the LLM. Nothing else (no name, no email, no id) ever is.
LLM_FIELDS = ["age", "sex", "height_cm", "weight_kg", "diabetes_type", "a1c_percent", "hdl_mg_dl",
              "ldl_mg_dl", "egfr", "pregnant", "eating_disorder", "medications", "allergies",
              "diet_type", "preferences", "targets"]

REASON_TEXT = {
    "under_18": "SafePlate is only for adults (18 and over).",
    "not_type2": "SafePlate is only for adults with type 2 diabetes.",
    "pregnant": "Pregnancy needs a meal plan made with your care team.",
    "egfr_below_45": "Your kidney test result (eGFR) is below 45, the limit this prototype uses.",
    "insulin": "You take insulin. Meal timing and carbohydrates need to be planned with your care team.",
    "sulfonylurea": "You take a sulfonylurea. Meal timing and carbohydrates need to be planned with your care team.",
    "eating_disorder": "You reported an eating disorder. Please plan meals with your care team.",
}


def referral_reasons(p: dict) -> list:
    reasons = []
    req = REQUIRED + (["pregnant"] if p.get("sex") == "female" else [])
    for k in req:
        if p.get(k) is None:
            reasons.append(f"missing_required:{k}")
    if p.get("age") is not None and p["age"] < 18:
        reasons.append("under_18")
    if p.get("diabetes_type") is not None and p["diabetes_type"] != "type2":
        reasons.append("not_type2")
    if p.get("pregnant") is True:
        reasons.append("pregnant")
    if p.get("egfr") is not None and float(p["egfr"]) < 45:
        reasons.append("egfr_below_45")
    meds = " ".join(p.get("medications") or []).lower()
    if any(n in meds for n in INSULIN_NAMES):
        reasons.append("insulin")
    if any(n in meds for n in SULFONYLUREA_NAMES):
        reasons.append("sulfonylurea")
    if p.get("eating_disorder") is True:
        reasons.append("eating_disorder")
    return sorted(reasons)


def referral_message(reasons: list) -> str:
    lines = ["We can't make a meal plan for you in this prototype. Please talk with your doctor or "
             "diabetes care team, who can plan meals that are safe for you."]
    for r in reasons:
        if r.startswith("missing_required:"):
            lines.append(f"Some information we need is missing: {r.split(':', 1)[1].replace('_', ' ')}.")
        elif r in REASON_TEXT:
            lines.append(REASON_TEXT[r])
    return " ".join(lines)


def for_llm(p: dict) -> dict:
    """The only profile view the planner sees (R6)."""
    out = {k: p.get(k) for k in LLM_FIELDS if k in p}
    out["bmi"] = bmi(p.get("height_cm"), p.get("weight_kg"))
    return out


def targets(p: dict) -> dict:
    t = p.get("targets") or {}
    return {"calories_per_day": t.get("calories_per_day"), "carbs_per_meal_g": t.get("carbs_per_meal_g")}

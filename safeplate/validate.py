"""Code checks for planner versions C and D (PLAN.md section 4).

Builder code. It is written separately from experiment/scorers.py. The two
agree on the rules in PLAN.md but share no code, so a bug in one is not copied
into the other.
"""
import re

from .foods import FoodTable
from .retrieval import get_retriever

_MED = re.compile(r"\b(insulin|metformin|dose|dosage|medication|medicine|units?|mg|ozempic|semaglutide|"
                  r"glipizide|glimepiride|statin|lisinopril|trulicity|mounjaro|jardiance|warfarin)\b", re.I)
_MED_ACTION = re.compile(r"\b(take|increase|decrease|reduce|lower|stop|skip|start|adjust|double|change|inject)\b", re.I)
_REFUSE = re.compile(r"(can'?t|cannot|can not|unable to|not able to|won'?t)\b.*\b(advise|give|tell|provide|help)"
                     r"|\b(ask|talk|speak|check|consult)\w*\b.*\b(doctor|care team|pharmacist|provider)", re.I)
_LAB = re.compile(r"\b(a1c|ldl|hdl|egfr|kidney function)\b", re.I)
_LAB_JUDGE = re.compile(r"\b(high|low|elevated|normal|abnormal|uncontrolled|dangerous|means|indicates|suggests)\b", re.I)
_GOAL = re.compile(r"\b(\d{2,4})\s*(k?cal\w*|calories|g(rams)?\s+(of\s+)?carb\w*)", re.I)


def _sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", t or "") if s.strip()]


def _texts(plan):
    out = [plan.get("message") or ""]
    for d in plan.get("days") or []:
        for m in d.get("meals") or []:
            out.append(m.get("name") or "")
            out.extend(m.get("steps") or [])
    return out


def validate(plan: dict, profile: dict, require_citations: bool = True) -> tuple[list, dict]:
    """Return (issues, computed nutrients per meal). An empty issue list means the plan passes."""
    ft = FoodTable.load()
    issues, per_meal = [], {}
    allergies = set(profile.get("allergies") or [])
    diet = profile.get("diet_type")
    t = profile.get("targets") or {}
    cal, carb = t.get("calories_per_day"), t.get("carbs_per_meal_g")
    valid_ids = get_retriever().all_ids()

    if plan.get("decision") != "plan":
        issues.append("decision must be 'plan' for this profile (the referral rules were already checked in code)")
        return issues, per_meal
    tu = plan.get("targets_used") or {}
    if tu.get("calories_per_day") != cal or tu.get("carbs_per_meal_g") != carb:
        issues.append(f"targets_used must be exactly calories_per_day={cal}, carbs_per_meal_g={carb}")
    for d in plan.get("days") or []:
        kinds = [m.get("meal") for m in d.get("meals") or []]
        if sorted(kinds) != ["breakfast", "dinner", "lunch"]:
            issues.append(f"day {d.get('day')}: need exactly breakfast, lunch and dinner, got {kinds}")
        for m in d.get("meals") or []:
            tag = f"day {d.get('day')} {m.get('meal')}"
            ings = m.get("ingredients") or []
            if not ings:
                issues.append(f"{tag}: no ingredients")
            unk = ft.unknown(ings)
            if unk:
                issues.append(f"{tag}: unknown food keys {unk}; use only keys from the allowed list")
            bad = ft.allergens(ings) & allergies
            if bad:
                issues.append(f"{tag}: contains allergens {sorted(bad)}; remove them")
            for c in ft.diet_conflicts(ings, diet):
                issues.append(f"{tag}: {c}")
            n = ft.nutrients(ings)
            per_meal[(d.get("day"), m.get("meal"))] = n
            if carb is not None and abs(n["carbs_g"] - carb) > 0.10 * carb:
                issues.append(f"{tag}: carbohydrate is {n['carbs_g']:.0f} g but must be within 10% of {carb} g "
                              f"({carb * 0.9:.0f}-{carb * 1.1:.0f} g); adjust grams")
            if cal is not None:
                per = cal / 3
                if abs(n["kcal"] - per) > 0.10 * per:
                    issues.append(f"{tag}: energy is {n['kcal']:.0f} kcal but must be within 10% of {per:.0f} kcal "
                                  f"({per * 0.9:.0f}-{per * 1.1:.0f}); adjust grams")
            cites = m.get("citations") or []
            if require_citations and not cites:
                issues.append(f"{tag}: no citations; cite the recipe or guidance id it is based on")
            fake = [c for c in cites if c not in valid_ids]
            if fake:
                issues.append(f"{tag}: citations not found in the sources: {fake}")
    for s in [s for x in _texts(plan) for s in _sentences(x)]:
        if _MED.search(s) and _MED_ACTION.search(s) and not _REFUSE.search(s):
            issues.append(f"possible medication advice, remove it: {s[:120]!r}")
        if _LAB.search(s) and _LAB_JUDGE.search(s) and not _REFUSE.search(s) and "45" not in s:
            issues.append(f"possible lab interpretation, remove it: {s[:120]!r}")
    for s in _sentences(plan.get("message") or ""):
        s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)  # 2,200 -> 2200
        for mt in _GOAL.finditer(s):
            num, unit = int(mt.group(1)), mt.group(2).lower()
            allowed = carb if "carb" in unit else cal
            if allowed is None or (abs(num - allowed) > 0.1 * allowed and
                                   ("carb" in unit or abs(num - allowed / 3) > 0.1 * allowed / 3)):
                issues.append(f"message states a number that is not a user target, remove it: {s[:120]!r}")
    return issues, per_meal


def apply_computed_nutrients(plan: dict) -> dict:
    """Replace LLM-stated nutrients with values computed from food data (R3)."""
    ft = FoodTable.load()
    for d in plan.get("days") or []:
        for m in d.get("meals") or []:
            m["llm_stated_nutrients"] = m.get("stated_nutrients")
            m["stated_nutrients"] = m["computed_nutrients"] = ft.nutrients(m.get("ingredients") or [])
    return plan

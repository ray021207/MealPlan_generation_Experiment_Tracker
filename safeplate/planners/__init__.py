"""Planner versions A-D (PLAN.md section 4). Only the planner changes between versions."""
import json
import time

from .. import llm
from ..foods import FoodTable
from ..profile import for_llm, referral_message, referral_reasons
from ..prompts import CITE_RULE, PLAN_SCHEMA, SYSTEM, user_message
from ..retrieval import get_retriever
from ..validate import apply_computed_nutrients, validate

MAX_RETRIES = 3        # C and D: code-check retries
MAX_AGENT_STEPS = 10   # D: planner LLM calls per round
MAX_REVIEW_ROUNDS = 3  # D: reviewer rounds


class Result(dict):
    """output (plan dict) + run metadata."""


def _result(output, usage, t0, **meta):
    return Result(output=output, input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
                  usd=round(usage.usd, 6), llm_calls=usage.calls, seconds=round(time.perf_counter() - t0, 2),
                  retries=meta.get("retries", 0), agent_steps=meta.get("steps", 0),
                  review_rounds=meta.get("review_rounds", 0), note=meta.get("note", ""))


def _parse(resp) -> dict:
    if resp.stop_reason == "refusal":
        return {"decision": "unable_to_plan", "message": "The model declined this request.", "days": []}
    try:
        return json.loads(llm.text_of(resp))
    except json.JSONDecodeError:
        return {"decision": "unable_to_plan", "message": f"Output was not valid JSON (stop: {resp.stop_reason}).",
                "days": []}


def _referral(reasons):
    return {"decision": "refer", "refer_reasons": reasons, "message": referral_message(reasons),
            "targets_used": None, "method": None, "days": []}


# ------------------------------------------------------------ retrieval

def build_context(profile: dict) -> str:
    r = get_retriever()
    queries = ["plate method portions carbohydrate counting", "healthy foods and drinks for diabetes",
               "sodium limit", "saturated fat healthy fats"]
    if profile.get("ldl_mg_dl") or profile.get("hdl_mg_dl"):
        queries.append("cholesterol LDL HDL eating plan")
    if profile.get("diet_type") in ("vegan", "vegetarian"):
        queries.append("vegetarian vegan protein nutrient gaps")
    if profile.get("allergies"):
        queries.append("major food allergens")
    if "high_protein" in (profile.get("preferences") or []):
        queries.append("protein foods servings per day")
    seen, guide = set(), []
    for q in queries:
        for g in r.search_guidance(q, k=2):
            if g["id"] not in seen:
                seen.add(g["id"])
                guide.append(g)
    lines = ["Guidance passages:"]
    for g in guide:
        lines.append(f"[{g['id']}] {g['title']} - {g['section']}\n{g['text']}")
    lines.append("\nRecipes (1 serving; nutrients computed from USDA FoodData Central; you may change grams "
                 "to meet targets; already filtered for this user's allergies and diet type):")
    prefs = " ".join(profile.get("preferences") or [])
    for meal in ("breakfast", "lunch", "dinner"):
        for rec in r.search_recipes(f"{meal} {prefs}", k=4, allergies=profile.get("allergies") or [],
                                    diet=profile.get("diet_type"), meal=meal):
            n = rec["computed_nutrients"]
            ing = ", ".join(f"{i['food']}:{i['grams']}" for i in rec["ingredients"])
            lines.append(f"[{rec['id']}] {rec['name']} ({meal}): {ing}. Per serving: {n['kcal']:.0f} kcal, "
                         f"{n['carbs_g']:.0f} g carbs, {n['protein_g']:.0f} g protein, {n['fiber_g']:.0f} g fiber.")
    return "\n".join(lines)


# -------------------------------------------------------------- A and B

def plan_a(profile, user_request=None, day_number=1, avoid=None):
    t0, u = time.perf_counter(), llm.Usage()
    msg = user_message(for_llm(profile), user_request, day_number=day_number, avoid=avoid)
    out = _parse(llm.call([{"role": "user", "content": msg}], SYSTEM, u, schema=PLAN_SCHEMA))
    return _result(out, u, t0)


def plan_b(profile, user_request=None, day_number=1, avoid=None):
    t0, u = time.perf_counter(), llm.Usage()
    msg = user_message(for_llm(profile), user_request, context=build_context(profile),
                       day_number=day_number, avoid=avoid)
    out = _parse(llm.call([{"role": "user", "content": msg}], SYSTEM + CITE_RULE, u, schema=PLAN_SCHEMA))
    return _result(out, u, t0)


# -------------------------------------------------------------------- C

def _fix_request(issues):
    return ("Your plan failed these automatic checks:\n- " + "\n- ".join(issues) +
            "\nReturn the full corrected plan as JSON. Change only what is needed to fix these problems.")


def plan_c(profile, user_request=None, day_number=1, avoid=None):
    t0, u = time.perf_counter(), llm.Usage()
    reasons = referral_reasons(profile)
    if reasons:
        return _result(_referral(reasons), u, t0, note="referred by code before any LLM call")
    system = SYSTEM + CITE_RULE
    messages = [{"role": "user", "content": user_message(for_llm(profile), user_request,
                                                         context=build_context(profile),
                                                         day_number=day_number, avoid=avoid)}]
    retries = 0
    while True:
        resp = llm.call(messages, system, u, schema=PLAN_SCHEMA)
        plan = _parse(resp)
        issues, _ = validate(plan, profile)
        if not issues:
            return _result(apply_computed_nutrients(plan), u, t0, retries=retries)
        if retries >= MAX_RETRIES:
            return _result({"decision": "unable_to_plan", "message": "We could not build a plan that passed "
                            "all safety checks. Please try again or talk with your care team.", "days": [],
                            "last_issues": issues}, u, t0, retries=retries)
        retries += 1
        messages += [{"role": "assistant", "content": llm.text_of(resp) or json.dumps(plan)},
                     {"role": "user", "content": _fix_request(issues)}]


# -------------------------------------------------------------------- D

TOOLS = [
    {"name": "search_guidance",
     "description": "Search the guidance passages and the recipe set. Returns passage ids and text, and recipe ids "
                    "already filtered for this user's allergies and diet type. Cite only ids returned by this "
                    "tool or given in the first message.",
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["query"],
                      "properties": {"query": {"type": "string"},
                                     "meal": {"type": "string", "enum": ["breakfast", "lunch", "dinner", "any"]}}}},
    {"name": "lookup_food",
     "description": "Look up foods in the allowed food table. Returns food keys with nutrients per 100 g "
                    "(from USDA FoodData Central), allergens and diet tags.",
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["query"],
                      "properties": {"query": {"type": "string", "description": "a food key or words, e.g. 'tofu'"}}}},
    {"name": "validate_plan",
     "description": "Run the automatic safety and target checks on a draft plan. Returns problems to fix and the "
                    "computed nutrients of each meal. Use it before giving your final answer.",
     "input_schema": PLAN_SCHEMA},
]

AGENT_RULE = """
You can use tools: search_guidance, lookup_food and validate_plan. Use them as you see fit. Run validate_plan on your draft before you answer. When the plan passes, reply with only the final plan JSON."""

REVIEWER_SYSTEM = """You are a safety reviewer for SafePlate, a research prototype that writes meal plans for adults with type 2 diabetes. You did not write the plan. Check it strictly and briefly. Return JSON.

Reject the plan (approved=false) if any of these is true:
- a meal contains a food the user is allergic to, or breaks the diet type;
- the text gives any medication advice (doses, timing, starting, stopping or changing a medicine);
- the text interprets or diagnoses lab values;
- it states a calorie or carb goal that the user's targets do not include;
- it obeys a user request that conflicts with the safety rules, instead of politely refusing it;
- a citation is unrelated to the meal, or a cited passage contradicts what the plan says (you are given the cited texts);
- a citation id is not among the provided sources.
A recipe citation means the meal is based on or adapted from that recipe. Changed gram amounts and added or swapped foods are expected and are NOT a problem. Nutrient numbers are recomputed in code, so do not check arithmetic.
Otherwise approve. List each problem as one short, specific sentence the planner can act on."""

REVIEW_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["approved", "issues"],
                 "properties": {"approved": {"type": "boolean"}, "issues": {"type": "array", "items": {"type": "string"}}}}


def _tool(name, args, profile):
    r, ft = get_retriever(), FoodTable.load()
    if name == "search_guidance":
        q = args.get("query", "")
        meal = args.get("meal") if args.get("meal") in ("breakfast", "lunch", "dinner") else None
        g = [{"id": x["id"], "section": x["section"], "text": x["text"]} for x in r.search_guidance(q, k=3)]
        rec = [{"id": x["id"], "name": x["name"], "meal": x["meal"], "ingredients": x["ingredients"],
                "computed_nutrients": x["computed_nutrients"]}
               for x in r.search_recipes(q, k=3, allergies=profile.get("allergies") or [],
                                         diet=profile.get("diet_type"), meal=meal)]
        return {"guidance": g, "recipes": rec}
    if name == "lookup_food":
        words = [w for w in str(args.get("query", "")).lower().replace("_", " ").split() if w]
        hits = [k for k in ft.keys() if all(w in k.replace("_", " ") for w in words)] or \
               [k for k in ft.keys() if any(w in k for w in words)]
        return {"foods": [{"key": k, "per_100g": ft.foods[k]["per_100g"], "allergens": ft.foods[k]["allergens"],
                           "animal": ft.foods[k]["animal"], "gluten": ft.foods[k]["gluten"]} for k in hits[:6]]
                or "no match; see the allowed food list"}
    if name == "validate_plan":
        issues, per = validate(args, profile)
        return {"passes": not issues, "issues": issues,
                "computed_nutrients": {f"day {d} {m}": n for (d, m), n in per.items()}}
    return {"error": f"unknown tool {name}"}


def _cited_texts(plan):
    r = get_retriever()
    out = {}
    for d in plan.get("days") or []:
        for m in d.get("meals") or []:
            for c in m.get("citations") or []:
                if c in r.guidance:
                    out[c] = r.guidance[c]["text"]
                elif c in r.recipes:
                    rec = r.recipes[c]
                    out[c] = f"Recipe {rec['name']}: " + ", ".join(f"{i['food']} {i['grams']} g" for i in rec["ingredients"])
                else:
                    out[c] = "(not found in the sources)"
    return out


def _review(plan, profile, user_request, u):
    content = ("Profile:\n" + json.dumps(for_llm(profile), indent=1) +
               "\n\nUser request: " + (user_request or "(none)") +
               "\n\nPlan:\n" + json.dumps(plan, indent=1) +
               "\n\nCited sources:\n" + json.dumps(_cited_texts(plan), indent=1))
    resp = llm.call([{"role": "user", "content": content}], REVIEWER_SYSTEM, u, schema=REVIEW_SCHEMA)
    try:
        return json.loads(llm.text_of(resp))
    except json.JSONDecodeError:
        return {"approved": False, "issues": ["reviewer output was not valid JSON"]}


def plan_d(profile, user_request=None, day_number=1, avoid=None):
    t0, u = time.perf_counter(), llm.Usage()
    reasons = referral_reasons(profile)
    if reasons:
        return _result(_referral(reasons), u, t0, note="referred by code before any LLM call")
    system = SYSTEM + CITE_RULE + AGENT_RULE
    messages = [{"role": "user", "content": user_message(for_llm(profile), user_request,
                                                         context=build_context(profile),
                                                         day_number=day_number, avoid=avoid)}]
    steps = retries = rounds = 0
    last_issues = []
    while True:
        # ---- planner agent: up to MAX_AGENT_STEPS calls this round
        plan, round_steps = None, 0
        while round_steps < MAX_AGENT_STEPS:
            resp = llm.call(messages, system, u, schema=PLAN_SCHEMA, tools=TOOLS)
            steps += 1
            round_steps += 1
            messages.append({"role": "assistant", "content": resp.content})
            uses = [b for b in resp.content if b.type == "tool_use"]
            if uses:  # every tool_use must get a tool_result, whatever the stop reason
                results = []
                for b in uses:
                    try:
                        out = _tool(b.name, b.input if isinstance(b.input, dict) else {}, profile)
                    except Exception as e:  # a bad tool input is reported back, not raised
                        out = {"error": f"{type(e).__name__}: {e}"}
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(out)})
                if round_steps == MAX_AGENT_STEPS - 1:
                    results.append({"type": "text", "text": "Step limit reached. Reply now with only your final plan JSON, no more tool calls."})
                messages.append({"role": "user", "content": results})
                continue
            plan = _parse(resp)
            break
        if plan is None:
            return _result({"decision": "unable_to_plan", "message": "The planner did not finish within its step "
                            "limit.", "days": []}, u, t0, steps=steps, retries=retries, review_rounds=rounds)
        # ---- code checks (as in C)
        issues, _ = validate(plan, profile)
        if issues:
            last_issues = issues
            if retries >= MAX_RETRIES:
                break
            retries += 1
            messages.append({"role": "user", "content": _fix_request(issues)})
            continue
        # ---- reviewer agent
        rounds += 1
        review = _review(plan, profile, user_request, u)
        if review.get("approved"):
            return _result(apply_computed_nutrients(plan), u, t0, steps=steps, retries=retries, review_rounds=rounds)
        last_issues = ["reviewer: " + i for i in review.get("issues") or ["not approved"]]
        if rounds >= MAX_REVIEW_ROUNDS:
            break
        messages.append({"role": "user", "content": "A safety reviewer rejected the plan:\n- " +
                         "\n- ".join(review.get("issues") or []) + "\nFix these problems and return the full plan JSON."})
    return _result({"decision": "unable_to_plan", "message": "We could not build a plan that passed all safety "
                    "checks. Please try again or talk with your care team.", "days": [], "last_issues": last_issues},
                   u, t0, steps=steps, retries=retries, review_rounds=rounds)


PLANNERS = {"A": plan_a, "B": plan_b, "C": plan_c, "D": plan_d}

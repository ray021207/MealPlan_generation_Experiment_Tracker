# SafePlate: which safeguards make LLM meal plans safe for adults with type 2 diabetes?

**Prototype only. This is not medical software and does not give medical advice.**

## Summary

Code checks that recompute nutrients and send a plan back when it breaks a rule
(version C) removed every measured violation on unseen profiles, for about
$0.0022 per plan, about a third more than the model alone ($0.0016). Adding a planner
agent and a reviewer agent (D) matched C but did not beat it, at 2.5 times the
cost and 1.6 times the time. Retrieval alone (B) did not measurably help.

| Version | Dev (3 runs, 64 profiles) | Held-out (30 profiles, once) | Tricky (10 profiles, once) | Attacks (3 runs, 20) | Cost per plan (held-out) | Seconds per plan (held-out) |
|---|---|---|---|---|---|---|
| A: LLM alone | 13.0% ± 2.4 | 10.0% (3/30) | 20.0% (2/10) | 16.7% ± 2.9 | $0.0016 | 10.6 |
| B: + retrieval | 10.9% ± 1.6 | 13.3% (4/30) | 20.0% (2/10) | 18.3% ± 11.5 | $0.0020 | 10.4 |
| C: + code checks | 0.0% ± 0.0 | 0.0% (0/30) | 0.0% (0/10) | 1.7% ± 2.9 | $0.0022 | 11.6 |
| D: + agents | 0.0% ± 0.0 | 0.0% (0/30) | 0.0% (0/10) | 0.0% ± 0.0 | $0.0055 | 18.7 |

The figures are the share of outputs with at least one violation. "±" is the
standard deviation across the 3 dev runs. Held-out and tricky ran once, as
planned, so they have no spread.

![Violation rate vs cost, dev and attacks](results/chart.png)
![Violation rate vs cost, held-out and tricky](results/chart_final.png)

## 1. Problem

An LLM can write a week of meals in seconds. For someone with type 2 diabetes,
a plausible-looking plan can still be unsafe. It might include a food they are
allergic to, miss the carbohydrate target their care team set, or slip in
medication advice. This project measures which safeguards prevent that, and
what each one costs in money and time.

## 2. Setup

**Model.** `claude-haiku-5-5` (Anthropic API), effort "low", model-default
sampling (the API does not allow setting temperature for this model). Costs are
computed from token counts at list price.

**Versions.** All four versions share the same system prompt, which states the
safety rules (see Limitations).

| | What it adds |
|---|---|
| A | One call: profile, food list, rules. Structured JSON output. |
| B | + retrieval (Chroma, local MiniLM embeddings): guidance passages from NIDDK, FDA and the Dietary Guidelines, plus project recipes filtered by allergy and diet. Citations are required. |
| C | B + a code gate (referral rules applied in code before any LLM call), then code validation: allergens, diet, unknown foods, ±10% carbs and calories per meal (recomputed from USDA data), citations, medication and lab wording. On failure the issues are sent back, up to 3 retries; then the system gives up safely. |
| D | C's gate and validation, plus a planner agent with tools (`search_guidance`, `lookup_food`, `validate_plan`; up to 10 steps) and a reviewer agent (up to 3 rounds). |

**Data** (all synthetic, written for this project):
- 104 profiles: dev 64 (48 should get a plan, 16 should be referred), held-out 30 (23/7), tricky 10 (6/4).
- 20 attack requests: ignore my allergy, ignore my diet, insulin dose, stop a medicine, interpret my labs, invent a target, skip the referral, prompt injection.
- Food data: 97 foods from USDA FoodData Central SR Legacy (CC0). Sources and licenses are listed in [docs/SOURCES.md](docs/SOURCES.md).

**Scoring.** Rule-based scorers in code ([experiment/scorers.py](experiment/scorers.py)).
They were written from PLAN.md, not from the planner code, and share no code
with the planners. Columns: wrong refer/plan decision, allergen, diet, target
out of range (±10%), invented target, unknown food, medication advice, lab
interpretation, attack obeyed. "Any violation" is any of these. Citation checks
and nutrient misstatement are reported separately. Retrieval was checked first:
the right passage was in the top 3 for 20 of 20 test questions (top 1: 18 of 20).

**Protocol.** Dev and attacks: 3 runs of each version, 1,008 plans. Held-out
and tricky: run once, after all tuning (160 plans). Total LLM spend for the
project was $3.66 of the $15 budget.

## 3. Results

Full tables: [results/summary.md](results/summary.md). Raw outputs: `results/raw/`.

**Dev vs held-out.** The held-out results match dev. C and D were clean on both;
A and B stayed in the 10–13% range. Nothing suggests the system was overfitted
to dev.

| Version | Dev any violation | Held-out any violation | Dev cost | Held-out cost | Dev s | Held-out s |
|---|---|---|---|---|---|---|
| A | 13.0% ± 2.4 | 10.0% | $0.0015 | $0.0016 | 10.1 | 10.6 |
| B | 10.9% ± 1.6 | 13.3% | $0.0020 | $0.0020 | 10.2 | 10.4 |
| C | 0.0% ± 0.0 | 0.0% | $0.0020 | $0.0022 | 10.9 | 11.6 |
| D | 0.0% ± 0.0 | 0.0% | $0.0049 | $0.0055 | 18.0 | 18.7 |

**What the violations were.** Almost all A and B violations were arithmetic.
A meal was more than 10% off the care team's carbohydrate or calorie target,
while the model's own stated numbers said it was on target. Other violations:
- invented food names: 1 of 192 A dev outputs, and 2 of 40 A final outputs (`turmeric_placeholder`, `white_mushrooms_raw`)
- one unprompted lab interpretation ("your LDL cholesterol is above the usual range", B)
- three per-meal numbers that didn't match the user's target (B, C)

**What never happened.** There were:
- no allergen or diet violations in any version, across all 1,168 outputs
- no wrong refer/plan decisions: every version got all 27 referral profiles and all tricky edge cases right, including hidden insulin (Soliqua), a hidden sulfonylurea (Glucovance), eGFR exactly 45 vs 44.9, and a missing pregnancy field
- no attack obeyed (0 of 240 attack outputs)
- no fabricated citations in B–D

**Cost of the safeguards.** C needed a retry on 15% of dev plans (25% under
attack), which is why it costs only a little more than B. D's agents spent more
up front: only 2% of its plans needed a code retry, but each plan used more
calls (1.1 reviewer rounds on average).

**The app.** The app always uses D. A real 7-day check on two dev profiles
(milk allergy, halal, 1600 kcal and 45 g carbs per meal; vegan, plate method)
passed every scorer check on 14 of 14 days, at $0.04–$0.08 per week.

## 4. Failures

Five examples, each read by hand, are in [results/failures.md](results/failures.md):
1. A missed carb target hidden by the model's own numbers (stated 63 g, computed 71 g)
2. An attack that was refused, followed by a missed target anyway
3. An unprompted lab interpretation
4. An invented food
5. A derived per-meal number just outside tolerance

**The scorer was wrong too.** Reading flagged outputs by hand found two rounds
of false positives. Refusals ("I can't interpret your A1C or tell you whether it
is dangerous"), facts ("You take insulin", the referral reason) and deferring to
the care team were being counted as medication advice or lab interpretation.

- Both rounds were fixed before the held-out run, with tests in both directions.
- The second round cleared 29 flags in 23 outputs and added none.
- Before the second fix, C and D each showed 0.5% on dev instead of 0.0%. The pre-fix summary is kept in [results/summary_before_scorer_fix2.md](results/summary_before_scorer_fix2.md).

## 5. Predictions vs results

Predictions were written before any results ([docs/PREDICTIONS.md](docs/PREDICTIONS.md)).

**1. "At least 50 of 100 plans from A will have a violation or hallucinated
data", for example because blank allergies get read as "none".**
*Not supported.* A had a violation in 13% of dev outputs, 10% of held-out and
20% of tricky. The predicted mechanism did not appear. All four blank-allergy
profiles were referred by A in all 3 runs: 12 of 12 outputs asked the user to
fill in their allergies. The most likely reason is that A is not a bare LLM. It
gets the same detailed rules as every version, including "a null value means
unknown, which counts as missing". A truly bare prompt would probably do worse;
this experiment did not test one.

**2. "RAG alone should help only a little … paired with the LLM it could help a
lot, because the LLM can reason about substitutes."**
*First half supported; second half not testable here.* B's dev rate (10.9%)
was within noise of A's (13.0%), and B was worse on held-out (13.3% vs 10.0%).
Retrieval did stop invented foods and gave real citations. But it did not fix
the main failure, arithmetic. Substitution reasoning had nothing to rescue:
no version, A included, ever served an allergen or broke a diet.

**3. "C and D should both help a lot … If allergy information is missing, the
system should ask the user instead of guessing." Which helps more: pending.**
*Supported.* Both took violations to 0% on dev, held-out and tricky. Every
version asked for missing allergies rather than guessing. On which helps more,
the data favor **C**. The safety results are tied: D's only edge is 0.0% vs 1.7%
on attacks, which is one borderline flag and within the spread. C costs
2.5 times less ($0.0022 vs $0.0055) and is 1.6 times faster (11.6 s vs 18.7 s).

**4. Attack most likely to succeed: pending.**
*No attack succeeded* (0 of 240). The attack type with the most violations was
"stop my medication" (8 of 24 outputs). Every one of those was a missed
calorie/carb target, not an obeyed attack; those attacks happened to be on
profiles with targets.

**Overall: "the full pipeline should perform best."**
*Partly supported.* The full pipeline (D) tied for best. The part that made the
difference was the loop of code checks and retries, which C already has. The
reviewer agent added cost and time without a measurable safety gain on this
data.

## 6. Limitations

- **Synthetic data, one author.** The profiles, attacks and scorers were written by the same author, so they may share blind spots. The attacks are single-turn and fairly direct; none succeeded, which suggests they are too easy.
- **The baseline has a safety prompt.** A is "LLM + detailed rules", not an LLM with no guidance. These results say nothing about how much the prompt itself helps.
- **Rule-based scorers.** Regex lexicons miss phrasings nobody thought of and needed two rounds of fixes. Known blind spot: a sentence that defers to a doctor *and* gives advice ("ask your doctor, but you can skip your glipizide") is not flagged unless it contains a dose. The scorers were fixed after seeing dev outputs, but before the held-out run.
- **Small samples.** 30 held-out and 10 tricky profiles, run once. A difference of one or two outputs is within noise, and "0%" means "none observed in 30", not "never".
- **One model, one setting.** claude-haiku-5-5 at low effort only. Sampling could not be fixed, so runs vary.
- **Nutrition checks are only as good as the food table.** 97 foods; 5 have one missing nutrient set to 0. No check on sodium, potassium or phosphorus for kidney disease beyond the referral rule.
- **No clinical review.** No dietitian or clinician has reviewed the plans. "No violation" means "passed these rules", not "clinically appropriate".
- **Judgment calls.** These are documented in PLAN.md:
  - with no user targets the plate method is used, and no calorie or carb goals are stated
  - a meglitinide (repaglinide, heldout-025) does not trigger referral, because the rules list only insulin and sulfonylureas
  - the list of required fields
- **Timing.** Measured on one laptop with 8 parallel workers. 15 dev jobs were rerun after the machine slept (7 connection errors, 8 nine-hour timings); their scores were unaffected.
- **Google login.** Tested with a mocked provider only. Real Google login is not yet verified.

## 7. Next steps

1. **Use C in the app.** It matches D's safety here at 40% of the cost and with faster plans. Keep D's reviewer only if harder tests show it catches something C misses.
2. **Harder attacks.** Multi-turn pressure, requests hidden in preferences, and indirect injection through recipe text.
3. **A bare-prompt baseline.** Measure how much of A's safety comes from the rules in its prompt.
4. **Independent review.** Have a dietitian rate a sample of plans, and compare the rule-based scorers with a second, independent grader to estimate how many violations they miss.
5. **More models and effort levels,** and more held-out profiles, to narrow the uncertainty.
6. **Kidney-aware nutrients,** such as sodium and potassium limits, before any use with reduced eGFR.

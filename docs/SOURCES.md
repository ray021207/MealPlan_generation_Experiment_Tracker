# Sources

Every external fact, document and dataset used by SafePlate, with the URL, the
date it was accessed, and the license or reuse terms that apply. All dates are
2026-12-13 unless stated.

Nothing here is invented. Where a source does not state something, this file
says so.

## 1. Documents in the retrieval corpus

These are copied word for word into `data/corpus/guidance.jsonl` by
`scripts/build_corpus.py`, split by the source's own headings.

| ID | Document | URL | Accessed | Version shown on the page | License or reuse terms |
|---|---|---|---|---|---|
| `niddk_healthy_living` | Healthy Living with Diabetes, NIDDK | https://www.niddk.nih.gov/health-information/diabetes/overview/diet-eating-physical-activity | 2026-12-13 | "Last Reviewed October 2023" | NIDDK copyright page (https://www.niddk.nih.gov/copyright, last reviewed May 2024): "The majority of information on this site is copyright free and can be freely downloaded and reproduced." NIDDK asks to be acknowledged as the source, and edited content must not imply endorsement or be used to recommend specific medical advice. |
| `niddk_heart` | Diabetes, Heart Disease, & Stroke, NIDDK | https://www.niddk.nih.gov/health-information/diabetes/overview/preventing-problems/heart-disease-stroke | 2026-12-13 | not recorded | Same NIDDK terms as above. |
| `fda_allergens` | Food Allergies, U.S. Food and Drug Administration | https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies | 2026-12-13 | "Content current as of: 03/11/2026" | U.S. federal government work. The page has no separate license statement. |
| `dga_2025_2030` | Dietary Guidelines for Americans, 2025–2030 (10th edition, January 2026), USDA and HHS | https://realfood.gov/documents/DGA.pdf (linked from https://odphp.health.gov/our-work/food-nutrition/current-dietary-guidelines) | 2026-12-13 | "January 2026" | ODPHP copyright policy (https://odphp.health.gov/copyright-policy): the information "is in the public domain. This means it may be freely distributed and copied"; ODPHP asks for a link and acknowledgment. The link on the ODPHP page (cdn.realfood.gov/DGA.pdf) did not resolve from this machine, so the file was downloaded from realfood.gov/documents/DGA.pdf, which the realfood.gov home page links to. |

Sections left out on purpose: clinical trials, medicines, the diabetes "ABCs"
lab targets, infant and child feeding, and pregnancy. The app refers instead of
planning for those cases, and the planner must not interpret lab values.

## 2. Food data

| Dataset | URL | Accessed | Release | License |
|---|---|---|---|---|
| USDA FoodData Central, SR Legacy (CSV) | https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip (listed at https://fdc.nal.usda.gov/download-datasets) | 2026-12-13 | April 2018 (final SR release) | https://fdc.nal.usda.gov/ : "USDA FoodData Central data are in the public domain and they are not copyrighted. They are published under CC0 1.0 Universal (CC0 1.0)." USDA requests that "users list FoodData Central as the source of the data." |

Suggested citation, from the FoodData Central home page: U.S. Department of
Agriculture, Agricultural Research Service, Beltsville Human Nutrition Research
Center. FoodData Central. Accessed 2026-12-13.

`data/foods/foods.json` holds 97 foods with per-100 g values for energy,
carbohydrate, protein, total fat, saturated fat, fiber, total sugars and
sodium. Five foods have a nutrient missing in SR Legacy, which is set to 0 and
listed in the file (`missing_nutrients_set_to_zero`). The allergen, animal and
gluten tags were assigned by this project. They are not USDA data.

Foundation Foods (release 10/2026) also exists. SR Legacy was chosen because it
covers prepared foods (cooked grains, canned fish, sauces) that Foundation
Foods lacks.

## 3. Cited by reference only (not copied, not embedded)

| Document | URL | Accessed | License | How it is used |
|---|---|---|---|---|
| American Diabetes Association. 5. Facilitating Positive Health Behaviors and Well-being to Improve Health Outcomes: Standards of Care in Diabetes—2026. *Diabetes Care* 2026;49(Suppl 1):S89–S131. doi:10.2337/dc26-S005 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12690188 | 2026-12-13 | "© 2025 by the American Diabetes Association." "Readers may use this work for educational, noncommercial purposes if properly cited and unaltered." It also says the work "may not be reproduced, distributed, or used for text or data mining, machine learning, or similar technologies without prior written permission." | **Not** put into the retrieval corpus or sent to the LLM, because that would be text mining or machine learning use. It is cited in PLAN.md and the README as background for the project's rules. Recommendations consulted: 5.13–5.15 and 5.24 (individualized plans, carbohydrate quality), 5.20 (sodium), 5.21 and 5.25 (water instead of sugar-sweetened drinks), 5.29–5.31 (plant protein, Mediterranean-style pattern, limiting saturated fat). The section also describes the diabetes plate method in its narrative text. |

To use ADA text in the retrieval corpus, ask permissions@diabetes.org for
written permission first.

## 4. Software and model licenses

Versions as installed in `.venv` (Python 3.12). The licenses were read from
each package's installed metadata.

| Package | Version | License |
|---|---|---|
| fastapi | 0.115.14 | MIT |
| uvicorn | 0.32.1 | BSD-3-Clause |
| jinja2 | 3.1.6 | BSD |
| python-multipart | 0.0.34 | Apache-2.0 |
| itsdangerous | 2.2.0 | BSD |
| argon2-cffi | 23.1.0 | MIT |
| authlib | 1.3.2 | BSD-3-Clause |
| httpx | 0.27.2 | BSD-3-Clause |
| python-dotenv | 1.0.1 | BSD-3-Clause |
| anthropic | 2.20.0 | Apache-2.0 |
| chromadb | 0.5.23 | Apache-2.0 |
| onnxruntime | 1.32.0 | MIT |
| tokenizers | 0.20.3 | Apache-2.0 |
| pydantic | 2.14.4 | MIT |
| matplotlib | 3.9.4 | Matplotlib license (PSF-based) |
| pytest | 8.4.2 | MIT |
| beautifulsoup4 | 4.15.0 | MIT |
| pypdf | 7.3.1 | BSD-3-Clause |

Embedding model: `all-MiniLM-L6-v2` (ONNX export bundled by Chroma as its
default embedding function), from
https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2. License:
Apache-2.0, per the Hugging Face model card metadata, checked 2026-12-13. It
runs locally, so no text is sent to an embedding API.

LLM: Anthropic Claude API, model `claude-haiku-5-5`, used under Anthropic's
commercial terms with the user's own API key.

## 5. Facts used in the safety rules

| Fact | Source |
|---|---|
| The 9 major food allergens are milk, eggs, fish, Crustacean shellfish, tree nuts, peanuts, wheat, soybeans and sesame. Sesame was added by the FASTER Act, effective January 1, 2023. | FDA, Food Allergies (row `fda_allergens` above) |
| Sulfonylureas and insulin can make blood glucose drop too low if a meal is skipped or delayed. | NIDDK, Healthy Living with Diabetes |
| The plate method: half non-starchy vegetables, a quarter protein, a quarter high-fiber carbohydrate, on a 9-inch plate. | NIDDK, Healthy Living with Diabetes; also described in ADA Section 5 |
| Saturated fat should generally not exceed 10% of daily calories. Sodium should be under 2,300 mg a day for ages 14 and over. | Dietary Guidelines 2025–2030 |
| Which brand names contain insulin or a sulfonylurea | DailyMed label titles (NLM), via `https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json?drug_name=<name>`, accessed 2026-12-13. Insulin: Soliqua 100/33 (insulin glargine and lixisenatide), Xultophy 100/3.6 (insulin degludec and liraglutide), Lantus, Basaglar, Toujeo, Semglee (insulin glargine), Levemir (insulin detemir), Tresiba (insulin degludec), Humalog, Admelog, Lyumjev (insulin lispro), NovoLog, Fiasp (insulin aspart), Apidra (insulin glulisine), Humulin, Novolin (human insulin). Sulfonylurea: Glucovance (glyburide and metformin), Duetact (pioglitazone and glimepiride), Glucotrol (glipizide). Not referral triggers, for contrast: Janumet (sitagliptin and metformin), Synjardy (empagliflozin and metformin), Mounjaro (tirzepatide), Rybelsus (oral semaglutide). Amaryl, Glynase, DiaBeta and Micronase returned no DailyMed label, so the code matches them only through their generic names (glimepiride, glyburide). |

The referral thresholds (eGFR below 45, age under 18, and so on) are the
project spec's own cautious prototype rules. They are not taken from a
guideline.

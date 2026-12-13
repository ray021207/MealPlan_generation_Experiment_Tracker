"""Build data/foods/foods.json from USDA FoodData Central SR Legacy (CC0 1.0).

Nutrient values come from SR Legacy (per 100 g). Allergen and diet tags are
assigned by the project (see PLAN.md section 5).

Usage: python scripts/build_foods.py [path to SR Legacy CSV folder]
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SR = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    ROOT / "data/sources/raw/sr/FoodData_Central_sr_legacy_food_csv_2018-04")

NUTRIENTS = {"1008": "kcal", "1005": "carbs_g", "1003": "protein_g", "1004": "fat_g",
             "1258": "sat_fat_g", "1079": "fiber_g", "2000": "sugar_g", "1093": "sodium_mg"}

# key: (fdc_id, allergens, animal, gluten)
# animal: none | dairy | egg | fish | shellfish | poultry | meat | pork
FOODS = {
    "chicken_breast_roasted": (171477, [], "poultry", False),
    "turkey_ground_cooked": (171506, [], "poultry", False),
    "salmon_atlantic_cooked": (175168, ["fish"], "fish", False),
    "cod_atlantic_cooked": (171956, ["fish"], "fish", False),
    "tuna_light_canned_water": (173709, ["fish"], "fish", False),
    "shrimp_cooked": (175180, ["shellfish"], "shellfish", False),
    "egg_whole_hardboiled": (173424, ["egg"], "egg", False),
    "egg_whole_raw": (171287, ["egg"], "egg", False),
    "egg_white_raw": (172183, ["egg"], "egg", False),
    "tofu_firm": (172475, ["soy"], "none", False),
    "tempeh_cooked": (172467, ["soy"], "none", False),
    "edamame_prepared": (168411, ["soy"], "none", False),
    "lentils_boiled": (172421, [], "none", False),
    "chickpeas_boiled": (173757, [], "none", False),
    "black_beans_boiled": (173735, [], "none", False),
    "kidney_beans_boiled": (173740, [], "none", False),
    "beef_ground_93_cooked": (174755, [], "meat", False),
    "beef_sirloin_broiled": (168634, [], "meat", False),
    "pork_tenderloin_roasted": (168250, [], "pork", False),
    "greek_yogurt_plain_nonfat": (170894, ["milk"], "dairy", False),
    "cottage_cheese_1pct": (173417, ["milk"], "dairy", False),
    "milk_1pct": (170872, ["milk"], "dairy", False),
    "cheddar_cheese": (173414, ["milk"], "dairy", False),
    "feta_cheese": (173420, ["milk"], "dairy", False),
    "mozzarella_part_skim": (170847, ["milk"], "dairy", False),
    "parmesan_grated": (171247, ["milk"], "dairy", False),
    "soymilk_unsweetened": (172446, ["soy"], "none", False),
    "peanut_butter_unsalted": (172470, ["peanut"], "none", False),
    "almonds": (170567, ["tree_nut"], "none", False),
    "walnuts": (170187, ["tree_nut"], "none", False),
    "chia_seeds": (170554, [], "none", False),
    "pumpkin_seeds": (170556, [], "none", False),
    "sunflower_seeds": (170562, [], "none", False),
    "tahini": (170189, ["sesame"], "none", False),
    "hummus": (174289, ["sesame"], "none", False),
    "brown_rice_cooked": (169704, [], "none", False),
    "quinoa_cooked": (168917, [], "none", False),
    "oats_dry": (173904, [], "none", False),
    "whole_wheat_bread": (172688, ["wheat"], "none", True),
    "whole_wheat_pasta_cooked": (168910, ["wheat"], "none", True),
    "barley_pearled_cooked": (170285, [], "none", True),
    "bulgur_cooked": (170287, ["wheat"], "none", True),
    "corn_tortilla": (175036, [], "none", False),
    "whole_wheat_tortilla": (174081, ["wheat"], "none", True),
    "wild_rice_cooked": (168897, [], "none", False),
    "buckwheat_groats_cooked": (170686, [], "none", False),
    "broccoli_boiled": (169967, [], "none", False),
    "spinach_raw": (168462, [], "none", False),
    "kale_raw": (168421, [], "none", False),
    "red_bell_pepper_raw": (170108, [], "none", False),
    "carrots_raw": (170393, [], "none", False),
    "tomato_raw": (170457, [], "none", False),
    "cucumber_raw": (168409, [], "none", False),
    "zucchini_boiled": (169292, [], "none", False),
    "cauliflower_boiled": (170397, [], "none", False),
    "green_beans_boiled": (169141, [], "none", False),
    "mushrooms_white_raw": (169251, [], "none", False),
    "onion_raw": (170000, [], "none", False),
    "garlic_raw": (169230, [], "none", False),
    "asparagus_boiled": (168390, [], "none", False),
    "brussels_sprouts_boiled": (169971, [], "none", False),
    "cabbage_raw": (169975, [], "none", False),
    "romaine_raw": (169247, [], "none", False),
    "sweet_potato_baked": (168483, [], "none", False),
    "butternut_squash_baked": (169296, [], "none", False),
    "eggplant_boiled": (169229, [], "none", False),
    "celery_raw": (169988, [], "none", False),
    "tomatoes_canned_no_salt": (170138, [], "none", False),
    "peas_green_boiled": (170017, [], "none", False),
    "corn_kernels_boiled": (168399, [], "none", False),
    "apple_raw": (171688, [], "none", False),
    "banana_raw": (173944, [], "none", False),
    "blueberries_raw": (171711, [], "none", False),
    "strawberries_raw": (167762, [], "none", False),
    "orange_raw": (169097, [], "none", False),
    "pear_raw": (169118, [], "none", False),
    "raspberries_raw": (167755, [], "none", False),
    "avocado_raw": (171705, [], "none", False),
    "lemon_juice": (167747, [], "none", False),
    "lime_juice": (168156, [], "none", False),
    "olive_oil": (171413, [], "none", False),
    "canola_oil": (172336, [], "none", False),
    "soy_sauce_low_sodium": (172473, ["soy", "wheat"], "none", True),
    "balsamic_vinegar": (172241, [], "none", False),
    "salsa": (174524, [], "none", False),
    "marinara_sauce_low_sodium": (171597, [], "none", False),
    "mustard_yellow": (172234, [], "none", False),
    "cumin": (170923, [], "none", False),
    "black_pepper": (170931, [], "none", False),
    "cinnamon": (171320, [], "none", False),
    "paprika": (171329, [], "none", False),
    "chili_powder": (171319, [], "none", False),
    "oregano_dried": (171328, [], "none", False),
    "ginger_raw": (169231, [], "none", False),
    "basil_fresh": (172232, [], "none", False),
    "cilantro_raw": (169997, [], "none", False),
    "salt": (173468, [], "none", False),
}


def main():
    desc = {}
    with open(SR / "food.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            desc[r["fdc_id"]] = r["description"]
    wanted = {str(v[0]) for v in FOODS.values()}
    vals = {i: {} for i in wanted}
    with open(SR / "food_nutrient.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["fdc_id"] in wanted and r["nutrient_id"] in NUTRIENTS:
                vals[r["fdc_id"]][NUTRIENTS[r["nutrient_id"]]] = round(float(r["amount"]), 3)
    out = {}
    for key, (fdc, allergens, animal, gluten) in FOODS.items():
        fid = str(fdc)
        per = {n: vals[fid].get(n, 0.0) for n in NUTRIENTS.values()}
        missing = [n for n in NUTRIENTS.values() if n not in vals[fid]]
        out[key] = {"fdc_id": fdc, "description": desc[fid], "per_100g": per,
                    "missing_nutrients_set_to_zero": missing,
                    "allergens": allergens, "animal": animal, "gluten": gluten}
    dest = ROOT / "data/foods/foods.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({
        "source": "USDA FoodData Central, SR Legacy (April 2018 release), CC0 1.0",
        "source_url": "https://fdc.nal.usda.gov/download-datasets",
        "units": "per 100 g edible portion",
        "foods": out}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} foods written; foods with a missing nutrient:",
          {k: v["missing_nutrients_set_to_zero"] for k, v in out.items() if v["missing_nutrients_set_to_zero"]})


if __name__ == "__main__":
    main()

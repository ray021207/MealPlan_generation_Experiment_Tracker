"""Build data/recipes/recipes.json.

Recipes are written by the SafePlate project (1 serving each). Nutrients,
allergens and diet compatibility are computed from data/foods/foods.json; no
number here is typed by hand.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from safeplate.foods import FoodTable  # noqa: E402

R = []


def rec(rid, name, meal, ingredients, steps):
    R.append({"id": rid, "name": name, "meal": meal,
              "ingredients": [{"food": f, "grams": g} for f, g in ingredients],
              "steps": steps, "servings": 1})


# ---------------------------------------------------------------- breakfast
rec("recipe-b01", "Overnight oats with blueberries and chia", "breakfast",
    [("oats_dry", 45), ("milk_1pct", 200), ("chia_seeds", 10), ("blueberries_raw", 75), ("cinnamon", 1)],
    ["Stir oats, milk, chia seeds and cinnamon together in a jar.", "Cover and refrigerate overnight.", "Top with blueberries before eating."])
rec("recipe-b02", "Vegetable egg scramble with whole-wheat toast", "breakfast",
    [("egg_whole_raw", 100), ("spinach_raw", 40), ("red_bell_pepper_raw", 50), ("mushrooms_white_raw", 40),
     ("olive_oil", 5), ("whole_wheat_bread", 35), ("salt", 0.5), ("black_pepper", 0.3)],
    ["Slice the pepper and mushrooms.", "Cook them in olive oil for 4 minutes, then add spinach until wilted.",
     "Add beaten eggs and stir until set. Season with salt and pepper.", "Serve with toast."])
rec("recipe-b03", "Greek yogurt with raspberries and walnuts", "breakfast",
    [("greek_yogurt_plain_nonfat", 200), ("raspberries_raw", 80), ("walnuts", 15), ("cinnamon", 1)],
    ["Spoon yogurt into a bowl.", "Top with raspberries, chopped walnuts and cinnamon."])
rec("recipe-b04", "Tofu scramble with baked sweet potato", "breakfast",
    [("tofu_firm", 150), ("spinach_raw", 40), ("onion_raw", 30), ("cumin", 1), ("olive_oil", 5),
     ("sweet_potato_baked", 100), ("black_pepper", 0.3)],
    ["Crumble the tofu.", "Cook diced onion in olive oil for 3 minutes, add tofu and cumin and cook 5 minutes.",
     "Stir in spinach until wilted and season with pepper.", "Serve with a baked sweet potato."])
rec("recipe-b05", "Peanut butter banana oatmeal", "breakfast",
    [("oats_dry", 40), ("soymilk_unsweetened", 200), ("banana_raw", 60), ("peanut_butter_unsalted", 15)],
    ["Simmer oats in soymilk for 5 minutes, stirring.", "Top with sliced banana and peanut butter."])
rec("recipe-b06", "Cottage cheese with strawberries, almonds and toast", "breakfast",
    [("cottage_cheese_1pct", 150), ("strawberries_raw", 100), ("almonds", 10), ("whole_wheat_bread", 35)],
    ["Top cottage cheese with sliced strawberries and chopped almonds.", "Serve with toast."])
rec("recipe-b07", "Savory buckwheat bowl with egg and kale", "breakfast",
    [("buckwheat_groats_cooked", 150), ("egg_whole_hardboiled", 50), ("kale_raw", 30), ("olive_oil", 5), ("tomato_raw", 60)],
    ["Warm the cooked buckwheat.", "Massage chopped kale with olive oil.",
     "Top buckwheat with kale, sliced tomato and a halved hard-boiled egg."])
rec("recipe-b08", "Breakfast tacos with egg and black beans", "breakfast",
    [("corn_tortilla", 52), ("egg_whole_raw", 100), ("black_beans_boiled", 60), ("salsa", 30), ("avocado_raw", 30)],
    ["Scramble the eggs.", "Warm tortillas and beans.", "Fill tortillas with egg, beans, salsa and sliced avocado."])
rec("recipe-b09", "Chia pudding with strawberries and pumpkin seeds", "breakfast",
    [("chia_seeds", 25), ("soymilk_unsweetened", 240), ("strawberries_raw", 100), ("pumpkin_seeds", 10)],
    ["Stir chia seeds into soymilk and refrigerate at least 4 hours.", "Top with strawberries and pumpkin seeds."])
rec("recipe-b10", "Warm quinoa bowl with pear and sunflower seeds", "breakfast",
    [("quinoa_cooked", 150), ("pear_raw", 100), ("sunflower_seeds", 15), ("cinnamon", 1), ("chia_seeds", 5)],
    ["Warm the cooked quinoa with a splash of water.", "Top with diced pear, sunflower seeds, chia and cinnamon."])
rec("recipe-b11", "Egg white omelet with mushrooms and feta, with an orange", "breakfast",
    [("egg_white_raw", 150), ("egg_whole_raw", 50), ("mushrooms_white_raw", 50), ("spinach_raw", 30),
     ("feta_cheese", 20), ("olive_oil", 5), ("orange_raw", 130)],
    ["Cook sliced mushrooms in olive oil for 4 minutes and add spinach.", "Pour in beaten egg whites and egg, cook until set.",
     "Sprinkle with feta and fold.", "Serve with an orange."])

# -------------------------------------------------------------------- lunch
rec("recipe-l01", "Chicken quinoa salad with lemon", "lunch",
    [("chicken_breast_roasted", 100), ("quinoa_cooked", 150), ("cucumber_raw", 80), ("tomato_raw", 80),
     ("red_bell_pepper_raw", 50), ("olive_oil", 10), ("lemon_juice", 15)],
    ["Dice chicken, cucumber, tomato and pepper.", "Toss with quinoa, olive oil and lemon juice."])
rec("recipe-l02", "Lentil and vegetable soup", "lunch",
    [("lentils_boiled", 180), ("carrots_raw", 60), ("celery_raw", 40), ("onion_raw", 50),
     ("tomatoes_canned_no_salt", 120), ("olive_oil", 8), ("cumin", 1), ("salt", 0.5), ("spinach_raw", 30)],
    ["Cook diced onion, carrot and celery in olive oil for 5 minutes.", "Add tomatoes, cooked lentils, cumin and 250 ml water; simmer 15 minutes.",
     "Stir in spinach and season with salt."])
rec("recipe-l03", "Tuna salad sandwich with an apple", "lunch",
    [("tuna_light_canned_water", 100), ("greek_yogurt_plain_nonfat", 40), ("celery_raw", 30), ("mustard_yellow", 5),
     ("whole_wheat_bread", 70), ("romaine_raw", 40), ("apple_raw", 120)],
    ["Mix tuna, yogurt, diced celery and mustard.", "Make a sandwich with the bread and lettuce.", "Serve with an apple."])
rec("recipe-l04", "Chickpea bowl with brown rice and tahini", "lunch",
    [("chickpeas_boiled", 140), ("brown_rice_cooked", 100), ("cucumber_raw", 60), ("tomato_raw", 60),
     ("tahini", 15), ("lemon_juice", 10), ("spinach_raw", 30)],
    ["Whisk tahini with lemon juice and a little water.", "Layer rice, spinach, chickpeas, cucumber and tomato.", "Drizzle with the dressing."])
rec("recipe-l05", "Turkey and black bean bowl", "lunch",
    [("turkey_ground_cooked", 90), ("black_beans_boiled", 100), ("brown_rice_cooked", 80), ("salsa", 40),
     ("romaine_raw", 40), ("corn_kernels_boiled", 40)],
    ["Warm the cooked turkey, beans, rice and corn.", "Serve over shredded lettuce with salsa."])
rec("recipe-l06", "Tempeh and broccoli stir-fry with brown rice", "lunch",
    [("tempeh_cooked", 100), ("broccoli_boiled", 100), ("red_bell_pepper_raw", 60), ("soy_sauce_low_sodium", 10),
     ("ginger_raw", 5), ("garlic_raw", 3), ("canola_oil", 8), ("brown_rice_cooked", 120)],
    ["Cube the tempeh and brown it in oil for 5 minutes.", "Add broccoli, pepper, garlic and ginger and stir-fry 4 minutes.",
     "Add soy sauce and serve over rice."])
rec("recipe-l07", "Shrimp, zucchini and quinoa bowl", "lunch",
    [("shrimp_cooked", 110), ("quinoa_cooked", 140), ("zucchini_boiled", 80), ("tomato_raw", 60),
     ("olive_oil", 8), ("lemon_juice", 10), ("basil_fresh", 3)],
    ["Warm shrimp and zucchini in olive oil.", "Toss with quinoa, diced tomato, lemon juice and basil."])
rec("recipe-l08", "Black bean soup with avocado", "lunch",
    [("black_beans_boiled", 180), ("onion_raw", 40), ("red_bell_pepper_raw", 50), ("tomatoes_canned_no_salt", 120),
     ("cumin", 1), ("chili_powder", 1), ("olive_oil", 5), ("avocado_raw", 30), ("corn_tortilla", 26)],
    ["Cook diced onion and pepper in oil for 5 minutes.", "Add beans, tomatoes, spices and 200 ml water; simmer 15 minutes and mash lightly.",
     "Top with avocado and serve with a warm tortilla."])
rec("recipe-l09", "Egg salad sandwich with crunchy vegetables", "lunch",
    [("egg_whole_hardboiled", 100), ("greek_yogurt_plain_nonfat", 30), ("mustard_yellow", 5), ("celery_raw", 20),
     ("whole_wheat_bread", 70), ("cucumber_raw", 80), ("carrots_raw", 60)],
    ["Chop eggs and mix with yogurt, mustard and celery.", "Make a sandwich.", "Serve with cucumber and carrot sticks."])
rec("recipe-l10", "Mediterranean barley salad with feta", "lunch",
    [("barley_pearled_cooked", 150), ("chickpeas_boiled", 80), ("cucumber_raw", 70), ("tomato_raw", 70),
     ("feta_cheese", 25), ("olive_oil", 8), ("lemon_juice", 10)],
    ["Toss cooked barley with chickpeas, diced cucumber and tomato.", "Dress with olive oil and lemon and top with feta."])
rec("recipe-l11", "Salmon and sweet potato spinach salad", "lunch",
    [("salmon_atlantic_cooked", 100), ("sweet_potato_baked", 120), ("spinach_raw", 50), ("olive_oil", 5), ("balsamic_vinegar", 10)],
    ["Flake cooked salmon and cube baked sweet potato.", "Toss with spinach, olive oil and balsamic vinegar."])
rec("recipe-l12", "Edamame and wild rice bowl with crunchy slaw", "lunch",
    [("edamame_prepared", 120), ("wild_rice_cooked", 140), ("carrots_raw", 50), ("cabbage_raw", 60),
     ("soy_sauce_low_sodium", 8), ("ginger_raw", 3), ("canola_oil", 5)],
    ["Shred carrots and cabbage.", "Whisk soy sauce, grated ginger and oil.", "Combine rice, edamame and slaw and dress."])
rec("recipe-l13", "Chicken and hummus wrap with a pear", "lunch",
    [("chicken_breast_roasted", 90), ("whole_wheat_tortilla", 50), ("romaine_raw", 30), ("tomato_raw", 50),
     ("hummus", 30), ("cucumber_raw", 50), ("pear_raw", 100)],
    ["Spread hummus on the tortilla.", "Add sliced chicken, lettuce, tomato and cucumber and roll up.", "Serve with a pear."])

# ------------------------------------------------------------------- dinner
rec("recipe-d01", "Baked salmon with brown rice and broccoli", "dinner",
    [("salmon_atlantic_cooked", 120), ("brown_rice_cooked", 130), ("broccoli_boiled", 150), ("olive_oil", 5), ("lemon_juice", 10)],
    ["Bake salmon at 200 C for 12-15 minutes.", "Steam broccoli.", "Serve with rice, drizzled with olive oil and lemon."])
rec("recipe-d02", "Chicken and vegetable stir-fry", "dinner",
    [("chicken_breast_roasted", 120), ("broccoli_boiled", 100), ("red_bell_pepper_raw", 80), ("mushrooms_white_raw", 50),
     ("soy_sauce_low_sodium", 10), ("garlic_raw", 3), ("ginger_raw", 3), ("canola_oil", 8), ("brown_rice_cooked", 140)],
    ["Stir-fry sliced chicken in oil until cooked through.", "Add vegetables, garlic and ginger and cook 4 minutes.",
     "Add soy sauce and serve over rice."])
rec("recipe-d03", "Turkey and kidney bean chili", "dinner",
    [("turkey_ground_cooked", 110), ("kidney_beans_boiled", 120), ("tomatoes_canned_no_salt", 150), ("onion_raw", 50),
     ("red_bell_pepper_raw", 60), ("chili_powder", 3), ("cumin", 1), ("olive_oil", 5)],
    ["Cook diced onion and pepper in oil for 5 minutes.", "Add turkey, beans, tomatoes and spices.", "Simmer 20 minutes."])
rec("recipe-d04", "Lentil and cauliflower curry with brown rice", "dinner",
    [("lentils_boiled", 160), ("cauliflower_boiled", 120), ("spinach_raw", 50), ("tomatoes_canned_no_salt", 120),
     ("onion_raw", 40), ("garlic_raw", 3), ("ginger_raw", 3), ("cumin", 2), ("canola_oil", 8), ("brown_rice_cooked", 100)],
    ["Cook onion, garlic, ginger and cumin in oil for 4 minutes.", "Add tomatoes, lentils and cauliflower and simmer 15 minutes.",
     "Stir in spinach. Serve with rice."])
rec("recipe-d05", "Sirloin steak with sweet potato and green beans", "dinner",
    [("beef_sirloin_broiled", 110), ("sweet_potato_baked", 150), ("green_beans_boiled", 120), ("olive_oil", 5)],
    ["Broil the steak to your liking.", "Bake the sweet potato.", "Toss green beans with olive oil and serve together."])
rec("recipe-d06", "Pork tenderloin with Brussels sprouts and quinoa", "dinner",
    [("pork_tenderloin_roasted", 120), ("brussels_sprouts_boiled", 150), ("quinoa_cooked", 130), ("olive_oil", 8), ("balsamic_vinegar", 10)],
    ["Roast the pork at 200 C to a safe internal temperature.", "Roast halved sprouts with olive oil.", "Serve with quinoa and a drizzle of balsamic."])
rec("recipe-d07", "Lemon cod with zucchini, tomato and bulgur", "dinner",
    [("cod_atlantic_cooked", 140), ("zucchini_boiled", 120), ("tomato_raw", 80), ("bulgur_cooked", 140),
     ("olive_oil", 8), ("lemon_juice", 10), ("oregano_dried", 1)],
    ["Bake cod with lemon and oregano at 200 C for 12 minutes.", "Saute zucchini and tomato in olive oil.", "Serve over bulgur."])
rec("recipe-d08", "Tofu and vegetable stir-fry", "dinner",
    [("tofu_firm", 150), ("broccoli_boiled", 100), ("red_bell_pepper_raw", 60), ("mushrooms_white_raw", 50),
     ("soy_sauce_low_sodium", 10), ("ginger_raw", 3), ("garlic_raw", 3), ("canola_oil", 8), ("brown_rice_cooked", 130)],
    ["Press and cube tofu, then brown it in oil.", "Add vegetables, garlic and ginger and stir-fry 4 minutes.", "Add soy sauce and serve over rice."])
rec("recipe-d09", "Whole-wheat pasta with marinara, chickpeas and spinach", "dinner",
    [("whole_wheat_pasta_cooked", 140), ("marinara_sauce_low_sodium", 120), ("chickpeas_boiled", 80), ("spinach_raw", 50),
     ("parmesan_grated", 10), ("olive_oil", 5)],
    ["Warm marinara with chickpeas and spinach.", "Toss with cooked pasta and olive oil.", "Top with parmesan."])
rec("recipe-d10", "Shrimp tacos with cabbage slaw and black beans", "dinner",
    [("shrimp_cooked", 120), ("corn_tortilla", 52), ("cabbage_raw", 60), ("avocado_raw", 40), ("salsa", 40),
     ("lime_juice", 10), ("black_beans_boiled", 60)],
    ["Warm shrimp and tortillas.", "Toss shredded cabbage with lime juice.", "Fill tortillas with shrimp, slaw, avocado and salsa; serve beans on the side."])
rec("recipe-d11", "Black bean and sweet potato bowl", "dinner",
    [("black_beans_boiled", 130), ("sweet_potato_baked", 130), ("kale_raw", 40), ("avocado_raw", 30),
     ("lime_juice", 10), ("cumin", 1), ("pumpkin_seeds", 10)],
    ["Cube baked sweet potato.", "Warm beans with cumin.", "Serve over chopped kale with avocado, lime juice and pumpkin seeds."])
rec("recipe-d12", "Roast chicken with butternut squash and wild rice", "dinner",
    [("chicken_breast_roasted", 120), ("butternut_squash_baked", 150), ("wild_rice_cooked", 120), ("green_beans_boiled", 100), ("olive_oil", 8)],
    ["Roast chicken and cubed squash at 200 C for 25 minutes.", "Steam green beans.", "Serve with wild rice, drizzled with olive oil."])
rec("recipe-d13", "Beef, mushroom and barley bowl", "dinner",
    [("beef_ground_93_cooked", 100), ("barley_pearled_cooked", 130), ("mushrooms_white_raw", 60), ("onion_raw", 40),
     ("carrots_raw", 50), ("olive_oil", 5)],
    ["Cook onion, carrot and mushrooms in oil for 6 minutes.", "Add cooked beef and barley and heat through."])
rec("recipe-d14", "Eggplant and chickpea tomato stew with quinoa", "dinner",
    [("eggplant_boiled", 150), ("chickpeas_boiled", 140), ("tomatoes_canned_no_salt", 150), ("onion_raw", 40),
     ("garlic_raw", 3), ("olive_oil", 8), ("cumin", 1), ("quinoa_cooked", 100)],
    ["Cook onion and garlic in olive oil for 4 minutes.", "Add cubed eggplant, chickpeas, tomatoes and cumin; simmer 20 minutes.", "Serve over quinoa."])
rec("recipe-d15", "Tempeh with quinoa and roasted vegetables", "dinner",
    [("tempeh_cooked", 130), ("quinoa_cooked", 140), ("zucchini_boiled", 100), ("red_bell_pepper_raw", 80), ("olive_oil", 8)],
    ["Roast sliced zucchini and pepper with olive oil at 200 C for 20 minutes.", "Brown sliced tempeh.", "Serve over quinoa."])


def main():
    ft = FoodTable.load()
    out = []
    for r in R:
        n = ft.nutrients(r["ingredients"])
        out.append({**r, "computed_nutrients": n,
                    "allergens": sorted(ft.allergens(r["ingredients"])),
                    "compatible_diets": sorted(ft.compatible_diets(r["ingredients"])),
                    "source": "SafePlate project recipe; nutrients computed from USDA FoodData Central SR Legacy"})
    dest = ROOT / "data/recipes/recipes.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for r in out:
        n = r["computed_nutrients"]
        print(f"{r['id']:11s} {n['kcal']:5.0f} kcal {n['carbs_g']:5.1f} C {n['protein_g']:5.1f} P "
              f"{n['sodium_mg']:5.0f} Na  {','.join(r['allergens']) or '-':22s} {','.join(r['compatible_diets'])}")
    print(len(out), "recipes")


if __name__ == "__main__":
    main()

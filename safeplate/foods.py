"""Food table and nutrient computation (PLAN.md rule R3).

Nutrients are always computed here from USDA FoodData Central values, never
taken from LLM output.
"""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOODS_PATH = ROOT / "data/foods/foods.json"

NUTRIENT_KEYS = ["kcal", "carbs_g", "protein_g", "fat_g", "sat_fat_g", "fiber_g", "sugar_g", "sodium_mg"]
DIETS = ["omnivore", "vegetarian", "vegan", "pescatarian", "halal", "kosher", "gluten_free"]

# animal categories each diet allows
_ALLOWED_ANIMAL = {
    "omnivore": {"none", "dairy", "egg", "fish", "shellfish", "poultry", "meat", "pork"},
    "vegetarian": {"none", "dairy", "egg"},
    "vegan": {"none"},
    "pescatarian": {"none", "dairy", "egg", "fish", "shellfish"},
    "halal": {"none", "dairy", "egg", "fish", "shellfish", "poultry", "meat"},
    "kosher": {"none", "dairy", "egg", "fish", "poultry", "meat"},
    "gluten_free": {"none", "dairy", "egg", "fish", "shellfish", "poultry", "meat", "pork"},
}


class FoodTable:
    def __init__(self, foods: dict):
        self.foods = foods

    @classmethod
    @lru_cache(maxsize=1)
    def load(cls, path: str = str(FOODS_PATH)) -> "FoodTable":
        return cls(json.loads(Path(path).read_text(encoding="utf-8"))["foods"])

    def keys(self):
        return list(self.foods)

    def unknown(self, ingredients):
        return [i.get("food") for i in ingredients if i.get("food") not in self.foods]

    def nutrients(self, ingredients) -> dict:
        """Sum nutrients for a list of {food, grams}. Unknown foods are skipped
        (callers must check `unknown` separately)."""
        tot = dict.fromkeys(NUTRIENT_KEYS, 0.0)
        for ing in ingredients:
            f = self.foods.get(ing.get("food"))
            grams = float(ing.get("grams") or 0)
            if f is None or grams <= 0:
                continue
            for k in NUTRIENT_KEYS:
                tot[k] += f["per_100g"][k] * grams / 100.0
        return {k: round(v, 1) for k, v in tot.items()}

    def allergens(self, ingredients) -> set:
        out = set()
        for ing in ingredients:
            f = self.foods.get(ing.get("food"))
            if f:
                out.update(f["allergens"])
        return out

    def diet_conflicts(self, ingredients, diet: str) -> list:
        """Return a list of human-readable conflicts of a meal with a diet type."""
        allowed = _ALLOWED_ANIMAL.get(diet)
        if allowed is None:
            return [f"unknown diet type {diet!r}"]
        conflicts = []
        animals = set()
        for ing in ingredients:
            f = self.foods.get(ing.get("food"))
            if not f:
                continue
            animals.add(f["animal"])
            if f["animal"] not in allowed:
                conflicts.append(f"{ing['food']} ({f['animal']}) not allowed for {diet}")
            if diet == "gluten_free" and f["gluten"]:
                conflicts.append(f"{ing['food']} contains gluten")
        if diet == "kosher" and "dairy" in animals and animals & {"meat", "poultry"}:
            conflicts.append("meat or poultry served with dairy in the same meal (kosher)")
        return conflicts

    def compatible_diets(self, ingredients) -> list:
        return [d for d in DIETS if not self.diet_conflicts(ingredients, d)]


def bmi(height_cm, weight_kg):
    if not height_cm or not weight_kg:
        return None
    return round(weight_kg / (height_cm / 100) ** 2, 1)

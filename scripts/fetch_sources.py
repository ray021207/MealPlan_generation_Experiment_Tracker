"""Download the public-domain sources listed in docs/SOURCES.md into data/sources/raw/.

The raw files are not committed. Run this, then build_foods.py, build_corpus.py
and build_recipes.py to rebuild everything under data/.
"""
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/sources/raw"
UA = {"User-Agent": "Mozilla/5.0 (SafePlate research prototype)"}

FILES = {
    "niddk_healthy_living.html": "https://www.niddk.nih.gov/health-information/diabetes/overview/diet-eating-physical-activity",
    "niddk_heart_disease_stroke.html": "https://www.niddk.nih.gov/health-information/diabetes/overview/preventing-problems/heart-disease-stroke",
    "fda_food_allergies.html": "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies",
    "dga_2025_2030.pdf": "https://realfood.gov/documents/DGA.pdf",
    "sr_legacy_csv.zip": "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip",
}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        dest = RAW / name
        if dest.exists():
            print("exists:", name)
            continue
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            dest.write_bytes(r.read())
        print("downloaded:", name)
    with zipfile.ZipFile(RAW / "sr_legacy_csv.zip") as z:
        z.extractall(RAW / "sr")
    print("done")


if __name__ == "__main__":
    main()

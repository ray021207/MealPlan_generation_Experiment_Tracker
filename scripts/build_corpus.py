"""Build data/corpus/guidance.jsonl from the downloaded public-domain sources.

Text is copied word for word, split by the sources' own headings. Sections that
are not about adult meal planning (clinical trials, infant feeding, medicines,
lab targets) are left out on purpose. ADA Standards text is not included: its
license forbids text mining and machine learning use (docs/SOURCES.md).
"""
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/sources/raw"

HTML_SOURCES = {
    "niddk_healthy_living": {
        "file": "niddk_healthy_living.html",
        "title": "Healthy Living with Diabetes (NIDDK)",
        "url": "https://www.niddk.nih.gov/health-information/diabetes/overview/diet-eating-physical-activity",
        "keep": ["Choose healthy foods and drinks", "Find the best times to eat or drink",
                 "Plan how much to eat or drink",
                 "Talk with your health care professional before taking dietary supplements",
                 "What can I do to reach or maintain a healthy weight?"],
    },
    "niddk_heart": {
        "file": "niddk_heart_disease_stroke.html",
        "title": "Diabetes, Heart Disease, & Stroke (NIDDK)",
        "url": "https://www.niddk.nih.gov/health-information/diabetes/overview/preventing-problems/heart-disease-stroke",
        "keep": ["High blood pressure", "Abnormal cholesterol levels",
                 "Develop or maintain healthy lifestyle habits"],
    },
    "fda_allergens": {
        "file": "fda_food_allergies.html",
        "title": "Food Allergies (FDA)",
        "url": "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies",
        "keep": ["Major Food Allergens", "Food Labels and Allergens", "Gluten"],
    },
}

DGA = {
    "file": "dga_2025_2030.pdf",
    "title": "Dietary Guidelines for Americans, 2025-2030 (USDA and HHS)",
    "url": "https://realfood.gov/documents/DGA.pdf",
    # (pdf page number, heading); in this layout the heading follows its bullets
    "keep": [(3, "Prioritize Protein Foods at Every Meal"), (3, "Consume Dairy"),
             (3, "Eat the Right Amount for You"), (4, "Eat Vegetables & Fruits Throughout the Day"),
             (4, "Incorporate Healthy Fats"), (4, "Focus on Whole Grains"),
             (5, "Limit Highly Processed Foods, Added Sugars,"), (5, "Added Sugars"),
             (6, "Sodium"), (6, "Limit Alcoholic Beverages"), (9, "Older Adults"),
             (10, "Individuals with Chronic Disease"), (10, "Vegetarians & Vegans")],
}


def clean(t):
    t = t.replace(" ", " ").replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", t)).strip()


def html_chunks(sid, cfg):
    soup = BeautifulSoup((RAW / cfg["file"]).read_text(encoding="utf-8"), "html.parser")
    main = soup.find("main") or soup.body
    heads = main.find_all(["h2", "h3"])
    out = []
    for h in heads:
        name = h.get_text(" ", strip=True)
        if name not in cfg["keep"]:
            continue
        parts = []
        for el in h.find_all_next():
            if el.name in ("h2", "h3") or (el.name == "h2"):
                break
            if el.name in ("p", "li") and not el.find(["p", "li"]):
                txt = el.get_text(" ", strip=True)
                if txt:
                    parts.append(("- " if el.name == "li" else "") + txt)
        text = clean("\n".join(parts))
        if text:
            out.append({"section": name, "text": text})
    found = {c["section"] for c in out}
    missing = set(cfg["keep"]) - found
    assert not missing, (sid, missing)
    return out


def dga_chunks():
    reader = PdfReader(str(RAW / DGA["file"]))
    out = []
    by_page = {}
    for page, head in DGA["keep"]:
        by_page.setdefault(page, []).append(head)
    for page, heads in by_page.items():
        text = clean(reader.pages[page - 1].extract_text())
        lines = [l for l in text.split("\n") if not l.startswith("Dietary Guidelines for Americans, 2025")]
        all_heads = {
            3: ["Prioritize Protein Foods at Every Meal", "Consume Dairy", "Eat the Right Amount for You", "Gut Health"],
            4: ["Eat Vegetables & Fruits Throughout the Day", "Incorporate Healthy Fats", "Focus on Whole Grains"],
            5: ["Limit Highly Processed Foods, Added Sugars,", "Added Sugars"],
            6: ["Sodium", "Limit Alcoholic Beverages"],
            9: ["Young Adulthood", "Pregnant Women", "Lactating Women", "Older Adults"],
            10: ["Individuals with Chronic Disease", "Vegetarians & Vegans"],
        }[page]
        buf = []
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line in all_heads:
                if line in heads:
                    body = " ".join(buf)
                    body = re.sub(r"\s*\+\s*", "\n- ", " " + body).strip()
                    out.append({"section": line.rstrip(","), "text": clean(body)})
                buf = []
                if line == "Limit Highly Processed Foods, Added Sugars,":
                    i += 1  # second line of the heading
            else:
                buf.append(line)
            i += 1
    found = {c["section"] for c in out}
    want = {h.rstrip(",") for _, h in DGA["keep"]}
    assert want <= found, want - found
    return out


def main():
    rows = []
    for sid, cfg in HTML_SOURCES.items():
        for n, c in enumerate(html_chunks(sid, cfg), 1):
            rows.append({"id": f"{sid}-{n:02d}", "source_id": sid, "title": cfg["title"],
                         "url": cfg["url"], **c})
    for n, c in enumerate(dga_chunks(), 1):
        rows.append({"id": f"dga-{n:02d}", "source_id": "dga_2025_2030", "title": DGA["title"],
                     "url": DGA["url"], **c})
    dest = ROOT / "data/corpus/guidance.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} chunks written")
    for r in rows:
        print(f"  {r['id']:26s} {len(r['text']):5d} chars  {r['section']}")


if __name__ == "__main__":
    main()

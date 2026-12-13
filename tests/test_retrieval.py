"""Milestone 2: the right source must be in the top 3 for the 20 questions."""
from experiment.eval_retrieval import evaluate
from safeplate.retrieval import get_retriever


def test_top3_hits_all_20():
    rows = evaluate(k=3)
    assert len(rows) == 20
    misses = [r for r in rows if not r["hit"]]
    assert not misses, misses


def test_recipe_search_filters_allergens_and_diet():
    r = get_retriever()
    got = r.search_recipes("high protein dinner", k=10, allergies=["soy", "peanut"], diet="vegan")
    assert got, "expected at least one vegan recipe without soy or peanut"
    for rec in got:
        assert not {"soy", "peanut"} & set(rec["allergens"])
        assert "vegan" in rec["compatible_diets"]

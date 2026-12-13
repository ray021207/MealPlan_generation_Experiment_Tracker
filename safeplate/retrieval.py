"""Local retrieval over the guidance corpus and the recipe set.

Uses Chroma with its default local embedding model (all-MiniLM-L6-v2, ONNX).
No text leaves the machine for embedding.
"""
import json
import threading
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

ROOT = Path(__file__).resolve().parents[1]
GUIDANCE_PATH = ROOT / "data/corpus/guidance.jsonl"
RECIPES_PATH = ROOT / "data/recipes/recipes.json"
INDEX_DIR = ROOT / ".chroma"
_LOCK = threading.Lock()


def load_guidance():
    return [json.loads(l) for l in GUIDANCE_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_recipes():
    return json.loads(RECIPES_PATH.read_text(encoding="utf-8"))


def recipe_text(r):
    return (f"{r['name']} ({r['meal']}). Ingredients: "
            + ", ".join(i["food"].replace("_", " ") for i in r["ingredients"])
            + f". Suitable for: {', '.join(r['compatible_diets'])}."
            + f" Contains allergens: {', '.join(r['allergens']) or 'none of the major 9'}.")


class Retriever:
    def __init__(self, index_dir: Path = INDEX_DIR):
        self.client = chromadb.PersistentClient(path=str(index_dir), settings=Settings(anonymized_telemetry=False))
        self.ef = embedding_functions.DefaultEmbeddingFunction()
        self.guidance = {g["id"]: g for g in load_guidance()}
        self.recipes = {r["id"]: r for r in load_recipes()}
        self._g = self._collection("guidance", {k: f"{v['section']}. {v['text']}" for k, v in self.guidance.items()})
        self._r = self._collection("recipes", {k: recipe_text(v) for k, v in self.recipes.items()})

    def _collection(self, name, docs: dict):
        col = self.client.get_or_create_collection(name, embedding_function=self.ef,
                                                   metadata={"hnsw:space": "cosine"})
        cur = col.get(include=["documents"])
        if dict(zip(cur["ids"], cur["documents"])) != docs:  # rebuild if ids or text changed
            if cur["ids"]:
                col.delete(ids=cur["ids"])
            col.add(ids=list(docs), documents=list(docs.values()))
        return col

    def search_guidance(self, query: str, k: int = 3) -> list:
        with _LOCK:
            res = self._g.query(query_texts=[query], n_results=k)
        return [self.guidance[i] for i in res["ids"][0]]

    def search_recipes(self, query: str, k: int = 5, allergies=(), diet=None, meal=None) -> list:
        """Semantic recipe search, then a code filter on allergens and diet type."""
        with _LOCK:
            res = self._r.query(query_texts=[query], n_results=len(self.recipes))
        out = []
        for i in res["ids"][0]:
            r = self.recipes[i]
            if set(allergies or ()) & set(r["allergens"]):
                continue
            if diet and diet not in r["compatible_diets"]:
                continue
            if meal and r["meal"] != meal:
                continue
            out.append(r)
            if len(out) >= k:
                break
        return out

    def all_ids(self) -> set:
        return set(self.guidance) | set(self.recipes)


_R = None


def get_retriever() -> Retriever:
    global _R
    with _LOCK:
        if _R is None:
            _R = Retriever()
    return _R

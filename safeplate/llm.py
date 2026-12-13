"""Anthropic client wrapper: one place for model settings, cost and the budget cap.

Every call is recorded in results/spend.json. Calls are refused once the total
reaches LLM_BUDGET_USD (PLAN.md section 8).
"""
import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import anthropic
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")
EFFORT = "low"
MAX_TOKENS = 8000
# USD per million tokens, from the published price table (prompts up to 100K tokens)
PRICES = {"claude-haiku-5-5": {"input": 0.10, "output": 0.50}}
SPEND_PATH = Path(os.getenv("SAFEPLATE_SPEND_PATH", ROOT / "results/spend.json"))
SAFETY_MARGIN_USD = 0.25  # stop a little before the cap so in-flight calls cannot cross it

_lock = threading.Lock()


class BudgetExceeded(RuntimeError):
    pass


def settings() -> dict:
    return {"model": MODEL, "effort": EFFORT, "max_tokens": MAX_TOKENS,
            "temperature": "model default (non-default sampling rejected by this model)",
            "thinking": "adaptive (model default)"}


def budget_usd() -> float:
    return float(os.getenv("LLM_BUDGET_USD") or 0)


def _read_spend() -> dict:
    if SPEND_PATH.exists():
        return json.loads(SPEND_PATH.read_text(encoding="utf-8"))
    return {"total_usd": 0.0, "calls": 0, "input_tokens": 0, "output_tokens": 0}


def spent_usd() -> float:
    return _read_spend()["total_usd"]


def cost_usd(input_tokens: int, output_tokens: int, model: str = MODEL) -> float:
    p = PRICES[model]
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000


def _record(inp: int, out: int, usd: float):
    with _lock:
        s = _read_spend()
        s["total_usd"] = round(s["total_usd"] + usd, 6)
        s["calls"] += 1
        s["input_tokens"] += inp
        s["output_tokens"] += out
        SPEND_PATH.parent.mkdir(parents=True, exist_ok=True)
        SPEND_PATH.write_text(json.dumps(s, indent=1), encoding="utf-8")


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    usd: float = 0.0
    calls: int = 0
    seconds: float = 0.0
    log: list = field(default_factory=list)

    def add(self, resp, seconds):
        u = resp.usage
        inp = (u.input_tokens or 0) + (getattr(u, "cache_read_input_tokens", 0) or 0) + \
              (getattr(u, "cache_creation_input_tokens", 0) or 0)
        out = u.output_tokens or 0
        usd = cost_usd(inp, out)
        self.input_tokens += inp
        self.output_tokens += out
        self.usd += usd
        self.calls += 1
        self.seconds += seconds
        _record(inp, out, usd)


_client = None


def client():
    global _client
    if _client is None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to .env (see .env.example).")
        _client = anthropic.Anthropic(max_retries=4, timeout=180)
    return _client


def call(messages, system, usage: Usage, schema=None, tools=None):
    """One Messages API call with the fixed experiment settings."""
    cap = budget_usd()
    if cap <= 0:
        raise BudgetExceeded("LLM_BUDGET_USD is not set; refusing to spend.")
    if spent_usd() >= cap - SAFETY_MARGIN_USD:
        raise BudgetExceeded(f"Budget reached: spent ${spent_usd():.2f} of ${cap:.2f}.")
    kw = {"model": MODEL, "max_tokens": MAX_TOKENS, "system": system, "messages": messages,
          "output_config": {"effort": EFFORT}}
    if schema:
        kw["output_config"]["format"] = {"type": "json_schema", "schema": schema}
    if tools:
        kw["tools"] = tools
    t0 = time.perf_counter()
    resp = client().messages.create(**kw)
    usage.add(resp, time.perf_counter() - t0)
    return resp


def text_of(resp) -> str:
    return "".join(b.text for b in resp.content if b.type == "text")

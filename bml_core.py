"""Core logic for the Business Model Library. Pure Python, no dependencies.

Models are compared by five mechanism facts (payer, payee, trigger, cadence,
owner), never by brand. The AI never sets evidence: a name or link starts as
Assumed, a description starts as Guessed, and Proven is earned on the entry.

Private content is left out unless BML_INCLUDE_PRIVATE=1 is set.
"""
from __future__ import annotations

import copy
import json
import math
import os
import pathlib
import re
from collections import Counter

FACT_KEYS = ("payer", "payee", "trigger", "cadence", "owner")
NOT_STATED = "Not stated"
EVIDENCE_RANK = {"Proven": 0, "Failed": 1, "Contested": 2, "Assumed": 3, "Guessed": 4}
OUTCOMES = ("Pending", "Worked", "Mixed", "Failed", "Launched")
DUPLICATE_THRESHOLD = 0.6
VARIANT_THRESHOLD = 0.25
MAX_TEXT = 4000

_STOP = set(
    "a an and are as at be by for from has have in into is it its of on or that the their this to with "
    "who whom what when how often per not they them then than there these those will".split()
)


def default_library_path() -> pathlib.Path:
    env = os.environ.get("BML_LIBRARY")
    return pathlib.Path(env) if env else pathlib.Path(__file__).resolve().parent / "library_public.json"


def include_private_default() -> bool:
    return os.environ.get("BML_INCLUDE_PRIVATE", "") == "1"


def clean(text: str, limit: int = MAX_TEXT) -> str:
    """Strip HTML and cap the length of anything that comes from outside."""
    text = re.sub(r"<[^>]*>", " ", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def _public_view(model: dict) -> dict:
    """What a reader without private access may see of one entry."""
    m = copy.deepcopy(model)
    for row in m["reg"]["rows"]:
        if row["layer"] == "private":
            row.update(status="Unchecked", note="", basis="", layer="public")
    m["reg"]["dependencies"] = [d for d in m["reg"]["dependencies"] if d["layer"] != "private"]
    m["cases"] = [c for c in m["cases"] if c["layer"] != "private"]
    m["numbers"] = [n for n in m["numbers"] if n["layer"] != "private"]
    m["risks"] = [r for r in m["risks"] if r["layer"] != "private"]
    m["notes"] = []
    t = m["track"]
    earned = t["sources"] >= 2 or (t["firstHand"] and t["signoff"])
    if m["evidence"] in ("Proven", "Failed", "Contested") and not earned:
        m["evidence"] = "Assumed"
        m["scope"] = ""
        m["evidenceNote"] = "First-hand evidence exists but is private. Shown as Assumed."
    m["verified"] = None
    return m


def filter_library(data: dict, include_private: bool) -> dict:
    data = copy.deepcopy(data)
    if include_private:
        return data
    kept = [_public_view(m) for m in data["models"] if m["layer"] != "private"]
    ids = {m["id"] for m in kept}
    for m in kept:
        m["relations"] = [r for r in m["relations"] if r["to"] in ids]
    data["models"] = kept
    data["transplants"] = {k: v for k, v in data["transplants"].items() if k.split("|")[0] in ids}
    data["decisions"] = []
    return data


def load_library(path=None, include_private=None) -> dict:
    path = pathlib.Path(path) if path else default_library_path()
    if include_private is None:
        include_private = include_private_default()
    data = json.loads(path.read_text(encoding="utf-8"))
    return filter_library(data, include_private)


# ---------------------------------------------------------------- search

def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP and len(w) > 1]


def model_text(m: dict) -> str:
    facts = " ".join(v for v in m["facts"].values() if v != NOT_STATED)
    return " ".join([m["name"], m["name"], m["summary"], facts, " ".join(m["sectors"]), " ".join(m["valueStreams"])])


class Index:
    """TF-IDF over the entry cards. Private notes are never in the card text."""

    def __init__(self, models: list[dict]):
        self.models = models
        docs = [Counter(tokens(model_text(m))) for m in models]
        n = len(docs)
        df = Counter(t for d in docs for t in d)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(d) for d in docs]

    def _vec(self, counts: Counter) -> dict:
        v = {t: c * self.idf.get(t, 1.0) for t, c in counts.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def query(self, text: str, k: int = 5) -> list[tuple[dict, float]]:
        q = self._vec(Counter(tokens(text)))
        scored = [(m, sum(w * v.get(t, 0.0) for t, w in q.items())) for m, v in zip(self.models, self.vecs)]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]


def search_models(lib: dict, query: str = "", sector: str = "", min_evidence: str = "", limit: int = 10) -> list[dict]:
    models = lib["models"]
    if sector:
        models = [m for m in models if sector.lower() in [s.lower() for s in m["sectors"]]]
    if min_evidence:
        if min_evidence not in EVIDENCE_RANK:
            raise ValueError("min_evidence must be one of " + ", ".join(EVIDENCE_RANK))
        models = [m for m in models if EVIDENCE_RANK[m["evidence"]] <= EVIDENCE_RANK[min_evidence]]
    if query.strip():
        ranked = Index(models).query(clean(query), k=limit) if models else []
        models = [m for m, score in ranked if score > 0]
    return [card(m) for m in models[:limit]]


def card(m: dict) -> dict:
    return {
        "id": m["id"], "name": m["name"], "summary": m["summary"], "evidence": m["evidence"],
        "scope": m["scope"], "sectors": m["sectors"], "valueStreams": m["valueStreams"], "facts": m["facts"],
    }


def get_model(lib: dict, model_id: str) -> dict:
    for m in lib["models"]:
        if m["id"] == model_id:
            return m
    return {"error": f"No model with id '{model_id}'.", "available": [x["id"] for x in lib["models"]]}


# ---------------------------------------------------------------- compare

def detect_facts(text: str) -> dict:
    t = text.lower()
    f = {k: NOT_STATED for k in FACT_KEYS}
    if re.search(r"customer pays", t):
        f["payer"] = "Customer"
    if re.search(r"installer|provider|operator", t):
        f["payee"] = "Installer" if "installer" in t else "Provider"
    if re.search(r"monthly|by the month", t):
        f["cadence"] = "Monthly"
    elif re.search(r"yearly|annual", t):
        f["cadence"] = "Yearly"
    elif re.search(r"per use|per charge|usage", t):
        f["cadence"] = "Per use"
    if re.search(r"(installer|provider|operator)[^.]*\bowns\b|\bowns\b[^.]*heat pump", t):
        f["owner"] = "Provider keeps ownership"
    return f


def fact_overlap(a: dict, b: dict) -> int:
    n = 0
    for k in FACT_KEYS:
        x, y = a.get(k, NOT_STATED).strip().lower(), b.get(k, NOT_STATED).strip().lower()
        if x != NOT_STATED.lower() and x == y:
            n += 1
    return n


def check_model(lib: dict, description: str, kind: str = "text") -> dict:
    """Compare a company name, link text or description with the library.

    Returns one of: exists, variant, new, needs_input. Never sets Proven.
    """
    text = clean(description)
    if not text:
        return {"result": "needs_input", "reason": "Nothing to compare."}
    facts = detect_facts(text)
    ranked = Index(lib["models"]).query(text, k=3)
    closest = [
        {"id": m["id"], "name": m["name"], "similarity": round(score, 3), "facts_in_common": fact_overlap(facts, m["facts"])}
        for m, score in ranked
    ]
    best = closest[0]
    words = len(text.split())
    if best["similarity"] >= DUPLICATE_THRESHOLD or best["facts_in_common"] == 5:
        result = "exists"
    elif best["similarity"] >= VARIANT_THRESHOLD or best["facts_in_common"] >= 3:
        result = "variant"
    elif words < 6:
        result = "needs_input"
    else:
        result = "new"
    out = {
        "result": result, "closest": closest, "detected_facts": facts,
        "starting_evidence": "Guessed" if kind == "text" else "Assumed",
        "rule": "Evidence is never set to Proven by a check. It is earned on the entry.",
    }
    if result == "needs_input":
        out["reason"] = "A name alone does not say how a company earns money. Give a link or describe who pays whom."
    return out


# ---------------------------------------------------------------- premortem and transplant

def premortem(lib: dict, model_id: str) -> dict:
    m = get_model(lib, model_id)
    if "error" in m:
        return m
    risks = m["risks"]
    basis = "recorded"
    if not risks:
        basis = "fallback"
        risks = [
            {"title": b.rstrip("."), "from": m["name"] + ", where it breaks", "evidence": "Assumed", "layer": m["layer"],
             "warning": "No early signal recorded yet.", "ask": "What would show this is happening, and who would see it first?"}
            for b in m["breaks"]
        ]
    risks = sorted(risks, key=lambda r: EVIDENCE_RANK[r["evidence"]])
    return {
        "model": m["name"], "basis": basis, "risks": risks, "questions": [r["ask"] for r in risks],
        "rule": "Every risk comes from an entry, a case or a note in the library. Nothing is invented.",
    }


def transplant(lib: dict, model_id: str, target_sector: str) -> dict:
    m = get_model(lib, model_id)
    if "error" in m:
        return m
    key = f"{model_id}|{target_sector}"
    t = lib["transplants"].get(key)
    if t:
        return {"model": m["name"], "from_sectors": m["sectors"], "to": target_sector, "curated": True,
                "evidence": "Guessed", **t,
                "rule": "A suggested analogy, not evidence. Check it against a source before use."}
    return {
        "model": m["name"], "from_sectors": m["sectors"], "to": target_sector, "curated": False, "evidence": "Guessed",
        "facts": m["facts"],
        "instruction": "Not curated for this pair. Map each of the five facts to the new sector, check who may run the "
                       "model there, and label the answer Guessed.",
    }


# ---------------------------------------------------------------- decisions

def log_decision(use_case: str, model_id: str, why: str, outcome: str = "Pending", result: str = "",
                 date: str = "", lib: dict | None = None, path=None) -> dict:
    """Append one decision to a separate log file. Never edits the library."""
    if outcome not in OUTCOMES:
        raise ValueError("outcome must be one of " + ", ".join(OUTCOMES))
    if lib is not None and not any(m["id"] == model_id for m in lib["models"]):
        raise ValueError(f"Unknown model id '{model_id}'.")
    record = {
        "useCase": clean(use_case, 400), "model": model_id, "why": clean(why, 600), "outcome": outcome,
        "result": clean(result, 600), "date": clean(date, 40) or "Not dated", "layer": "private",
    }
    if not record["useCase"] or not record["why"]:
        raise ValueError("use_case and why are required.")
    target = pathlib.Path(path or os.environ.get("BML_DECISIONS") or default_library_path().with_name("decisions.jsonl"))
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"saved": True, "file": str(target), "record": record}

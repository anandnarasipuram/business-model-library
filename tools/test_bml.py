import json
import pathlib

import pytest

import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
import bml_core as core
import bml_watch as watch

LIB = pathlib.Path(__file__).resolve().parent.parent / "library_public.json"


@pytest.fixture
def pub():
    return core.load_library(LIB, include_private=False)


@pytest.fixture
def full():
    return core.load_library(LIB, include_private=True)


def test_private_hidden_by_default(pub, full):
    if len(pub["models"]) == len(full["models"]):
        pytest.skip("public copy of the library: no private entries to hide")
    assert all(m["layer"] != "private" for m in pub["models"])
    assert pub["decisions"] == []
    assert all(m["notes"] == [] for m in pub["models"])


def test_public_never_shows_unearned_proven(pub):
    for m in pub["models"]:
        if m["evidence"] == "Proven":
            t = m["track"]
            assert t["sources"] >= 2 or (t["firstHand"] and t["signoff"])


def test_search(full):
    r = core.search_models(full, "heat pump hardware subscription")
    assert r and "hwsw" in [x["id"] for x in r]
    assert core.search_models(full, sector="Heating")
    assert all(x["evidence"] == "Proven" for x in core.search_models(full, min_evidence="Proven"))
    with pytest.raises(ValueError):
        core.search_models(full, min_evidence="Bogus")


def test_get_model_unknown(full):
    assert "error" in core.get_model(full, "nope")


def test_check_needs_input_and_never_proven(full):
    assert core.check_model(full, "")["result"] == "needs_input"
    r = core.check_model(full, "Acme")
    assert r["result"] == "needs_input"
    r = core.check_model(full, "Customer pays monthly to the installer who owns the heat pump and keeps the hardware")
    assert r["starting_evidence"] != "Proven"
    assert r["result"] in ("exists", "variant", "new")


def test_check_strips_html(full):
    r = core.check_model(full, "<script>alert(1)</script> customer pays monthly installer owns heat pump")
    assert "script" not in json.dumps(r["detected_facts"]).lower()


def test_premortem_and_transplant(full):
    p = core.premortem(full, "hwsw")
    assert p["risks"] and p["questions"]
    ranks = [core.EVIDENCE_RANK[r["evidence"]] for r in p["risks"]]
    assert ranks == sorted(ranks)
    t = core.transplant(full, "hwsw", "EV charging")
    assert t["curated"] and t["evidence"] == "Guessed"
    t2 = core.transplant(full, "hwsw", "District heat")
    assert not t2["curated"] and "facts" in t2
    assert "error" in core.premortem(full, "nope")


def test_log_decision(full, tmp_path):
    p = tmp_path / "d.jsonl"
    r = core.log_decision("Use case <b>x</b>", "hwsw", "Because", "Worked", lib=full, path=p)
    assert r["saved"] and "<b>" not in p.read_text()
    with pytest.raises(ValueError):
        core.log_decision("x", "hwsw", "y", "Nope", lib=full, path=p)
    with pytest.raises(ValueError):
        core.log_decision("x", "missing", "y", lib=full, path=p)


def test_ssrf_guard():
    for u in ("file:///etc/passwd", "http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/", "ftp://x.org/"):
        assert not watch.is_safe_url(u)


def test_watch_offline(tmp_path, full):
    html = "<html><script>x()</script><p>A new provider offers a heat pump with a monthly subscription and keeps ownership of the hardware.</p></html>"
    cfg = {"sources": ["https://example.org/a", "http://127.0.0.1/x"], "keywords": ["heat pump"],
           "offline_fixture": {"https://example.org/a": html}}
    cp = tmp_path / "watch.json"
    cp.write_text(json.dumps(cfg))
    lib_copy = tmp_path / "library.json"
    lib_copy.write_text(LIB.read_text())
    res = watch.run(str(cp), library_path=lib_copy, out_path=tmp_path / "c.json")
    assert len(res["candidates"]) == 1 and res["candidates"][0]["status"] == "Needs review"
    assert res["errors"]
    assert json.loads(LIB.read_text()) == json.loads(lib_copy.read_text())

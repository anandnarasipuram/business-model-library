"""Watch queue for the Business Model Library.

Run:  python bml_watch.py watch.json
Reads a list of sources and keywords, fetches public pages, and writes candidates.json.
It never edits the library. Every candidate goes to human review.

watch.json:
{
  "sources": ["https://example.org/news"],
  "keywords": ["heat pump", "subscription", "tariff"],
  "offline_fixture": {"https://example.org/news": "<html>...</html>"}
}
"""
from __future__ import annotations

import ipaddress
import json
import pathlib
import re
import socket
import sys
import urllib.parse
import urllib.request

import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
import bml_core as core

MAX_BYTES = 500_000
TIMEOUT = 10


def is_safe_url(url: str) -> bool:
    """Allow http and https only, and refuse private, loopback and link-local addresses."""
    parts = urllib.parse.urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parts.hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    return True


def fetch(url: str, fixture: dict | None = None) -> str:
    if fixture is not None:
        if url not in fixture:
            raise ValueError("not in fixture")
        return fixture[url]
    if not is_safe_url(url):
        raise ValueError("refused: only public http and https addresses are allowed")
    req = urllib.request.Request(url, headers={"User-Agent": "bml-watch/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310
        return resp.read(MAX_BYTES).decode("utf-8", errors="replace")


def sentences(html: str) -> list[str]:
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    text = core.clean(html, limit=MAX_BYTES)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 30]


def candidates_from(url: str, html: str, keywords: list[str], lib: dict, limit: int = 5) -> list[dict]:
    kws = [k.lower() for k in keywords if k.strip()]
    out = []
    for s in sentences(html):
        hits = [k for k in kws if k in s.lower()]
        if not hits:
            continue
        check = core.check_model(lib, s, kind="text")
        out.append({
            "source": url, "text": s[:400], "keywords": hits, "check": check["result"],
            "closest": check["closest"][:1], "evidence": "Guessed", "status": "Needs review",
        })
        if len(out) >= limit:
            break
    return out


def run(config_path: str, library_path=None, out_path=None) -> dict:
    cfg = json.loads(pathlib.Path(config_path).read_text(encoding="utf-8"))
    lib = core.load_library(library_path)
    fixture = cfg.get("offline_fixture")
    found, errors = [], []
    for url in cfg.get("sources", []):
        try:
            html = fetch(url, fixture)
            found += candidates_from(url, html, cfg.get("keywords", []), lib)
        except Exception as exc:  # one bad source must not stop the run
            errors.append({"source": url, "error": core.clean(str(exc), 200)})
    result = {"candidates": found, "errors": errors,
              "rule": "Candidates are Guessed until a person reviews them. The library is not edited."}
    target = pathlib.Path(out_path) if out_path else pathlib.Path(config_path).with_name("candidates.json")
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python bml_watch.py watch.json")
    res = run(sys.argv[1])
    print(f"{len(res['candidates'])} candidates, {len(res['errors'])} errors. See candidates.json.")

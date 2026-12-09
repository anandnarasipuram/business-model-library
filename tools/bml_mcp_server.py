"""MCP server for the Business Model Library.

Run:  python bml_mcp_server.py
Env:  BML_LIBRARY          path to library.json (default: library_public.json in the repo root)
      BML_INCLUDE_PRIVATE  set to 1 to include your private entries, notes and decisions
      BML_DECISIONS        path of the decision log (default: decisions.jsonl next to the library)
"""
from __future__ import annotations

import pathlib as _pl, sys as _sys
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
import bml_core as core

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

INSTRUCTIONS = (
    "Business Model Library for energy and IoT products. Models are compared by five facts: who pays, "
    "who is paid, what triggers payment, how often, who owns the hardware. Always report the evidence "
    "level (Proven, Contested, Failed, Assumed, Guessed) next to any claim. Transplant answers are "
    "Guessed. Never present a check result as Proven."
)

server = _Server("business-model-library", instructions=INSTRUCTIONS)


def _lib() -> dict:
    return core.load_library()


@server.tool()
def search_models(query: str = "", sector: str = "", min_evidence: str = "", limit: int = 10) -> dict:
    """Find models by words, sector or minimum evidence (Proven, Failed, Contested, Assumed, Guessed)."""
    lib = _lib()
    return {"models": core.search_models(lib, query, sector, min_evidence, max(1, min(limit, 25))),
            "sectors": lib["meta"]["sectors"]}


@server.tool()
def get_model(model_id: str) -> dict:
    """Open one entry: mechanism facts, who may run it, cases, numbers, relations and sources."""
    return core.get_model(_lib(), model_id)


@server.tool()
def check_model(description: str, kind: str = "text") -> dict:
    """Compare a company name (kind=name), link text (kind=link) or description (kind=text) with the library.

    Returns exists, variant, new or needs_input, with the closest entries and the five facts found.
    """
    if kind not in ("name", "link", "text"):
        raise ValueError("kind must be name, link or text")
    return core.check_model(_lib(), description, kind)


@server.tool()
def premortem(model_id: str) -> dict:
    """List the ways a model failed before, with early warnings and questions to answer first."""
    return core.premortem(_lib(), model_id)


@server.tool()
def transplant(model_id: str, target_sector: str) -> dict:
    """Map a model to another sector. Curated pairs come back as Guessed; others return the five facts."""
    return core.transplant(_lib(), model_id, target_sector)


@server.tool()
def log_decision(use_case: str, model_id: str, why: str, outcome: str = "Pending", result: str = "", date: str = "") -> dict:
    """Write a decision to your own log file. Never changes the library."""
    return core.log_decision(use_case, model_id, why, outcome, result, date, lib=_lib())


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()

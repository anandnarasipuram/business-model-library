# Business Model Library: MCP server and watch

Files: `../library_public.json` (the data), `../bml_core.py` (logic), `bml_mcp_server.py` (MCP), `bml_watch.py` (watch queue), `test_bml.py`.

## Install
    pip install mcp pytest
    python -m pytest -q test_bml.py

## Use in Claude Code
    claude mcp add business-model-library -- python /full/path/bml_mcp_server.py

Private entries, notes and decisions stay hidden. To include them on your own machine only:
    claude mcp add business-model-library -e BML_INCLUDE_PRIVATE=1 -- python /full/path/bml_mcp_server.py

Tools: search_models, get_model, check_model, premortem, transplant, log_decision.

## Watch
    python bml_watch.py watch.json
Writes `candidates.json`. It never edits the library; every candidate needs a person's review.

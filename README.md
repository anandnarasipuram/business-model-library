# Business Model Library (energy and IoT)

One repo, one version. A library of business models for energy and IoT products, with the five facts of each model (who pays, who gets paid, trigger, how often, who owns the asset), evidence levels, cases and sources.

## What is in here
| Path | What it is |
|---|---|
| `app.py`, `store.py`, `bml_core.py` | The Streamlit app: library, match a use case, pre-mortem, move to a sector, company index. After password login: add a model, log decisions. |
| `library_public.json` | The 36 public models. Private models, notes and decisions are never in this repo. |
| `companies.csv` | The company index: 101 European and some non-European energy and IoT companies, with products, business model, catalogue model and profit evidence with source links. |
| `setup.sql`, `secrets.toml.example` | Supabase tables and the secrets template for hosting. |
| `tools/` | MCP server, watch script and tests. They read `library_public.json` and `bml_core.py` from the repo root. See `tools/README.md`. |
| `canvas/` | Sources of the Claude design canvas (the `.dc.html` boards and the build and check scripts; the build reads `library_public.json`). |

## Website on Cloudflare
`web/` turns the boards in `canvas/src` into a site, served by a Cloudflare Worker (`wrangler.jsonc`). Every push to `main` deploys it.

To allow saving, add two secrets to the Worker in the Cloudflare dashboard: `APP_PASSWORD` (long) and `SUPABASE_SECRET_KEY`. Without them the site is read-only.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Without secrets the app stores added models in a local file. For hosting use Supabase, so data survives restarts.

## Host for free
1. Supabase: create a project, run `setup.sql` in the SQL Editor.
2. Streamlit Community Cloud: New app, this repo, branch `main`, main file `app.py`.
3. In the app's Secrets, paste `secrets.toml.example` with your real `APP_PASSWORD` and Supabase URL and service key. Never commit them.

Free tiers change: apps sleep when idle and Supabase free projects pause when unused. Check both before relying on it.

## Evidence rule
Models are desk research. `Assumed` means described by the company, not proven to work. Only a human sets `Proven`.

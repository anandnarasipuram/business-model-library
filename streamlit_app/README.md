# Business Model Library (full version, free hosting)

Stack: GitHub (code only) + Streamlit Community Cloud (runs the app) + Supabase free tier (stores your models and decisions).

## Setup, step by step

1. **Supabase**: create a free project at supabase.com. Open SQL Editor, paste the content of `setup.sql`, click Run.
2. **Keys**: Project Settings -> API. Copy the Project URL and the `service_role` key. This key is a secret: it only goes into Streamlit's Secrets box, never into GitHub or a chat.
3. **GitHub**: new repo, upload all files in this folder (the `.gitignore` keeps secrets and local data out). Public is fine because no private data is in the repo.
4. **Streamlit Cloud**: share.streamlit.io -> New app -> pick the repo, main file `app.py`. Before deploying open Advanced settings -> Secrets and paste the content of `secrets.toml.example` with your real values.
5. **Open the app**: visitors see the 36 public models, read-only. Enter your password in the sidebar to get "Add a model" and "Decisions" tabs.

## What lives where
- Starter models: `library_public.json` (public only; your private model is not in this file).
- Models you add and all decisions: Supabase. Private ones show only after login.
- Without secrets the app falls back to a local file. On Streamlit Cloud that file is wiped on restart, so always set the Supabase secrets.

## Limits to check
Free tiers change. Streamlit apps sleep after inactivity and wake on the next visit; Supabase free projects pause after a period of no use. Check both pricing pages before relying on this.
Because the service key bypasses row rules, only this app should ever hold it.

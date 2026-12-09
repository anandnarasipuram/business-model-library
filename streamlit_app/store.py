"""Storage for the Streamlit app: Supabase when secrets exist, a local JSON file otherwise."""
import json, os, pathlib


class LocalStore:
    kind = "local"

    def __init__(self, path=None):
        self.path = pathlib.Path(path or os.environ.get("BML_DATA", "bml_data.json"))
        if not self.path.exists():
            self._write({"models": {}, "decisions": {}})

    def _read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, d):
        self.path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    def list_models(self):
        return list(self._read()["models"].values())

    def save_model(self, m):
        d = self._read(); d["models"][m["id"]] = m; self._write(d)

    def list_decisions(self):
        return list(self._read()["decisions"].values())

    def save_decision(self, r):
        d = self._read(); d["decisions"][r["id"]] = r; self._write(d)


class SupabaseStore:
    kind = "supabase"

    def __init__(self, client):
        self.c = client

    def _all(self, table):
        return [row["data"] for row in self.c.table(table).select("data").execute().data]

    def _put(self, table, obj):
        self.c.table(table).upsert({"id": obj["id"], "data": obj}).execute()

    def list_models(self):
        return self._all("bml_models")

    def save_model(self, m):
        self._put("bml_models", m)

    def list_decisions(self):
        return self._all("bml_decisions")

    def save_decision(self, r):
        self._put("bml_decisions", r)


def get_store(secrets):
    try:
        sb = secrets["supabase"]
        url, key = sb["url"], sb["key"]
    except Exception:
        return LocalStore()
    from supabase import create_client
    return SupabaseStore(create_client(url, key))

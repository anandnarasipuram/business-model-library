import datetime, pathlib, re, uuid
import pandas as pd
import streamlit as st
import bml_core as b
import theme
from store import get_store

HERE = pathlib.Path(__file__).resolve().parent
st.set_page_config(page_title="Business Model Library", page_icon="🔌", layout="wide")
st.markdown(theme.CSS, unsafe_allow_html=True)


@st.cache_resource
def store():
    return get_store(st.secrets)


@st.cache_data
def base_lib():
    return b.load_library(str(HERE / "library_public.json"), include_private=False)


def secret(key, default=""):
    try:
        return st.secrets[key]
    except Exception:
        return default


# Password gate: without APP_PASSWORD set, everyone is a visitor (public models only, read-only).
pw = secret("APP_PASSWORD")
with st.sidebar:
    st.subheader("Access")
    if "owner" not in st.session_state:
        st.session_state.owner = False
    if not st.session_state.owner:
        if pw:
            attempt = st.text_input("Password", type="password")
            if attempt and attempt == pw:
                st.session_state.owner = True
                st.rerun()
            elif attempt:
                st.error("Wrong password")
        else:
            st.caption("No APP_PASSWORD set: read-only visitor mode.")
    else:
        st.success("Signed in: you can add models and see private entries.")
        if st.button("Sign out"):
            st.session_state.owner = False
            st.rerun()
    st.caption(f"Storage: {store().kind}")
owner = st.session_state.owner

# Library = starter file + everything added in the database. Private entries only for the owner.
stored = store().list_models()
by_id = {m["id"]: m for m in base_lib()["models"]}
for m in stored:
    by_id[m["id"]] = m
lib = dict(base_lib())
lib["models"] = [m for m in by_id.values() if owner or m.get("layer", "public") != "private"]
models = lib["models"]
names = {m["id"]: m["name"] for m in models}
sectors = sorted({s for m in models for s in m["sectors"]})

st.markdown(f'<div class="bml-nav">{theme.LOGO}<span class="t">Business Model Library</span></div>', unsafe_allow_html=True)
st.markdown('<div class="bml-hero">Which business model fits your energy or IoT product?</div>', unsafe_allow_html=True)
st.markdown(f'<div class="bml-sub">{len(models)} business models, each with the five facts: who pays, who gets paid, trigger, how often, who owns the asset. '
            'Desk research from public sources. Assumed means described by the company, not proven to work.</div>', unsafe_allow_html=True)

tabs = ["Library", "Match a use case", "Pre-mortem", "Move to a sector", "Companies"] + (["Add a model", "Decisions"] if owner else [])
tab_lib, tab_match, tab_pre, tab_move, tab_comp, *owner_tabs = st.tabs(tabs)


def show_model(m):
    f = m["facts"]
    st.markdown(theme.chips(m["sectors"]) + theme.chips(m.get("valueStreams", []), off=True), unsafe_allow_html=True)
    st.markdown(m["summary"])
    st.table({"Fact": ["Who pays", "Who gets paid", "Trigger", "How often", "Who owns the asset"],
              "Value": [f["payer"], f["payee"], f["trigger"], f["cadence"], f["owner"]]})
    nums = [n for n in m.get("numbers", []) if n.get("value") not in (None, "")]
    if nums:
        st.markdown("**Numbers**")
        for n in nums:
            st.markdown(f"- {n['label']}: {n['value']} _(source: {n.get('source') or 'none given'})_")
    elif m.get("numbers"):
        st.markdown('<div class="bml-muted">No numbers filled in yet for this model.</div>', unsafe_allow_html=True)
    if m.get("cases"):
        st.markdown("**Cases**")
        for c in m["cases"]:
            st.markdown(f"- **{c['name']}** ({c['context']}): {c['note']}")
    cw, cb = st.columns(2)
    with cw:
        st.markdown("**What works**")
        for x in m.get("works", []):
            st.markdown(f"- {x}")
    with cb:
        st.markdown("**What breaks**")
        for x in m.get("breaks", []):
            st.markdown(f"- {x}")
    if m.get("sources"):
        st.markdown("**Sources**")
        for s in m["sources"]:
            st.markdown(f"- {s}")
    st.caption(f"Evidence: {m['evidence']}. {m.get('evidenceNote', '')} Verified: {m.get('verified', '')}. Review by: {m.get('reviewBy', '')}.")


with tab_lib:
    c1, c2, c3 = st.columns([3, 2, 2])
    q = c1.text_input("Search", placeholder="e.g. battery, heat pump, tenants, subscription")
    sec = c2.selectbox("Sector", [""] + sectors, format_func=lambda s: s or "All sectors")
    ev = c3.selectbox("Evidence at least", ["", "Proven", "Assumed"], format_func=lambda s: s or "Any")
    res = b.search_models(lib, query=q, sector=sec, min_evidence=ev, limit=50)
    st.write(f"{len(res)} models")
    for r in res:
        with st.expander(f"{theme.EV_GLYPH.get(r['evidence'], '○')}  {r['name']}  ·  {r['evidence']}"):
            show_model(b.get_model(lib, r["id"]))

with tab_match:
    st.write("Describe your idea in a few sentences. The tool compares it with the five facts of each model: who pays, who gets paid, trigger, how often, who owns the asset.")
    txt = st.text_area("Your use case", height=140, placeholder="We want to rent heat pumps to housing companies with no upfront cost, paid monthly...")
    if st.button("Find closest models") and txt.strip():
        out = b.check_model(lib, txt)
        st.markdown(f"**Result: {out['result']}.** Starting evidence for your idea: {out['starting_evidence']}.")
        for c in out["closest"]:
            st.markdown(f"- **{c['name']}**: similarity {c['similarity']}, facts in common {c['facts_in_common']}")
        st.caption(out["rule"])

with tab_pre:
    mid = st.selectbox("Model", list(names), format_func=names.get, key="pre")
    if st.button("Run pre-mortem"):
        out = b.premortem(lib, mid)
        for r in out["risks"]:
            st.markdown(f"**{r['title']}**")
            st.markdown(f"- Warning sign: {r['warning']}\n- Ask: {r['ask']}")

with tab_move:
    mid2 = st.selectbox("Model", list(names), format_func=names.get, key="mv")
    tgt = st.selectbox("Move to sector", sectors)
    if st.button("Show how it would change"):
        out = b.transplant(lib, mid2, tgt)
        st.markdown(f"**{out['model']}** from {', '.join(out['from_sectors'])} to **{out['to']}**")
        st.table({"Fact": list(out["facts"]), "Today": list(out["facts"].values())})
        st.info(out["instruction"])


@st.cache_data
def get_companies():
    return pd.read_csv(HERE / "companies.csv").fillna("")


with tab_comp:
    cdf = get_companies()
    st.write(f"{len(cdf)} companies in the index. 'Catalogue model' shows which library model fits their business model; "
             "'Not mapped yet' means nobody has checked. Profit evidence is only as good as its source link.")
    k1, k2, k3 = st.columns([3, 2, 2])
    cq = k1.text_input("Search companies", placeholder="e.g. heat pump, metering, battery")
    cseg = k2.selectbox("Segment", [""] + sorted(s for s in cdf["Segment"].unique() if s), format_func=lambda s: s or "All segments")
    cmap = k3.selectbox("Mapping", ["All", "Mapped to a model", "Not mapped yet"])
    view = cdf
    if cq:
        mask = view.apply(lambda r: cq.lower() in " ".join(map(str, r.values)).lower(), axis=1)
        view = view[mask]
    if cseg:
        view = view[view["Segment"] == cseg]
    if cmap == "Mapped to a model":
        view = view[~view["Catalogue model"].str.startswith("Not mapped")]
    elif cmap == "Not mapped yet":
        view = view[view["Catalogue model"].str.startswith("Not mapped")]
    st.write(f"{len(view)} shown")
    show_cols = ["Company", "Country", "Segment", "Catalogue model", "Profit evidence", "Products or offering", "Business model (as stated in the source)", "Why it is listed", "Source"]
    st.dataframe(view[show_cols], hide_index=True,
                 column_config={"Source": st.column_config.LinkColumn("Source", display_text="open")})
    st.download_button("Download as CSV", cdf.to_csv(index=False).encode("utf-8"), "companies.csv", "text/csv")

if owner:
    tab_add, tab_dec = owner_tabs
    evid = lib["meta"]["evidenceLevels"]
    streams = lib["meta"]["valueStreams"]
    all_sectors = lib["meta"]["sectors"]

    with tab_add:
        st.write("New models start as Guessed or Assumed. Proven is only for things you saw work first-hand.")
        with st.form("add_model", clear_on_submit=True):
            name = st.text_input("Name")
            summary = st.text_area("One-paragraph summary")
            c1, c2 = st.columns(2)
            sec_pick = c1.multiselect("Sectors", all_sectors)
            vs_pick = c2.multiselect("Value streams", streams)
            f1, f2 = st.columns(2)
            payer = f1.text_input("Who pays")
            payee = f2.text_input("Who gets paid")
            trigger = f1.text_input("Trigger (what makes money move)")
            cadence = f2.text_input("How often")
            owner_f = st.text_input("Who owns the asset")
            source = st.text_input("Source link or note")
            e1, e2, e3 = st.columns(3)
            evidence = e1.selectbox("Evidence", ["Guessed", "Assumed"])
            first_hand = e2.checkbox("I saw this work first-hand (allows Proven)")
            layer = e3.selectbox("Visibility", ["private", "public"])
            ok = st.form_submit_button("Save model")
        if ok:
            if not (name.strip() and summary.strip() and sec_pick):
                st.error("Name, summary and at least one sector are needed.")
            else:
                mid = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or uuid.uuid4().hex[:8]
                if mid in by_id:
                    mid += "-" + uuid.uuid4().hex[:4]
                today = datetime.date.today().strftime("%d %b %Y")
                m = {"id": mid, "name": name.strip(), "summary": summary.strip(),
                     "evidence": "Proven" if (first_hand and evidence == "Assumed") else evidence,
                     "scope": "own entry", "evidenceNote": "Added by hand in the app.", "layer": layer,
                     "sectors": sec_pick, "involves": [], "valueStreams": vs_pick, "scaling": "",
                     "facts": {"payer": payer, "payee": payee, "trigger": trigger, "cadence": cadence, "owner": owner_f},
                     "match": {"capex": "n/a", "contexts": ["generic"]}, "glyph": "", "relations": [],
                     "cases": [], "numbers": [], "works": [], "breaks": [], "notes": "", "track": [],
                     "sources": [source] if source.strip() else [], "verified": f"{today}, own entry",
                     "reviewBy": "", "reviewWhy": "", "risks": []}
                store().save_model(m)
                st.success(f"Saved '{m['name']}' ({layer}).")
                st.rerun()
        if not stored:
            st.info("Nothing stored yet. The 36 starter models come from the file; your own models appear here once saved.")

    with tab_dec:
        st.write("Log what you decided with a model, then come back and record how it went.")
        with st.form("add_dec", clear_on_submit=True):
            uc = st.text_input("Use case")
            mdl = st.selectbox("Model chosen", [m["id"] for m in models], format_func=lambda i: next(x["name"] for x in models if x["id"] == i))
            why = st.text_area("Why this model")
            go = st.form_submit_button("Log decision")
        if go and uc.strip():
            store().save_decision({"id": uuid.uuid4().hex[:10], "useCase": uc.strip(), "model": mdl, "why": why.strip(),
                                   "outcome": "Pending", "result": "", "date": datetime.date.today().isoformat(), "layer": "private"})
            st.rerun()
        decs = sorted(store().list_decisions(), key=lambda d: d.get("date", ""), reverse=True)
        st.write(f"{len(decs)} decisions")
        outcomes = ["Pending", "Worked", "Mixed", "Failed", "Launched"]
        for d in decs:
            with st.expander(f"{d['date']} · {d['useCase']} · {d['outcome']}"):
                st.markdown(f"Model: **{names.get(d['model'], d['model'])}**  \nWhy: {d.get('why', '')}")
                oc = st.selectbox("Outcome", outcomes, index=outcomes.index(d["outcome"]), key=f"o{d['id']}")
                rs = st.text_input("Result", d.get("result", ""), key=f"r{d['id']}")
                if st.button("Update", key=f"u{d['id']}"):
                    d.update(outcome=oc, result=rs)
                    store().save_decision(d)
                    st.rerun()

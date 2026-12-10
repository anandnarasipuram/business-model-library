"""Turn the canvas boards in canvas/src into a static site in web/dist."""
import csv
import html.parser
import importlib.util
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB, SRC, OUT = ROOT / "web", ROOT / "canvas" / "src", ROOT / "web" / "dist"

spec = importlib.util.spec_from_file_location("canvas_build", ROOT / "canvas" / "tools" / "build.py")
canvas = importlib.util.module_from_spec(spec)
shutil.rmtree(OUT, ignore_errors=True)
spec.loader.exec_module(canvas)  # reuses the shared fonts, styles and nav
shutil.rmtree(ROOT / "canvas" / "build", ignore_errors=True)
OUT.mkdir(parents=True)

PAGES = {"Main": "/", "Entry": "/entry", "Matcher": "/matcher", "Premortem": "/premortem",
         "Transplant": "/transplant", "Decisions": "/decisions", "Add": "/add"}
canvas.NAV_ITEMS = [i for i in canvas.NAV_ITEMS if i[2][:-8] in PAGES] + [("companies", "Companies", "Companies.dc.html")]
PAGES["Companies"] = "/companies"

EXTRA_CSS = """#access{display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:center;gap:8px 14px;padding:8px 40px;font-size:14px;color:#54606D}
#access form{display:flex;gap:8px;align-items:center}
#access input,#access button{font:inherit;padding:6px 10px;border:1px solid #8E978F;background:#FBFBF8;color:#14202B}
#access button{border:1.5px solid #14202B;font-weight:700;cursor:pointer}"""


def sub(text, old, new, count=1):
    """Replace and fail loudly if the canvas source no longer contains the text."""
    if old not in text:
        raise SystemExit(f"build: expected text not found: {old[:70]!r}")
    return text.replace(old, new, count)


def patch(name, t):
    if name == "Main":
        t = sub(t, "return {\nname: m.name, summary", "return {\nid: m.id, name: m.name, summary")
        t = sub(t, 'href="Entry.dc.html"', 'href="/entry?id={{r.id}}"')
        t = re.sub(r'<a [^>]*href="Connect\.dc\.html"[^>]*>.*?</a>', "", t, flags=re.S)
        t = re.sub(r"<p [^>]*>Prefer to ask in plain words\?.*?</p>", "", t, flags=re.S)
    if name == "Entry":
        t = sub(t, "this.state = { id: 'hwsw',", "this.state = { id: new URLSearchParams(location.search).get('id') || 'hwsw',")
    if name == "Matcher":
        t = sub(t, "usecase: 'Housing cooperative", "usecase: sessionStorage.getItem('bml-usecase') || 'Housing cooperative")
    if name == "Transplant":
        t = re.sub(r'<a [^>]*href="Connect\.dc\.html"[^>]*>.*?</a>', "", t, flags=re.S)
    if name == "Decisions":
        t = sub(t, "const d = { id: 'n' + (s.items.length + 1),", "const d = { id: crypto.randomUUID().slice(0, 12),")
        t = sub(t, "this.setState({ items: [d].concat(s.items), fUse: '', fWhy: '', fResult: '', fDate: '', fOutcome: 'Pending' });",
                "window.BML.save('decisions', d).then((ok) => ok && this.setState({ items: [d].concat(this.state.items), fUse: '', fWhy: '', fResult: '', fDate: '', fOutcome: 'Pending' }));")
    if name == "Add":
        t = sub(t, "for (const m of LIB) for (const k of", "const typed = v.trim().toLowerCase();\nif (typed.length > 3) for (const m of LIB) if (m.name.toLowerCase().indexOf(typed) >= 0) return { id: m.id, word: v.trim() };\nfor (const m of LIB) for (const k of")
        t = sub(t, "layer: s.mode === 'link' ? 'team' : 'private',", "layer: 'private',")
        t = sub(t, "const submitted = s.layer !== 'private';", """const submitted = false;
const saveDraft = () => {
const base = s.dName.trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 30) || 'model';
const id = base + '-' + crypto.randomUUID().slice(0, 4);
const pub = s.layer === 'public';
const entry = {
id, name: s.dName.trim(), summary: s.dSummary.trim(), evidence: s.evidence, scope: '', evidenceNote: 'Added by hand.', layer: s.layer,
sectors: Object.keys(s.sectors).filter((k) => s.sectors[k]), involves: involves.filter((x) => x.checked).map((x) => x.label), valueStreams: [s.stream], scaling: 'Not stated',
facts: s.facts, match: { capex: 'n/a', contexts: ['generic'] },
glyph: { boxes: [[3, 8, 24, 24, 0], [105, 8, 24, 24, 0]], lines: [[27, 20, 105, 20, 'money']] }, diagram: false,
reg: { rows: [], dependencies: [] }, relations: [], cases: [], numbers: [], works: [], breaks: [], notes: [], risks: [],
track: { firstHand: false, sources: pub ? 1 : 0, signoff: false }, sources: s.mode === 'link' ? [s.value.trim()] : [],
verified: null, reviewBy: 'not set', reviewWhy: ''
};
window.BML.save('models', entry).then((ok) => ok && this.setState({ phase: 'added', dupId: null, savedId: id }));
};""")
        t = sub(t, "force: () => this.setState({ phase: 'added', dupId: null }),", "force: saveDraft,")
        t = sub(t, "else this.setState({ phase: 'added' });", "else saveDraft();")
        t = sub(t, "reset,\n", "reset, savedId: s.savedId,\n")
        t = re.sub(r'<label[^>]*><input type="radio" name="layer" id="layer-team".*?</label>', "", t, flags=re.S)
        t = sub(t, "Public, with a source, after a reviewer approves it", "Public, with a source")
        t = sub(t, "A reviewer sees which facts are open.", "Open facts stay marked.")
        t = sub(t, "A reviewer may return the entry for them.", "Fill them in when you know more.")
        t = sub(t, "Private entries are added at once. Team and public entries go to the review queue and stay private until a reviewer approves them.",
                "Entries are saved at once. Private ones show only when you are signed in.")
        t = re.sub(r'<sc-if value="\{\{wasSubmitted\}\}"[^>]*><a href="Review\.dc\.html".*?</sc-if>', "", t, flags=re.S)
        t = sub(t, '<a href="Entry.dc.html" class="btn" style="text-align:center">Open the entry</a>', '<a href="/entry?id={{savedId}}" class="btn" style="text-align:center">Open the entry</a>')
    for page, url in PAGES.items():
        t = t.replace(f"{page}.dc.html", url)
    return t


class Tree(html.parser.HTMLParser):
    VOID = {"input", "br", "img", "hr", "meta", "link"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = []
        self.stack = [("", self.root)]

    def handle_starttag(self, tag, attrs):
        node = [tag, {k: (True if v is None else v) for k, v in attrs}, []]
        self.stack[-1][1].append(node)
        if tag not in self.VOID:
            self.stack.append((tag, node[2]))

    def handle_startendtag(self, tag, attrs):
        self.stack[-1][1].append([tag, {k: (True if v is None else v) for k, v in attrs}, []])

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if data.strip() or " " in data:
            self.stack[-1][1].append(re.sub(r"\s+", " ", data))


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def shell(name, title, style, body):
    key = name.lower()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Business Model Library</title>
{canvas.FONTS}
{style}
<style>{EXTRA_CSS}</style>
</head>
<body>
<div id="access"></div>
{body}
<script src="/preact.min.js"></script>
<script src="/runtime.js"></script>
<script src="/{key}.js"></script>
<script>BML.start("{key}")</script>
</body>
</html>
"""


for name in PAGES:
    if name == "Companies":
        continue
    text = patch(name, (SRC / f"{name}.dc.html").read_text(encoding="utf-8"))
    text = text.replace("<!--FONTS-->", "").replace("/*BASE*/", canvas.BASE)
    text = re.sub(r"<!--NAV:(\w+)-->", lambda m: patch("nav", canvas.nav(m.group(1))), text)
    title = re.search(r"<title>(.*?)</title>", text).group(1)
    style = "".join(re.findall(r"<style>.*?</style>", text, re.S))
    body = re.search(r"<x-dc>(.*)</x-dc>", text, re.S).group(1)
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)
    script = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', text, re.S).group(1)
    script = re.sub(r"/\*DATA:(\w+)\*/null", r'__DATA("\1")', script)
    tree = Tree()
    tree.feed(body)
    (OUT / f"{name.lower()}.js").write_text(
        f"window.TEMPLATE={js(tree.root)};\nwindow.PAGE=function(DCLogic,__DATA){{\n{script}\nreturn Component;\n}};\n", encoding="utf-8")
    extra = ""
    if name == "Main":
        extra = '\n<script>addEventListener("input",(e)=>{if(e.target.id==="usecase")sessionStorage.setItem("bml-usecase",e.target.value)})</script>'
    file = "index" if name == "Main" else name.lower()
    (OUT / f"{file}.html").write_text(shell(name, title, style, '<div id="root"><p style="padding:40px">Loading…</p></div>' + extra), encoding="utf-8")

companies_style = f"""<style>{canvas.BASE}
.wrap{{max-width:1280px;margin:0 auto;padding:0 40px 80px}}
.filters{{display:flex;flex-wrap:wrap;gap:16px;padding:8px 0 16px}}
.scroll{{overflow-x:auto;background:#F3F4EF;border:1px solid #C5CBC4}}
table{{border-collapse:collapse;min-width:1500px;font-size:14px}}
th,td{{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid #C5CBC4}}
td a{{text-decoration:underline}}</style>"""
companies_body = canvas.nav("companies") + """<div class="wrap">
<h1 class="disp" style="font-size:40px;padding:40px 0 12px">Company index</h1>
<p class="serif" style="font-size:19px;max-width:70ch">Catalogue model shows which library model fits. Not mapped yet means nobody has checked. Profit evidence is only as good as its source link.</p>
<div class="filters">
<div class="fld" style="flex:2 1 260px"><label for="cq">Search</label><input type="text" id="cq"></div>
<div class="fld" style="flex:1 1 200px"><label for="cseg">Segment</label><select id="cseg"><option value="">All segments</option></select></div>
<div class="fld" style="flex:1 1 200px"><label for="cmap">Mapping</label><select id="cmap"><option value="">All</option><option value="yes">Mapped to a model</option><option value="no">Not mapped yet</option></select></div>
</div>
<p class="muted" style="display:flex;gap:24px;padding-bottom:10px"><span id="ccount"></span><a href="/companies.csv" download style="text-decoration:underline">Download as CSV</a></p>
<div class="scroll"><table id="ctable"><thead><tr></tr></thead><tbody></tbody></table></div>
</div>"""
(OUT / "companies.html").write_text(shell("Companies", "Companies", companies_style, patch("nav", companies_body)), encoding="utf-8")

library = json.loads((ROOT / "library_public.json").read_text(encoding="utf-8"))
assert all(m["layer"] != "private" for m in library["models"]), "private model in the public file"
(OUT / "library.json").write_text(js(library), encoding="utf-8")
with open(ROOT / "companies.csv", encoding="utf-8-sig", newline="") as f:
    (OUT / "companies.json").write_text(js(list(csv.DictReader(f))), encoding="utf-8")
shutil.copy(ROOT / "companies.csv", OUT)
shutil.copy(WEB / "runtime.js", OUT)
shutil.copy(WEB / "companies.js", OUT)
shutil.copy(WEB / "vendor" / "preact.min.js", OUT)
print("built", len(list(OUT.iterdir())), "files")

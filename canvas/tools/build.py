"""Fill the page templates in src/ with the shared head, nav and library data.

Usage: python3 tools/build.py
Writes the finished artboard files to build/project/.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "build" / "project"
OUT.mkdir(parents=True, exist_ok=True)

LIB_FILE = SRC / "library.json"
if not LIB_FILE.exists():
    LIB_FILE = ROOT.parent / "library_public.json"
LIB = json.loads(LIB_FILE.read_text(encoding="utf-8"))

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900'
    '&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&display=swap" rel="stylesheet">'
)

BASE = """/* tokens: ground #E6E9E3, paper #F3F4EF, ink #14202B, muted #54606D, rule #C5CBC4, money #8A4616, energy #1C5CA8, data #44505E, earth = green #2F8F46 + yellow #E3C400 (private), solid energy blue edge (team). */
body{margin:0;background:#E6E9E3;color:#14202B;font-family:'Archivo','Helvetica Neue',Arial,sans-serif;font-size:16px;line-height:1.45}
a{color:inherit;text-decoration:none}
a:focus-visible,input:focus-visible,textarea:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid #1C5CA8;outline-offset:2px}
h1,h2,h3,p{margin:0}
h1,h2{text-wrap:balance}
.disp{font-stretch:125%;font-weight:800;letter-spacing:-0.01em}
.serif{font-family:'Newsreader',Georgia,serif}
.muted{color:#54606D}
.nav a{padding:8px 4px;font-weight:500}
.nav a:hover{text-decoration:underline;text-underline-offset:4px}
.tag{font-size:13px;line-height:1;padding:5px 8px;border:1px solid #8E978F;border-radius:3px;background:#F3F4EF;white-space:nowrap}
.tag.dash{border-style:dashed}
.btn{font:inherit;font-weight:700;padding:12px 20px;border:1.5px solid #14202B;background:#14202B;color:#F3F4EF;cursor:pointer;display:inline-block;text-align:center}
.btn.alt{background:#F3F4EF;color:#14202B}
.btn.sm{padding:8px 14px;font-size:15px}
.btn:disabled{opacity:.4;cursor:not-allowed}
.pill{font:inherit;font-weight:600;font-size:15px;padding:9px 14px;cursor:pointer;border:1.5px solid #14202B}
.chk{display:flex;align-items:center;gap:10px;padding:4px 0;font-size:15px}
.chk input{width:18px;height:18px;margin:0;accent-color:#14202B;flex:0 0 18px}
.fld{display:flex;flex-direction:column;gap:6px}
.fld label,.fld legend{font-weight:700;font-size:15px}
.fld input[type=text],.fld textarea,.fld select{font:inherit;padding:11px 12px;border:1px solid #8E978F;background:#FBFBF8;color:#14202B}
.ev{display:inline-block;flex:0 0 14px;width:14px;height:14px;box-sizing:border-box;vertical-align:-2px}
.ev.proven{background:#14202B;border-radius:50%}
.ev.contested{border:1.5px solid #14202B;border-radius:50%;background:linear-gradient(90deg,#14202B 50%,#F3F4EF 50%)}
.ev.failed{background:linear-gradient(45deg,transparent 42%,#14202B 42% 58%,transparent 58%),linear-gradient(-45deg,transparent 42%,#14202B 42% 58%,transparent 58%)}
.ev.assumed{border:1.5px solid #14202B;border-radius:50%}
.ev.guessed{border:1.5px dashed #14202B;border-radius:50%}
.edge{position:relative}
.edge::before{content:"";position:absolute;left:0;top:0;bottom:0;width:7px}
.l-private::before{background:repeating-linear-gradient(180deg,#2F8F46 0 10px,#E3C400 10px 20px)}
.l-team::before{background:#1C5CA8}
.chip{display:inline-block;font-size:13px;font-weight:600;line-height:1;padding:5px 8px;border:1.5px solid #14202B;border-radius:3px;background:#F3F4EF;white-space:nowrap}
.chip.off{border-style:dashed;border-color:#8E978F;color:#54606D;font-weight:500}
.chip.bad{background:#14202B;color:#F3F4EF}
.rowline{display:flex;flex-wrap:wrap;gap:6px 24px;padding:12px 0;border-top:1px solid #C5CBC4}
"""

NAV_ITEMS = [
    ("library", "Library", "Main.dc.html"),
    ("match", "Match a use case", "Matcher.dc.html"),
    ("premortem", "Pre-mortem", "Premortem.dc.html"),
    ("transplant", "Move to a sector", "Transplant.dc.html"),
    ("decisions", "Decisions", "Decisions.dc.html"),
    ("add", "Add a model", "Add.dc.html"),
    ("review", "Review and watch", "Review.dc.html"),
    ("connect", "Use in Claude", "Connect.dc.html"),
]


def nav(active):
    links = []
    for key, label, href in NAV_ITEMS:
        style = ' style="border-bottom:2px solid #14202B"' if key == active else ""
        links.append(f'<a href="{href}"{style}>{label}</a>')
    return (
        '<div class="nav" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;'
        'gap:12px 32px;padding:18px 40px;border-bottom:1px solid #C5CBC4">\n'
        '<a href="Main.dc.html" style="display:flex;align-items:center;gap:12px">'
        '<svg aria-hidden="true" width="36" height="24" viewBox="0 0 36 24">'
        '<line x1="0" y1="5" x2="36" y2="5" stroke="#8A4616" stroke-width="3"/>'
        '<line x1="0" y1="12" x2="36" y2="12" stroke="#1C5CA8" stroke-width="3"/>'
        '<line x1="0" y1="19" x2="36" y2="19" stroke="#44505E" stroke-width="3" stroke-dasharray="5 4"/></svg>'
        '<span class="disp" style="font-size:18px">Business Model Library</span></a>\n'
        '<div style="display:flex;flex-wrap:wrap;gap:8px 22px">' + "".join(links) + "</div>\n</div>"
    )


def project(kind):
    models = LIB["models"]
    if kind == "main":
        out = []
        for m in models:
            out.append({
                "id": m["id"], "name": m["name"], "summary": m["summary"], "evidence": m["evidence"],
                "scope": m["scope"], "evidenceNote": m["evidenceNote"], "layer": m["layer"],
                "sectors": m["sectors"], "involves": m["involves"], "valueStreams": m["valueStreams"],
                "glyph": m["glyph"], "sources": len(m["sources"]), "verified": m["verified"],
                "reviewBy": m["reviewBy"],
                "hasNotes": bool(m["notes"]) or any(c["layer"] == "private" for c in m["cases"]),
            })
        return out
    if kind == "full":
        return models
    if kind == "matcher":
        return [{k: m[k] for k in ("id", "name", "summary", "evidence", "scope", "layer", "valueStreams",
                                     "match", "reg", "track", "works", "breaks", "sectors")} for m in models]
    if kind == "premortem":
        return [{k: m[k] for k in ("id", "name", "evidence", "layer", "risks", "breaks")} for m in models]
    if kind == "names":
        return [{"id": m["id"], "name": m["name"], "evidence": m["evidence"], "layer": m["layer"]} for m in models]
    if kind == "transplant":
        return [{k: m[k] for k in ("id", "name", "sectors", "facts", "evidence", "layer")} for m in models]
    raise KeyError(kind)


def data_for(token):
    kind = token
    if kind == "TRANSPLANTS":
        return LIB["transplants"]
    if kind == "DECISIONS":
        return LIB["decisions"]
    if kind == "META":
        return LIB["meta"]
    return project(kind)


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def build(path):
    text = path.read_text(encoding="utf-8")
    text = text.replace("<!--FONTS-->", FONTS).replace("/*BASE*/", BASE)
    text = re.sub(r"<!--NAV:(\w+)-->", lambda m: nav(m.group(1)), text)
    text = re.sub(r"/\*DATA:(\w+)\*/null", lambda m: js(data_for(m.group(1))), text)
    leftovers = re.findall(r"<!--[A-Z]+[:\w]*-->|/\*DATA:\w+\*/", text)
    if leftovers:
        sys.exit(f"{path.name}: unfilled placeholders {leftovers}")
    (OUT / path.name).write_text(text, encoding="utf-8")
    return len(text)


if __name__ == "__main__":
    for p in sorted(SRC.glob("*.dc.html")):
        print(p.name, build(p))

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&display=swap');
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input, .stApp textarea, .stApp td, .stApp th, .stApp summary { font-family: 'Archivo','Helvetica Neue',Arial,sans-serif !important; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
.stApp { background:#E6E9E3; color:#14202B; }
[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:1180px; padding-top:1.2rem; padding-bottom:4rem; }
[data-testid="stSidebar"] { background:#F3F4EF; border-right:1px solid #C5CBC4; }
h1,h2,h3 { color:#14202B; text-wrap:balance; }
.bml-nav { display:flex; align-items:center; gap:12px; padding:6px 0 18px; border-bottom:1px solid #C5CBC4; margin-bottom:22px; }
.bml-nav .t { font-stretch:125%; font-weight:800; letter-spacing:-0.01em; font-size:18px; }
.bml-hero { font-stretch:125%; font-weight:800; letter-spacing:-0.01em; font-size:2.6rem; line-height:1.05; margin:0 0 10px; }
.bml-sub { font-family:'Newsreader',Georgia,serif !important; font-size:1.15rem; color:#54606D; max-width:60ch; margin-bottom:18px; }
.bml-chip { display:inline-block; font-size:13px; font-weight:600; line-height:1; padding:5px 8px; margin:0 6px 6px 0; border:1.5px solid #14202B; border-radius:3px; background:#F3F4EF; white-space:nowrap; }
.bml-chip.off { border-style:dashed; border-color:#8E978F; color:#54606D; font-weight:500; }
.bml-muted { color:#54606D; font-size:14px; }
[data-testid="stTabs"] [role="tablist"] { border-bottom:1px solid #C5CBC4; gap:18px; }
[data-testid="stTabs"] button[role="tab"] { padding:8px 4px; font-weight:500; color:#14202B; }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { font-weight:700; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background:#14202B; height:2px; }
[data-testid="stExpander"] { background:#F3F4EF; border:1px solid #C5CBC4; border-radius:0; box-shadow:none; }
[data-testid="stExpander"] details { border:none; }
[data-testid="stExpander"] summary { padding:14px 16px; font-weight:600; }
[data-testid="stExpander"] summary:hover { background:#ECEEE8; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] button { border-radius:0; border:1.5px solid #14202B; background:#14202B; color:#F3F4EF; font-weight:700; padding:10px 20px; }
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] button:hover { background:#F3F4EF; color:#14202B; border-color:#14202B; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div { border-radius:0 !important; background:#FBFBF8 !important; border:1px solid #8E978F !important; }
label p { font-weight:700; font-size:15px; }
:focus-visible { outline:3px solid #1C5CA8 !important; outline-offset:2px; }
[data-testid="stTable"] table, [data-testid="stDataFrame"] { border:1px solid #C5CBC4; }
[data-testid="stAlert"] { border-radius:0; }
</style>
"""

LOGO = (
    '<svg aria-hidden="true" width="36" height="24" viewBox="0 0 36 24">'
    '<line x1="0" y1="5" x2="36" y2="5" stroke="#8A4616" stroke-width="3"/>'
    '<line x1="0" y1="12" x2="36" y2="12" stroke="#1C5CA8" stroke-width="3"/>'
    '<line x1="0" y1="19" x2="36" y2="19" stroke="#44505E" stroke-width="3" stroke-dasharray="5 4"/></svg>'
)

EV_GLYPH = {"Proven": "●", "Contested": "◐", "Failed": "✕", "Assumed": "○", "Guessed": "◌"}


def chips(items, off=False):
    cls = "bml-chip off" if off else "bml-chip"
    return "".join(f'<span class="{cls}">{i}</span>' for i in items)

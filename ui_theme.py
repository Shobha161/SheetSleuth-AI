"""Visual identity for SheetSleuth: palette, dark/light themes and all CSS.

Palette (original): Graphite #171722, Surface #252536, Lime #C7F36B,
Lavender #A99BFF, Amber #F2B86B, Coral #F07878.
"""

import html

# Fonts load from Google Fonts when the computer is online.
# Offline, the browser quietly falls back to system fonts. No data is sent.
FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
    "&family=DM+Serif+Display&display=swap');"
)


def esc(value) -> str:
    """HTML-escape anything that comes from a user's file before it is shown."""
    return html.escape("" if value is None else str(value), quote=True)


THEMES = {
    "dark": {
        "bg": "#171722", "surface": "#252536", "surface2": "#353548",
        "text": "#F5F5FA", "muted": "#B4B4C8",
        "border": "#3C3C54", "border-strong": "#55556F",
        "lime": "#C7F36B", "lav": "#A99BFF", "amber": "#F2B86B", "coral": "#F07878",
        "lime-text": "#C7F36B", "lav-text": "#A99BFF",
        "amber-text": "#F2B86B", "coral-text": "#F07878",
        "seg-bg": "#C7F36B", "seg-text": "#14141C",
        "amber-bg": "#3A342F", "amber-border": "#6A5538",
        "success-bg": "#2B3629", "success-border": "#5B7A35",
        "error-bg": "#3B2A33", "error-border": "#7C4350",
        "info-bg": "#2F2E4C", "info-border": "#5D559B",
        "sidebar-bg": "#252536", "hl": "rgba(242,184,107,.25)",
        "shadow": "0 6px 20px -10px rgba(0,0,0,.55)",
    },
    "light": {
        "bg": "#F3F0F8", "surface": "#FFFFFF", "surface2": "#ECE8F7",
        "text": "#252536", "muted": "#6B6B82",
        "border": "#CFC9E0", "border-strong": "#B2AACB",
        "lime": "#C7F36B", "lav": "#A99BFF", "amber": "#F2B86B", "coral": "#F07878",
        "lime-text": "#587A0A", "lav-text": "#6A58D6",
        "amber-text": "#A8691A", "coral-text": "#C84B4B",
        "seg-bg": "#C7F36B", "seg-text": "#252536",
        "amber-bg": "#FFF7EA", "amber-border": "#E3CFA6",
        "success-bg": "#F2FADF", "success-border": "#B5D77A",
        "error-bg": "#FDECEC", "error-border": "#EBB0B0",
        "info-bg": "#EEEBFF", "info-border": "#C3B9F3",
        "sidebar-bg": "#FFFFFF", "hl": "rgba(242,184,107,.35)",
        "shadow": "0 6px 18px -10px rgba(37,37,54,.25)",
    },
}

BASE_CSS = """
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"]{
  background:var(--bg)!important; color:var(--text);
  font-family:'Inter','Segoe UI',system-ui,sans-serif;}
[data-testid="stHeader"]{background:transparent!important;}
footer, #MainMenu{visibility:hidden;}
.block-container{max-width:1180px;padding:2.2rem 2.6rem 3rem;}
.stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp li{color:var(--text);}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--muted)!important;}
[data-testid="stElementContainer"]{margin:0;}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{background:var(--sidebar-bg)!important;border-right:1px solid var(--border);color:var(--text);}
[data-testid="stSidebar"] .block-container,[data-testid="stSidebarUserContent"]{padding-top:1.4rem;}
[data-testid="stSidebarContent"]{position:relative;height:100vh;}
[data-testid="stSidebarContent"],[data-testid="stSidebarUserContent"]{overflow:hidden!important;}
.brand-row{display:flex;align-items:center;gap:.85rem;}
.logo{width:46px;height:46px;border-radius:14px;background:var(--lime);color:#14141C;
  display:flex;align-items:center;justify-content:center;font-weight:800;font-size:1.3rem;line-height:1;flex:none;}
.brand-name{font-weight:700;font-size:1.15rem;line-height:1.15;color:var(--text)!important;}
.brand-sub{font-size:.62rem;letter-spacing:.09em;font-weight:700;line-height:1.2;color:var(--muted)!important;margin-top:.2rem;}
.side-rule{height:1px;background:var(--border);margin:1.1rem 0 .8rem;}
.side-label{font-size:.62rem;letter-spacing:.1em;font-weight:700;color:var(--muted);margin:0 0 .1rem 0;}
div[class*="st-key-nav_"],div[class*="st-key-nav_"] [data-testid="stButton"]{width:100%;}
div[class*="st-key-nav_"] button{width:100%;min-height:3.2rem;justify-content:flex-start;text-align:left;gap:.7rem;
  background:transparent;border:none;color:var(--muted);padding:.8rem 1rem;border-radius:14px;
  font-weight:500;white-space:nowrap;}
div[class*="st-key-nav_"] button [data-testid="stMarkdownContainer"]{flex:1;text-align:left;}
div[class*="st-key-nav_"] button:hover{background:var(--surface2);color:var(--text);}
div[class*="st-key-nav_"][class*="_active"] button{background:var(--surface2);color:var(--text);
  font-weight:700;box-shadow:inset 4px 0 0 var(--lime);}
div[class*="st-key-nav_"] button p{color:inherit;text-align:left;white-space:nowrap;}
div[class*="st-key-appearance_box"]{position:fixed;left:1.25rem;bottom:1.4rem;width:calc(21rem - 2.5rem);gap:.5rem;z-index:5;}
.st-key-appearance_box [data-testid="stHorizontalBlock"]{display:flex;gap:.6rem;width:100%;}
.st-key-appearance_box [data-testid="stColumn"]{flex:1 1 0;min-width:0;width:auto;}
div[class*="st-key-themebtn_"],div[class*="st-key-themebtn_"] [data-testid="stButton"]{width:100%;}
div[class*="st-key-themebtn_"] button{width:100%;justify-content:center;min-height:2.6rem;
  background:var(--surface);border:1px solid var(--border-strong);color:var(--muted);
  border-radius:12px;font-weight:700;padding:.5rem 0;}
div[class*="st-key-themebtn_"] button:hover{border-color:var(--lime);color:var(--text);}
div[class*="st-key-themebtn_"][class*="_active"] button{background:var(--seg-bg);border-color:var(--seg-bg);color:var(--seg-text);}
div[class*="st-key-themebtn_"] button p{color:inherit;}

/* ---------- buttons ---------- */
.stButton>button,[data-testid="stDownloadButton"]>button{width:100%;border-radius:14px;
  background:var(--surface);border:1px solid var(--border-strong);color:var(--text);font-weight:700;padding:.7rem 1.2rem;}
.stButton>button p,[data-testid="stDownloadButton"]>button p{color:inherit;white-space:nowrap;}
.stButton>button:hover,[data-testid="stDownloadButton"]>button:hover{border-color:var(--lime);color:var(--text);}
button[data-testid^="stBaseButton-primary"]{background:var(--lime)!important;color:#14141C!important;border:none!important;}
button[data-testid^="stBaseButton-primary"] p{color:#14141C!important;}
div[class*="st-key-linkbtn_"] button{width:auto;background:none;border:none;color:var(--lime-text);
  padding:0;font-weight:600;}
div[class*="st-key-linkbtn_"] button:hover{text-decoration:underline;border:none;}
div[class*="st-key-linkbtn_theme"]{align-self:flex-end;width:auto;}
div[class*="st-key-linkbtn_theme"] button{width:auto;background:var(--surface);border:1px solid var(--border-strong);
  color:var(--text);border-radius:999px;padding:.45rem 1.1rem;font-size:.82rem;font-weight:600;white-space:nowrap;}
div[class*="st-key-linkbtn_theme"] button p{color:inherit;white-space:nowrap;}
div[class*="st-key-linkbtn_theme"] button:hover{text-decoration:none;border:1px solid var(--lime);color:var(--text);}
div[class*="st-key-flt_"] button{border-radius:14px;height:3rem;font-size:.8rem;white-space:nowrap;padding:0 .6rem;}
div[class*="st-key-flt_"][class*="_active"] button{border-color:var(--lime);background:var(--surface2);}

/* ---------- inputs ---------- */
div[data-baseweb="input"],div[data-baseweb="base-input"]{background:var(--surface)!important;border-radius:14px!important;}
div[data-baseweb="input"]{border:1px solid var(--border-strong)!important;}
[data-testid="stTextInput"] input{color:var(--text)!important;-webkit-text-fill-color:var(--text)!important;
  caret-color:var(--text);background:transparent!important;height:3rem;}
[data-testid="stTextInputRootElement"]{background:var(--surface)!important;border-radius:14px!important;}
[data-testid="stTextInput"] input::placeholder{color:var(--muted);}
[data-testid="stTextInput"] input{padding-right:3.4rem!important;}
[data-testid="stTextInput"] [data-testid="InputInstructions"]{display:none!important;}

/* search arrow: a real button placed inside the search box, shown only while text is typed */
div[class*="st-key-searchwrap"]{position:relative;}
div[class*="st-key-searchgo"]{position:absolute;right:.4rem;top:.3rem;width:1.9rem!important;z-index:6;}
div[class*="st-key-searchgo"] [data-testid="stButton"]{width:1.9rem;}
div[class*="st-key-searchgo"] button{width:1.9rem;min-width:1.9rem;height:1.9rem;min-height:1.9rem;padding:0;
  border-radius:9px;background:var(--lime);border:none;color:#14141C;
  display:flex;align-items:center;justify-content:center;}
div[class*="st-key-searchgo"] button:hover{background:var(--lime);border:none;color:#14141C;filter:brightness(.93);}
div[class*="st-key-searchgo"] button p{color:#14141C;font-size:1rem;font-weight:800;line-height:1;margin:0;}
div[class*="st-key-searchwrap"]:not(:has(input:not(:placeholder-shown))) div[class*="st-key-searchgo"]{display:none;}

/* ---------- headings and text ---------- */
.pg-title{font-size:2.1rem;font-weight:700;margin:0;line-height:1.15;}
.pg-sub{color:var(--muted);font-size:.9rem;margin:.3rem 0 1rem;}
.pg-sub b{color:var(--text);font-weight:600;}
.muted{color:var(--muted);}
.section-title{font-size:1.35rem;font-weight:700;margin:2rem 0 .2rem;}
.section-sub{color:var(--muted);font-size:.85rem;margin-bottom:.8rem;}
.card-title{font-weight:700;font-size:1.05rem;margin-bottom:.9rem;}

/* ---------- home ---------- */
.hero{text-align:center;margin:1.4rem 0 1.6rem;}
.tagline{font-family:'DM Serif Display',Georgia,serif;font-weight:400;font-size:2.7rem;margin:0 0 .5rem;line-height:1.15;}
.hero-sub{color:var(--muted);font-size:1rem;margin:0;}
.privacy-note{text-align:center;color:var(--muted);font-size:.78rem;margin-top:.9rem;}
[data-testid="stFileUploaderDropzone"]{background:var(--surface);border:1.5px solid var(--border-strong);
  border-radius:28px;padding:2.6rem 1.5rem!important;min-height:340px;box-sizing:border-box;
  display:flex!important;flex-direction:column!important;
  align-items:center!important;justify-content:center!important;gap:.3rem;}
[data-testid="stFileUploaderDropzone"]::before{content:"";display:block;flex:none;width:90px;height:90px;
  border-radius:26px;background-color:var(--surface2);background-repeat:no-repeat;background-position:center;
  background-size:42px 42px;margin:0 auto 1rem;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='ARROWCOLOR' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 19V5M5 12l7-7 7 7'/%3E%3C/svg%3E");}
[data-testid="stFileUploaderDropzone"] svg{display:none;}
[data-testid="stFileUploaderDropzoneInstructions"]{display:block;text-align:center;}
[data-testid="stFileUploaderDropzoneInstructions"]>*{display:none;}
[data-testid="stFileUploaderDropzoneInstructions"]::before{content:"Drop your spreadsheet here";display:block;
  font-weight:700;font-size:1.3rem;color:var(--text);}
[data-testid="stFileUploaderDropzoneInstructions"]::after{content:"or browse files from your computer";display:block;
  font-size:.9rem;color:var(--muted);margin-top:.3rem;}
[data-testid="stFileUploaderDropzone"] button{background:var(--lime);border:none;border-radius:14px;
  padding:.7rem 2.4rem;font-size:0;margin-top:1rem;}
[data-testid="stFileUploaderDropzone"] button>*{display:none;}
[data-testid="stFileUploaderDropzone"] button::after{content:"Browse Files";font-size:.95rem;font-weight:700;color:#14141C;}
div[class*="st-key-rcard_"]{background:var(--surface);border:1px solid var(--border);box-shadow:var(--shadow);
  border-radius:20px;padding:1.2rem 1.4rem;min-height:92px;gap:0;justify-content:center;}
div[class*="st-key-rrow_"]{display:flex;flex-direction:row;flex-wrap:nowrap;align-items:center;
  justify-content:space-between;gap:1rem;width:100%;}
div[class*="st-key-rrow_"]>[data-testid="stElementContainer"]:first-child{flex:1 1 auto;min-width:0;}
div[class*="st-key-rbtn_"]{flex:none;width:auto;}
div[class*="st-key-rbtn_"] [data-testid="stButton"]{width:auto;}
div[class*="st-key-rbtn_"] button{width:auto;min-width:8.5rem;white-space:nowrap;background:none;border:none;
  color:var(--lime-text);padding:.4rem .2rem;font-size:.85rem;font-weight:700;justify-content:flex-end;}
div[class*="st-key-rbtn_"] button p{color:inherit;white-space:nowrap;}
div[class*="st-key-rbtn_"] button:hover{text-decoration:underline;border:none;color:var(--lime-text);}
.recent{display:flex;align-items:center;gap:1rem;}
.recent-icon{width:42px;height:42px;border-radius:12px;background:var(--surface2);color:var(--lav-text);
  display:flex;align-items:center;justify-content:center;font-size:1.2rem;flex:none;}
.recent-name{font-weight:700;font-size:1rem;overflow-wrap:anywhere;}
.recent-meta{color:var(--muted);font-size:.8rem;margin-top:.2rem;}

/* ---------- overview ---------- */
.banner{border:1px solid var(--border-strong);border-left-width:5px;background:var(--surface2);border-radius:18px;
  padding:1rem 1.4rem;margin:.2rem 0 1rem;overflow-wrap:anywhere;}
.banner h3{margin:0 0 .15rem;font-size:1.2rem;font-weight:700;}
.banner h3:last-child{margin:0;}
.banner p{margin:0;color:var(--muted);font-size:.85rem;}
.banner.success{background:var(--success-bg);border-color:var(--success-border);border-left-color:var(--lime);
  box-shadow:0 0 26px -10px var(--lime);}
.banner.success h3{color:var(--lime-text);}
.banner.warning,.banner.amber{background:var(--amber-bg);border-color:var(--amber-border);border-left-color:var(--amber);
  box-shadow:0 0 26px -10px var(--amber);}
.banner.warning h3,.banner.amber h3{color:var(--amber-text);}
.banner.error{background:var(--error-bg);border-color:var(--error-border);border-left-color:var(--coral);
  box-shadow:0 0 26px -10px var(--coral);}
.banner.error h3{color:var(--coral-text);}
.banner.info{background:var(--info-bg);border-color:var(--info-border);border-left-color:var(--lav);
  box-shadow:0 0 26px -10px var(--lav);}
.banner.info h3{color:var(--lav-text);}
.stat-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem;margin-bottom:1rem;}
.stat{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:1.1rem 1.3rem;position:relative;
  box-shadow:var(--shadow);}
.stat-label{font-size:.66rem;letter-spacing:.08em;font-weight:700;color:var(--muted);text-transform:uppercase;}
.stat-num{font-size:2rem;font-weight:700;margin-top:.5rem;}
.chip{position:absolute;right:1.1rem;top:1rem;width:30px;height:30px;border-radius:9px;}
.c-lav{background:var(--lav);} .c-lime{background:var(--lime);} .c-amber{background:var(--amber);} .c-coral{background:var(--coral);}
div[class*="st-key-card_"]{background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:1.3rem 1.5rem;
  box-shadow:var(--shadow);}
.seg-bar{display:flex;height:42px;border-radius:14px;overflow:hidden;margin:1.4rem 0 1.4rem;}
.seg-bar div{height:100%;}
.legend-row{display:flex;align-items:center;gap:.7rem;padding:.35rem 0;font-size:.9rem;}
.legend-row .dot{width:14px;height:14px;border-radius:4px;flex:none;}
.legend-row .n{margin-left:auto;font-weight:700;}
.note{color:var(--muted);font-size:.75rem;margin-top:.4rem;}
.dq-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;}
.dq-label{color:var(--muted);font-size:.82rem;}
.dq-val{font-size:1.4rem;font-weight:700;margin-top:.3rem;overflow-wrap:anywhere;}

/* ---------- investigate ---------- */
div[class*="st-key-rec_"]{background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:1.1rem 1.4rem .4rem;
  box-shadow:var(--shadow);}
.rec-title{font-weight:700;font-size:1.05rem;}
.badge{display:inline-block;margin:.55rem 0 .7rem;padding:.3rem .8rem;border-radius:999px;background:var(--surface2);
  border:1px solid var(--border);font-size:.66rem;font-weight:800;letter-spacing:.06em;}
.b-both{color:var(--lime-text);} .b-iqr{color:var(--amber-text);} .b-forest{color:var(--lav-text);}
.rec-sum{color:var(--muted);font-size:.9rem;}
[data-testid="stExpander"]{border:none!important;background:transparent!important;}
[data-testid="stExpander"] details{border:none!important;background:transparent!important;}
[data-testid="stExpander"] summary{justify-content:flex-end;gap:.4rem;padding:.2rem .5rem;
  background:transparent!important;border-radius:10px;}
[data-testid="stExpander"] summary:hover{background:var(--surface2)!important;}
[data-testid="stExpander"] details[open]>summary{background:transparent!important;}
[data-testid="stExpanderDetails"]{background:transparent!important;}
[data-testid="stExpander"] summary p{color:var(--lime-text);font-weight:700;font-size:.8rem;}
[data-testid="stExpander"] summary svg{color:var(--lime-text);}
.dt{font-weight:700;font-size:.92rem;margin:1rem 0 .4rem;}
.dt.tech{color:var(--muted);font-size:.78rem;letter-spacing:.06em;text-transform:uppercase;}
.simple p{margin:.3rem 0;font-size:.9rem;color:var(--text);}
.tbl-wrap{overflow-x:auto;border:1px solid var(--border);border-radius:12px;}
table.rowtable{width:100%;border-collapse:collapse;font-size:.84rem;}
.rowtable th{color:var(--muted);font-weight:600;text-align:left;padding:.5rem .8rem;border-bottom:1px solid var(--border);white-space:nowrap;}
.rowtable td{padding:.5rem .8rem;white-space:nowrap;}
.rowtable td.hl{background:var(--hl);font-weight:700;}
.formula{font-family:ui-monospace,Consolas,monospace;font-size:.8rem;color:var(--muted);margin:.25rem 0;}
.empty{color:var(--muted);text-align:center;padding:2rem 0;}

/* ---------- about ---------- */
.about-hero{background:var(--surface);border:1px solid var(--border);border-radius:22px;padding:1.4rem 1.6rem;margin-bottom:1.2rem;
  box-shadow:var(--shadow);}
.about-top{display:flex;align-items:center;gap:.8rem;}
.about-top b{color:var(--text);}
.about-top .logo{width:38px;height:38px;border-radius:11px;font-size:1.05rem;}
.pill{margin-left:auto;padding:.3rem .9rem;border-radius:999px;background:var(--surface2);color:var(--lime-text);font-size:.68rem;font-weight:800;letter-spacing:.08em;}
.about-hero .tagline{font-size:2rem;margin:1.1rem 0 .5rem;}
.about-hero p.d{color:var(--muted);font-size:.9rem;max-width:640px;margin:0 0 .9rem;}
.tags span{display:inline-block;margin-right:.5rem;padding:.35rem .9rem;border-radius:999px;background:var(--surface2);
  border:1px solid var(--border);font-size:.72rem;font-weight:700;}
.tags .t1{color:var(--lime-text);} .tags .t2{color:var(--lav-text);}
.acc-1{--accent:var(--lav);--accent-text:var(--lav-text);}
.acc-2{--accent:var(--lime);--accent-text:var(--lime-text);}
.acc-3{--accent:var(--amber);--accent-text:var(--amber-text);}
.acc-4{--accent:var(--coral);--accent-text:var(--coral-text);}
div[class*="st-key-abtcard_1"]{--accent:var(--lav);--accent-text:var(--lav-text);}
div[class*="st-key-abtcard_2"]{--accent:var(--lime);--accent-text:var(--lime-text);}
div[class*="st-key-abtcard_3"]{--accent:var(--amber);--accent-text:var(--amber-text);}
div[class*="st-key-abtcard_4"]{--accent:var(--coral);--accent-text:var(--coral-text);}
div[class*="st-key-abtcard_"]{position:relative;gap:0;display:flex;flex-direction:column;justify-content:space-between;
  background:var(--surface);border:1.5px solid var(--accent);box-shadow:var(--shadow);
  border-radius:20px;padding:1.1rem 1.3rem;min-height:200px;transition:transform .18s ease,box-shadow .18s ease;}
div[class*="st-key-abtcard_"]:hover,div[class*="st-key-abtcard_"][class*="_open"]{transform:translateY(-4px);
  box-shadow:0 12px 30px -10px var(--accent);}
div[class*="st-key-abtbtn_"]{align-self:flex-end;width:auto;margin-top:.8rem;}
div[class*="st-key-abtbtn_"] [data-testid="stButton"]{width:auto;}
div[class*="st-key-abtbtn_"] button{width:auto;min-width:7.5rem;white-space:nowrap;cursor:pointer;
  background:var(--surface2);border:1px solid var(--accent);color:var(--accent-text);
  border-radius:12px;padding:.45rem 1.1rem;font-size:.8rem;font-weight:700;}
div[class*="st-key-abtbtn_"] button p{color:inherit;white-space:nowrap;}
div[class*="st-key-abtbtn_"] button:hover{background:var(--accent);border-color:var(--accent);color:#14141C;}
div[class*="st-key-abtbtn_"] button:hover p{color:#14141C;}
.abt-top{display:flex;justify-content:space-between;align-items:center;}
.abt-num{background:var(--surface2);color:var(--accent-text);font-size:.7rem;font-weight:800;padding:.3rem .7rem;border-radius:999px;}
.abt-icon{color:var(--accent-text);font-size:1.3rem;}
.abt-title{font-weight:700;font-size:1.05rem;margin:.9rem 0 .35rem;}
.abt-desc{color:var(--muted);font-size:.85rem;max-width:80%;}
.abt-panel{background:var(--surface);border:1px solid var(--border);border-left:5px solid var(--accent);
  border-radius:16px;padding:1.2rem 1.5rem;margin:1rem 0;box-shadow:var(--shadow);}
.abt-panel h4{margin:0 0 .6rem;font-size:1.05rem;color:var(--accent-text);}
.abt-panel p,.abt-panel li{font-size:.9rem;margin:.35rem 0;color:var(--text);}
.abt-panel ul{padding-left:1.2rem;margin:.3rem 0;}
.abt-sub{font-weight:700;font-size:.92rem;margin:1rem 0 .1rem;color:var(--text);}
.abt-sub:first-child{margin-top:.2rem;}
.abt-hint{color:var(--muted);font-size:.75rem;margin-top:.6rem;}
.limits{background:var(--amber-bg);border:1px solid var(--amber-border);border-radius:18px;padding:1.2rem 1.5rem;margin-top:1.2rem;
  box-shadow:var(--shadow);}
.limits h3{margin:0 0 .7rem;font-size:1.1rem;}
.limits ul{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(3,1fr);gap:.55rem 1rem;}
.limits li{font-size:.78rem;color:var(--muted);}
.limits li::before{content:"\\2022  ";color:var(--amber-text);}
.footer-brand{background:#252536;border-radius:16px;text-align:center;padding:.9rem;margin-top:1rem;}
.footer-brand b{color:#F5F5FA;font-size:.95rem;} .footer-brand div{color:#B4B4C8;font-size:.75rem;margin-top:.2rem;}
"""

HIDE_SIDEBAR = """
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"]{display:none!important;}
"""


def build_css(theme: str, show_sidebar: bool) -> str:
    variables = ";".join(f"--{k}:{v}" for k, v in THEMES[theme].items())
    arrow = "%23C7F36B" if theme == "dark" else "%23587A0A"
    css = FONT_IMPORT + ":root{" + variables + "}" + BASE_CSS.replace("ARROWCOLOR", arrow)
    if not show_sidebar:
        css += HIDE_SIDEBAR
    return "<style>" + css + "</style>"
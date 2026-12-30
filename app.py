import base64
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from detection import (
    ID_PATTERN,
    _fmt,
    combine_findings,
    explain_forest,
    explain_outliers,
    iqr_analysis,
    isolation_forest_analysis,
    numeric_candidate_columns,
)
from exporting import (
    annotated_dataset,
    flagged_rows_table,
    to_csv_bytes,
    to_excel_bytes,
)
from profiling import overview_stats
from ui_theme import THEMES, build_css, esc

MAX_RECORD_CARDS = 50  # cards shown at once; search and filters narrow the list
MAX_ROWS_FOR_EXCEL = 50_000  # larger files: CSV export only
TOP_SHARE = 0.05  # pattern check may list the top 5% most unusual rows
MAX_HISTORY = 6

KIND_LABEL = {"both": "BOTH", "iqr": "IQR ONLY", "forest": "ISOLATION FOREST"}
KIND_CLASS = {"both": "b-both", "iqr": "b-iqr", "forest": "b-forest"}

st.set_page_config(
    page_title="SheetSleuth", page_icon="🔍", layout="wide",
    initial_sidebar_state="expanded",
)

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("theme", "dark")
ss.setdefault("history", [])
ss.setdefault("current", None)
ss.setdefault("uploader_n", 0)
ss.setdefault("inv_filter", "all")
ss.setdefault("inv_search", "")
ss.setdefault("about_open", None)


# =====================================================================
# Callbacks
# =====================================================================
def go_page(page):
    ss.page = page


def set_theme(name):
    ss.theme = name


def toggle_theme():
    ss.theme = "light" if ss.theme == "dark" else "dark"


def upload_another():
    ss.page = "home"
    ss.uploader_n += 1


def open_result(index):
    ss.current = ss.history[index]["bundle"]
    ss.page = "overview"
    ss.inv_filter = "all"
    ss.inv_search = ""


def set_filter(name):
    ss.inv_filter = name


def toggle_about(index):
    ss.about_open = None if ss.about_open == index else index


# =====================================================================
# Reading and analysing a file
# =====================================================================
def load_file(uploaded_file) -> pd.DataFrame:
    """Read an uploaded CSV or XLSX file into a DataFrame.
    Raises ValueError with a readable message if the file cannot be used."""
    name = uploaded_file.name.lower()

    if not (name.endswith(".csv") or name.endswith(".xlsx")):
        raise ValueError("Unsupported file type. Please upload a .csv or .xlsx file.")

    try:
        if name.endswith(".csv"):
            try:
                df = pd.read_csv(uploaded_file)
            except UnicodeDecodeError:
                uploaded_file.seek(0)
                df = pd.read_csv(uploaded_file, encoding="latin-1")
        else:
            df = pd.read_excel(uploaded_file, engine="openpyxl")
    except pd.errors.EmptyDataError:
        # Must come before any generic ValueError handling,
        # because EmptyDataError is a subclass of ValueError.
        raise ValueError("The file is empty. Please upload a file that contains data.")
    except Exception as e:
        raise ValueError(f"The file could not be read. Details: {e}")

    if df.shape[1] == 0 or df.shape[0] == 0:
        raise ValueError("The file has no data rows or no columns.")

    return df


def _plain(value) -> str:
    """Show an original cell value as it is in the file (no thousands commas)."""
    if pd.isna(value):
        return "(empty)"
    if isinstance(value, (float, np.floating)) and float(value).is_integer():
        return str(int(value))
    return str(value)


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def record_title(df, id_col, row_num) -> str:
    """'Order 1011 • Row 12' when the file has an ID-like column, else 'Row 12'."""
    if id_col is None:
        return f"Row {row_num}"
    value = df.iloc[row_num - 2][id_col]
    if pd.isna(value):
        return f"Row {row_num}"
    label = re.sub(r"(_id$|^id_|\s*id$)", "", str(id_col), flags=re.IGNORECASE)
    label = label.replace("_", " ").strip().title() or "ID"
    return f"{label} {_plain(value)} • Row {row_num}"


def build_records(b) -> list:
    """One entry per flagged row: kind, title, one-line summary, search text."""
    df, outliers = b["df"], b["outliers"]
    records = []
    for row in b["findings"]["all"]:
        in_iqr = row in b["iqr_reasons"]
        forest = b["forest_explanations"].get(row)
        kind = "both" if (in_iqr and forest) else ("iqr" if in_iqr else "forest")

        if kind == "both":
            summary = "Unusual values detected by both methods"
        elif kind == "iqr":
            parts = []
            for _, r in outliers[outliers["Row in file"] == row].iterrows():
                above = str(r["Direction"]).startswith("above")
                limit = r["Upper bound"] if above else r["Lower bound"]
                parts.append(
                    f"{_cap(r['Column'])} {_fmt(r['Value'])} is "
                    f"{'above the upper' if above else 'below the lower'} limit {_fmt(limit)}"
                )
            summary = "; ".join(parts)
        else:
            names = [p.split(" = ")[0] for p in forest["values_text"].split("; ") if p][:2]
            what = " and ".join(names) if names else "values"
            summary = f"Unusual combination of {what} • Score {forest['score']:.2f}"

        title = record_title(df, b["id_col"], row)
        search = " ".join(
            [str(row), title, KIND_LABEL[kind], summary]
            + [_plain(v) for v in df.iloc[row - 2].tolist()]
            + b["iqr_reasons"].get(row, [])
            + [forest["values_text"] if forest else ""]
        ).lower()
        records.append(
            {"row": row, "kind": kind, "title": title, "summary": summary, "search": search}
        )
    return records


def analyze(uploaded_file, report) -> dict:
    """Run the whole pipeline. report(fraction, text) updates the progress bar."""
    report(0.10, "Reading your file…")
    df = load_file(uploaded_file)

    report(0.30, "Checking data quality…")
    stats = overview_stats(df)
    usable, excluded = numeric_candidate_columns(df)

    report(0.50, "Looking for extreme values…")
    bounds, outliers, skipped = iqr_analysis(df, usable)
    iqr_reasons = explain_outliers(df, outliers)

    report(0.70, "Looking for unusual patterns…")
    forest_results, forest_info = isolation_forest_analysis(df, usable, top_share=TOP_SHARE)
    forest_explanations = explain_forest(df, forest_results, forest_info, iqr_reasons)

    report(0.90, "Preparing your results…")
    findings = combine_findings(iqr_reasons, forest_explanations)
    annotated = annotated_dataset(df, iqr_reasons, forest_explanations, forest_results)
    csv_bytes = to_csv_bytes(annotated)
    xlsx_bytes = None
    if len(df) <= MAX_ROWS_FOR_EXCEL:
        flagged = flagged_rows_table(df, iqr_reasons, forest_explanations)
        flagged_sheet = (
            flagged if not flagged.empty
            else pd.DataFrame({"Note": ["No rows were flagged."]})
        )
        xlsx_bytes = to_excel_bytes(
            {"Flagged rows": flagged_sheet, "All rows with results": annotated}
        )

    bundle = {
        "name": uploaded_file.name,
        "stem": re.sub(r"\.(csv|xlsx)$", "", uploaded_file.name, flags=re.IGNORECASE),
        "df": df, "stats": stats, "usable": usable, "excluded": excluded,
        "id_col": next((c for c in df.columns if ID_PATTERN.search(str(c))), None),
        "bounds": bounds, "outliers": outliers, "skipped": skipped,
        "iqr_reasons": iqr_reasons,
        "forest_results": forest_results, "forest_info": forest_info,
        "forest_explanations": forest_explanations,
        "findings": findings,
        "checks_ran": (not bounds.empty) or forest_info["ran"],
        "csv_bytes": csv_bytes, "xlsx_bytes": xlsx_bytes,
    }
    bundle["records"] = build_records(bundle)
    report(1.0, "Done")
    return bundle


# =====================================================================
# Shared pieces
# =====================================================================
LOGO = '<div class="logo">S</div>'


def brand_html(height):
    """Full logo image (symbol + name) if logo files exist, else the old S tile and name."""
    folder = Path(__file__).parent
    names = ("logo_dark.png" if ss.theme == "dark" else "logo_light.png", "logo.png")
    for name in names:
        p = folder / name
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode()
            return (f'<img src="data:image/png;base64,{b64}" alt="SheetSleuth AI" '
                    f'style="height:{height}px;width:auto;max-width:100%;display:block">')
    return (f'<div class="brand-row">{LOGO}<div class="brand-name">SheetSleuth</div></div>')


def banner_html(kind, title, sub=None) -> str:
    """Status banner. kind is one of: success, warning, error, info."""
    body = f"<h3>{esc(title)}</h3>"
    if sub:
        body += f"<p>{esc(sub)}</p>"
    return f'<div class="banner {kind}">{body}</div>'


def render_sidebar():
    nav = [
        ("home", "Home", ":material/home:", "home"),
        ("overview", "Overview", ":material/dashboard:", "overview"),
        ("investigate", "Investigate Records", ":material/manage_search:", "investigate"),
        ("about", "About SheetSleuth", ":material/info:", "about"),
    ]
    with st.sidebar:
        st.html(
            f'{brand_html(52)}'
            '<div class="side-rule"></div>'
        )
        for key, label, icon, page in nav:
            active = "_active" if ss.page == page else ""
            st.button(label, key=f"nav_{key}{active}", icon=icon, on_click=go_page, args=(page,))
        # Pinned to the bottom of the sidebar by CSS (position: fixed).
        with st.container(key="appearance_box"):
            st.html('<div class="side-label">APPEARANCE</div>')
            c1, c2 = st.columns(2, gap="small")
            c1.button(
                "Dark", key="themebtn_dark" + ("_active" if ss.theme == "dark" else ""),
                on_click=set_theme, args=("dark",),
            )
            c2.button(
                "Light", key="themebtn_light" + ("_active" if ss.theme == "light" else ""),
                on_click=set_theme, args=("light",),
            )


def need_analysis() -> bool:
    """Overview / Investigate need an analysed file. Show a friendly prompt if none."""
    if ss.current is not None:
        return False
    st.html('<h1 class="pg-title">No file yet</h1>'
            '<p class="pg-sub">Upload a spreadsheet on the Home page to see results here.</p>')
    st.button("Go to Home", key="go_home_empty", type="primary", on_click=go_page, args=("home",))
    return True


def file_line(name):
    """'Current file: x • Upload Another' (Upload Another is a working button)."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.html(f'<span class="muted" style="font-size:.9rem">Current file: '
                f'<b style="color:var(--text)">{esc(name)}</b> •</span>')
        st.button("Upload Another", key="btn_upload", on_click=upload_another)


# =====================================================================
# Page 1: Home and upload
# =====================================================================
def page_home():
    left, right = st.columns([5, 1.4], vertical_alignment="center")
    left.html(brand_html(54))
    right.button("Appearance ◐", key="linkbtn_theme", on_click=toggle_theme)

    st.html(
        '<div class="hero"><h1 class="tagline">Find the unusual. Understand the data.</h1>'
        '<p class="hero-sub">A simple way to investigate unusual records in your spreadsheets.</p></div>'
    )

    _, mid, _ = st.columns([1, 2.6, 1])
    with mid:
        uploaded = st.file_uploader(
            "Upload a spreadsheet", type=["csv", "xlsx"],
            key=f"uploader_{ss.uploader_n}", label_visibility="collapsed",
        )
        st.html('<div class="privacy-note">CSV and XLSX supported &nbsp;•&nbsp; '
                'Your files are processed locally</div>')

        if uploaded is not None:
            bar = st.progress(0.0, text="Reading your file…")
            try:
                bundle = analyze(uploaded, lambda f, t: bar.progress(f, text=t))
            except ValueError as err:
                bar.empty()
                st.html(banner_html("error", str(err)))
            else:
                ss.history = [h for h in ss.history if h["name"] != bundle["name"]]
                ss.history.insert(0, {
                    "name": bundle["name"], "rows": bundle["stats"]["rows"],
                    "flagged": len(bundle["findings"]["all"]), "bundle": bundle,
                })
                ss.history = ss.history[:MAX_HISTORY]
                ss.current = bundle
                ss.inv_filter = "all"
                ss.inv_search = ""
                ss.page = "overview"
                st.rerun()

    st.html('<div class="section-title">Recent Activity</div>'
            '<div class="section-sub">Reopen an analysis from this session</div>')
    if not ss.history:
        st.html('<div class="muted" style="font-size:.9rem">No files analysed yet in this session.</div>')
    for start in range(0, len(ss.history), 2):
        cols = st.columns(2, gap="medium")
        for offset, col in enumerate(cols):
            idx = start + offset
            if idx >= len(ss.history):
                continue
            h = ss.history[idx]
            with col:
                with st.container(key=f"rcard_{idx}"):
                    with st.container(horizontal=True, vertical_alignment="center", key=f"rrow_{idx}"):
                        st.html(
                            f'<div class="recent"><div class="recent-icon">▤</div><div>'
                            f'<div class="recent-name">{esc(h["name"])}</div>'
                            f'<div class="recent-meta">{h["rows"]:,} rows &nbsp;•&nbsp; '
                            f'{h["flagged"]:,} flagged</div></div></div>'
                        )
                        st.button("View Results →", key=f"rbtn_{idx}", on_click=open_result, args=(idx,))


# =====================================================================
# Page 2: Overview
# =====================================================================
def banner_text(b):
    """Returns (kind, title, sub). kind: info, warning or success."""
    n = len(b["findings"]["all"])
    if not b["checks_ran"]:
        return ("info", "The unusual-value checks could not run",
                "They need at least one numerical column with 4 or more values.")
    if n:
        noun = "record deserves" if n == 1 else "records deserve"
        return ("warning", f"{n:,} {noun} review",
                "Unusual does not automatically mean incorrect. Review the records before making changes.")
    if b["forest_info"]["ran"] and not b["bounds"].empty:
        return ("success", "No unusual records found",
                "No unusual values or patterns were found in the columns checked.")
    return ("success", "No unusual records found",
            "No extreme values were found. The pattern check could not run on this file.")


def breakdown_html(b):
    f = b["findings"]
    items = [("Both", len(f["both"]), "var(--lav)"),
             ("IQR only", len(f["iqr_only"]), "var(--amber)"),
             ("Isolation Forest only", len(f["forest_only"]), "var(--lime)")]
    total = sum(n for _, n, _ in items)
    if not total:
        return '<div class="card-title">Detection Breakdown</div><div class="muted">No flagged records to break down.</div>'
    segs = "".join(
        f'<div style="width:{100 * n / total:.2f}%;background:{color}"></div>'
        for _, n, color in items if n
    )
    legend = "".join(
        f'<div class="legend-row"><span class="dot" style="background:{color}"></span>'
        f'{label}<span class="n">{n:,}</span></div>'
        for label, n, color in items
    )
    return (f'<div class="card-title">Detection Breakdown</div>'
            f'<div class="seg-bar">{segs}</div>{legend}')


def score_chart(b):
    colors = THEMES[ss.theme]
    scores = b["forest_results"]["Anomaly score"].to_numpy(dtype=float)
    counts, edges = np.histogram(scores, bins=10)
    centers = (edges[:-1] + edges[1:]) / 2
    fig = go.Figure(go.Bar(
        x=centers, y=counts, width=(edges[1] - edges[0]) * 0.85,
        marker_color=colors["lav"],
        hovertemplate="Score %{x:.2f}<br>%{y} row(s)<extra></extra>",
    ))
    fig.add_vline(
        x=0.55, line=dict(color=colors["amber"], width=2),
        annotation_text="0.55 threshold", annotation_position="top right",
        annotation_font_color=colors["amber"],
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=colors["muted"]), showlegend=False, height=270,
        margin=dict(l=10, r=10, t=20, b=10), bargap=0.1,
        xaxis=dict(title="Unusualness score", showgrid=False,
                   range=[min(edges[0], 0.5) - 0.02, max(edges[-1], 0.62) + 0.02]),
        yaxis=dict(title="Rows", gridcolor=colors["border"], zeroline=False, rangemode="tozero"),
    )
    return fig


def page_overview():
    b = ss.current
    st.html('<h1 class="pg-title">Overview</h1>')
    file_line(b["name"])

    kind, title, sub = banner_text(b)
    st.html(banner_html(kind, title, sub))

    s = b["stats"]
    n_flagged = len(b["findings"]["all"])
    cards = [("Total Records", f"{s['rows']:,}", "c-lav"),
             ("Numerical Columns", f"{len(b['usable']):,}", "c-lime"),
             ("Flagged Records", f"{n_flagged:,}" if b["checks_ran"] else "–", "c-amber"),
             ("Missing Cells", f"{s['missing_total']:,}", "c-coral")]
    st.html('<div class="stat-grid">' + "".join(
        f'<div class="stat"><div class="stat-label">{label}</div>'
        f'<div class="stat-num">{value}</div><div class="chip {chip}"></div></div>'
        for label, value, chip in cards) + "</div>")

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(key="card_breakdown"):
            st.html(breakdown_html(b))
    with c2:
        with st.container(key="card_scores"):
            st.html('<div class="card-title">Unusualness Score Distribution</div>')
            if b["forest_info"]["ran"]:
                st.plotly_chart(score_chart(b), width="stretch")
                st.html('<div class="note">Relative Isolation Forest scores — not probabilities</div>')
            else:
                st.html(f'<div class="muted">The pattern check did not run, so there are no scores to show. '
                        f'{esc(b["forest_info"]["message"])}</div>')

    excluded = ", ".join(str(c) for c in b["excluded"]) or "None"
    st.html(
        '<div style="height:1rem"></div>'
        '<div class="stat" style="padding:1.3rem 1.5rem"><div class="card-title">Data Quality</div>'
        '<div class="dq-grid">'
        f'<div><div class="dq-label">Missing cells</div><div class="dq-val">{s["missing_total"]:,}</div></div>'
        f'<div><div class="dq-label">Duplicate rows</div><div class="dq-val">{s["duplicate_rows"]:,}</div></div>'
        f'<div><div class="dq-label">Excluded ID columns</div><div class="dq-val">{esc(excluded)}</div></div>'
        '</div></div>'
    )

    if n_flagged:
        st.html('<div style="height:.6rem"></div>')
        _, centre, _ = st.columns([1.2, 1, 1.2])
        centre.button("Investigate Flagged Records →", key="to_investigate", type="primary",
                      on_click=go_page, args=("investigate",))


# =====================================================================
# Page 3: Investigate records
# =====================================================================
def details_html(b, rec) -> str:
    """Original row, then a plain explanation, then the technical calculations."""
    df, row = b["df"], rec["row"]
    out = b["outliers"]
    mine = out[out["Row in file"] == row]
    forest = b["forest_explanations"].get(row)
    col_lookup = {str(c): c for c in df.columns}
    hl_cols = set(mine["Column"])

    series = df.iloc[row - 2]
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    cells = "".join(
        f'<td class="{"hl" if str(c) in hl_cols else ""}">{esc(_plain(series.iloc[i]))}</td>'
        for i, c in enumerate(df.columns)
    )
    html_parts = [
        '<div class="dt">Original row</div>'
        f'<div class="tbl-wrap"><table class="rowtable"><tr>{head}</tr><tr>{cells}</tr></table></div>'
    ]

    simple = []
    for _, r in mine.iterrows():
        typical = _fmt(df[col_lookup[r["Column"]]].median())
        direction = "higher" if str(r["Direction"]).startswith("above") else "lower"
        simple.append(
            f"<b>{esc(r['Column'])}</b> is {esc(_fmt(r['Value']))}. Most values in this column "
            f"are around {esc(typical)}, so this one is much {direction} than usual."
        )
    if forest:
        if forest["combination_only"]:
            simple.append("No single value in this row is extreme, but the combination of values "
                          "is unusual compared with the other rows.")
        else:
            simple.append("The combination of values across the columns is also unusual "
                          "compared with the other rows.")
        if forest["values_text"]:
            simple.append("Values that differ most from typical: " + esc(forest["values_text"]) + ".")
    html_parts.append('<div class="dt">What this means</div><div class="simple">'
                      + "".join(f"<p>{s}</p>" for s in simple) + "</div>")

    tech = []
    if not mine.empty:
        brow = b["bounds"].set_index("Column")
        body = ""
        for _, r in mine.iterrows():
            bb = brow.loc[r["Column"]]
            body += ("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in [
                r["Column"], _fmt(r["Value"]), _fmt(bb["Q1"]), _fmt(bb["Q3"]), _fmt(bb["IQR"]),
                _fmt(bb["Lower bound"]), _fmt(bb["Upper bound"])]) + "</tr>")
            if str(r["Direction"]).startswith("above"):
                formula = (f"Upper limit = Q3 + 1.5 × IQR = {_fmt(bb['Q3'])} + 1.5 × "
                           f"{_fmt(bb['IQR'])} = {_fmt(bb['Upper bound'])}")
            else:
                formula = (f"Lower limit = Q1 − 1.5 × IQR = {_fmt(bb['Q1'])} − 1.5 × "
                           f"{_fmt(bb['IQR'])} = {_fmt(bb['Lower bound'])}")
            tech.append(f'<div class="formula">{esc(r["Column"])}: {esc(formula)}</div>')
        heads = "".join(f"<th>{h}</th>" for h in
                        ["Column", "Value", "Q1", "Q3", "IQR", "Lower limit", "Upper limit"])
        tech.insert(0, '<div class="tbl-wrap"><table class="rowtable">'
                       f'<tr>{heads}</tr>{body}</table></div>')
        tech.append('<div class="note">Extreme-value check (IQR). Limits are rounded to 2 decimals.</div>')
    if forest:
        pct = int(round(b["forest_info"]["top_share"] * 100))
        tech.append(
            f'<div class="formula" style="margin-top:.6rem">Pattern check (Isolation Forest): '
            f'unusualness score {forest["score"]:.3f}, rank {forest["rank"]} of {forest["rows_scored"]}. '
            f'Listed because it is within the top {pct}% of rows and the score is at least 0.55.</div>'
            '<div class="note">Scores are relative to the other rows in this file. '
            '0.5 is average and closer to 1 is more unusual. They are not probabilities.</div>'
        )
    html_parts.append('<div class="dt tech">Technical calculations</div>' + "".join(tech))
    return "".join(html_parts)


def page_investigate():
    b = ss.current
    n_flagged = len(b["findings"]["all"])

    left, c_up, c_csv, c_xlsx = st.columns([2.8, 1, 1, 1], gap="small", vertical_alignment="center")
    left.html('<h1 class="pg-title">Investigate Records</h1>'
              f'<p class="pg-sub">Current file: <b>{esc(b["name"])}</b></p>')
    c_up.button("Upload Another", key="btn_upload_inv", on_click=upload_another)
    c_csv.download_button(
        "Export CSV", data=b["csv_bytes"], file_name=f"{b['stem']}_sheetsleuth_results.csv",
        mime="text/csv", key="dl_csv", on_click="ignore",
    )
    if b["xlsx_bytes"] is not None:
        c_xlsx.download_button(
            "Export Excel", data=b["xlsx_bytes"], file_name=f"{b['stem']}_sheetsleuth_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_xlsx", on_click="ignore",
        )
    else:
        c_xlsx.button("Export Excel", key="dl_xlsx_off", disabled=True,
                      help=f"Excel export is available for files up to {MAX_ROWS_FOR_EXCEL:,} rows.")

    if n_flagged:
        noun = "record needs" if n_flagged == 1 else "records need"
        st.html(banner_html("warning", f"{n_flagged:,} {noun} review",
                            "Inspect the evidence before deciding whether a value is incorrect."))
    else:
        kind, title, sub = banner_text(b)
        st.html(banner_html(kind, title, sub))
        return

    cols = st.columns([3.2, 0.7, 0.75, 0.95, 1.55], gap="small")
    with cols[0]:
        # The arrow button sits inside the search box (CSS) and shows only while text is typed.
        # Clicking it moves focus out of the box, which applies the search, same as Enter.
        with st.container(key="searchwrap"):
            query = st.text_input(
                "Search", key="inv_search", label_visibility="collapsed",
                placeholder="Search flagged records by ID, row, number or text...",
            )
            st.button("→", key="searchgo", help="Apply search")
    filters = [("all", "All"), ("both", "Both"), ("iqr", "IQR Only"), ("forest", "Isolation Forest Only")]
    for col, (key, label) in zip(cols[1:], filters):
        col.button(label, key=f"flt_{key}" + ("_active" if ss.inv_filter == key else ""),
                   on_click=set_filter, args=(key,))

    q = query.strip().lower()
    shown = [r for r in b["records"]
             if (ss.inv_filter == "all" or r["kind"] == ss.inv_filter)
             and (not q or q in r["search"])]

    st.html('<div style="height:.4rem"></div>')
    if not shown:
        st.html('<div class="empty">No flagged records match your search or filter.</div>')
    for rec in shown[:MAX_RECORD_CARDS]:
        with st.container(key=f"rec_{rec['row']}"):
            st.html(
                f'<div class="rec-title">{esc(rec["title"])}</div>'
                f'<span class="badge {KIND_CLASS[rec["kind"]]}">{KIND_LABEL[rec["kind"]]}</span>'
                f'<div class="rec-sum">{esc(rec["summary"])}</div>'
            )
            with st.expander("Expand"):
                st.html(details_html(b, rec))
        st.html('<div style="height:.3rem"></div>')
    if len(shown) > MAX_RECORD_CARDS:
        st.caption(f"Showing the first {MAX_RECORD_CARDS} of {len(shown):,} records. "
                   "Use search or the filters to narrow the list. Exports include every flagged record.")

    st.caption("Cards are collapsed by default. Expand a record to see its original row "
               "and relevant calculated explanation.")


# =====================================================================
# Page 4: About SheetSleuth
# =====================================================================
ABOUT_CARDS = [
    ("01", "What is SheetSleuth?", "Analyses spreadsheet data and explains unusual records.", "ⓘ"),
    ("02", "How does it work?", "IQR finds column extremes; Isolation Forest finds unusual row combinations.", "ϟ"),
    ("03", "Main Features", "File support, profiling, detection, explanations and exports.", "▦"),
    ("04", "Privacy", "Files are processed locally. Original spreadsheets are not modified.", "▣"),
]

ABOUT_BODY = {
    1: """<p>It analyses spreadsheet data, identifies unusual records,
and provides calculated explanations to help users investigate them.</p>""",
    2: """<div class="abt-sub">IQR Detection</div>
<p>Finds unusually high or low numerical values within individual columns.</p>
<div class="abt-sub">Isolation Forest</div>
<p>Finds unusual combinations of values across entire records.</p>""",
    3: """<ul><li>CSV &amp; Excel support</li>
<li>Data profiling</li>
<li>Two detection methods</li>
<li>Calculated explanations</li>
<li>Result exports</li>
<li>Original data preserved</li></ul>""",
    4: """<div class="abt-sub">Your data stays local</div>
<p>Files are processed locally. Original spreadsheets are not modified.</p>
<div class="abt-sub">Things to keep in mind</div>
<ul><li>Only numerical columns are analysed.</li>
<li>Only the first Excel worksheet is read.</li>
<li>Isolation Forest scores are relative, not probabilities.</li>
<li>A flagged record is unusual, not necessarily incorrect.</li>
<li>Pattern detection requires at least 10 records and 2 numerical columns.</li></ul>""",
}

# Heading shown above each opened card's content.
ABOUT_PANEL_TITLE = {
    1: "01 — What is SheetSleuth?",
    2: "02 — How does it work?",
    3: "03 — Main Features",
    4: "04 — Privacy & Limitations",
}

LIMITATIONS = [
    "Numerical columns only",
    "First Excel worksheet only",
    "Isolation Forest scores are relative, not probabilities",
    "Flagged does not necessarily mean incorrect",
    "Pattern detection: at least 10 rows and 2 numerical columns",
]


def about_panel(i):
    st.html(f'<div class="abt-panel acc-{i}"><h4>{ABOUT_PANEL_TITLE[i]}</h4>{ABOUT_BODY[i]}'
            '<div class="abt-hint"></div></div>')


def page_about():
    st.html('<h1 class="pg-title">About SheetSleuth</h1>'
            '<p class="pg-sub">Learn what it does, how it works, and what to expect.</p>')
    st.html(
        f'<div class="about-hero"><div class="about-top">{brand_html(44)}'
        '<span class="pill">ABOUT</span></div>'
        '<div class="tagline">Find the unusual. Understand the data.</div>'
        '<p class="d">A spreadsheet anomaly-detection tool that helps identify unusual numerical '
        'records and understand why they stand out.</p>'
        '<div class="tags"><span class="t1">CSV &amp; XLSX</span><span class="t2">Anomaly Detection</span>'
        '<span>Local Processing</span></div></div>'
    )

    for start in (0, 2):
        cols = st.columns(2, gap="medium")
        for offset, col in enumerate(cols):
            i = start + offset + 1
            num, title, desc, icon = ABOUT_CARDS[i - 1]
            with col:
                is_open = "_open" if ss.about_open == i else ""
                with st.container(key=f"abtcard_{i}{is_open}"):
                    st.html(
                        f'<div class="abt-top"><span class="abt-num">{num}</span>'
                        f'<span class="abt-icon">{icon}</span></div>'
                        f'<div class="abt-title">{title}</div><div class="abt-desc">{desc}</div>'
                    )
                    st.button(
                        "Close ✕" if ss.about_open == i else "Explore ↗",
                        key=f"abtbtn_{i}", on_click=toggle_about, args=(i,),
                    )
        # The opened card's content appears right under its own row.
        if ss.about_open in (start + 1, start + 2):
            about_panel(ss.about_open)

    st.html('<div class="limits"><h3>Current Limitations</h3><ul>'
            + "".join(f"<li>{x}</li>" for x in LIMITATIONS) + "</ul></div>"
            '<div class="footer-brand"><b>SheetSleuth</b>'
            '<div>Understand your data. Investigate with confidence.</div></div>')


# =====================================================================
# Page dispatch
# =====================================================================
st.markdown(build_css(ss.theme, ss.page != "home"), unsafe_allow_html=True)

if ss.page != "home":
    render_sidebar()

if ss.page == "home":
    page_home()
elif ss.page == "about":
    page_about()
elif not need_analysis():
    if ss.page == "overview":
        page_overview()
    else:
        page_investigate()

"""
Banner & Argos Feynman Wiki - SVG figure toolkit.

A wiki article carries two kinds of visuals (see data/concepts/_README.md):

  * RASTER illustrations - warm, painterly analogy scenes. Generated OUTSIDE
    this repo with gpt-image-2 / Gemini, from the prompts in each article's
    frontmatter. The *soul*.

  * SVG diagrams - crisp, structural, label-perfect. Generated HERE, by code.
    Deterministic, free to regenerate, themeable, perfect text every time.
    The *skeleton*.

This module is the SVG side. The primitive toolkit at the top is shared with
wiki #1 (Windmill) - it is the reusable part. Below it, one builder function
per diagram, named <slug>_<figure_id>, and a runner that writes every diagram
to assets/concepts/<slug>/<figure_id>.svg:

    python src/figures.py

Bilingual labels: EN is wired now; ES is one dict entry away (every builder
accepts a `lang` argument).
"""
from __future__ import annotations

import io
import json
import math
import re
import sys
from pathlib import Path
from textwrap import wrap

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# ===========================================================================
# Theme - the four house colors plus supports. Flat only: no gradients, no
# shadows. That is what keeps every article cohesive.
# ===========================================================================
CORAL = "#e64a7a"   # the accent - the protected / correct element
INK = "#1e293b"     # deep navy - text and structure
CREAM = "#fdf6ec"   # warm paper - canvas background
AMBER = "#f59e0b"   # the single warning accent - the trap / the anomaly

CORAL_T = "#f9dfe8"  # coral tint - filled bands / chips
AMBER_T = "#fbe9c9"  # amber tint
INK_T = "#dde2ea"    # cool grey tint
PAPER = "#fffdf8"    # near-white card face
MUTE = "#6b7280"     # muted grey - secondary text / quiet strokes
LINE = "#cbd5e1"     # soft grey - light strokes / dividers
AMBER_D = "#8a5208"  # dark amber - readable text on an amber tint

FONT = "Segoe UI, Helvetica Neue, Arial, sans-serif"
MONO = "Consolas, Menlo, Monaco, monospace"


# ===========================================================================
# Primitive toolkit - every builder is assembled from these.
# ===========================================================================
def esc(s) -> str:
    """XML-escape text content."""
    return (str(s).replace("&", "&amp;")
                  .replace("<", "&lt;")
                  .replace(">", "&gt;"))


# Arrowhead markers, one per line color. orient lets them point any way.
_DEFS = f"""<defs>
  <marker id="ah-ink" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="{INK}"/>
  </marker>
  <marker id="ah-coral" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="{CORAL}"/>
  </marker>
  <marker id="ah-amber" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="{AMBER}"/>
  </marker>
</defs>
"""


def svg_open(w: int, h: int, title: str = "") -> str:
    """Open an SVG canvas with the warm cream background."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="{FONT}">\n'
            f'  <title>{esc(title)}</title>\n'
            f'{_DEFS}'
            f'  <rect width="{w}" height="{h}" rx="16" fill="{CREAM}"/>\n')


def svg_close() -> str:
    return "</svg>\n"


def rrect(x, y, w, h, r, fill, stroke="none", sw=2.0, dash=None) -> str:
    """A rounded rectangle."""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>\n')


def text(x, y, s, size: float = 15, fill=INK, anchor="start",
         weight="400", mono=False, italic=False, spacing=None) -> str:
    """A single line of text."""
    ff = f' font-family="{MONO}"' if mono else ""
    st = ' font-style="italic"' if italic else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'  <text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{ff}{st}{ls}>'
            f'{esc(s)}</text>\n')


def arrow(x1, y1, x2, y2, color=INK, sw=2.5, dashed=False, bow=0.0) -> str:
    """A line (or quadratic curve, when bow != 0) ending in an arrowhead.
    Positive bow arcs the curve downward on screen."""
    marker = {CORAL: "ah-coral", AMBER: "ah-amber"}.get(color, "ah-ink")
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    if bow:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + bow
        return (f'  <path d="M{x1},{y1} Q{mx:.1f},{my:.1f} {x2},{y2}" '
                f'fill="none" stroke="{color}" stroke-width="{sw}"{dash} '
                f'marker-end="url(#{marker})"/>\n')
    return (f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{sw}"{dash} '
            f'marker-end="url(#{marker})"/>\n')


def hline(x, y, w, color=LINE, sw=1.5) -> str:
    """A plain horizontal divider line."""
    return (f'  <line x1="{x}" y1="{y}" x2="{x + w}" y2="{y}" '
            f'stroke="{color}" stroke-width="{sw}"/>\n')


def circle_num(cx, cy, n, color=CORAL) -> str:
    """A small circled step number."""
    return (f'  <circle cx="{cx}" cy="{cy}" r="13" fill="{PAPER}" '
            f'stroke="{color}" stroke-width="2"/>\n'
            + text(cx, cy + 5, n, size=15, fill=color,
                   anchor="middle", weight="800"))


def caption(w, y, s) -> str:
    """A centered small-caps style label across the canvas width."""
    return text(w / 2, y, s, size=12.5, fill=MUTE,
                anchor="middle", weight="700", spacing="0.5")


def pill(cx, cy, w, label, fill, stroke, txt, sw=2.0, dash=None,
         size=12.5, mono=True) -> str:
    """A small centered chip - used for cell values like a CRN or NULL."""
    h = 26
    return (rrect(cx - w / 2, cy - h / 2, w, h, h / 2, fill, stroke, sw, dash)
            + text(cx, cy + size * 0.34, label, size, txt,
                   anchor="middle", weight="700", mono=mono))


# ===========================================================================
# Data loaders - figures that quote argos_catalog.json read it here. Built
# fixtures fall back to baked-in sample numbers so a builder always renders,
# even on a clean checkout that has not yet run src/argos_ingest.py.
# ===========================================================================
ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT_DIR / "data" / "argos_catalog.json"


def load_argos_catalog() -> dict | None:
    """Return the rollup if it exists; otherwise None (callers fall back)."""
    if not CATALOG_PATH.exists():
        return None
    try:
        return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


# ===========================================================================
# F0 - What one college actually reports today (evidence from argos_tool)
# ===========================================================================
# Sample numbers used when argos_catalog.json is missing - kept in sync with
# the May 2026 export so the article still renders end-to-end on a fresh
# checkout. Real numbers come from the catalog when present.
_F0_TABLES_FALLBACK = [
    ("pwvempl", 98), ("spriden", 66), ("nbbposn", 63), ("pebempl", 61),
    ("ftvorgn", 44), ("govsdav", 40), ("nbrjobs", 24), ("spbpers", 22),
    ("ptrcaln", 18), ("phrdedn", 17),
]
_F0_DOMAINS_FALLBACK = [
    ("HR / Payroll", 142, CORAL),
    ("Position & Budget", 35, INK),
    ("General / Other", 13, MUTE),
    ("Finance / GL", 1, AMBER),
]
# Stable color slots for the four domains, in declared display order.
_F0_DOMAIN_COLORS = (CORAL, INK, MUTE, AMBER)


def _f0_top_tables_data():
    cat = load_argos_catalog()
    if not cat:
        return _F0_TABLES_FALLBACK
    rows = cat.get("table_frequency", [])[:10]
    return [(r["table"], int(r["report_count"])) for r in rows]


def _f0_domains_data():
    cat = load_argos_catalog()
    if not cat:
        return _F0_DOMAINS_FALLBACK
    rows = cat.get("domain_summary", [])
    out = []
    for i, r in enumerate(rows):
        color = _F0_DOMAIN_COLORS[i % len(_F0_DOMAIN_COLORS)]
        out.append((r["domain"], int(r["report_count"]), color))
    return out


def f0_top_tables(lang: str = "en") -> str:
    """beat 5 - horizontal bar chart of the 10 most-used Banner objects."""
    rows = _f0_top_tables_data()
    W, H = 720, 470
    s = svg_open(W, H, "Top Banner objects by Argos report count")

    # title
    s += text(40, 44, "Top Banner objects by Argos report count",
              15.5, INK, weight="800")
    s += text(40, 64, "from argos_catalog.json - 191 DataBlocks scanned",
              11.5, MUTE, italic=True)

    # bar geometry
    label_x = 40
    label_w = 110
    bar_x = label_x + label_w + 12
    bar_w_max = 470
    bar_h = 26
    gap = 8
    y0 = 92

    max_count = max(c for _, c in rows) if rows else 1
    for i, (tname, count) in enumerate(rows):
        y = y0 + i * (bar_h + gap)
        # table label (mono)
        s += text(label_x, y + bar_h * 0.7, tname, 13.5, INK,
                  weight="700", mono=True)
        # rail
        s += rrect(bar_x, y + 3, bar_w_max, bar_h - 6, (bar_h - 6) / 2,
                   PAPER, LINE, 1.2)
        # filled bar - the top row is coral, the rest ink
        w = max(2, (count / max_count) * bar_w_max)
        fill = CORAL if i == 0 else INK
        s += rrect(bar_x, y + 3, w, bar_h - 6, (bar_h - 6) / 2,
                   fill, fill, 0)
        # count label, just past the bar end
        s += text(bar_x + w + 8, y + bar_h * 0.72,
                  str(count), 13, INK, weight="700", mono=True)

    # caption strip at the bottom
    s += hline(40, H - 36, W - 80, color=LINE)
    s += text(40, H - 18,
              "longer bar = more reports touch this table",
              11.5, MUTE, italic=True)
    return s + svg_close()


def f0_domains(lang: str = "en") -> str:
    """beat 3 - the four functional domains as a stacked horizontal band."""
    rows = _f0_domains_data()
    total = sum(c for _, c, _ in rows) or 1
    W, H = 900, 260
    s = svg_open(W, H, "Argos reports by functional domain")

    # title
    s += text(40, 46, "Argos reports by functional domain",
              15.5, INK, weight="800")
    s += text(40, 66, f"{total} DataBlocks, classified by their dominant "
              "table prefix",
              11.5, MUTE, italic=True)

    # stacked horizontal band
    band_x = 40
    band_y = 92
    band_w = W - 80
    band_h = 40
    # rail
    s += rrect(band_x, band_y, band_w, band_h, band_h / 2,
               PAPER, LINE, 1.4)

    # segments
    cursor = band_x
    for label, count, color in rows:
        seg_w = (count / total) * band_w
        if seg_w < 1:
            continue
        # round only the outermost corners by drawing a rect that bleeds
        # into the rail's clip - simpler: square segments stacked exactly.
        s += rrect(cursor, band_y, seg_w, band_h, 0, color, color, 0)
        # in-segment percent if there's room
        pct = round(100 * count / total)
        if seg_w > 60:
            txt_fill = "#ffffff" if color in (CORAL, INK, AMBER) else INK
            s += text(cursor + seg_w / 2, band_y + band_h * 0.62,
                      f"{pct}%", 13.5, txt_fill,
                      anchor="middle", weight="800")
        cursor += seg_w
    # re-stroke the outline so segment edges read as one rail
    s += rrect(band_x, band_y, band_w, band_h, band_h / 2,
               "none", INK, 1.6)

    # legend
    lg_y = band_y + band_h + 32
    col_w = 280
    for i, (label, count, color) in enumerate(rows):
        lg_x = band_x + (i % 3) * col_w
        y = lg_y + (i // 3) * 50
        # swatch
        s += rrect(lg_x, y - 10, 16, 16, 4, color, color, 0)
        # label + count
        s += text(lg_x + 24, y + 3,
                  f"{label}", 13, INK, weight="700")
        s += text(lg_x + 24, y + 22,
                  f"{count} reports", 11.5, MUTE)
    return s + svg_close()


# ===========================================================================
# G4 - Build the Position dimension: SCD Type 2 timeline + row anatomy
# ===========================================================================
def g4_scd_type2(lang: str = "en") -> str:
    """build it - one position code over time has multiple dim_position
    versions (SCD Type 2). Three fact rows at three different months
    each point at the version that was current that month."""
    W, H = 720, 500
    s = svg_open(W, H, "SCD Type 2 - one position, three versions, three facts")

    s += text(40, 44, "Position 100123 across two years - three versions",
              15.5, INK, weight="800")
    s += text(40, 64,
              "the natural key (position_code) is constant; each change "
              "creates a new surrogate (position_key)",
              11.5, MUTE, italic=True)

    # Time axis: 24 months Jan-2024 .. Dec-2025
    axis_x = 60
    axis_w = W - 80                  # 640
    n_months = 24
    month_w = axis_w / n_months      # ~26.67

    # ---- Top strip: NATURAL KEY constant ----
    nk_y = 96
    s += rrect(axis_x, nk_y, axis_w, 32, 8, INK_T, INK, 1.4)
    s += text(axis_x + 14, nk_y + 21,
              "position_code = 100123",
              13, INK, weight="800", mono=True)
    s += text(axis_x + 230, nk_y + 21,
              "(Banner's natural key - constant across all versions)",
              11, MUTE, italic=True)

    # ---- Middle: three SCD versions as bands ----
    ver_y = 148
    ver_h = 60

    # version spans (in month indices 0..24)
    versions = (
        # (label, start_month, end_month, position_key, fill, stroke, text_fill)
        ("v1: Director of IT",         0,  9,  "1042", CORAL,  CORAL, CREAM),
        ("v2: Sr Director, IT",        9,  14, "1187", AMBER,  AMBER, CREAM),
        ("v3: VP, Information Tech.",  14, 24, "1304", INK,    INK,   CREAM),
    )

    for (label, start_m, end_m, pkey, fill, stroke, text_fill) in versions:
        bx = axis_x + start_m * month_w
        bw = (end_m - start_m) * month_w
        s += rrect(bx, ver_y, bw, ver_h, 10, fill, stroke, 1.8)
        s += text(bx + bw / 2, ver_y + 22,
                  label, 11.2, text_fill, anchor="middle",
                  weight="800")
        s += text(bx + bw / 2, ver_y + 42,
                  f"key {pkey}", 11.5, text_fill,
                  anchor="middle", weight="700", mono=True)

    # ---- Month labels along the axis (every 3 months) ----
    month_label_y = ver_y + ver_h + 18
    month_labels = (
        (0,  "Jan 2024"), (3,  "Apr 2024"), (6,  "Jul 2024"),
        (9,  "Oct 2024"), (12, "Jan 2025"), (15, "Apr 2025"),
        (18, "Jul 2025"), (21, "Oct 2025"), (24, "Dec 2025"),
    )
    for (mi, lbl) in month_labels:
        cx = axis_x + mi * month_w
        # tiny tick mark
        s += (f'  <line x1="{cx}" y1="{ver_y + ver_h}" '
              f'x2="{cx}" y2="{ver_y + ver_h + 6}" '
              f'stroke="{LINE}" stroke-width="1.4"/>\n')
        anchor = "end" if mi == 24 else "middle"
        s += text(cx, month_label_y, lbl,
                  10, MUTE, anchor=anchor, weight="600")

    # ---- Bottom: three fact rows pointing UP to their version ----
    fact_y = 306
    fact_h = 84
    fact_w = 180
    # fact points (in months)
    facts = (
        # (month_index, card_center_x, date_key, expected_position_key, color)
        (7,  160, "20240801", "1042", CORAL),    # Aug 2024 -> v1
        (10, 360, "20241101", "1187", AMBER),    # Nov 2024 -> v2
        (15, 560, "20250401", "1304", INK),      # Apr 2025 -> v3
    )
    for (mi, card_cx, dkey, pkey, color) in facts:
        target_x = axis_x + mi * month_w
        # arrow from card top up to the version band
        s += arrow(card_cx, fact_y - 4, target_x, ver_y + ver_h + 22,
                   color, 2.0, bow=-22)
        # the fact card
        bx = card_cx - fact_w / 2
        s += rrect(bx, fact_y, fact_w, fact_h, 10, PAPER, color, 2.0)
        s += text(card_cx, fact_y + 20,
                  "fct_position_budget", 10, color,
                  anchor="middle", weight="800", mono=True)
        s += hline(bx + 12, fact_y + 28, fact_w - 24,
                   color=color, sw=1.0)
        s += text(bx + 18, fact_y + 49,
                  f"date_key   = {dkey}", 10.5, INK,
                  mono=True, weight="600")
        s += text(bx + 18, fact_y + 68,
                  f"posn_key  = {pkey}", 10.5, color,
                  mono=True, weight="800")

    # bottom caption
    s += text(W / 2, H - 20,
              "each fact remembers the version that was true at its date "
              "- that is what Type 2 buys you",
              12, MUTE, anchor="middle", weight="700",
              italic=True, spacing="0.4")
    return s + svg_close()


def g4_position_anatomy(lang: str = "en") -> str:
    """build it - one row of dim_position with attributes grouped into
    SCD control / identity / classification / status. The SCD control
    group is the most important - it's what makes Type 2 work."""
    W, H = 720, 500
    s = svg_open(W, H, "Anatomy of one dim_position row")

    s += text(40, 44, "One row of dim_position - four attribute groups",
              15.5, INK, weight="800")
    s += text(40, 64,
              "example: v2 of position 100123, current Oct 2024 -> Mar 2025",
              11.5, MUTE, italic=True)

    cell_h = 62
    cell_gap = 6

    def group_box(x, y, w, label, fill, accent, cells):
        out = rrect(x, y, w, 22, 10, fill, accent, 1.6)
        out += text(x + w / 2, y + 16, label, 11, accent,
                    anchor="middle", weight="800", spacing="0.6")
        n_cells = len(cells)
        cell_w = (w - (n_cells - 1) * cell_gap) / n_cells
        cy = y + 30
        for i, (col, val) in enumerate(cells):
            cx = x + i * (cell_w + cell_gap)
            out += rrect(cx, cy, cell_w, cell_h, 10, PAPER, accent, 1.6)
            out += text(cx + cell_w / 2, cy + 21,
                        col, 9, accent, anchor="middle",
                        weight="700", mono=True)
            out += text(cx + cell_w / 2, cy + 44,
                        val, 10.5, INK, anchor="middle",
                        weight="800", mono=True)
        return out

    # Wider cells by group: long SCD control names get the full row.
    s += group_box(
        40, 100, 640, "SCD CONTROL", CORAL_T, CORAL,
        [("position_key", "1187"),
         ("effective_start_date", "2024-10-01"),
         ("effective_end_date", "2025-02-28"),
         ("current_flag", "FALSE")])
    s += group_box(
        40, 212, 310, "IDENTITY", INK_T, INK,
        [("position_code", "100123"),
         ("position_title", "Sr Director, IT")])
    s += group_box(
        370, 212, 310, "CLASSIFICATION", AMBER_T, AMBER_D,
        [("pclass_code", "E32"),
         ("eclass_code", "F"),
         ("salary_grade", "12")])
    s += group_box(
        40, 324, 310, "STATUS", INK_T, INK,
        [("position_status", "A"),
         ("is_active", "TRUE")])

    # CALLOUT: surrogate key uniqueness rule
    cb_y = 324
    s += rrect(370, cb_y, 310, 100, 12, CORAL_T, CORAL, 1.8)
    s += text(386, cb_y + 21,
              "The discipline: exactly ONE row per", 11, CORAL,
              weight="800")
    s += text(386, cb_y + 38,
              "position_code has current_flag = TRUE", 11, CORAL,
              weight="800")
    s += text(386, cb_y + 57,
              "Enforced at the schema level by a partial unique index:",
              10.5, INK)
    s += text(386, cb_y + 75,
              "UNIQUE (position_code)",
              10.5, INK, mono=True, weight="800")
    s += text(386, cb_y + 88,
              "WHERE current_flag = TRUE",
              10.5, INK, mono=True, weight="800")

    # bottom caption
    s += text(W / 2, H - 20,
              "this row is v2 - retired. v3 (current) lives in another row "
              "with current_flag = TRUE",
              12, MUTE, anchor="middle", weight="700",
              italic=True, spacing="0.4")

    return s + svg_close()


# ===========================================================================
# G5 - Build the Position-Budget fact: row anatomy + monthly load flow
# ===========================================================================
def g5_fact_anatomy(lang: str = "en") -> str:
    """One fct_position_budget row with roles, grain PK, and measure cells."""
    W, H = 720, 360
    s = svg_open(W, H, "One full-detail fct_position_budget row")

    s += text(40, 34, "One full-detail row of fct_position_budget",
              15.5, INK, weight="800")
    s += text(40, 55,
              "the row is allowed to contain keys, measures, and provenance - nothing else",
              11.5, MUTE, italic=True)
    s += hline(40, 70, W - 80, color=LINE)

    # Text-width audit with Consolas Bold at 7.8px:
    # longest label is source_loaded_at=... (90.96px); 100px cell fits.
    # tightest cells are position/date (77.71px); 86px cells clear 8px.
    row_x = 10
    gap = 3
    cell_y = 116
    cell_h = 58
    label_size = 7.8
    widths = (86, 73, 86, 91, 60, 96, 86, 100)
    cells = (
        ("position_key=1087", CORAL_T, CORAL, CORAL),
        ("fund_key=12001", CORAL_T, CORAL, CORAL),
        ("date_key=20260930", CORAL_T, CORAL, CORAL),
        ("employee_key=38201", INK_T, INK, INK),
        ("org_key=410", INK_T, INK, INK),
        ("budgeted_amt=$8,420", AMBER_T, AMBER, AMBER_D),
        ("actual_amt=$8,420", AMBER_T, AMBER, AMBER_D),
        ("source_loaded_at=...", PAPER, MUTE, MUTE),
    )

    xs = []
    x = row_x
    for w in widths:
        xs.append(x)
        x += w + gap

    def span_bar(start_i, end_i, label, fill, stroke, txt):
        x0 = xs[start_i]
        w = (xs[end_i] + widths[end_i]) - x0
        out = rrect(x0, 84, w, 22, 10, fill, stroke, 1.5)
        out += text(x0 + w / 2, 99, label, 9.5, txt,
                    anchor="middle", weight="900", spacing="0.4")
        return out

    s += span_bar(0, 2, "GRAIN PRIMARY KEY", CORAL_T, CORAL, CORAL)
    s += span_bar(3, 4, "INFORMATIONAL FKs", INK_T, INK, INK)
    s += span_bar(5, 6, "ADDITIVE MEASURES", AMBER_T, AMBER, AMBER_D)
    s += span_bar(7, 7, "PROVENANCE", PAPER, MUTE, MUTE)

    for i, (label, fill, stroke, txt) in enumerate(cells):
        cx = xs[i] + widths[i] / 2
        s += rrect(xs[i], cell_y, widths[i], cell_h, 8, fill, stroke, 1.6)
        s += text(cx, cell_y + 34, label, label_size, txt,
                  anchor="middle", weight="800", mono=True)

    # FK arrows to the conformed dimensions. They are staggered to avoid
    # chip collisions while preserving the one-row fact sequence.
    dims = (
        (0, 210, 102, "dim_position"),
        (1, 232, 76, "dim_fund"),
        (2, 210, 76, "dim_date"),
        (3, 232, 104, "dim_employee"),
        (4, 210, 126, "dim_organization"),
    )
    for i, chip_y, chip_w, label in dims:
        cx = xs[i] + widths[i] / 2
        s += arrow(cx, cell_y + cell_h + 3, cx, chip_y - 17,
                   CORAL if i < 3 else INK, 1.4)
        s += pill(cx, chip_y, chip_w, label, PAPER,
                  CORAL if i < 3 else INK, INK,
                  sw=1.2, size=8.6, mono=True)

    callout_y = 280
    s += rrect(40, callout_y, 640, 52, 12, CORAL_T, CORAL, 1.8)
    s += text(W / 2, callout_y + 20,
              "Composite PK on (position_key, fund_key, date_key) - the database refuses duplicate rows",
              10.5, CORAL, anchor="middle", weight="800")
    s += text(W / 2, callout_y + 38,
              "at the grain. The grain is enforced, not asked.",
              10.5, INK, anchor="middle", weight="700")

    return s + svg_close()


def g5_load_flow(lang: str = "en") -> str:
    """Monthly incremental load from Banner to the position-budget fact."""
    W, H = 720, 340
    s = svg_open(W, H, "Monthly load for fct_position_budget")

    s += text(40, 32, "Monthly load - Banner to fct_position_budget",
              15.5, INK, weight="800")
    s += text(40, 53,
              "extract changed Banner rows, resolve keys, upsert the fact, then advance both watermarks",
              11.5, MUTE, italic=True)
    s += hline(40, 69, W - 80, color=LINE)

    # Text-width audit:
    # WHERE line 1 has 39 chars at mono 7.2 -> about 154px; 210px label fits.
    # UPSERT label has 54 chars at mono 7.1 -> about 211px; 236px label fits.
    # dim_organization has 16 chars at mono 8.2 -> about 72px; 118px chip fits.
    stage_y = 106
    stage_h = 82
    banner_x, banner_w = 28, 148
    staging_x, staging_w = 206, 168
    warehouse_x, warehouse_w = 420, 150
    wm_x, wm_w = 590, 108
    cy = stage_y + stage_h / 2

    # Stage 1 - Extract.
    s += circle_num(banner_x + 16, stage_y + 16, "1", CORAL)
    s += rrect(banner_x, stage_y, banner_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(banner_x + banner_w / 2, stage_y + 22, "EXTRACT",
              10.5, CORAL, anchor="middle", weight="900", spacing="0.5")
    s += text(banner_x + banner_w / 2, stage_y + 43, "BANNER",
              14, INK, anchor="middle", weight="900", mono=True)
    s += pill(banner_x + 46, stage_y + 64, 62, "NBBPOSN",
              CORAL_T, CORAL, CORAL, sw=1.3, size=8.8, mono=True)
    s += pill(banner_x + 102, stage_y + 64, 62, "NBRPLBD",
              CORAL_T, CORAL, CORAL, sw=1.3, size=8.8, mono=True)

    # Stage 2 - Transform.
    s += circle_num(staging_x + 16, stage_y + 16, "2", INK)
    s += rrect(staging_x, stage_y, staging_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(staging_x + staging_w / 2, stage_y + 22, "TRANSFORM",
              10.5, INK, anchor="middle", weight="900", spacing="0.5")
    s += text(staging_x + staging_w / 2, stage_y + 43, "STAGING",
              14, INK, anchor="middle", weight="900", mono=True)
    s += text(staging_x + staging_w / 2, stage_y + 61,
              "resolve surrogate keys", 9.5, INK,
              anchor="middle", weight="800")
    s += text(staging_x + staging_w / 2, stage_y + 75,
              "AS OF snapshot_date", 9.2, CORAL,
              anchor="middle", weight="800", mono=True)

    # Stage 3 - Load.
    s += circle_num(warehouse_x + 16, stage_y + 16, "3", CORAL)
    s += rrect(warehouse_x, stage_y, warehouse_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(warehouse_x + warehouse_w / 2, stage_y + 22, "LOAD",
              10.5, CORAL, anchor="middle", weight="900", spacing="0.5")
    s += text(warehouse_x + warehouse_w / 2, stage_y + 43, "WAREHOUSE",
              14, INK, anchor="middle", weight="900", mono=True)
    s += pill(warehouse_x + warehouse_w / 2, stage_y + 65, 132,
              "fct_position_budget", CORAL_T, CORAL, CORAL,
              sw=1.3, size=8.8, mono=True)

    # Stage 4 - Watermark advance.
    s += circle_num(wm_x + wm_w - 18, stage_y - 18, "4", MUTE)
    s += rrect(wm_x, stage_y, wm_w, stage_h, 14, PAPER, MUTE, 1.6)
    s += text(wm_x + wm_w / 2, stage_y + 22, "WATERMARK",
              9.5, MUTE, anchor="middle", weight="900", spacing="0.5")
    s += text(wm_x + wm_w / 2, stage_y + 40, "etl_watermark",
              9.5, INK, anchor="middle", weight="900", mono=True)
    s += text(wm_x + wm_w / 2, stage_y + 58,
              "advance NBBPOSN", 7.2, INK, anchor="middle",
              weight="700", mono=True)
    s += text(wm_x + wm_w / 2, stage_y + 72,
              "advance NBRPLBD", 7.2, INK, anchor="middle",
              weight="700", mono=True)

    # Forward arrows and their labels.
    s += arrow(banner_x + banner_w + 2, cy, staging_x - 6, cy,
               CORAL, 2.4)
    s += rrect(122, 73, 206, 30, 8, PAPER, CORAL, 1.4)
    s += text(225, 85, "WHERE nbrplbd_activity_date > :wm1 OR",
              6.8, CORAL, anchor="middle", weight="800", mono=True)
    s += text(225, 97, "nbbposn_activity_date > :wm2",
              6.8, CORAL, anchor="middle", weight="800", mono=True)

    s += arrow(staging_x + staging_w + 2, cy, warehouse_x - 6, cy,
               CORAL, 2.4)
    s += pill(462, 86, 224,
              "UPSERT ON CONFLICT (position_key, fund_key, date_key)",
              PAPER, CORAL, CORAL, sw=1.4, size=6.6, mono=True)

    s += arrow(warehouse_x + warehouse_w + 2, cy, wm_x - 6, cy,
               MUTE, 2.0)
    s += pill(614, 86, 62, "on commit", PAPER, MUTE, MUTE,
              sw=1.2, size=8.8, mono=False)

    # Dimension lookups under staging.
    s += pill(250, 205, 92, "dim_position", PAPER, INK, INK,
              sw=1.1, size=8.2, mono=True)
    s += pill(330, 205, 68, "dim_fund", PAPER, INK, INK,
              sw=1.1, size=8.2, mono=True)
    s += pill(239, 228, 68, "dim_date", PAPER, INK, INK,
              sw=1.1, size=8.2, mono=True)
    s += pill(323, 228, 100, "dim_employee", PAPER, INK, INK,
              sw=1.1, size=8.2, mono=True)
    s += pill(288, 251, 118, "dim_organization", PAPER, INK, INK,
              sw=1.1, size=8.2, mono=True)
    s += text(396, 228, "SCD-aware joins:", 10.2, AMBER_D,
              weight="900")
    s += text(396, 245, "position_key for the version", 9.8, AMBER_D,
              weight="800")
    s += text(396, 261, "current at snapshot_date", 9.8, AMBER_D,
              weight="800", mono=True)

    s += rrect(40, 286, 640, 42, 12, AMBER_T, AMBER, 1.6)
    s += text(W / 2, 302,
              "All four stages run in one transaction inside one Windmill flow,",
              10.5, AMBER_D, anchor="middle", weight="800")
    s += text(W / 2, 318,
              "scheduled monthly on day 2 or 3 after Banner month-end close.",
              10.5, INK, anchor="middle", weight="700")

    return s + svg_close()


# ===========================================================================
# G6 - ETL with Windmill: six-step flow and monthly schedule behavior
# ===========================================================================
def g6_flow_anatomy(lang: str = "en") -> str:
    """Six Windmill scripts wired as one monthly position-budget load flow."""
    W, H = 720, 720
    s = svg_open(W, H, "Windmill six-step Position-Budget load flow")

    s += text(40, 32, "Windmill flow - load_fct_position_budget",
              15.5, INK, weight="800")
    s += text(40, 53,
              "six scripts; step 4 fans out to watermark advance and notification",
              11.5, MUTE, italic=True)
    s += hline(40, 72, W - 80, color=LINE)

    flow_x, flow_y, flow_w, flow_h = 78, 88, 564, 600
    s += rrect(flow_x, flow_y, flow_w, flow_h, 18, "none", INK_T, 2.0)
    s += rrect(182, 96, 356, 28, 14, PAPER, INK_T, 1.4)
    s += text(360, 115,
              "monthly at 02:00 - one ordered Windmill flow",
              10.5, INK, anchor="middle", weight="800")

    box_x, box_w, box_h = 150, 420, 58
    step_gap = 40
    y0 = 138
    steps = (
        ("1", "read_watermarks",
         "read last successful Banner change points",
         "watermarks + snapshot"),
        ("2", "extract_from_banner",
         "query NBBPOSN and NBRPLBD deltas",
         "staging_table_name"),
        ("3", "transform_resolve_keys",
         "join dimensions as of the snapshot",
         "transformed_staging"),
        ("4", "load_fact",
         "UPSERT the grain into the fact table",
         "rows_loaded"),
        ("5", "advance_watermarks",
         "write new successful high-water marks",
         "load_status"),
        ("6", "notify_completion",
         "send run summary and row counts",
         "no output"),
    )

    for i, (sid, name, desc, out) in enumerate(steps):
        y = y0 + i * (box_h + step_gap)
        stroke = CORAL if sid in ("1", "4", "5") else INK
        s += rrect(box_x, y, box_w, box_h, 12, PAPER, stroke, 1.7)
        s += circle_num(box_x + 24, y + 20, sid, stroke)
        s += text(box_x + 56, y + 24, name, 11, CORAL,
                  weight="900", mono=True)
        s += text(box_x + 56, y + 42, desc, 9.6, INK, weight="700")
        s += text(box_x + box_w - 18, y + 42, f"out: {out}", 8.3, MUTE,
                  anchor="end", weight="700", mono=True)

    connector_labels = (
        "watermarks + snapshot",
        "staging_table_name",
        "transformed_staging",
        "rows_loaded",
        "load_status",
    )
    cx = box_x + box_w / 2
    for i, label in enumerate(connector_labels):
        y = y0 + i * (box_h + step_gap) + box_h
        next_y = y0 + (i + 1) * (box_h + step_gap)
        mid_y = (y + next_y) / 2
        s += arrow(cx, y + 5, cx, next_y - 6, CORAL, 2.2)
        w = max(88, len(label) * 5.3 + 20)
        s += pill(cx, mid_y, w, label, PAPER, CORAL, CORAL,
                  sw=1.15, size=8.5, mono=True)

    s += hline(40, H - 28, W - 80, color=LINE)
    s += caption(W, H - 10,
                 "steps 5 and 6 both fire after load_fact completes")
    return s + svg_close()


def g6_full_flow(lang: str = "en") -> str:
    """Full-detail Windmill YAML rendering for the Position-Budget flow."""
    W, H = 720, 900
    s = svg_open(W, H, "Full Windmill flow for load_fct_position_budget")

    # Text-width audit notes:
    # - Main step cards have 436px inner width; longest description is about
    #   242px at 9.6px Segoe, leaving generous room for the retry badge.
    # - Branch cards have 202px inner width; their one-line descriptions are
    #   capped at 8.6px and stay under 158px.
    # - Mono data pills below are sized from 0.60em per character + padding.
    def step_card(x, y, w, h, sid, name, desc, color, chips=(),
                  name_size=11.6, desc_size=9.6):
        card = rrect(x, y, w, h, 14, PAPER, color, 1.9)
        card += rrect(x, y, 8, h, 4, color, color, 0)
        card += rrect(x + 18, y + 18, 28, 28, 9, CREAM, color, 1.5)
        card += text(x + 32, y + 37, sid, 14, color,
                     anchor="middle", weight="900", mono=True)
        card += text(x + 62, y + 29, name, name_size, INK,
                     weight="900")
        card += text(x + 62, y + 46, desc, desc_size, MUTE,
                     weight="650", italic=True)
        cx = x + 62
        for label, chip_w, fill, stroke, txt in chips:
            card += pill(cx + chip_w / 2, y + h - 14, chip_w, label,
                         fill, stroke, txt, sw=1.1, size=7.8, mono=True)
            cx += chip_w + 8
        return card

    def data_label(cx, cy, w, label, stroke, txt):
        return (rrect(cx - w / 2, cy - 9, w, 18, 9,
                      CREAM, stroke, 0.9)
                + text(cx, cy + 3.1, label, 7.5, txt,
                       anchor="middle", weight="700", mono=True))

    # Background bands and containers.
    s += rrect(28, 24, 664, 112, 18, PAPER, INK_T, 1.8)
    s += rrect(36, 32, 174, 92, 16, CREAM, CORAL_T, 1.4)
    s += rrect(238, 43, 244, 56, 16, CREAM, INK_T, 1.3)
    s += rrect(510, 32, 174, 92, 16, CREAM, INK_T, 1.4)
    s += rrect(188, 146, 500, 652, 18, "none", INK_T, 2.0)
    s += rrect(36, 360, 132, 82, 14, PAPER, AMBER, 1.8)
    s += rrect(34, 826, 652, 44, 14, PAPER, INK_T, 1.5)

    # Top band content.
    s += rrect(58, 45, 48, 48, 24, PAPER, CORAL, 1.8)
    s += text(82, 73, "02:00", 9.2, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(123, 62, "schedule", 10.2, INK, weight="900")
    s += text(123, 83, "0 2 2 * *", 10.2, CORAL,
              weight="900", mono=True)
    s += text(123, 105, "monthly - campus time zone",
              7.8, MUTE, anchor="middle", weight="700")
    s += text(123, 117, "catch_up off",
              7.8, MUTE, anchor="middle", weight="700")

    s += text(360, 67, "load_fct_position_budget", 16.2, INK,
              anchor="middle", weight="900", mono=True)
    s += text(360, 88, "Windmill OpenFlow YAML rendered as execution graph",
              9.6, MUTE, anchor="middle", weight="700", italic=True)

    s += text(597, 49, "resources", 9.8, INK,
              anchor="middle", weight="900")
    s += pill(597, 72, 150, "banner_oracle_readonly",
              PAPER, AMBER, AMBER_D, sw=1.2, size=8.1, mono=True)
    s += pill(597, 101, 160, "warehouse_postgres_writer",
              PAPER, CORAL, CORAL, sw=1.2, size=8.1, mono=True)

    # Step cards.
    full_x, full_w = 212, 452
    a_y, b_y, c_y, d_y = 160, 274, 402, 520
    full_h, b_h = 84, 104
    branch_y, branch_h = 674, 92
    branch_w, branch_gap = 218, 16
    e_x, f_x = full_x, full_x + branch_w + branch_gap

    s += step_card(
        full_x, a_y, full_w, full_h, "a", "read_watermarks",
        "loads current watermark state + computes snapshot date",
        CORAL,
        (("warehouse_pg", 78, PAPER, CORAL, CORAL),),
    )
    s += step_card(
        full_x, b_y, full_w, b_h, "b", "extract_from_banner",
        "Banner SELECT with watermark filter; writes staging table",
        AMBER,
        (("banner_oracle", 84, PAPER, AMBER, AMBER_D),
         ("warehouse_pg", 78, PAPER, CORAL, CORAL)),
    )
    s += rrect(full_x + full_w - 124, b_y + 54, 108, 28, 14,
               AMBER_T, AMBER, 1.3)
    s += text(full_x + full_w - 70, b_y + 66, "retry: 3x",
              7.9, AMBER_D, anchor="middle", weight="900", mono=True)
    s += text(full_x + full_w - 70, b_y + 78, "60s delay",
              7.6, AMBER_D, anchor="middle", weight="900", mono=True)

    s += step_card(
        full_x, c_y, full_w, full_h, "c", "transform_resolve_keys",
        "SCD-aware surrogate-key lookups; writes transformed staging",
        INK,
        (("in_memory", 70, PAPER, INK, INK),
         ("dim keys", 58, PAPER, INK, INK)),
    )
    s += step_card(
        full_x, d_y, full_w, full_h, "d", "load_fact",
        "UPSERT into fct_position_budget (idempotent)",
        CORAL,
        (("warehouse_pg", 78, PAPER, CORAL, CORAL),
         ("upsert", 50, PAPER, CORAL, CORAL)),
    )
    s += step_card(
        e_x, branch_y, branch_w, branch_h, "e", "advance_watermarks",
        "moves etl_watermark forward",
        CORAL,
        (("warehouse_pg", 78, PAPER, CORAL, CORAL),),
        name_size=10.2, desc_size=8.6,
    )
    s += step_card(
        f_x, branch_y, branch_w, branch_h, "f", "notify_completion",
        "posts Slack row count + watermark",
        CORAL,
        (("slack_webhook", 86, PAPER, CORAL, CORAL),),
        name_size=10.2, desc_size=8.6,
    )

    # Failure handler card content.
    s += text(102, 389, "failure_module", 10.8, AMBER_D,
              anchor="middle", weight="900", mono=True)
    s += text(102, 411, "on retries exhausted", 8.8, INK,
              anchor="middle", weight="800")
    s += text(102, 426, "page on-call via Slack", 8.8, MUTE,
              anchor="middle", weight="750")

    # Arrows and typed payload labels.
    arrow_x = full_x + full_w - 16
    s += arrow(arrow_x, a_y + full_h + 3, arrow_x, b_y - 6,
               CORAL, 2.2)
    s += arrow(arrow_x, b_y + b_h + 3, arrow_x, c_y - 6,
               CORAL, 2.2)
    s += arrow(arrow_x, c_y + full_h + 3, arrow_x, d_y - 6,
               INK, 2.2)

    joint_x = full_x + full_w / 2
    joint_y = 646
    e_mid = e_x + branch_w / 2
    f_mid = f_x + branch_w / 2
    s += arrow(joint_x, d_y + full_h + 3, joint_x, joint_y,
               CORAL, 2.2)
    s += arrow(joint_x, joint_y, e_mid, branch_y - 6,
               CORAL, 2.0, bow=-14)
    s += arrow(joint_x, joint_y, f_mid, branch_y - 6,
               CORAL, 2.0, bow=-14)
    s += arrow(188, 184, 168, 399, AMBER, 1.9, dashed=True, bow=28)

    s += data_label(423, 259, 304,
                    "watermark_nbbposn, watermark_nbrplbd, snapshot_date",
                    CORAL, CORAL)
    s += data_label(430, 390, 162, "staging_table, snapshot_date",
                    CORAL, CORAL)
    s += data_label(432, 508, 116, "transformed_table",
                    INK, INK)
    s += data_label(286, 640, 158, "max_activity via flow input",
                    CORAL, CORAL)
    s += data_label(610, 640, 82, "rows_loaded",
                    CORAL, CORAL)

    # Bottom legend.
    legend_y = 848
    s += rrect(52, legend_y, 12, 12, 2, CORAL, CORAL, 0)
    s += text(72, legend_y + 10, "warehouse write", 9.2, INK,
              weight="800")
    s += rrect(196, legend_y, 12, 12, 2, AMBER, AMBER, 0)
    s += text(216, legend_y + 10, "Banner read (external)", 9.2, INK,
              weight="800")
    s += rrect(398, legend_y, 12, 12, 2, INK, INK, 0)
    s += text(418, legend_y + 10, "in-memory transform", 9.2, INK,
              weight="800")
    s += arrow(560, legend_y + 6, 596, legend_y + 6,
               AMBER, 1.8, dashed=True)
    s += text(606, legend_y + 10, "failure handler", 9.2, INK,
              weight="800")

    return s + svg_close()


def g6_schedule_pattern(lang: str = "en") -> str:
    """Twelve monthly scheduled fires, retry behavior, and manual backfill."""
    W, H = 720, 320
    s = svg_open(W, H, "A year of Windmill monthly runs")

    s += text(40, 31, "Monthly schedule - success advances the watermark",
              15.5, INK, weight="800")
    s += text(40, 52,
              "twelve scheduled fires, two retry attempts, and one manual backfill",
              11.5, MUTE, italic=True)

    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    axis_x, axis_w, axis_y = 58, 604, 84
    step = axis_w / 11
    xs = [axis_x + i * step for i in range(12)]

    s += hline(axis_x, axis_y, axis_w, color=LINE, sw=1.8)
    for x, m in zip(xs, months):
        s += rrect(x - 1, axis_y - 7, 2, 14, 1, LINE, LINE, 0)
        s += text(x, axis_y - 18, m, 10.5, INK,
                  anchor="middle", weight="800")
        s += text(x, axis_y + 21, "02:00", 7.6, MUTE,
                  anchor="middle", weight="700", mono=True)

    run_top, run_h = 122, 34
    fail_i = 2
    retry1_x = xs[fail_i] + 14
    retry2_x = xs[fail_i] + 27
    manual_x = xs[7] + 22

    for i, x in enumerate(xs):
        if i == fail_i:
            s += rrect(x - 3, run_top, 6, run_h, 3, AMBER, AMBER, 0)
            s += text(x, run_top + 21, "x", 11, CREAM,
                      anchor="middle", weight="900")
        else:
            s += rrect(x - 3, run_top, 6, run_h, 3, CORAL, CORAL, 0)
            s += text(x, run_top + 21, "✓", 11, CREAM,
                      anchor="middle", weight="900")

    for x in (retry1_x, retry2_x):
        s += rrect(x - 2.8, run_top + 4, 5.6, run_h - 4, 3,
                   CORAL, CORAL, 0)
        s += text(x, run_top + 21, "✓", 10.5, CREAM,
                  anchor="middle", weight="900")
    s += text(xs[fail_i] + 38, 160, "retry after", 9.4, AMBER_D,
              weight="800")
    s += text(xs[fail_i] + 38, 174, "transient failure", 9.4, AMBER_D,
              weight="800")

    s += rrect(manual_x - 3, run_top + 10, 6, run_h - 4, 3,
               CORAL, CORAL, 0)
    s += text(manual_x, run_top + 25, "✓", 11, CREAM,
              anchor="middle", weight="900")
    s += text(manual_x + 20, 182, "manual run - backfill for",
              9.2, CORAL, weight="800")
    s += text(manual_x + 20, 196, "late-arriving NBBPOSN changes",
              9.2, CORAL, weight="800")

    # Bottom watermark track. March stays flat through the failed attempt,
    # then advances after the retry succeeds.
    track_y = 244
    s += text(40, track_y - 32, "watermark track", 10.8, INK,
              weight="900", mono=True)
    s += hline(58, track_y, 604, color=LINE, sw=3.0)
    levels = [232, 226, 220, 214, 208, 202, 196, 190, 184, 178, 172, 166]
    points = [
        (xs[0], levels[0]), (xs[1], levels[1]),
        (xs[fail_i], levels[1]), (retry2_x, levels[2]),
        (xs[3], levels[3]), (xs[4], levels[4]), (xs[5], levels[5]),
        (xs[6], levels[6]), (xs[7], levels[7]), (manual_x, levels[8]),
        (xs[8], levels[8]), (xs[9], levels[9]), (xs[10], levels[10]),
        (xs[11], levels[11]), (662, levels[11]),
    ]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        s += hline(x1, y1, x2 - x1, color=CORAL, sw=3.0)
        if y2 != y1:
            s += rrect(x2 - 1.5, min(y1, y2), 3, abs(y2 - y1),
                       1.5, CORAL, CORAL, 0)

    s += arrow(xs[fail_i], run_top + run_h + 2,
               xs[fail_i] + 10, levels[1], AMBER, 1.7, bow=20)
    s += text(xs[fail_i] + 42, 214, "no advance", 9.4, AMBER_D,
              weight="800")

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "failed attempts do not move state; successful retries and manual runs do")
    return s + svg_close()


# ===========================================================================
# G7 - Validate: reconciliation cycle and failure diagnosis
# ===========================================================================
def g7_reconciliation_cycle(lang: str = "en") -> str:
    """Banner report and warehouse aggregate reconcile before dashboards."""
    W, H = 720, 440
    s = svg_open(W, H, "Monthly reconciliation cycle")

    s += text(40, 32, "Monthly reconciliation before dashboards refresh",
              15.5, INK, weight="800")
    s += text(40, 53,
              "Banner reference totals and warehouse aggregates run side by side",
              11.5, MUTE, italic=True)

    top_y, top_h = 76, 116
    left_x, right_x, box_w = 40, 400, 280
    cmp_x, cmp_y, cmp_w, cmp_h = 260, 226, 200, 78
    verdict_y, verdict_w, verdict_h = 336, 300, 72

    # Arrows sit behind the cards.
    s += arrow(left_x + box_w / 2, top_y + top_h + 5,
               cmp_x + 18, cmp_y - 7, CORAL, 2.4)
    s += arrow(right_x + box_w / 2, top_y + top_h + 5,
               cmp_x + cmp_w - 18, cmp_y - 7, CORAL, 2.4)
    s += arrow(cmp_x + 54, cmp_y + cmp_h + 5,
               188, verdict_y - 7, CORAL, 2.1)
    s += arrow(cmp_x + cmp_w - 54, cmp_y + cmp_h + 5,
               532, verdict_y - 7, AMBER, 2.1)

    s += rrect(left_x, top_y, box_w, top_h, 14, PAPER, INK, 1.8)
    s += text(left_x + 18, top_y + 26, "BANNER REFERENCE",
              11, CORAL, weight="900", spacing="0.5")
    s += text(left_x + 18, top_y + 52, "Banner Position Control",
              14, INK, weight="900")
    s += rrect(left_x + 18, top_y + 66, box_w - 36, 34, 8,
               CREAM, LINE, 1.0)
    s += text(left_x + 30, top_y + 87,
              "SUM(nbrplbd_budget) by fund, fiscal year",
              9.2, INK, weight="800", mono=True)

    s += rrect(right_x, top_y, box_w, top_h, 14, PAPER, INK, 1.8)
    s += text(right_x + 18, top_y + 26, "WAREHOUSE AGGREGATE",
              11, CORAL, weight="900", spacing="0.5")
    s += text(right_x + 18, top_y + 52, "fct_position_budget",
              14, INK, weight="900", mono=True)
    s += rrect(right_x + 18, top_y + 66, box_w - 36, 34, 8,
               CREAM, LINE, 1.0)
    s += text(right_x + 30, top_y + 87,
              "SUM(f.budgeted_amt * 12)",
              10.4, INK, weight="800", mono=True)

    s += rrect(cmp_x, cmp_y, cmp_w, cmp_h, 16, CORAL_T, CORAL, 2.3)
    s += text(cmp_x + cmp_w / 2, cmp_y + 25, "COMPARE",
              13.5, CORAL, anchor="middle", weight="900")
    s += hline(cmp_x + 24, cmp_y + 36, cmp_w - 48, color=CORAL, sw=1.2)
    for i, grain in enumerate(("fiscal year", "per-org", "per-fund")):
        s += text(cmp_x + cmp_w / 2, cmp_y + 54 + i * 13,
                  grain, 9.7, INK, anchor="middle", weight="800")

    s += rrect(40, verdict_y, verdict_w, verdict_h, 12,
               CORAL_T, CORAL, 2.0)
    s += text(58, verdict_y + 25, "✓ AGREE", 12.5, CORAL,
              weight="900")
    s += text(58, verdict_y + 47,
              "variance < threshold -> dashboards refresh,",
              9.6, INK, weight="800")
    s += text(58, verdict_y + 61,
              "completion notification",
              9.6, INK, weight="800")

    s += rrect(380, verdict_y, verdict_w, verdict_h, 12,
               AMBER_T, AMBER, 2.0)
    s += text(398, verdict_y + 25, "⚠ VARIANCE", 12.5, AMBER_D,
              weight="900")
    s += text(398, verdict_y + 47,
              "variance > threshold -> dashboards held,",
              9.4, INK, weight="800")
    s += text(398, verdict_y + 61,
              "on-call paged; reconciliation_history flagged",
              9.4, INK, weight="800")

    s += hline(40, H - 18, W - 80, color=LINE)
    return s + svg_close()


def g7_discrepancy_diagnosis(lang: str = "en") -> str:
    """Decision tree for diagnosing a reconciliation variance."""
    W, H = 720, 460
    s = svg_open(W, H, "Decision tree for reconciliation failure diagnosis")

    s += text(40, 31, "Diagnosing a reconciliation failure",
              15.5, INK, weight="800")
    s += text(40, 52,
              "start with total variance, then classify the likely failure mode",
              11.5, MUTE, italic=True)

    root = (210, 70, 300, 54)
    small = (36, 164, 206, 74)
    mid = (270, 164, 180, 54)
    large = (486, 164, 198, 78)
    leaves = (
        (30, 334, 205, 76, "load gap / fund-set mismatch",
         ("re-run extract for missing fund",), "SELECT fund_key",
         "FROM staging EXCEPT fact"),
        (258, 334, 205, 76, "late-arriving change",
         ("re-load month; see G4 watch-out",), "SELECT ... FROM nbrplbd",
         "WHERE activity_date > :wm"),
        (486, 334, 205, 76, "rounding amplification",
         ("expected; tighten threshold", "if recurring"), "GROUP BY fund_key",
         "HAVING ABS(variance) > 0"),
    )

    root_cx = root[0] + root[2] / 2
    root_bottom = root[1] + root[3]
    s += arrow(root_cx, root_bottom + 4, small[0] + small[2] / 2,
               small[1] - 8, CORAL, 2.0, bow=-14)
    s += arrow(root_cx, root_bottom + 4, mid[0] + mid[2] / 2,
               mid[1] - 8, AMBER, 2.0)
    s += arrow(root_cx, root_bottom + 4, large[0] + large[2] / 2,
               large[1] - 8, AMBER, 2.0, bow=14)

    mid_cx = mid[0] + mid[2] / 2
    for x, y, w, h, *_ in leaves:
        s += arrow(mid_cx, mid[1] + mid[3] + 6, x + w / 2,
                   y - 8, AMBER, 1.8, bow=(x + w / 2 - mid_cx) / 18)

    s += rrect(root[0], root[1], root[2], root[3], 14,
               CORAL_T, CORAL, 2.4)
    s += text(root[0] + root[2] / 2, root[1] + 24,
              "Reconciliation failed", 13.5, CORAL,
              anchor="middle", weight="900")
    s += text(root[0] + root[2] / 2, root[1] + 42,
              "variance = $X", 12.2, INK,
              anchor="middle", weight="900", mono=True)

    s += rrect(small[0], small[1], small[2], small[3], 12,
               PAPER, INK, 1.6)
    s += text(small[0] + 14, small[1] + 22, "$X < $1.00 per fund",
              10.6, INK, weight="900", mono=True)
    s += text(small[0] + 14, small[1] + 42, "rounding drift - log,",
              10.3, INK, weight="800")
    s += text(small[0] + 14, small[1] + 58, "no action",
              10.3, INK, weight="800")
    s += text(small[0] + 112, small[1] + 67, "GROUP BY fund_key",
              7.8, MUTE, weight="800", mono=True)

    s += rrect(mid[0], mid[1], mid[2], mid[3], 12,
               AMBER_T, AMBER, 2.0)
    s += text(mid[0] + mid[2] / 2, mid[1] + 22,
              "$1.00 - $50.00", 10.8, AMBER_D,
              anchor="middle", weight="900", mono=True)
    s += text(mid[0] + mid[2] / 2, mid[1] + 42,
              "investigate", 12.2, INK,
              anchor="middle", weight="900")

    s += rrect(large[0], large[1], large[2], large[3], 12,
               AMBER_T, AMBER, 2.0)
    s += text(large[0] + 14, large[1] + 22,
              "$X >= $50 OR", 10.2, AMBER_D,
              weight="900", mono=True)
    s += text(large[0] + 14, large[1] + 38,
              "missing / extra fund", 10.2, AMBER_D,
              weight="900", mono=True)
    s += text(large[0] + 14, large[1] + 58,
              "structural failure - page on-call,",
              9.3, INK, weight="800")
    s += text(large[0] + 14, large[1] + 71,
              "hold dashboards", 9.3, INK, weight="800")

    questions = (
        (132, 290, "all funds in both sides?"),
        (360, 290, "split changed in place?"),
        (588, 290, "single-fund rounding?"),
    )
    for cx, cy, label in questions:
        s += pill(cx, cy, 168, label, PAPER, AMBER, AMBER_D,
                  sw=1.1, size=8.4, mono=False)

    for x, y, w, h, title, action_lines, q1, q2 in leaves:
        s += rrect(x, y, w, h, 12, PAPER, INK, 1.5)
        s += text(x + 14, y + 20, title, 9.7, INK,
                  weight="900")
        for i, line in enumerate(action_lines):
            s += text(x + 14, y + 38 + i * 12, line, 8.6, INK,
                      weight="800")
        qy = y + (55 if len(action_lines) > 1 else 50)
        s += rrect(x + 12, qy, w - 24, 20, 6, CREAM, LINE, 0.9)
        s += text(x + 20, qy + 8, q1, 7.2, MUTE,
                  weight="800", mono=True)
        s += text(x + 20, qy + 17, q2, 7.2, MUTE,
                  weight="800", mono=True)

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "diagnosis routes the failed reconciliation to the next query")
    return s + svg_close()


# ===========================================================================
# G3 - Build the Date dimension: anatomy + three-calendar overlay
# ===========================================================================
def g3_date_anatomy(lang: str = "en") -> str:
    """build it - one row of dim_date with attributes grouped into the
    three calendar contexts (calendar, academic, fiscal)."""
    W, H = 720, 490
    s = svg_open(W, H, "Anatomy of one dim_date row")

    s += text(40, 44, "One row of dim_date - three calendars side by side",
              15.5, INK, weight="800")
    s += text(40, 64,
              "example: 2025-08-15 (mid-August, a real production date)",
              11.5, MUTE, italic=True)

    cell_h = 62
    cell_gap = 6
    y_cells = 150

    def group_box(x, y, w, label, fill, accent, cells):
        out = rrect(x, y, w, 22, 10, fill, accent, 1.6)
        out += text(x + w / 2, y + 16, label, 11, accent,
                    anchor="middle", weight="800", spacing="0.6")
        n_cells = len(cells)
        cell_w = (w - (n_cells - 1) * cell_gap) / n_cells
        cy = y + 30
        for i, (col, val) in enumerate(cells):
            cx = x + i * (cell_w + cell_gap)
            out += rrect(cx, cy, cell_w, cell_h, 10, PAPER, accent, 1.6)
            out += text(cx + cell_w / 2, cy + 21,
                        col, 9.5, accent, anchor="middle",
                        weight="700", mono=True)
            out += text(cx + cell_w / 2, cy + 44,
                        val, 11, INK, anchor="middle",
                        weight="800", mono=True)
        return out

    s += group_box(
        40, y_cells, 640, "CALENDAR", INK_T, INK,
        [("full_date", "2025-08-15"),
         ("day_name", "Friday"),
         ("month_name", "August"),
         ("year", "2025")])
    s += group_box(
        40, 262, 310, "ACADEMIC", CORAL_T, CORAL,
        [("term_code", "202580"),
         ("term_type", "FALL"),
         ("in_term", "TRUE")])
    s += group_box(
        370, 262, 310, "FISCAL", AMBER_T, AMBER_D,
        [("fiscal_year", "2026"),
         ("period_no", "2"),
         ("quarter", "1")])

    # surrogate-key callout above all groups
    sk_y = 90
    s += rrect(40, sk_y, 280, 36, 10, CORAL, CORAL, 0)
    s += text(54, sk_y + 23, "date_key (PK):", 12, CREAM, weight="700")
    s += text(160, sk_y + 23, "20250815", 14, CREAM,
              weight="800", mono=True)
    s += text(238, sk_y + 23, "(YYYYMMDD)", 10.5, CREAM, italic=True)
    s += arrow(180, sk_y + 36, 180, y_cells - 14,
               INK, 1.6, dashed=True)

    # bottom strip: flags
    flag_y = 394
    s += hline(40, flag_y - 12, W - 80, color=LINE)
    s += text(40, flag_y + 10, "FLAGS:",
              11, MUTE, weight="800", spacing="0.6")
    flag_items = (
        ("weekend",      "FALSE", 116, flag_y),
        ("business_day", "TRUE",  250, flag_y),
        ("holiday",      "FALSE", 400, flag_y),
        ("first_month",  "FALSE", 116, flag_y + 30),
        ("last_month",   "FALSE", 286, flag_y + 30),
    )
    for fname, fval, flag_x, fy in flag_items:
        s += text(flag_x, fy + 10,
                  fname, 10.5, INK, mono=True, weight="700")
        s += text(flag_x + 102, fy + 10,
                  fval, 10.5, INK, mono=True)

    # bottom caption
    s += text(W / 2, H - 18,
              "one row, three calendars, no joins needed",
              12, MUTE, anchor="middle", weight="700",
              italic=True, spacing="0.4")

    return s + svg_close()


def g3_calendar_overlay(lang: str = "en") -> str:
    """build it - the three calendars (calendar months, academic terms,
    fiscal periods) overlaid on the same year, with one date pinned to
    show it lives in all three contexts at once."""
    W, H = 720, 380
    s = svg_open(W, H, "Three calendars overlaid on the same year")

    s += text(40, 44,
              "Three calendars on the same year - and one date in all of them",
              15.5, INK, weight="800")
    s += text(40, 64,
              "the dimension stores all three contexts on every row",
              11.5, MUTE, italic=True)

    # geometry
    axis_x = 40
    axis_w = W - 80
    lane_h = 38
    lane_gap = 10
    lane_label_w = 88
    plot_x = axis_x + lane_label_w
    plot_w = axis_w - lane_label_w
    pmonth_w = plot_w / 12

    months = ("J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D")
    months_full = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

    y0 = 100  # top of first lane

    # ---- lane 1: CALENDAR MONTHS ----
    s += text(axis_x, y0 + lane_h * 0.66, "CALENDAR",
              11, INK, weight="800", spacing="0.6")
    for i in range(12):
        cx = plot_x + i * pmonth_w
        s += rrect(cx, y0, pmonth_w - 1, lane_h, 6,
                   INK_T, INK, 1.2)
        s += text(cx + pmonth_w / 2, y0 + lane_h * 0.66,
                  months[i], 11, INK, anchor="middle", weight="700")

    # ---- lane 2: ACADEMIC TERMS ----
    y1 = y0 + lane_h + lane_gap
    s += text(axis_x, y1 + lane_h * 0.66, "ACADEMIC",
              11, CORAL, weight="800", spacing="0.6")
    terms = (
        # (name, start_month_idx, end_month_idx, fill, stroke, text_fill)
        ("SPRING", 0.5, 4.5, CORAL, CORAL, CREAM),
        ("SUMMER", 4.8, 7.4, AMBER, AMBER, CREAM),
        ("FALL",   7.7, 11.5, INK,  INK,   CREAM),
    )
    for (name, start_m, end_m, fill, stroke, text_fill) in terms:
        bx = plot_x + start_m * pmonth_w
        bw = (end_m - start_m) * pmonth_w
        s += rrect(bx, y1, bw, lane_h, 8, fill, stroke, 1.6)
        s += text(bx + bw / 2, y1 + lane_h * 0.66,
                  name, 11.5, text_fill, anchor="middle",
                  weight="800", spacing="0.5")

    # ---- lane 3: FISCAL PERIODS (Jul = period 1, FY changes Jul 1) ----
    y2 = y1 + lane_h + lane_gap
    s += text(axis_x, y2 + lane_h * 0.66, "FISCAL",
              11, AMBER_D, weight="800", spacing="0.6")
    for i in range(12):
        cx = plot_x + i * pmonth_w
        # months 0..5 (Jan..Jun) -> periods 7..12 of prior FY
        # months 6..11 (Jul..Dec) -> periods 1..6 of current FY
        period_no = i + 7 if i < 6 else i - 5
        is_current_fy = i >= 6
        s += rrect(cx, y2, pmonth_w - 1, lane_h, 6,
                   AMBER_T if is_current_fy else INK_T,
                   AMBER if is_current_fy else MUTE, 1.2)
        s += text(cx + pmonth_w / 2, y2 + lane_h * 0.66,
                  str(period_no), 11,
                  AMBER_D if is_current_fy else MUTE,
                  anchor="middle", weight="700")
    # FY boundary line at July 1 (between month index 5 and 6)
    fy_x = plot_x + 6 * pmonth_w
    s += (f'  <line x1="{fy_x}" y1="{y0 - 6}" x2="{fy_x}" '
          f'y2="{y2 + lane_h + 6}" stroke="{AMBER}" stroke-width="2.4" '
          f'stroke-dasharray="6 4"/>\n')
    s += text(fy_x + 4, y0 - 10, "FY boundary (Jul 1)",
              10.5, AMBER_D, weight="700", italic=True)

    # ---- month labels along the bottom ----
    label_y = y2 + lane_h + 18
    for i in range(12):
        cx = plot_x + i * pmonth_w + pmonth_w / 2
        s += text(cx, label_y, months_full[i],
                  10, MUTE, anchor="middle", weight="600")

    # ---- pin: Aug 15 cross-cut all three lanes ----
    # Aug = month index 7. Mid-month -> x = plot_x + 7.5*pmonth_w
    pin_x = plot_x + 7.5 * pmonth_w
    s += (f'  <line x1="{pin_x}" y1="{y0 - 4}" x2="{pin_x}" '
          f'y2="{y2 + lane_h + 4}" stroke="{CORAL}" '
          f'stroke-width="2.8"/>\n')
    s += (f'  <circle cx="{pin_x}" cy="{y0 - 12}" r="6" '
          f'fill="{CORAL}" stroke="{CORAL}" stroke-width="0"/>\n')

    # ---- callout box for the pinned date ----
    box_w, box_h = 240, 56
    box_x = W - box_w - 40
    box_y = H - box_h - 36
    s += rrect(box_x, box_y, box_w, box_h, 12, PAPER, CORAL, 2.0)
    s += text(box_x + 14, box_y + 22, "Aug 15, 2025",
              12.5, CORAL, weight="800", mono=True)
    s += text(box_x + 14, box_y + 42,
              "Calendar Aug + FALL term + FY26 P2",
              11, INK, weight="700")

    return s + svg_close()


# ===========================================================================
# G2 - Declare the grain: candidate grains + one row dissected
# ===========================================================================
def g2_grain_candidates(lang: str = "en") -> str:
    """build it - 5 candidate grains, scored on row count + verdict.
    The recommended grain (position x fund x month) is coral-highlighted."""
    W, H = 720, 480
    s = svg_open(W, H, "Five candidate grains for the Position-Budget fact")

    s += text(40, 44, "Five candidate grains - and the one that wins",
              15.5, INK, weight="800")
    s += text(40, 64,
              "row counts assume 600 active positions, 60 months of history",
              11.5, MUTE, italic=True)

    # column layout
    col_grain_x              = 40               # candidate name (mono)
    col_rows_x,  col_rows_w  = 372, 120         # 5-year row count
    col_verd_x,  col_verd_w  = 504, 176         # verdict pill
    row_h, gap = 50, 8
    y0 = 96

    # header
    s += text(col_grain_x + 8, y0 + 16, "CANDIDATE GRAIN",
              11, MUTE, weight="700", spacing="0.6")
    s += text(col_rows_x + col_rows_w / 2, y0 + 16, "5-YEAR ROWS",
              11, MUTE, weight="700", spacing="0.6", anchor="middle")
    s += text(col_verd_x + col_verd_w / 2, y0 + 16, "VERDICT",
              11, MUTE, weight="700", spacing="0.6", anchor="middle")
    s += hline(col_grain_x, y0 + 26, W - 80, color=LINE)

    # (label, rows_text, verdict_label, is_winner)
    rows = (
        ("position x month",                 "~36k",  "rejected", False),
        ("position x fund x month",          "~50k",  "RECOMMENDED", True),
        ("position x pay-period x fund",     "~1.3M", "later (fact #2)", False),
        ("position x day x fund",            "~15M",  "rejected", False),
        ("position x employee x fund x month", "~75k", "rejected", False),
    )
    for i, (label, count, verdict, win) in enumerate(rows):
        y = y0 + 38 + i * (row_h + gap)
        fill = CORAL_T if win else PAPER
        stroke = CORAL if win else LINE
        sw = 2.2 if win else 1.0
        # full-row band
        s += rrect(col_grain_x, y, W - 80, row_h, 10, fill, stroke, sw)
        # grain name (mono)
        s += text(col_grain_x + 14, y + row_h / 2 + 5,
                  label, 13.5 if win else 13, INK,
                  weight="800" if win else "600", mono=True)
        # 5-year row count
        s += text(col_rows_x + col_rows_w / 2, y + row_h / 2 + 5,
                  count, 14 if win else 13, INK,
                  weight="800" if win else "600", mono=True,
                  anchor="middle")
        # verdict pill - coral fill for winner, muted for others
        pill_fill = CORAL if win else PAPER
        pill_stroke = CORAL if win else MUTE
        pill_text = CREAM if win else MUTE
        pill_x = col_verd_x + 14
        pill_y = y + row_h / 2 - 14
        pill_w = col_verd_w - 28
        s += rrect(pill_x, pill_y, pill_w, 28, 14,
                   pill_fill, pill_stroke, 1.6)
        s += text(pill_x + pill_w / 2, pill_y + 19,
                  verdict, 11.5, pill_text,
                  anchor="middle", weight="800", spacing="0.4")

    return s + svg_close()


def g2_grain_dissected(lang: str = "en") -> str:
    """build it - one row of fct_position_budget broken into grain keys,
    measures, and dimension references. The grain keys are coral; the
    measures are ink; the dim refs hang off muted boxes pointing to
    surrounding dim_* tables."""
    W, H = 720, 520
    s = svg_open(W, H, "One row of fct_position_budget, dissected")

    s += text(40, 44, "One row of fct_position_budget - the grain in action",
              15.5, INK, weight="800")
    s += text(40, 64,
              "three grain keys + two measures + two dimension references",
              11.5, MUTE, italic=True)

    # main row card geometry
    card_x, card_y = 40, 96
    card_w, card_h = 640, 188
    s += rrect(card_x, card_y, card_w, card_h, 14, PAPER, INK, 2.0)

    # Two internal rows keep every monospace label inside its cell.
    col_pad = 14
    gap = 8
    inner_w = card_w - 2 * col_pad

    s += text(card_x + col_pad + inner_w / 2, card_y - 8, "ONE FACT ROW",
              11, INK, anchor="middle", weight="800", spacing="0.6")
    s += text(card_x + col_pad + inner_w / 2, card_y + 22, "GRAIN KEYS",
              11, CORAL, anchor="middle", weight="800", spacing="0.6")

    cell_h = 58
    cell_y = card_y + 32
    # grain cells (3)
    grain_cell_w = (inner_w - 2 * gap) / 3
    grain_cells = (
        ("posn_key",     "100123"),
        ("fund_key",     "11-A"),
        ("month_key",    "2025-08"),
    )
    grain_x0 = card_x + col_pad
    grain_centers = []
    for i, (k, v) in enumerate(grain_cells):
        cx = grain_x0 + i * (grain_cell_w + gap)
        grain_centers.append(cx + grain_cell_w / 2)
        s += rrect(cx, cell_y, grain_cell_w, cell_h, 8,
                   CORAL_T, CORAL, 1.8)
        s += text(cx + grain_cell_w / 2, cell_y + 22,
                  k, 11, CORAL, anchor="middle", weight="700",
                  mono=True)
        s += text(cx + grain_cell_w / 2, cell_y + 46,
                  v, 14, INK, anchor="middle", weight="800",
                  mono=True)

    s += text(card_x + col_pad + 148, card_y + 111, "MEASURES",
              11, INK, anchor="middle", weight="800", spacing="0.6")
    s += text(card_x + col_pad + 454, card_y + 111, "DIMENSION REFS",
              11, MUTE, anchor="middle", weight="800", spacing="0.6")

    lower_y = card_y + 120
    lower_cell_w = (inner_w - 3 * gap) / 4
    lower_cells = (
        ("budgeted_amt", "$8,420", PAPER, INK, INK),
        ("actual_amt", "$8,420", PAPER, INK, INK),
        ("employee_key", "47281", INK_T, MUTE, MUTE),
        ("org_key", "INFO_OPS", INK_T, MUTE, MUTE),
    )
    lower_centers = {}
    for i, (k, v, fill, stroke, txt_color) in enumerate(lower_cells):
        cx = grain_x0 + i * (lower_cell_w + gap)
        center = cx + lower_cell_w / 2
        lower_centers[k] = center
        s += rrect(cx, lower_y, lower_cell_w, cell_h, 8,
                   fill, stroke, 1.6)
        s += text(center, lower_y + 22,
                  k, 10.5, txt_color, anchor="middle", weight="700",
                  mono=True)
        s += text(center, lower_y + 46,
                  v, 13.5 if stroke == MUTE else 15, INK,
                  anchor="middle", weight="800", mono=True)

    # arrows down to the dim_* boxes around the perimeter
    # 5 dim boxes: dim_position, dim_fund, dim_date, dim_employee, dim_org
    dim_box_y = 372
    dim_box_h = 72
    dim_box_w = 120
    dim_labels = (
        ("dim_position", grain_centers[0], cell_y + cell_h + 2, 100),
        ("dim_fund",     grain_centers[1], cell_y + cell_h + 2, 230),
        ("dim_date",     grain_centers[2], cell_y + cell_h + 2, 360),
        ("dim_employee", lower_centers["employee_key"], lower_y + cell_h + 2,
         490),
        ("dim_org",      lower_centers["org_key"], lower_y + cell_h + 2, 620),
    )

    # measures get no arrow - they are values, not references
    # arrows start at cell bottom (cell_y + cell_h = 180) and end at box top
    for label, src_cx, src_y, box_cx in dim_labels:
        # box geometry
        bx = box_cx - dim_box_w / 2
        # decide color: grain-key boxes coral, ref boxes muted
        is_grain = label in ("dim_position", "dim_fund", "dim_date")
        stroke = CORAL if is_grain else MUTE
        fill_text = CORAL if is_grain else MUTE
        arrow_color = CORAL if is_grain else INK
        s += arrow(src_cx, src_y, box_cx, dim_box_y - 2, arrow_color, 1.8)
        s += rrect(bx, dim_box_y, dim_box_w, dim_box_h, 12,
                   PAPER, stroke, 1.6, dash="5 4")
        s += text(box_cx, dim_box_y + 28, label, 11.5,
                  fill_text, anchor="middle", weight="800",
                  mono=True)
        s += text(box_cx, dim_box_y + 48,
                  "one row per", 10, MUTE, anchor="middle",
                  italic=True)
        s += text(box_cx, dim_box_y + 62,
                  label.split("_", 1)[-1], 10.5, INK,
                  anchor="middle", weight="700")

    # bottom caption
    s += text(W / 2, H - 16,
              'grain sentence: "one row = one (position, fund, month)"',
              12, INK, anchor="middle", weight="700", italic=True)

    return s + svg_close()


# ===========================================================================
# G1 - Pick a process: scoring three first-star candidates
# ===========================================================================
def g1_criteria(lang: str = "en") -> str:
    """build it - Kimball's 4 criteria scored against 3 candidate processes.
    Position-Budget wins, so its column is accented."""
    W, H = 720, 390
    s = svg_open(W, H, "Kimball's four criteria scored across three candidates")

    s += text(40, 44, "Pick a process - three candidates",
              15.5, INK, weight="800")
    s += text(40, 64, "Kimball's four criteria, scored low / med / high",
              11.5, MUTE, italic=True)

    # column layout
    col_x = (260, 388, 520)            # x of each candidate column center
    col_w = 116
    candidates = ("Registration", "HR / Payroll", "Position-Budget")
    winner = 2  # index into col_x

    # header row
    hy = 96
    s += rrect(40, hy, 200, 38, 10, PAPER, LINE, 1.2)
    s += text(56, hy + 24, "criterion", 13, INK, weight="700")
    for i, label in enumerate(candidates):
        accent = i == winner
        fill = CORAL_T if accent else PAPER
        stroke = CORAL if accent else LINE
        sw = 2.0 if accent else 1.2
        s += rrect(col_x[i] - col_w / 2, hy, col_w, 38, 10, fill, stroke, sw)
        s += text(col_x[i], hy + 24, label, 12.5, INK,
                  anchor="middle", weight="800")

    # rows: (criterion, [reg_score, hr_score, pb_score], note)
    # Scores reflect production Argos catalog (670 DataBlocks, May 2026).
    # Pain ranks HR > Reg > P-B by raw frequency. P-B wins on the two
    # criteria that gate first-star success: grain + political will.
    rows = (
        ("Most pain",              (2, 3, 1),
         "recurs every month"),
        ("Most data",              (2, 3, 3),
         "clean dimensions"),
        ("Clearest grain",         (3, 1, 3),
         "one clear row"),
        ("Highest political will", (1, 2, 3),
         "CFO priority"),
    )

    ry = hy + 50
    row_h = 50
    for i, (crit, scores, note) in enumerate(rows):
        y = ry + i * row_h
        # criterion label
        s += rrect(40, y, 200, row_h - 4, 10, PAPER, LINE, 1.0)
        s += text(56, y + 26, crit, 13, INK, weight="700")
        s += text(56, y + 38, note, 10.5, MUTE, italic=True)
        # cells
        for j, score in enumerate(scores):
            accent = j == winner
            fill = CORAL_T if accent else PAPER
            stroke = CORAL if accent else LINE
            sw = 1.6 if accent else 1.0
            s += rrect(col_x[j] - col_w / 2, y, col_w, row_h - 4,
                       10, fill, stroke, sw)
            # 3 dots, filled = score level
            for k in range(3):
                cx = col_x[j] - 18 + k * 18
                cy = y + (row_h - 4) / 2
                filled = k < score
                dot_fill = (CORAL if j == winner else INK) if filled else PAPER
                dot_stroke = CORAL if j == winner else INK
                s += (f'  <circle cx="{cx}" cy="{cy}" r="6" '
                      f'fill="{dot_fill}" stroke="{dot_stroke}" '
                      f'stroke-width="1.6"/>\n')

    # winner badge
    by = ry + 4 * row_h + 4
    s += rrect(col_x[winner] - col_w / 2, by, col_w, 22, 11,
               CORAL, CORAL, 0)
    s += text(col_x[winner], by + 15, "FIRST STAR", 11, CREAM,
              anchor="middle", weight="800", spacing="0.6")

    return s + svg_close()


def g1_scope(lang: str = "en") -> str:
    """build it - the Position-Budget star's boundary: in scope vs out."""
    W, H = 720, 380
    s = svg_open(W, H, "What is in scope for star #1, what is explicitly out")

    s += text(40, 44, "The Position-Budget star - scope boundary",
              15.5, INK, weight="800")
    s += text(40, 64, "every table in the dashed circle ships in star #1; "
              "everything else waits",
              11.5, MUTE, italic=True)

    # in-scope card (left)
    s += rrect(40, 92, 360, 252, 16, PAPER, CORAL, 2.4, dash="6 5")
    s += text(62, 122, "IN SCOPE - star #1", 13, CORAL, weight="800",
              spacing="0.6")
    s += text(62, 138, "ships at the end of fiscal Q3", 11, MUTE, italic=True)

    in_tables = (
        ("NBBPOSN",  "Position master",       "fact + dimension"),
        ("NBRJOBS",  "Job assignment",        "bridge to person"),
        ("PWVEMPL",  "Employee view",         "person dimension"),
        ("PEBEMPL",  "Employee detail",       "supporting attrs"),
        ("FTVORGN",  "Organization",          "org dimension"),
        ("GOVSDAV",  "GL fund detail",        "fund + account"),
        ("calendar", "Date dimension",        "month grain"),
    )
    for i, (name, desc, role) in enumerate(in_tables):
        y = 160 + i * 26
        s += text(62, y, name, 12.5, INK, weight="700", mono=True)
        s += text(160, y, desc, 12, INK)
        s += text(388, y, role, 10.5, CORAL, weight="700",
                  anchor="end", italic=True)

    # out-of-scope card (right) - faded
    s += rrect(420, 92, 260, 252, 16, PAPER, LINE, 1.6, dash="4 4")
    s += text(442, 122, "OUT OF SCOPE", 13, MUTE, weight="800", spacing="0.6")
    s += text(442, 138, "for later stars - not star #1", 11, MUTE,
              italic=True)
    out_tables = (
        ("PHRDEDN",  "Deductions"),
        ("PHREARN",  "Earnings"),
        ("PHRHIST",  "Pay history"),
        ("SFRSTCR",  "Registration"),
        ("SGBSTDN",  "Student general"),
        ("SHRTCKN",  "Course grades"),
        ("TBRACCD",  "AR detail"),
    )
    for i, (name, desc) in enumerate(out_tables):
        y = 160 + i * 26
        s += text(442, y, name, 12.5, MUTE, weight="700", mono=True)
        s += text(540, y, desc, 11.5, MUTE)

    return s + svg_close()


# ===========================================================================
# E1 - The Phantom INNER JOIN: when a WHERE breaks your LEFT JOIN
# ===========================================================================
def e1_left_join(lang: str = "en") -> str:
    """beat 3 - the LEFT JOIN keeps every left row; the unmatched one is
    kept too, padded with NULL."""
    W, H = 720, 508
    s = svg_open(W, H, "How a LEFT JOIN keeps every left-hand row")

    # --- left table: students (the protected table) ---
    s += rrect(40, 44, 296, 150, 14, PAPER, CORAL, 2.5)
    s += text(62, 73, "students", 15, INK, weight="700")
    s += text(62, 91, "left table - kept no matter what", 11, MUTE)
    s += hline(62, 103, 252)
    for i, n in enumerate(("Student 1", "Student 2", "Student 3")):
        s += text(62, 130 + i * 25, n, 13.5, INK)

    # --- right table: sfrstcr (course registration) ---
    s += rrect(384, 44, 296, 150, 14, PAPER, MUTE, 1.6)
    s += text(406, 73, "sfrstcr", 15, INK, weight="700", mono=True)
    s += text(406, 91, "right table - course registration", 11, MUTE)
    s += hline(406, 103, 252)
    s += text(406, 130, "Student 1", 13.5, INK)
    s += pill(620, 126, 92, "CRN 10421", CORAL_T, CORAL, INK, sw=1.6)
    s += text(406, 155, "Student 2", 13.5, INK)
    s += pill(620, 151, 92, "CRN 10580", CORAL_T, CORAL, INK, sw=1.6)
    s += text(406, 180, "Student 3 - no row", 12.5, MUTE, italic=True)

    # --- the join node ---
    s += arrow(188, 194, 322, 232, INK, 2.2, bow=14)
    s += arrow(532, 194, 398, 232, INK, 2.2, bow=14)
    s += rrect(300, 230, 120, 40, 20, CORAL, CORAL, 2)
    s += text(360, 255, "LEFT JOIN", 13.5, CREAM, anchor="middle",
              weight="700", mono=True)
    s += arrow(360, 270, 360, 300, INK, 2.4)

    # --- result of the join ---
    s += rrect(132, 304, 456, 180, 14, PAPER, INK, 2)
    s += text(154, 334, "result of the LEFT JOIN", 14, INK, weight="700")
    s += text(154, 352, "all three students survive", 11, MUTE)
    s += hline(154, 363, 412)
    s += text(176, 384, "STUDENT", 10.5, MUTE, weight="700", spacing="0.6")
    s += text(458, 384, "REGISTRATION", 10.5, MUTE, weight="700",
              spacing="0.6", anchor="middle")
    rows = (("Student 1", "CRN 10421", "ok"),
            ("Student 2", "CRN 10580", "ok"),
            ("Student 3", "NULL", "null"))
    for i, (name, val, kind) in enumerate(rows):
        cy = 408 + i * 30
        s += text(176, cy + 4, name, 13.5, INK)
        if kind == "ok":
            s += pill(458, cy, 96, val, CORAL_T, CORAL, INK, sw=1.6)
        else:
            s += pill(458, cy, 96, val, CREAM, AMBER, AMBER_D, sw=1.6,
                      dash="4 3")

    return s + svg_close()


def e1_three_values(lang: str = "en") -> str:
    """beat 4 - the WHERE keeps only TRUE; it drops UNKNOWN exactly as it
    drops FALSE."""
    W, H = 720, 352
    s = svg_open(W, H, "Why the WHERE drops the rows with NULL")

    # --- banner ---
    s += rrect(40, 34, 640, 58, 12, PAPER, INK, 2)
    s += text(62, 60, "The WHERE keeps a row only when its test is TRUE.",
              14, INK, weight="700")
    s += text(62, 79, "It drops FALSE - and drops UNKNOWN in exactly the "
              "same way.", 11.5, MUTE)

    lanes = (
        ("rsts_code = 'RE'", "TRUE", "kept",
         "the WHERE keeps it", CORAL, CORAL_T),
        ("rsts_code = 'AU'", "FALSE", "dropped",
         "filtered out - expected", MUTE, INK_T),
        ("rsts_code = NULL", "UNKNOWN", "dropped",
         "and here is the bug", AMBER, AMBER_T),
    )
    for i, (expr, verdict, outcome, note, accent, tint) in enumerate(lanes):
        yt = 112 + i * 76
        cy = yt + 28
        # input
        s += rrect(40, yt, 200, 56, 10, PAPER, MUTE, 1.6)
        s += text(140, cy + 4, expr, 13, INK, anchor="middle", mono=True)
        s += arrow(240, cy, 286, cy, INK, 2.2)
        # verdict
        sw = 2.6 if accent is AMBER else 2.0
        s += rrect(288, yt, 140, 56, 10, tint, accent, sw)
        s += text(358, cy + 5, verdict, 15, INK, anchor="middle",
                  weight="800")
        s += arrow(428, cy, 474, cy, INK, 2.2)
        # outcome
        s += rrect(476, yt, 204, 56, 10, tint, accent, sw)
        s += text(578, cy - 4, outcome, 14, INK, anchor="middle",
                  weight="700")
        s += text(578, cy + 14, note, 11, MUTE, anchor="middle")

    return s + svg_close()


def e1_argos(lang: str = "en") -> str:
    """beat 6 - the query Oracle runs is your DataBlock SQL plus the filters
    Argos appends to the WHERE."""
    W, H = 720, 392
    s = svg_open(W, H, "How Argos assembles the final query")

    # --- input A: the DataBlock SQL (what you wrote) ---
    s += rrect(40, 40, 300, 92, 12, PAPER, CORAL, 2.5)
    s += text(60, 67, "DataBlock SQL", 14, INK, weight="700")
    s += text(60, 90, "... LEFT JOIN sfrstcr r ...", 11.5, INK, mono=True)
    s += text(60, 113, "what you wrote and reviewed", 11, MUTE)

    # --- input B: the Argos UI filter (added later) ---
    s += rrect(380, 40, 300, 92, 12, PAPER, MUTE, 1.6)
    s += text(400, 67, "Argos UI filter", 14, INK, weight="700")
    s += text(400, 90, "rsts_code = 'RE'", 11.5, INK, mono=True)
    s += text(400, 113, "added later, from the interface", 11, MUTE)

    # --- the assemble node ---
    s += arrow(190, 132, 322, 156, INK, 2.2, bow=10)
    s += arrow(530, 132, 398, 156, INK, 2.2, bow=10)
    s += rrect(266, 154, 188, 40, 20, CORAL_T, CORAL, 2)
    s += text(360, 179, "Argos assembles it", 13, INK, anchor="middle",
              weight="700")
    s += arrow(360, 194, 360, 222, INK, 2.4)

    # --- the query Oracle actually runs ---
    s += rrect(40, 226, 640, 142, 12, PAPER, INK, 2)
    s += text(62, 253, "The query Oracle actually runs", 14, INK,
              weight="700")
    s += hline(62, 265, 596)
    s += text(62, 290, "FROM spriden s    LEFT JOIN sfrstcr r    ON ...",
              12, INK, mono=True)
    s += rrect(62, 302, 556, 30, 7, AMBER_T, AMBER, 2.2)
    s += text(76, 322, "WHERE r.sfrstcr_rsts_code = 'RE'", 12, AMBER_D,
              mono=True)
    s += text(604, 322, "appended by Argos", 10.5, AMBER_D, anchor="end",
              italic=True)
    s += text(62, 353, "You approved the DataBlock SQL; this WHERE line was "
              "pinned on afterward.", 11, MUTE)

    return s + svg_close()


# ===========================================================================
# A1 - PIDM as the universal person key
# ===========================================================================
def a1_pidm_ring(lang: str = "en") -> str:
    """PIDM is the shared join hub behind Banner person-bearing tables."""
    W, H = 720, 380
    s = svg_open(W, H, "PIDM as the universal join column")

    s += text(40, 44, "PIDM is the universal join column",
              15.5, INK, weight="800")
    s += text(40, 64, "every person-bearing table carries the same person key",
              11.5, MUTE, italic=True)

    hub_x, hub_y = 360, 188
    hub_w = 110

    cards = (
        ("SPRIDEN", "identity + name history", "spriden_pidm",
         270, 86, 360, 140, 360, 133),
        ("SFRSTCR", "course registration", "sfrstcr_pidm",
         500, 161, 500, 188, 415, 188),
        ("SGBSTDN", "general student", "sgbstdn_pidm",
         270, 262, 360, 262, 360, 243),
        ("GOBEACC", "user account", "gobeacc_pidm",
         40, 161, 220, 188, 305, 188),
    )

    # Arrows are drawn first so the table cards and hub sit cleanly on top.
    for _, _, _, _, _, x1, y1, x2, y2 in cards:
        s += arrow(x1, y1, x2, y2, CORAL, 2.0)

    for name, desc, pidm_col, x, y, *_ in cards:
        s += rrect(x, y, 180, 66, 12, PAPER, LINE, 1.4)
        s += text(x + 16, y + 23, name, 13.5, INK, weight="800", mono=True)
        s += text(x + 16, y + 42, desc, 10.5, MUTE)
        s += text(x + 164, y + 58, pidm_col, 10.5, CORAL,
                  anchor="end", weight="700", mono=True)

    s += rrect(hub_x - hub_w / 2, hub_y - hub_w / 2, hub_w, hub_w,
               18, CORAL, CORAL, 0)
    s += text(hub_x, hub_y - 3, "PIDM", 30, CREAM,
              anchor="middle", weight="900", mono=True)
    s += text(hub_x, hub_y + 18, "integer - one per person", 9.5, CREAM,
              anchor="middle", weight="600", italic=True)

    s += hline(40, H - 38, W - 80, color=LINE)
    s += caption(W, H - 18, "one column - four tables - one shared person")
    return s + svg_close()


# ===========================================================================
# A2 - Banner table-name prefixes
# ===========================================================================
def a2_prefix_anatomy(lang: str = "en") -> str:
    """Banner table names split into system area, application, and object."""
    W, H = 720, 420
    s = svg_open(W, H, "Banner table-name prefix anatomy")

    s += text(36, 34, "Banner table names carry three positional clues",
              15.5, INK, weight="800")
    s += text(36, 54,
              "letter 1 = system area, letters 2-3 = application, rest = object",
              11.5, MUTE, italic=True)

    legend_x, legend_y, legend_w, legend_h = 532, 84, 148, 218
    strip_x, strip_y, strip_w, strip_h, gap = 36, 76, 468, 64, 18
    app_fills = {CORAL: CORAL_T, AMBER: AMBER_T, INK: INK_T, MUTE: "#eef1f5"}
    rows = (
        ("SPRIDEN", "S", "PR", "IDEN", CORAL,
         "S = Student | PR = Person record | IDEN = identification"),
        ("SFRSTCR", "S", "FR", "STCR", CORAL,
         "S = Student | FR = Course registration | STCR = student course"),
        ("NBBPOSN", "N", "BB", "POSN", INK,
         "N = Position Control | BB = Budget/base | POSN = position"),
        ("FTVORGN", "F", "TV", "ORGN", AMBER,
         "F = Finance | TV = validation table | ORGN = organization"),
    )

    # Widths leave at least 8px beyond the approximate mono text extents.
    seg_w = (36, 58, 104)
    for i, (name, area, app, obj, color, note) in enumerate(rows):
        y = strip_y + i * (strip_h + gap)
        s += rrect(strip_x, y, strip_w, strip_h, 12, PAPER, LINE, 1.3)
        s += rrect(strip_x + 16, y + 11, seg_w[0], 32, 8,
                   app_fills[color], color, 1.4)
        s += rrect(strip_x + 16 + seg_w[0] + 4, y + 11, seg_w[1], 32, 8,
                   app_fills[color], color, 1.1)
        s += rrect(strip_x + 16 + seg_w[0] + seg_w[1] + 8, y + 11,
                   seg_w[2], 32, 8, PAPER, INK, 1.1)
        s += text(strip_x + 16 + seg_w[0] / 2, y + 34, area,
                  20, color, anchor="middle", weight="900", mono=True)
        s += text(strip_x + 16 + seg_w[0] + 4 + seg_w[1] / 2, y + 34, app,
                  20, color, anchor="middle", weight="900", mono=True)
        s += text(strip_x + 16 + seg_w[0] + seg_w[1] + 8 + seg_w[2] / 2,
                  y + 34, obj, 20, INK, anchor="middle",
                  weight="900", mono=True)
        s += text(strip_x + 236, y + 26, name, 16.5, INK,
                  weight="900", mono=True)
        s += text(strip_x + 16, y + 57, note, 9.0, MUTE,
                  weight="700")

    s += rrect(legend_x, legend_y, legend_w, legend_h, 14, PAPER, INK, 1.6)
    s += text(legend_x + 18, legend_y + 28, "system area",
              12.5, INK, weight="900")
    s += hline(legend_x + 18, legend_y + 40, legend_w - 36)
    legend = (
        ("S", "Student", CORAL),
        ("F", "Finance", AMBER),
        ("N", "Position Control", INK),
        ("G", "General", MUTE),
    )
    for i, (letter, label, color) in enumerate(legend):
        y = legend_y + 65 + i * 36
        s += rrect(legend_x + 18, y - 20, 28, 28, 7,
                   app_fills.get(color, INK_T), color, 1.4)
        s += text(legend_x + 32, y, letter, 16, color,
                  anchor="middle", weight="900", mono=True)
        s += text(legend_x + 56, y - 1, label, 11.5, INK, weight="700")

    s += caption(W, H - 24,
                 "read Banner names left to right: area, application, object")
    return s + svg_close()


# ===========================================================================
# A3 - Validation tables as code translators
# ===========================================================================
def a3_validation_join(lang: str = "en") -> str:
    """A code in a data row joins to its validation-table description."""
    W, H = 720, 340
    s = svg_open(W, H, "Validation table join from SGBSTDN to STVMAJR")

    s += text(36, 34, "Validation tables translate compact codes",
              15.5, INK, weight="800")

    left_x, right_x, card_y = 36, 410, 72
    card_w, card_h = 274, 132
    s += rrect(left_x, card_y, card_w, card_h, 14, PAPER, INK, 1.8)
    s += rrect(right_x, card_y, card_w, card_h, 14, PAPER, INK, 1.8)
    s += text(left_x + 18, card_y + 28, "SGBSTDN",
              14, INK, weight="900", mono=True)
    s += text(right_x + 18, card_y + 28, "STVMAJR",
              14, INK, weight="900", mono=True)
    s += hline(left_x + 18, card_y + 42, card_w - 36)
    s += hline(right_x + 18, card_y + 42, card_w - 36)

    left_cells = (
        (left_x + 18, card_y + 58, 108, "pidm", "38201", PAPER, INK),
        (left_x + 132, card_y + 58, 122, "term_eff", "'202610'", PAPER, INK),
        (left_x + 18, card_y + 94, 138, "majr_code_1", "'BIO'",
         CORAL_T, CORAL),
        (left_x + 164, card_y + 94, 90, "levl_code", "'UG'", PAPER, INK),
    )
    right_cells = (
        (right_x + 18, card_y + 58, 132, "stvmajr_code", "'BIO'",
         CORAL_T, CORAL),
        (right_x + 158, card_y + 58, 98, "desc", "'Biology'", PAPER, INK),
        (right_x + 18, card_y + 94, 176, "valid_major_ind", "'Y'", PAPER, INK),
    )
    for x, y, w, label, value, fill, stroke in left_cells + right_cells:
        s += rrect(x, y, w, 26, 7, fill, stroke, 1.25)
        s += text(x + 8, y + 11, label, 7.5,
                  stroke if stroke == CORAL else MUTE,
                  weight="800", mono=True)
        s += text(x + w - 8, y + 21, value, 10.5, INK,
                  anchor="end", weight="900", mono=True)

    # The join arrow lives entirely in the clean 100px gap between cards.
    arrow_y = card_y + 107
    s += arrow(left_x + card_w + 12, arrow_y, right_x - 12, arrow_y,
               CORAL, 2.8)
    s += rrect(321, arrow_y - 29, 78, 20, 10, CREAM, CORAL, 1.2)
    s += text(360, arrow_y - 15, "JOIN ON code", 9.2, CORAL,
              anchor="middle", weight="900")

    sql_y = 250
    s += rrect(84, sql_y - 24, 552, 38, 10, PAPER, LINE, 1.2)
    s += text(W / 2, sql_y,
              "LEFT JOIN stvmajr ON stvmajr_code = sgbstdn_majr_code_1",
              13, INK, anchor="middle", weight="800", mono=True)
    s += text(W / 2, sql_y + 36,
              "the join translates the code to its description",
              11.5, MUTE, anchor="middle", weight="700", italic=True)

    return s + svg_close()


# ===========================================================================
# A4 - Banner schemas and synonyms
# ===========================================================================
def a4_schema_map(lang: str = "en") -> str:
    """Schema boxes with table chips, one cross-schema join, and a synonym."""
    W, H = 720, 440
    s = svg_open(W, H, "Banner schemas, cross-schema joins, and synonyms")

    s += text(36, 32, "Tables live in schemas; joins can cross them",
              15.5, INK, weight="800")
    s += text(36, 52,
              "the schema prefix names the owner, not a different kind of table",
              11.5, MUTE, italic=True)

    boxes = (
        ("SATURN", 36, 76, 282, 128, CORAL,
         ("SPRIDEN", "SGBSTDN", "SFRSTCR", "SCBCRSE")),
        ("GENERAL", 402, 76, 282, 128, INK,
         ("GOBEACC", "GORADID", "GOREMAL")),
        ("PAYROLL", 36, 236, 198, 96, INK,
         ("PHRHIST", "PEBEMPL")),
        ("FIMSMGR", 262, 236, 198, 96, INK,
         ("FOBAPPD", "FTVORGN")),
        ("TAISMGR", 486, 236, 198, 96, INK,
         ("TBRACCD", "TBBDETC")),
    )
    for name, x, y, w, h, stroke, chips in boxes:
        s += rrect(x, y, w, h, 14, PAPER, stroke, 1.8)
        s += text(x + 16, y + 26, name, 13, CORAL,
                  weight="900", mono=True)
        s += hline(x + 16, y + 38, w - 32)
        chip_w, chip_h = 82, 26
        for i, chip in enumerate(chips):
            row, col = divmod(i, 2)
            if name == "SATURN" and chip == "SPRIDEN":
                row, col = 0, 2
            elif name == "SATURN" and chip == "SGBSTDN":
                row, col = 0, 0
            elif name == "SATURN" and chip == "SFRSTCR":
                row, col = 1, 0
            elif name == "SATURN" and chip == "SCBCRSE":
                row, col = 1, 1
            if name == "SATURN" and chip == "SPRIDEN":
                cx = x + w - chip_w - 16
            else:
                cx = x + 16 + col * 92
            cy = y + 52 + row * 36
            fill = CORAL_T if chip in {"SPRIDEN", "GOBEACC"} else CREAM
            chip_stroke = CORAL if chip in {"SPRIDEN", "GOBEACC"} else LINE
            s += rrect(cx, cy, chip_w, chip_h, 8, fill, chip_stroke, 1.2)
            s += text(cx + chip_w / 2, cy + 17, chip, 10.8, INK,
                      anchor="middle", weight="900", mono=True)

    # Route through the open corridor between the top schema boxes.
    y_join = 140
    s += arrow(326, y_join, 394, y_join, CORAL, 2.2, dashed=True)
    s += rrect(320, y_join - 28, 80, 21, 10, CREAM, CORAL, 1.1)
    s += text(360, y_join - 13, "JOIN PIDM", 9.5, CORAL,
              anchor="middle", weight="900")

    note_x, note_y = 110, 368
    s += rrect(note_x, note_y, 500, 30, 15, PAPER, LINE, 1.2)
    s += text(note_x + 18, note_y + 20,
              "PUBLIC SYNONYM gobeacc -> general.gobeacc",
              11.5, INK, weight="900", mono=True)
    s += text(W / 2, 420,
              "synonyms let you write SELECT * FROM gobeacc without the schema prefix",
              11, MUTE, anchor="middle", weight="700", italic=True)

    return s + svg_close()


# ===========================================================================
# A5 - Effective dating as a row stack
# ===========================================================================
def a5_effective_stack(lang: str = "en") -> str:
    """A single NBRJOBS record appears as dated versions; MAX wins today."""
    W, H = 720, 380
    s = svg_open(W, H, "Effective-dated rows as versions in time")

    s += text(40, 44, "Same person - same record - four versions in time",
              15.5, INK, weight="800")

    x, y0 = 40, 78
    row_w, row_h, gap = 620, 50, 8
    rows = (
        ("2019-08-15", "Adjunct Instructor"),
        ("2021-01-04", "Full-Time Faculty"),
        ("2023-08-22", "Senior Faculty"),
        ("2025-08-18", "Department Chair"),
    )

    for i, (eff_date, label) in enumerate(rows):
        y = y0 + i * (row_h + gap)
        current = i == len(rows) - 1
        fill = CORAL_T if current else PAPER
        stroke = CORAL if current else LINE
        sw = 2.4 if current else 1.2
        main_fill = INK if current else MUTE
        s += rrect(x, y, row_w, row_h, 12, fill, stroke, sw)
        s += text(x + 20, y + 31, "pidm = 47281", 13, main_fill,
                  weight="700", mono=True)
        s += text(x + 166, y + 31, f"eff_date = {eff_date}", 13, main_fill,
                  weight="700", mono=True)
        s += text(x + 386, y + 31, label, 13, main_fill, weight="700")
        if current:
            s += pill(x + row_w - 54, y + row_h / 2, 86, "CURRENT",
                      CORAL, CORAL, CREAM, sw=0, size=11.5, mono=False)

    arrow_x = 676
    s += text(arrow_x, y0 + 70, "MAX(eff_date)", 10, CORAL,
              anchor="middle", weight="800", mono=True)
    s += text(arrow_x, y0 + 86, "<= TODAY", 10, CORAL,
              anchor="middle", weight="800", mono=True)
    s += arrow(arrow_x, y0 + 98, arrow_x, y0 + 3 * (row_h + gap) + 25,
               CORAL, 2.5)

    s += hline(40, H - 38, W - 80, color=LINE)
    s += caption(W, H - 18, "effective dating appends history instead of overwriting it")
    return s + svg_close()


# ===========================================================================
# A7 - Banner TERM codes
# ===========================================================================
def a7_term_anatomy(lang: str = "en") -> str:
    """TERM code split into its format parts and the STVTERM row it maps to."""
    W, H = 720, 380
    s = svg_open(W, H, "Anatomy of Banner term code 202610")

    s += text(40, 31, "Anatomy of term code '202610'",
              15.5, INK, weight="800")
    s += text(40, 52,
              "the code is compact, but STVTERM is the authority",
              11.5, MUTE, italic=True)

    # Text-width audit: large mono 36px uses about 21.6px per character.
    # The 4-digit and 2-digit segment boxes are 96px and 54px wide, leaving
    # at least 8px interior padding around 86.4px and 43.2px of text.
    code_y = 72
    left_x, left_w = 284, 96
    right_x, right_w = left_x + left_w, 54
    s += rrect(left_x, code_y, left_w, 48, 10, CORAL_T, CORAL, 1.8)
    s += rrect(right_x, code_y, right_w, 48, 10, AMBER_T, AMBER, 1.8)
    s += text(left_x - 18, code_y + 35, "'", 36, MUTE,
              weight="800", mono=True)
    s += text(left_x + 8, code_y + 35, "2026", 36, CORAL,
              weight="900", mono=True)
    s += text(right_x + 7, code_y + 35, "10", 36, AMBER_D,
              weight="900", mono=True)
    s += text(right_x + right_w + 6, code_y + 35, "'", 36, MUTE,
              weight="800", mono=True)

    s += text(left_x + left_w / 2, 137, "YYYY",
              10.8, CORAL, anchor="middle", weight="800")
    s += text(left_x + left_w / 2, 152, "academic year anchor",
              10.2, CORAL, anchor="middle", weight="800")
    s += text(right_x + right_w / 2 + 98, 137, "TT - season",
              10.8, AMBER_D, anchor="middle", weight="800")
    s += text(right_x + right_w / 2 + 98, 152,
              "10=Fall at most installations;",
              9.5, AMBER_D, anchor="middle", weight="700", italic=True)
    s += text(right_x + right_w / 2 + 98, 166,
              "verify STVTERM",
              9.5, AMBER_D, anchor="middle", weight="700", italic=True)

    s += arrow(W / 2, 176, W / 2, 197, CORAL, 2.2)
    s += pill(W / 2, 186, 148, "looks up in STVTERM",
              PAPER, CORAL, CORAL, sw=1.4, size=10.5, mono=False)

    row_x, row_y, row_w, row_h = 20, 218, 680, 88
    s += rrect(row_x, row_y, row_w, row_h, 14, PAPER, INK, 1.8)
    s += text(row_x + 18, row_y + 24, "STVTERM row for 202610",
              12.5, INK, weight="900", mono=True)
    s += hline(row_x + 18, row_y + 34, row_w - 36, color=LINE)

    cell_y, cell_h = row_y + 44, 34
    gap = 4
    widths = (113, 92, 125, 120, 116, 82)
    labels = (
        ("STVTERM_CODE", "'202610'", CORAL_T, CORAL, 8.3, 12.0),
        ("STVTERM_DESC", "'Fall 2026'", PAPER, INK, 8.3, 11.6),
        ("STVTERM_START_DATE", "2026-08-24", PAPER, INK, 7.2, 11.4),
        ("STVTERM_END_DATE", "2026-12-15", PAPER, INK, 7.2, 11.4),
        ("STVTERM_ACYR_CODE", "'202627'", AMBER_T, AMBER, 7.2, 11.5),
        ("STVTERM_FA_PROC_YR", "'2627'", AMBER_T, AMBER, 7.0, 11.5),
    )

    cx = row_x + 16
    acyr_center = fa_center = 0
    for i, (label, value, fill, stroke, label_size, value_size) in enumerate(labels):
        cw = widths[i]
        center = cx + cw / 2
        s += rrect(cx, cell_y, cw, cell_h, 7, fill, stroke, 1.15)
        s += text(center, cell_y + 13, label, label_size,
                  stroke if stroke != INK else MUTE,
                  anchor="middle", weight="800", mono=True)
        s += text(center, cell_y + 28, value, value_size, INK,
                  anchor="middle", weight="900", mono=True)
        if i == 4:
            acyr_center = center
            s += text(cx + cw - 10, cell_y + 16, "*", 14, AMBER_D,
                      anchor="middle", weight="900")
        if i == 5:
            fa_center = center
            s += text(cx + cw - 8, cell_y + 29, "*", 14, AMBER_D,
                      anchor="middle", weight="900")
        cx += cw + gap

    foot_x, foot_y, foot_w, foot_h = 180, 320, 360, 42
    s += arrow(acyr_center, cell_y + cell_h + 1, 315, foot_y - 3,
               AMBER, 1.5, bow=18)
    s += arrow(fa_center, cell_y + cell_h + 1, 405, foot_y - 3,
               AMBER, 1.5, bow=10)
    s += rrect(foot_x, foot_y, foot_w, foot_h, 10, AMBER_T, AMBER, 1.4)
    s += text(W / 2, foot_y + 17,
              "* ACYR may use its own format",
              10.2, AMBER_D, anchor="middle", weight="800", italic=True)
    s += text(W / 2, foot_y + 32,
              "FA_PROC_YR is federal FA year",
              10.2, AMBER_D, anchor="middle", weight="800", italic=True)

    return s + svg_close()


def a7_term_sort(lang: str = "en") -> str:
    """Lexicographic term-code order lines up with real-world time order."""
    W, H = 720, 320
    s = svg_open(W, H, "String sorting term codes matches chronological order")

    s += text(40, 31, "String sort equals time sort",
              15.5, INK, weight="800")
    s += text(40, 52,
              "the YYYYTT format makes ordinary ORDER BY line up with time",
              11.5, MUTE, italic=True)

    xs = (105, 255, 405, 555)
    codes = ("'202510'", "'202520'", "'202530'", "'202610'")

    s += text(40, 83, "STRING SORT (ORDER BY term_code)",
              11, INK, weight="900", spacing="0.6")
    s += hline(80, 110, 560, color=LINE, sw=1.6)
    for x, code in zip(xs, codes):
        s += pill(x, 110, 96, code, PAPER, CORAL, CORAL,
                  sw=1.5, size=12, mono=True)

    for x in xs:
        s += arrow(x, 128, x, 180, CORAL, 1.8)

    s += rrect(132, 148, 456, 32, 16, CORAL_T, CORAL, 1.5)
    s += text(W / 2, 168,
              "Lexicographic = chronological. The format does the work.",
              12.2, CORAL, anchor="middle", weight="900")

    axis_y = 222
    s += hline(80, axis_y, 560, color=INK, sw=2.0)
    dates = (
        ("Aug 2025", "Fall 25"),
        ("Jan 2026", "Spring 26"),
        ("Jun 2026", "Summer 26"),
        ("Aug 2026", "Fall 26"),
    )
    for x, (month, term) in zip(xs, dates):
        s += rrect(x - 5, axis_y - 5, 10, 10, 5, CORAL, CORAL, 0)
        s += text(x, axis_y + 28, month, 10.5, INK,
                  anchor="middle", weight="800")
        s += text(x, axis_y + 45, term, 10.5, MUTE,
                  anchor="middle", weight="700")

    s += text(W / 2, 296, "CHRONOLOGICAL ORDER (real-world time)",
              11, INK, anchor="middle", weight="900", spacing="0.6")

    return s + svg_close()


# ===========================================================================
# A6 - Argos report anatomy
# ===========================================================================
def a6_anatomy(lang: str = "en") -> str:
    """Argos report layers: parameters, report layout, and DataBlock SQL."""
    W, H = 720, 460
    s = svg_open(W, H, "Argos report anatomy")

    s += text(36, 32, "Argos report, x-rayed into three layers",
              15.5, INK, weight="800")

    x, w = 44, 632
    param_y, param_h = 60, 86
    report_y, report_h = 190, 82
    data_y, data_h = 320, 104

    # Arrows are drawn in the open gaps first, then layer cards sit on top.
    s += arrow(26, param_y + param_h / 2, 26, data_y + data_h / 2,
               CORAL, 2.0)
    s += arrow(694, param_y + param_h / 2, 694, data_y + data_h / 2,
               CORAL, 2.0)
    s += rrect(204, 154, 312, 22, 11, CREAM, CORAL, 1.0)
    s += text(360, 169, "parameter values flow down into the SQL",
              10, CORAL, anchor="middle", weight="800")
    s += arrow(236, data_y - 12, 236, report_y + report_h + 10,
               INK, 2.0, bow=-18)
    s += arrow(484, data_y - 12, 484, report_y + report_h + 10,
               INK, 2.0, bow=18)
    s += rrect(260, 286, 200, 22, 11, CREAM, INK, 1.0)
    s += text(360, 301, "rows flow up into the layout",
              10, INK, anchor="middle", weight="800")

    s += rrect(x, param_y, w, param_h, 14, PAPER, CORAL, 1.8)
    s += text(x + 18, param_y + 27, "PARAMETERS",
              13, CORAL, weight="900", mono=True)
    widgets = (
        (128, "v", ":main_DD_term_code", "dropdown"),
        (318, "|", ":main_EB_subj_code", "edit-box"),
        (508, "[]", ":main_DT_as_of", "date-picker"),
    )
    for cx, icon, label, kind in widgets:
        s += rrect(cx, param_y + 38, 140, 30, 8, CORAL_T, CORAL, 1.2)
        s += rrect(cx + 10, param_y + 45, 22, 16, 4, PAPER, CORAL, 1.0)
        s += text(cx + 21, param_y + 57, icon, 9, CORAL,
                  anchor="middle", weight="900", mono=True)
        s += text(cx + 40, param_y + 52, label, 8.8, INK,
                  weight="800", mono=True)
        s += text(cx + 40, param_y + 64, kind, 8.4, MUTE, weight="700")

    s += rrect(x, report_y, w, report_h, 14, PAPER, INK, 1.8)
    s += text(x + 18, report_y + 27, "REPORT",
              13, INK, weight="900", mono=True)
    col_x, col_y = x + 140, report_y + 25
    cols = (("CRN", 48), ("Subject", 78), ("Course#", 78),
            ("Student ID", 96), ("Student Name", 126))
    for label, cw in cols:
        s += rrect(col_x, col_y, cw, 26, 5, CREAM, LINE, 1.0)
        s += text(col_x + cw / 2, col_y + 17, label, 9.2, INK,
                  anchor="middle", weight="800")
        col_x += cw + 4
    s += text(W / 2, report_y + 66, "PDF / CSV / Excel export",
              10.5, MUTE, anchor="middle", weight="800")

    s += rrect(x, data_y, w, data_h, 14, PAPER, CORAL, 1.8)
    s += text(x + 18, data_y + 27, "DATABLOCK",
              13, CORAL, weight="900", mono=True)
    sql = (
        "SELECT r.sfrstcr_crn, s.spriden_id, ...",
        "FROM sfrstcr r JOIN spriden s",
        "  ON s.spriden_pidm = r.sfrstcr_pidm",
        "WHERE r.sfrstcr_term_code = :main_DD_term_code;",
    )
    for i, line in enumerate(sql):
        s += text(x + 38, data_y + 50 + i * 16, line,
                  10.8, INK, weight="800", mono=True)

    return s + svg_close()


# ===========================================================================
# B1 - Join every PIDM-bearing source through SPRIDEN
# ===========================================================================
def b1_join_pattern(lang: str = "en") -> str:
    """Three source PIDMs converge on the canonical SPRIDEN identity row."""
    W, H = 720, 380
    s = svg_open(W, H, "Join PIDM-bearing sources through SPRIDEN")

    def table_card(x, y, w, title, rows, accent_rows=(), border=INK):
        card_h = 36 + len(rows) * 16
        s2 = rrect(x, y, w, card_h, 12, PAPER, border, 1.8)
        s2 += text(x + 14, y + 23, title, 12.2,
                   border if border != INK else INK, weight="900", mono=True)
        s2 += hline(x + 12, y + 32, w - 24)
        for i, row in enumerate(rows):
            ry = y + 49 + i * 16
            if i in accent_rows:
                s2 += rrect(x + 13, ry - 12, w - 26, 17, 5,
                            CORAL_T, CORAL, 1.0)
            s2 += text(x + 23, ry, row, 9.8,
                       CORAL if i in accent_rows else INK,
                       weight="800" if i in accent_rows else "600",
                       mono=True)
        return s2

    left_x, left_w = 42, 190
    src = [
        ("SFRSTCR", 52, ("pidm", "term_code", "crn")),
        ("PHRHIST", 152, ("pidm", "year", "gross")),
        ("GOBEACC", 252, ("pidm", "userid", "status")),
    ]
    for name, y, rows in src:
        s += table_card(left_x, y, left_w, name, rows, (0,))

    right_x, right_y, right_w = 498, 62, 180
    spr_rows = ("pidm", "id", "last_name", "first_name",
                "change_ind", "entity_ind")
    s += table_card(right_x, right_y, right_w, "SPRIDEN", spr_rows,
                    (0,), CORAL)

    source_pidm = [(left_x + left_w, y + 49) for _, y, _ in src]
    target = (right_x, right_y + 49)
    for (x1, y1), bow in zip(source_pidm, (-10, 8, 26)):
        s += arrow(x1 + 4, y1 - 4, target[0] - 5, target[1] - 4,
                   CORAL, 2.2, bow=bow)

    labels = (
        (252, 58, "ON source_pidm = spriden_pidm",
         "AND change_ind IS NULL AND entity_ind = 'P'"),
        (252, 202, "ON source_pidm = spriden_pidm",
         "AND change_ind IS NULL AND entity_ind = 'P'"),
        (252, 298, "ON source_pidm = spriden_pidm",
         "AND change_ind IS NULL AND entity_ind = 'P'"),
    )
    for x, y, line1, line2 in labels:
        s += text(x, y, line1, 7.6, CORAL, weight="800", mono=True)
        s += text(x, y + 12, line2, 7.6, CORAL, weight="800", mono=True)

    s += text(W / 2, 362,
              "ON pidm = pidm AND change_ind IS NULL AND entity_ind = 'P' - three conditions, every time.",
              11.2, AMBER_D, anchor="middle", weight="800", italic=True)
    return s + svg_close()


# ===========================================================================
# B2 - Compound join on term_code and CRN
# ===========================================================================
def b2_compound_join(lang: str = "en") -> str:
    """SFRSTCR joins to SSBSECT only through the term + CRN pair."""
    W, H = 720, 380
    s = svg_open(W, H, "Compound join: term code plus CRN")

    def table_card(x, y, w, title, rows, accent_rows):
        s2 = rrect(x, y, w, 166, 14, PAPER, INK, 1.8)
        s2 += text(x + 16, y + 27, title, 14, INK,
                   weight="900", mono=True)
        s2 += hline(x + 16, y + 40, w - 32)
        centers = {}
        for i, row in enumerate(rows):
            ry = y + 70 + i * 26
            if i in accent_rows:
                s2 += rrect(x + 16, ry - 17, w - 32, 22, 6,
                            CORAL_T, CORAL, 1.1)
            color = CORAL if i in accent_rows else INK
            s2 += text(x + 28, ry, row, 12, color,
                       weight="850" if i in accent_rows else "600",
                       mono=True)
            centers[row] = (x, x + w, ry - 6)
        return s2, centers

    left, lcenters = table_card(
        48, 48, 250, "SFRSTCR",
        ("pidm", "term_code", "crn", "credit_hr"),
        (1, 2),
    )
    right, rcenters = table_card(
        422, 48, 250, "SSBSECT",
        ("term_code", "crn", "subj_code", "crse_numb"),
        (0, 1),
    )
    s += left + right

    s += arrow(lcenters["term_code"][1] + 6, lcenters["term_code"][2],
               rcenters["term_code"][0] - 6, rcenters["term_code"][2],
               CORAL, 2.4)
    s += arrow(lcenters["crn"][1] + 6, lcenters["crn"][2],
               rcenters["crn"][0] - 6, rcenters["crn"][2],
               CORAL, 2.4)

    s += rrect(70, 238, 580, 58, 10, PAPER, LINE, 1.2)
    s += text(W / 2, 263,
              "ON sect.ssbsect_term_code = r.sfrstcr_term_code",
              11.2, INK, anchor="middle", weight="800", mono=True)
    s += text(W / 2, 283,
              "AND sect.ssbsect_crn       = r.sfrstcr_crn",
              11.2, INK, anchor="middle", weight="800", mono=True)

    s += text(W / 2, 338,
              "CRN alone is NOT global - it is reused across terms. Both conditions are required.",
              11.2, AMBER_D, anchor="middle", weight="850", italic=True)
    return s + svg_close()


# ===========================================================================
# B4 - Two aliases for two SPRIDEN joins
# ===========================================================================
def b4_two_aliases(lang: str = "en") -> str:
    """Student and advisor PIDMs each get their own SPRIDEN alias."""
    W, H = 720, 380
    s = svg_open(W, H, "Two SPRIDEN aliases from one intermediate table")

    def card(x, y, w, title, rows, border, accents):
        h = 68 + len(rows) * 22
        s2 = rrect(x, y, w, h, 12, PAPER, border, 1.9)
        s2 += text(x + 14, y + 25, title, 12.5, border,
                   weight="900", mono=True)
        s2 += hline(x + 12, y + 36, w - 24)
        centers = {}
        for i, (label, color) in enumerate(rows):
            ry = y + 60 + i * 22
            if color:
                fill = CORAL_T if color == CORAL else AMBER_T
                txt = CORAL if color == CORAL else AMBER_D
                s2 += rrect(x + 12, ry - 16, w - 24, 21, 6,
                            fill, color, 1.1)
            else:
                txt = INK
            s2 += text(x + 22, ry, label, 10.2, txt,
                       weight="850" if color else "600", mono=True)
            centers[label] = (x, x + w, ry - 6)
        return s2, centers

    left, lc = card(36, 92, 180, "SPRIDEN  s", (
        ("pidm", CORAL), ("last_name", None), ("first_name", None),
    ), CORAL, ())
    center, cc = card(260, 64, 200, "SGRADVR", (
        ("sgradvr_pidm", CORAL),
        ("sgradvr_advr_pidm", AMBER),
        ("sgradvr_term_code_eff", None),
        ("sgradvr_prim_ind", None),
    ), INK, ())
    right, rc = card(504, 92, 180, "SPRIDEN  ai", (
        ("pidm", AMBER), ("last_name", None), ("first_name", None),
    ), AMBER, ())
    s += left + center + right

    s += text(126, 244, "alias = student", 10.5, CORAL,
              anchor="middle", weight="800", italic=True)
    s += text(594, 244, "alias = advisor identity", 10.5, AMBER_D,
              anchor="middle", weight="800", italic=True)

    s += arrow(cc["sgradvr_pidm"][0] - 6, cc["sgradvr_pidm"][2],
               lc["pidm"][1] + 6, lc["pidm"][2],
               CORAL, 2.4)
    s += arrow(cc["sgradvr_advr_pidm"][1] + 6,
               cc["sgradvr_advr_pidm"][2],
               rc["pidm"][0] - 6, rc["pidm"][2],
               AMBER, 2.4)

    s += text(W / 2, 336,
              "Two SPRIDEN joins, two aliases, same 3-condition ON clause on each.",
              12, MUTE, anchor="middle", weight="800", italic=True)
    return s + svg_close()


# ===========================================================================
# B5 - Security assignments route through GOBEACC
# ===========================================================================
def b5_security_chain(lang: str = "en") -> str:
    """Current class membership (GURUCLS) routes to PIDM through GOBEACC."""
    W, H = 720, 360
    s = svg_open(W, H, "Security joins route through GOBEACC")

    def chain_card(x, y, w, title, rows, highlights, border=INK):
        h = 70 + len(rows) * 22
        s2 = rrect(x, y, w, h, 12, PAPER, border, 1.8)
        s2 += text(x + 13, y + 25, title, 12.5,
                   border if border != INK else INK,
                   weight="900", mono=True)
        s2 += hline(x + 12, y + 36, w - 24)
        centers = {}
        for i, row in enumerate(rows):
            ry = y + 60 + i * 22
            color = highlights.get(row)
            if color:
                fill = CORAL_T if color == CORAL else AMBER_T
                txt = CORAL if color == CORAL else AMBER_D
                s2 += rrect(x + 12, ry - 16, w - 24, 21, 6,
                            fill, color, 1.0)
            else:
                txt = INK
            s2 += text(x + 22, ry, row, 10.4, txt,
                       weight="850" if color else "600", mono=True)
            centers[row] = (x, x + w, ry - 6)
        return s2, centers

    y = 84
    gura, gu = chain_card(32, y, 176, "GURUCLS",
                          ("userid", "class_code", "activity_date"),
                          {"userid": CORAL})
    gobe, go = chain_card(272, y, 176, "GOBEACC",
                          ("username", "pidm"),
                          {"username": CORAL, "pidm": AMBER})
    spr, sp = chain_card(512, y, 176, "SPRIDEN",
                         ("pidm", "id", "last_name", "first_name",
                          "change_ind", "entity_ind"),
                         {"pidm": AMBER}, AMBER)
    s += gura + gobe + spr

    s += arrow(gu["userid"][1] + 6, gu["userid"][2],
               go["username"][0] - 6, go["username"][2],
               CORAL, 2.4)
    s += arrow(go["pidm"][1] + 6, go["pidm"][2],
               sp["pidm"][0] - 6, sp["pidm"][2],
               AMBER, 2.4)
    s += text(240, 113, "= username", 9.0, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(480, 118, "ON pidm", 8.2, AMBER_D,
              anchor="middle", weight="900", mono=True)
    s += text(480, 130, "+ 3-cond", 8.2, AMBER_D,
              anchor="middle", weight="900", mono=True)

    s += text(360, 232,
              "GOBEACC has no status column:",
              10.2, AMBER_D, anchor="middle", weight="850", italic=True)
    s += text(360, 248,
              "employment is in PEBEMPL, Banner login in GURLOGN",
              10.2, AMBER_D, anchor="middle", weight="800", italic=True)

    s += text(W / 2, 328,
              "GURUCLS holds today's members; GURACLS is only its change log.",
              11.6, MUTE, anchor="middle", weight="850", italic=True)
    return s + svg_close()


# ===========================================================================
# B6 - Catalog rows versus section offerings
# ===========================================================================
def b6_catalog_section(lang: str = "en") -> str:
    """One SCBCRSE catalog row can back many SSBSECT section rows."""
    W, H = 720, 440
    s = svg_open(W, H, "Catalog entry versus section offerings")

    s += text(58, 58, "SCBCRSE - the catalog entry (the WORK)",
              13, CORAL, weight="900")
    s += text(430, 52, "SSBSECT - sections",
              12.2, INK, weight="900")
    s += text(430, 68, "(the BORROWABLE COPIES)",
              10.4, INK, weight="900")

    left_x, left_y, left_w = 36, 82, 302
    s += rrect(left_x, left_y, left_w, 202, 14, PAPER, CORAL, 2.0)
    s += text(left_x + 18, left_y + 30, "SCBCRSE row", 12.5,
              CORAL, weight="900", mono=True)
    s += hline(left_x + 16, left_y + 42, left_w - 32)
    catalog_rows = (
        ("subj_code = 'ENGL'", CORAL),
        ("crse_numb = '201'", CORAL),
        ("eff_term = '202110'", None),
        ("title = 'Introduction to", None),
        ("        British Literature'", None),
        ("credit_hr = 3", None),
    )
    catalog_centers = []
    for i, (label, color) in enumerate(catalog_rows):
        ry = left_y + 68 + i * 20
        if color:
            s += rrect(left_x + 16, ry - 15, left_w - 32, 20, 6,
                       CORAL_T, CORAL, 1.0)
            catalog_centers.append(ry - 5)
        s += text(left_x + 26, ry, label, 9.8,
                  CORAL if color else INK,
                  weight="850" if color else "600", mono=True)
    catalog_target_y = sum(catalog_centers) / len(catalog_centers)

    def section_card(x, y, term, crn, instructor):
        w, h = 250, 76
        s2 = rrect(x, y, w, h, 11, PAPER, INK, 1.5)
        s2 += text(x + 14, y + 21, f"term={term}  crn={crn}",
                   9.4, INK, weight="800", mono=True)
        s2 += rrect(x + 14, y + 30, w - 28, 20, 5,
                    CORAL_T, CORAL, 1.0)
        pair_y = y + 44
        s2 += text(x + 24, pair_y, "subj='ENGL'   crse='201'",
                   9.2, CORAL, weight="850", mono=True)
        s2 += text(x + 14, y + 66,
                   f"seq=001  instructor={instructor}",
                   9.0, MUTE, weight="700", mono=True)
        return s2, (x, pair_y - 5)

    starts = []
    for y, term, crn, instr in (
        (82, "202110", "12345", "Smith"),
        (176, "202210", "34567", "Jones"),
        (270, "202310", "56789", "Chen"),
    ):
        card_svg, start = section_card(430, y, term, crn, instr)
        s += card_svg
        starts.append(start)

    for x, y in starts:
        s += arrow(x - 6, y, left_x + left_w + 6, catalog_target_y,
                   CORAL, 2.2, bow=0)

    s += text(W / 2, 402,
              "One catalog entry, many sections; students enroll in sections, not in the catalog.",
              11.8, MUTE, anchor="middle", weight="800", italic=True)
    return s + svg_close()


# ===========================================================================
# B3 - The MAX(eff_date) correlated-subquery pattern
# ===========================================================================
def b3_max_subquery(lang: str = "en") -> str:
    """Two passes over an effective-dated table: MAX date, then join back."""
    W, H = 720, 510
    s = svg_open(W, H, "The MAX effective-date subquery pattern")

    s += text(40, 40, "The MAX(eff_date) pattern has two passes",
              15.5, INK, weight="800")

    # --- inner query panel ---
    s += rrect(40, 60, 640, 160, 14, PAPER, INK, 1.8)
    s += text(62, 88, "inner: one row per PIDM with the latest date",
              14, INK, weight="800")
    s += text(62, 110,
              "SELECT pidm, MAX(eff_date) FROM nbrjobs GROUP BY pidm",
              11.5, CORAL, weight="700", mono=True)
    s += hline(62, 122, 596)
    s += text(196, 146, "pidm", 10.5, MUTE, weight="700", mono=True)
    s += text(336, 146, "max_eff_date", 10.5, MUTE, weight="700", mono=True)
    inner_rows = (("47281", "2025-08-18"),
                  ("51002", "2024-03-11"),
                  ("62144", "2025-08-18"))
    for i, (pidm, dt) in enumerate(inner_rows):
        y = 168 + i * 20
        s += text(196, y, pidm, 12.5, INK, mono=True)
        s += text(336, y, dt, 12.5, INK, mono=True)

    # --- join node between panels ---
    s += arrow(360, 220, 360, 234, CORAL, 2.5)
    s += pill(360, 250, 238, "JOIN ON pidm AND eff_date",
              CORAL, CORAL, CREAM, sw=0, size=12, mono=True)
    s += arrow(360, 266, 360, 294, CORAL, 2.5)

    # --- outer query panel ---
    s += rrect(40, 294, 640, 144, 14, PAPER, INK, 1.8)
    s += text(62, 322, "outer: the full current NBRJOBS row",
              14, INK, weight="800")
    s += hline(62, 336, 596)
    headers = (("pidm", 76), ("eff_date", 170), ("job_title", 300),
               ("salary_grade", 500))
    for label, hx in headers:
        s += text(hx, 358, label, 10.5, MUTE, weight="700", mono=True)
    outer_rows = (
        ("47281", "2025-08-18", "Department Chair", "F12"),
        ("51002", "2024-03-11", "Payroll Analyst", "S08"),
        ("62144", "2025-08-18", "Financial Aid Lead", "S10"),
    )
    for i, (pidm, dt, title, grade) in enumerate(outer_rows):
        y = 382 + i * 22
        s += text(76, y, pidm, 12.5, INK, mono=True)
        s += text(170, y, dt, 12.5, INK, mono=True)
        s += pill(270, y - 4, 32, "OK", CORAL_T, CORAL, CORAL,
                  sw=1.4, size=10.5, mono=True)
        s += text(300, y, title, 12.5, INK)
        s += text(500, y, grade, 12.5, INK, mono=True)

    s += hline(40, H - 26, W - 80, color=LINE)
    s += caption(W, H - 10, "two passes - same table - one correct row each")
    return s + svg_close()


# ===========================================================================
# C1 - Common SQL dialect idioms translated into Oracle
# ===========================================================================
def c1_dialect_table(lang: str = "en") -> str:
    """Two-column table of common generic SQL idioms and Oracle equivalents."""
    W, H = 720, 400
    s = svg_open(W, H, "Oracle equivalents for common SQL idioms")

    x, y = 42, 42
    table_w = 636
    header_h, row_h = 34, 32
    col_w = table_w / 2
    rows = (
        ("NOW()", "SYSDATE"),
        ("ISNULL(a,b)", "NVL(a,b)"),
        ("+ (string concat)", "||"),
        ("TOP 10", "WHERE ROWNUM <= 10"),
        ("GETDATE()", "SYSDATE"),
        ("LEN(s)", "LENGTH(s)"),
        ("CONVERT(t, expr)", "TO_CHAR / TO_NUMBER / TO_DATE"),
        ("SELECT 1 (no FROM)", "SELECT 1 FROM dual"),
    )

    # Text-width audit at 10.4px mono: longest cell is 29 chars ~= 181px.
    # Each column is 318px wide, leaving far more than 8px side padding.
    s += rrect(x, y, table_w, header_h + len(rows) * row_h,
               12, PAPER, LINE, 1.4)
    headers = ("Generic SQL / Other Dialect", "Oracle Equivalent")
    for i, label in enumerate(headers):
        cx = x + i * col_w
        s += rrect(cx, y, col_w, header_h, 0, INK, INK, 0)
        s += text(cx + col_w / 2, y + 22, label, 12.2, PAPER,
                  anchor="middle", weight="900")

    for r, (left, right) in enumerate(rows):
        ry = y + header_h + r * row_h
        base = PAPER if r % 2 == 0 else CREAM
        s += rrect(x, ry, col_w, row_h, 0, base, LINE, 0.8)
        s += rrect(x + col_w, ry, col_w, row_h, 0, CORAL_T, CORAL, 0.8)
        s += text(x + 14, ry + 21, left, 10.4, INK,
                  weight="750", mono=True)
        s += text(x + col_w + 14, ry + 21, right, 10.4, CORAL,
                  weight="850", mono=True)

    s += text(W / 2, 372,
              "Most Oracle migrations start with these mechanical substitutions.",
              11.2, MUTE, anchor="middle", weight="700", italic=True)
    return s + svg_close()


# ===========================================================================
# C2 - SQL Server idioms translated into Oracle
# ===========================================================================
def c2_translation_table(lang: str = "en") -> str:
    """Three-column SQL Server to Oracle translation table."""
    W, H = 720, 460
    s = svg_open(W, H, "SQL Server to Oracle translation table")

    x, y = 24, 34
    cols = (150, 246, 276)
    header_h, row_h = 32, 32
    rows = (
        ("Date/Time", "current date/time", "GETDATE()", "SYSDATE"),
        ("Date/Time", "add months", "DATEADD(month, n, d)",
         "ADD_MONTHS(d, n)"),
        ("Date/Time", "year part", "DATEPART(year, d)",
         "EXTRACT(YEAR FROM d)"),
        ("NULL handling", "null replacement", "ISNULL(a, b)",
         "NVL(a, b)"),
        ("String ops", "concat", "a + b", "a || b"),
        ("String ops", "length", "LEN(s)", "LENGTH(s)"),
        ("String ops", "find substring", "CHARINDEX(needle, hay)",
         "INSTR(hay, needle)"),
        ("Limiting", "top N rows", "SELECT TOP 10 *",
         "WHERE ROWNUM <= 10"),
        ("Conversion", "cast to string", "CONVERT(varchar, d, 23)",
         "TO_CHAR(d, 'YYYY-MM-DD')"),
        ("Identifiers", "quoted name", "[Square Brackets]",
         '"Double Quotes"'),
    )
    table_w = sum(cols)

    # Text-width audit at 9.0px mono: longest cell is 24 chars ~= 130px.
    # SQL Server and Oracle columns are 246px/276px wide with 12px padding.
    s += rrect(x, y, table_w, header_h + len(rows) * row_h,
               12, PAPER, LINE, 1.4)
    headers = ("Category", "SQL Server", "Oracle")
    hx = x
    for i, label in enumerate(headers):
        s += rrect(hx, y, cols[i], header_h, 0, INK, INK, 0)
        s += text(hx + cols[i] / 2, y + 21, label, 11.8, PAPER,
                  anchor="middle", weight="900")
        hx += cols[i]

    category_fill = {
        "Date/Time": CREAM,
        "NULL handling": PAPER,
        "String ops": CREAM,
        "Limiting": PAPER,
        "Conversion": CREAM,
        "Identifiers": PAPER,
    }
    for r, (category, label, sql_server, oracle) in enumerate(rows):
        ry = y + header_h + r * row_h
        base = category_fill[category]
        cx = x
        s += rrect(cx, ry, cols[0], row_h, 0, base, LINE, 0.8)
        s += text(cx + 12, ry + 20, label, 9.0, INK,
                  weight="760", mono=True)
        cx += cols[0]
        s += rrect(cx, ry, cols[1], row_h, 0, base, LINE, 0.8)
        s += text(cx + 12, ry + 20, sql_server, 9.0, INK,
                  weight="760", mono=True)
        cx += cols[1]
        s += rrect(cx, ry, cols[2], row_h, 0, CORAL_T, CORAL, 0.8)
        s += text(cx + 12, ry + 20, oracle, 9.0, CORAL,
                  weight="850", mono=True)

    foot_y = 424
    s += rrect(42, foot_y, W - 84, 26, 9, AMBER_T, AMBER, 1.4)
    s += text(W / 2, foot_y + 18,
              "Most are mechanical - see C3 for semantic-difference gotchas.",
              10.2, AMBER_D, anchor="middle", weight="850", italic=True)
    return s + svg_close()


# ===========================================================================
# C3 - Oracle to PostgreSQL migration substitutions and semantic traps
# ===========================================================================
def c3_migration_table(lang: str = "en") -> str:
    """Oracle to PostgreSQL, as Argos runs it: loud breaks (an error) vs quiet ones (no error, different values)."""
    W, H = 720, 440
    s = svg_open(W, H, "Oracle to PostgreSQL migration table")

    x, y = 38, 34
    cols = (222, 268, 154)
    header_h, row_h = 32, 34
    rows = (
        ("NVL(a, b)", "COALESCE(a, b)", "error - easy", INK),
        ("DECODE(x, a, b, c)", "CASE WHEN ... END", "error - easy", INK),
        ("SYSDATE", "CAST(NOW() AS timestamp)", "error - easy", INK),
        ("WHERE ROWNUM <= n", "LIMIT n", "error - easy", INK),
        ("FROM DUAL", "(remove it)", "error - easy", INK),
        ("(+) outer join", "LEFT JOIN ... ON", "error - rewrite", INK),
        ("'A' || NULL = 'A'", "'A' || NULL = NULL", "no error - audit", AMBER),
        ("7 / 2 = 3.5", "7 / 2 = 3", "no error - audit", AMBER),
    )
    table_w = sum(cols)

    # Text-width audit at 9.8px mono: longest data cell is 22 chars ~= 130px.
    # The smallest text column is 222px; badges are 132px in a 154px column.
    s += rrect(x, y, table_w, header_h + len(rows) * row_h,
               12, PAPER, LINE, 1.4)
    headers = ("Oracle", "PostgreSQL", "When it breaks")
    hx = x
    for i, label in enumerate(headers):
        s += rrect(hx, y, cols[i], header_h, 0, INK, INK, 0)
        s += text(hx + cols[i] / 2, y + 21, label, 12, PAPER,
                  anchor="middle", weight="900")
        hx += cols[i]

    for r, (oracle, postgres, badge, badge_color) in enumerate(rows):
        ry = y + header_h + r * row_h
        base = PAPER if r % 2 == 0 else CREAM
        s += rrect(x, ry, cols[0], row_h, 0, base, LINE, 0.8)
        s += rrect(x + cols[0], ry, cols[1], row_h, 0, base, LINE, 0.8)
        s += rrect(x + cols[0] + cols[1], ry, cols[2], row_h,
                   0, base, LINE, 0.8)
        s += text(x + 12, ry + 22, oracle, 9.8, INK,
                  weight="770", mono=True)
        s += text(x + cols[0] + 12, ry + 22, postgres, 9.8, INK,
                  weight="770", mono=True)
        badge_x = x + cols[0] + cols[1] + 11
        badge_w = 132
        badge_fill = INK if badge_color == INK else AMBER_T
        badge_text = PAPER if badge_color == INK else AMBER_D
        s += rrect(badge_x, ry + 7, badge_w, 20, 10,
                   badge_fill, badge_color, 1.2)
        s += text(badge_x + badge_w / 2, ry + 21, badge, 8.6,
                  badge_text, anchor="middle", weight="900", mono=True)

    note_y = 386
    s += rrect(42, note_y, W - 84, 38, 10, AMBER_T, AMBER, 1.5)
    s += text(W / 2, note_y + 17,
              "The loud rows stop with an error: cheap to find, cheap to fix.",
              10.0, AMBER_D, anchor="middle", weight="850", italic=True)
    s += text(W / 2, note_y + 32,
              "The quiet rows run and return other values: find them first.",
              10.0, AMBER_D, anchor="middle", weight="850", italic=True)
    return s + svg_close()


# ===========================================================================
# C4 - Legacy Oracle (+) joins translated to ANSI JOINs
# ===========================================================================
def c4_join_translation(lang: str = "en") -> str:
    """Panel-arrow-panel comparison for legacy Oracle outer join syntax."""
    W, H = 720, 380
    s = svg_open(W, H, "Legacy (+) to ANSI JOIN translation")

    s += rrect(40, 28, W - 80, 38, 12, INK, INK, 0)
    s += text(W / 2, 52, "Legacy (+) -> ANSI JOIN translation",
              14.0, PAPER, anchor="middle", weight="900")

    rows = (
        ("LEFT JOIN", "WHERE a.x = b.x(+)", "LEFT JOIN b ON b.x = a.x"),
        ("RIGHT JOIN", "WHERE a.x(+) = b.x", "RIGHT JOIN b ON a.x = b.x"),
        ("FULL OUTER JOIN", "WHERE a.x(+) = b.x(+)",
         "FULL OUTER JOIN b ON a.x = b.x"),
    )
    left_x, left_w = 42, 260
    right_x, right_w = 398, 280
    row_h = 58

    # Text-width audit at 10.6px mono: longest panel text is 31 chars
    # ~= 197px, which fits inside the 260px and 280px panels with padding.
    for i, (label, legacy, ansi) in enumerate(rows):
        ry = 88 + i * 80
        cy = ry + row_h / 2
        s += text(left_x, ry - 9, label, 10.2, INK,
                  weight="900", spacing="0.5")
        s += rrect(left_x, ry, left_w, row_h, 10, AMBER_T, AMBER, 1.8)
        s += text(left_x + 16, ry + 36, legacy, 10.6, AMBER_D,
                  weight="850", mono=True)
        s += arrow(left_x + left_w + 18, cy, right_x - 24, cy,
                   CORAL, 2.8)
        s += text((left_x + left_w + right_x) / 2, cy - 11, "=",
                  11.0, CORAL, anchor="middle", weight="900", mono=True)
        s += rrect(right_x, ry, right_w, row_h, 10, CORAL, CORAL, 0)
        s += text(right_x + 16, ry + 36, ansi, 10.6, PAPER,
                  weight="850", mono=True)

    note_y = 326
    s += rrect(42, note_y, W - 84, 36, 10, AMBER_T, AMBER, 1.5)
    s += text(W / 2, note_y + 16,
              "Filter conditions on the OUTER side must move INTO the ON clause.",
              10.0, AMBER_D, anchor="middle", weight="850", italic=True)
    s += text(W / 2, note_y + 30,
              "See E1 for the WHERE-vs-ON trap.",
              10.0, AMBER_D, anchor="middle", weight="850", italic=True)
    return s + svg_close()


# ===========================================================================
# D1 - Argos parameter scopes
# ===========================================================================
def d1_variable_anatomy(lang: str = "en") -> str:
    """An Argos variable read left to right: form, control type, name, list column."""
    W, H = 720, 370
    s = svg_open(W, H, "Reading an Argos variable name")

    s += text(38, 32, "Reading an Argos variable, left to right", 15.5, INK, weight="800")
    s += text(38, 53, "counts from one production estate of about 1,150 DataBlocks",
              11.5, MUTE, italic=True)

    size = 26
    cw = size * 0.6
    parts = ((":", None), ("main", (CORAL_T, CORAL)), ("_", None), ("DD", (AMBER_T, AMBER)),
             ("_", None), ("term_code", (INK_T, INK)), (".Description", (PAPER, MUTE)))
    total = sum(len(p) for p, _ in parts) * cw
    x = (W - total) / 2
    base_y = 118
    centers = []
    for part, colors in parts:
        w = len(part) * cw
        if colors:
            fill, stroke = colors
            s += rrect(round(x - 3, 1), base_y - 27, round(w + 6, 1), 38, 8, fill, stroke, 1.6,
                       dash="5 4" if part.startswith(".") else None)
            centers.append(x + w / 2)
        s += text(round(x, 1), base_y, part, size, INK, weight="800", mono=True)
        x += w

    cards = (
        ("THE FORM", CORAL, CORAL_T, ("form Main on all", "1,152 DataBlocks;", "a 2nd form: Report_")),
        ("CONTROL TYPE", AMBER_D, AMBER_T, ("EB 1,387  MC 244", "DT 240  DD 127", "LB 75  CB 64")),
        ("YOUR NAME", INK, INK_T, ("free text that must", "match the control", "exactly")),
        ("LIST COLUMN", MUTE, PAPER, (".Code 129", ".Description 18", "or any column")),
    )
    card_w, gap, card_y, card_h = 152, 14, 190, 96
    x0 = (W - (4 * card_w + 3 * gap)) / 2
    for i, (title, ink, fill, lines) in enumerate(cards):
        cx = x0 + i * (card_w + gap)
        s += arrow(round(centers[i], 1), base_y + 14, round(cx + card_w / 2, 1), card_y - 4, ink if ink in (CORAL, AMBER) else INK, 1.4)
        s += rrect(round(cx, 1), card_y, card_w, card_h, 10, fill, ink, 1.6)
        s += text(round(cx + 12, 1), card_y + 22, title, 11, ink, weight="900", spacing="0.5")
        for j, line in enumerate(lines):
            s += text(round(cx + 12, 1), card_y + 44 + j * 18, line, 10.4, INK, weight="700", mono=True)

    note_y = 308
    s += rrect(35, note_y, 650, 36, 10, AMBER_T, AMBER, 1.6)
    s += text(W / 2, note_y + 23,
              "No scopes: a variable is visible to the whole DataBlock. No :lcl_ or :dbn_ in 1,152.",
              11.2, AMBER_D, anchor="middle", weight="900", italic=True)
    return s + svg_close()


# ===========================================================================
# D2 - Argos assembles queries by string substitution
# ===========================================================================
def d2_substitution(lang: str = "en") -> str:
    """SQL template + user value becomes the concrete SQL Oracle receives."""
    W, H = 720, 280
    s = svg_open(W, H, "Argos string substitution before Oracle sees SQL")

    s += text(40, 33, "Argos substitution - template plus value becomes SQL",
              15.5, INK, weight="800")
    s += text(40, 53,
              "the colon token is replaced before the statement reaches Oracle",
              11.5, MUTE, italic=True)

    # Text-width audit at mono 9.0:
    # left SQL prefix 28 chars -> 151.2px; placeholder 18 chars -> 97.2px.
    # Together they fit inside the 251px inner width by starting the highlight
    # under the full placeholder and letting its rounded fill touch the edge.
    box_y, box_h = 86, 108
    left_x, left_w = 25, 275
    mid_x, mid_w = 327, 115
    right_x, right_w = 465, 230
    sql_y = box_y + 68
    sql_size = 9.0
    char_w = sql_size * 0.6

    s += rrect(left_x, box_y, left_w, box_h, 14, PAPER, INK, 1.8)
    s += text(left_x + left_w / 2, box_y + 25, "TEMPLATE",
              11, INK, anchor="middle", weight="900", spacing="0.6")
    s += text(left_x + 16, box_y + 47, "WHERE clause in the DataBlock",
              10.5, MUTE, weight="700")
    prefix = "WHERE r.sfrstcr_term_code = "
    placeholder = ":main_DD_term_code"
    code_x = left_x + 14
    s += text(code_x, sql_y, prefix, sql_size, INK, weight="700", mono=True)
    ph_x = code_x + len(prefix) * char_w
    s += rrect(ph_x - 2, sql_y - 13, len(placeholder) * char_w + 4, 18,
               5, CORAL_T, CORAL, 1.1)
    s += text(ph_x, sql_y, placeholder, sql_size, CORAL,
              weight="800", mono=True)

    s += rrect(mid_x, box_y + 16, mid_w, box_h - 32, 14, PAPER, CORAL, 1.8)
    s += text(mid_x + mid_w / 2, box_y + 43, "PARAMETER",
              10.5, CORAL, anchor="middle", weight="900", spacing="0.5")
    s += text(mid_x + mid_w / 2, box_y + 60, "user input",
              10, MUTE, anchor="middle", italic=True, weight="700")
    s += pill(mid_x + mid_w / 2, box_y + 84, 78, "'202610'",
              CORAL_T, CORAL, CORAL, sw=1.4, size=11.5, mono=True)

    s += rrect(right_x, box_y, right_w, box_h, 14, PAPER, INK, 1.8)
    s += text(right_x + right_w / 2, box_y + 25, "ORACLE RECEIVES",
              11, INK, anchor="middle", weight="900", spacing="0.6")
    s += text(right_x + 16, box_y + 47, "the concrete SQL text",
              10.5, MUTE, weight="700")
    r_prefix = "WHERE r.sfrstcr_term_code = "
    value = "'202610'"
    r_code_x = right_x + 14
    s += text(r_code_x, sql_y, r_prefix, sql_size, INK,
              weight="700", mono=True)
    val_x = r_code_x + len(r_prefix) * char_w
    s += rrect(val_x - 2, sql_y - 13, len(value) * char_w + 4, 18,
               5, CORAL_T, CORAL, 1.1)
    s += text(val_x, sql_y, value, sql_size, CORAL,
              weight="800", mono=True)

    s += arrow(left_x + left_w + 3, box_y + 54, mid_x - 6, box_y + 54,
               CORAL, 2.3)
    s += pill(313, box_y + 37, 28, "+", PAPER, CORAL, CORAL,
              sw=1.4, size=13, mono=False)
    s += arrow(mid_x + mid_w + 4, box_y + 54, right_x - 6, box_y + 54,
               CORAL, 2.3)
    s += pill(454, box_y + 37, 28, "=", PAPER, CORAL, CORAL,
              sw=1.4, size=13, mono=False)

    s += rrect(52, 220, 616, 40, 12, AMBER_T, AMBER, 1.6)
    s += text(W / 2, 238,
              "String substitution, not bind variable. Oracle sees '202610',",
              11.5, AMBER_D, anchor="middle", weight="800", italic=True)
    s += text(W / 2, 254,
              "never sees :main_DD_term_code.",
              11.5, AMBER_D, anchor="middle", weight="800", italic=True)

    return s + svg_close()


def d2_where_assembly(lang: str = "en") -> str:
    """Three optional widgets and the WHERE text assembled from them."""
    W, H = 720, 400
    s = svg_open(W, H, "Argos optional filters assembled into a WHERE clause")

    s += text(40, 31, "Three filters - three substitution behaviors",
              15.5, INK, weight="800")
    s += text(40, 51,
              "filled values are inlined; empty input is short-circuited",
              11.5, MUTE, italic=True)

    # Text-width audit: top widgets have 196px inner width. Longest mono token
    # ':main_DT_hire_from' is 17 chars at 9.5 -> 96.9px, so it fits.
    panel_y, panel_w, panel_h = 72, 212, 92
    xs = (30, 254, 478)

    def widget(x, title, selected, param, note, stroke, fill=PAPER):
        out = rrect(x, panel_y, panel_w, panel_h, 13, fill, stroke, 1.7)
        out += text(x + 14, panel_y + 23, title, 12.5, INK, weight="800")
        out += text(x + 14, panel_y + 44, selected, 11.2,
                    stroke if stroke != MUTE else MUTE, weight="800")
        out += text(x + 14, panel_y + 63, "maps to", 9.5, MUTE,
                    weight="700")
        out += text(x + 70, panel_y + 63, param, 9.5,
                    stroke if stroke != MUTE else MUTE,
                    weight="800", mono=True)
        out += text(x + 14, panel_y + 81, note, 9.5,
                    stroke if stroke != MUTE else MUTE,
                    weight="700", italic=True)
        return out

    s += widget(xs[0], "Term Code", "'Fall 2026' selected",
                ":main_DD_term_code", "required - user filled", CORAL,
                CORAL_T)

    s += rrect(xs[1], panel_y, panel_w, panel_h, 13, PAPER, CORAL, 1.7)
    s += text(xs[1] + 14, panel_y + 23, "Employee Class",
              12.5, INK, weight="800")
    s += text(xs[1] + 14, panel_y + 43, "[x] All (*)",
              10.5, CORAL, weight="800", mono=True)
    s += text(xs[1] + 14, panel_y + 58, "[ ] Faculty (F)",
              10.5, MUTE, weight="700", mono=True)
    s += text(xs[1] + 14, panel_y + 73, "[ ] Part-time (P)",
              10.5, MUTE, weight="700", mono=True)
    s += text(xs[1] + 124, panel_y + 58, ":main_MC_ecls",
              9.5, CORAL, weight="800", mono=True)
    s += text(xs[1] + 124, panel_y + 76, "left on All",
              9.5, CORAL, weight="700", italic=True)

    s += widget(xs[2], "Hire Date Range", "(no dates picked)",
                ":main_DT_hire_from", "empty - user left blank", MUTE)

    for x, color in ((xs[0] + panel_w / 2, CORAL),
                     (xs[1] + panel_w / 2, CORAL),
                     (xs[2] + panel_w / 2, MUTE)):
        s += arrow(x, panel_y + panel_h + 2, x, 184, color, 1.7,
                   dashed=(color == MUTE))

    band_x, band_y, band_w, band_h = 40, 186, 640, 88
    s += rrect(band_x, band_y, band_w, band_h, 14, PAPER, INK, 1.6)
    s += text(band_x + 18, band_y + 22, "SUBSTITUTION BEHAVIOR",
              10.5, INK, weight="900", spacing="0.6")

    row1_y = band_y + 44
    prefix1 = "r.sfrstcr_term_code = "
    val1 = "'202610'"
    s += text(band_x + 18, row1_y, prefix1, 11.2, INK,
              weight="700", mono=True)
    v1_x = band_x + 18 + len(prefix1) * 11.2 * 0.6
    s += pill(v1_x + 27, row1_y - 4, 58, val1, CORAL_T, CORAL, CORAL,
              sw=1.1, size=9.8, mono=True)
    s += text(band_x + 420, row1_y, "substituted",
              10.5, CORAL, weight="800", italic=True)

    row2_y = band_y + 66
    prefix2 = "pe.pebempl_ecls_code = "
    s += text(band_x + 18, row2_y, prefix2, 11.2, INK,
              weight="700", mono=True)
    v2_x = band_x + 18 + len(prefix2) * 11.2 * 0.6
    s += pill(v2_x + 19, row2_y - 4, 38, "'*'",
              CORAL_T, CORAL, CORAL, sw=1.1, size=9.4, mono=True)
    s += text(band_x + 420, row2_y, "left on All: always true",
              10.5, CORAL, weight="800", italic=True)

    row3_y = band_y + 84
    s += text(band_x + 18, row3_y, "(skipped - empty input)",
              10.5, MUTE, weight="800", mono=True, italic=True)
    s += text(band_x + 260, row3_y,
              "template short-circuited the predicate",
              10.5, MUTE, weight="700", italic=True)

    final_x, final_y, final_w, final_h = 50, 302, 620, 74
    s += rrect(final_x, final_y, final_w, final_h, 14, CORAL_T, CORAL, 1.8)
    s += text(final_x + 18, final_y + 23, "FINAL WHERE Oracle receives",
              10.5, CORAL, weight="900", spacing="0.6")
    sql_x = final_x + 22
    sql1_y = final_y + 47
    sql2_y = final_y + 65
    s += text(sql_x, sql1_y, "WHERE r.sfrstcr_term_code = ",
              12, INK, weight="800", mono=True)
    s += text(sql_x + 30 * 12 * 0.6, sql1_y, "'202610'",
              12, CORAL, weight="900", mono=True)
    # One run (SVG collapses spaces between runs): 45 mono chars at 7.2px
    # = 324px from sql_x 72 -> ends near 396, clear of "no date predicate".
    s += text(sql_x, sql2_y, "  AND ('*' = '*' OR pe.pebempl_ecls_code = '*')",
              12, INK, weight="800", mono=True)
    s += text(final_x + final_w - 20, final_y + 65, "no date predicate",
              10.5, MUTE, anchor="end", weight="800", italic=True)

    return s + svg_close()


# ===========================================================================
# D3 - Seven Argos SQL parameter patterns
# ===========================================================================
def d3_pattern_card(lang: str = "en") -> str:
    """One safe optional multi-value recipe card from the Argos binder."""
    W, H = 720, 380
    s = svg_open(W, H, "Optional multi-value Argos pattern card")

    card_x, card_y, card_w, card_h = 42, 38, 636, 304
    s += rrect(card_x + 8, card_y + 8, card_w, card_h, 18,
               INK_T, INK_T, 0)
    s += rrect(card_x, card_y, card_w, card_h, 18, PAPER, INK, 2.0)

    s += rrect(card_x, card_y, card_w, 54, 18, CORAL, CORAL, 0)
    s += text(W / 2, card_y + 34,
              "OPTIONAL MULTI-SELECT (list)",
              17, CREAM, anchor="middle", weight="900", mono=True)

    sub_y = card_y + 80
    s += text(card_x + 28, sub_y,
              "When the user may pick some values, or all of them:",
              12.2, MUTE, weight="800", italic=True)
    s += text(card_x + 28, sub_y + 18,
              "the list carries a * row, and the predicate lets * through.",
              12.2, MUTE, weight="800", italic=True)

    code_x, code_y = card_x + 38, card_y + 126
    code_w, code_h = card_w - 76, 88
    s += rrect(code_x, code_y, code_w, code_h, 12, CREAM, LINE, 1.4)
    code_lines = (
        "WHERE (:main_MC_ecls = '*'",
        "    OR pe.pebempl_ecls_code = :main_MC_ecls)",
        "-- several picks: write =, Argos sends the list",
    )
    for i, line in enumerate(code_lines):
        s += text(code_x + 22, code_y + 30 + i * 23, line,
                  14, INK, weight="800", mono=True)

    warn_x, warn_y = card_x + 24, card_y + 230
    warn_w, warn_h = card_w - 48, 58
    s += rrect(warn_x, warn_y, warn_w, warn_h, 12, AMBER_T, AMBER, 1.8)
    s += text(warn_x + 18, warn_y + 21,
              "WARNING: x IN (:multi) OR :multi IS NULL looks natural,",
              10.7, AMBER_D, weight="900", mono=True, italic=True)
    s += text(warn_x + 18, warn_y + 39,
              "but the estate writes = (260 of 270 multi-selects)",
              10.7, AMBER_D, weight="800", mono=True, italic=True)
    s += text(warn_x + 18, warn_y + 55,
              "and makes 'all' an explicit * row.",
              10.7, AMBER_D, weight="800", mono=True, italic=True)

    s += caption(W, H - 14,
                 "safe recipe: a * row for all, and = against the list")
    return s + svg_close()


def d4_union_anatomy(lang: str = "en") -> str:
    """UNION ALL DataBlock with one layout discriminator per branch.
    Each branch's literal is color-coded to match its consumer report's
    border, so the branch->report mapping is visible without dashed
    arrows crossing the layout."""
    W, H = 720, 480
    s = svg_open(W, H, "UNION ALL DataBlock layout anatomy")

    s += text(38, 32, "One DataBlock, three layouts, three reports",
              15.5, INK, weight="800")
    s += text(38, 52,
              "each SELECT branch stamps a layout value before UNION ALL",
              11.5, MUTE, italic=True)

    branch_x, branch_w, branch_h = 130, 460, 56
    # branches start at y=74, then 154, then 234 (gaps of 24 between).
    branch_ys = (74, 154, 234)
    literals = ("SUMMARY", "DETAIL", "EXCEPTION")
    # one color per literal/branch; consumer border uses the same color.
    branch_colors = (CORAL, AMBER, INK)
    branch_fills = (CORAL_T, AMBER_T, INK_T)

    # First pass: draw UNION ALL labels in the gaps between branches
    # (so the branch cards drawn next sit cleanly on top).
    for i in range(2):
        gap_y = branch_ys[i] + branch_h + 12
        s += text(W / 2, gap_y, "UNION ALL",
                  11, MUTE, anchor="middle", weight="900", mono=True,
                  spacing="0.5")

    # Second pass: draw the branch cards on top.
    for i, (y, literal) in enumerate(zip(branch_ys, literals)):
        color = branch_colors[i]
        fill = branch_fills[i]
        s += rrect(branch_x, y, branch_w, branch_h, 12, PAPER, INK, 1.4)
        s += text(branch_x + 16, y + 22, "SELECT",
                  11.2, INK, weight="800", mono=True)
        # the literal pill is colored per branch (this is the mapping
        # signal — Report A's border below will match this color).
        lit_w = 96
        lit_x = branch_x + 86
        s += rrect(lit_x, y + 8, lit_w, 22, 7, fill, color, 1.4)
        s += text(lit_x + lit_w / 2, y + 23, f"'{literal}'",
                  10.5, color, anchor="middle", weight="900", mono=True)
        s += text(lit_x + lit_w + 10, y + 23, "AS layout, ...",
                  11.2, INK, weight="800", mono=True)
        s += text(branch_x + 16, y + 43, "FROM shared_source",
                  10.5, MUTE, weight="700", mono=True)

    # "one DataBlock output" pill, well below the last branch.
    output_y = branch_ys[2] + branch_h + 36  # = 234 + 56 + 36 = 326
    s += arrow(W / 2, output_y - 18, W / 2, output_y - 2,
               CORAL, 2.4)
    s += pill(W / 2, output_y + 10, 168, "one DataBlock output",
              PAPER, CORAL, CORAL, sw=1.5, size=10.5, mono=False)

    # three consumer reports below the pill, each bordered in the
    # same color as its branch literal — that is the mapping.
    consumer_y, consumer_w, consumer_h = 376, 200, 80
    consumer_xs = (40, 260, 480)
    for i, (x, literal) in enumerate(zip(consumer_xs, literals)):
        color = branch_colors[i]
        fill = branch_fills[i]
        # a tiny color-strip header makes the match obvious
        s += rrect(x, consumer_y, consumer_w, 8, 4, color, color, 0)
        s += rrect(x, consumer_y, consumer_w, consumer_h, 10,
                   PAPER, color, 1.8)
        s += text(x + consumer_w / 2, consumer_y + 32,
                  f"Report {chr(65 + i)}",
                  13.5, INK, anchor="middle", weight="900")
        s += text(x + consumer_w / 2, consumer_y + 56,
                  f"WHERE layout =",
                  10, MUTE, anchor="middle", weight="700", mono=True)
        s += text(x + consumer_w / 2, consumer_y + 70,
                  f"'{literal}'",
                  11, color, anchor="middle", weight="900", mono=True)

    # bottom hint: the color match IS the mapping.
    s += text(W / 2, H - 12,
              "branch literal color = consumer report border color",
              10, MUTE, anchor="middle", italic=True)

    return s + svg_close()


# ===========================================================================
# E2 - SPRIDEN change indicator
# ===========================================================================
def e2_change_ind_stack(lang: str = "en") -> str:
    """SPRIDEN keeps name history; only NULL change_ind is current."""
    W, H = 720, 420
    s = svg_open(W, H, "SPRIDEN change indicators and the current name")

    s += text(40, 44, "One PIDM - three name rows - only one is current",
              15.5, INK, weight="800")

    table_x, table_y = 30, 70
    table_w = 660
    s += rrect(table_x, table_y, table_w, 174, 14, PAPER, INK, 1.8)
    s += text(table_x + 22, table_y + 28, "SPRIDEN",
              14, INK, weight="800", mono=True)
    s += hline(table_x + 22, table_y + 42, table_w - 44)

    cols = (("PIDM", 58), ("LAST_NAME", 158), ("FIRST_NAME", 362),
            ("CHANGE_IND", 500))
    for label, cx in cols:
        s += text(table_x + cx, table_y + 66, label, 10.5, MUTE,
                  weight="800", spacing="0.6")

    rows = (
        ("38201", "Garcia", "Maria", "'N'", False),
        ("38201", "Lopez-Garcia", "Maria", "'N'", False),
        ("38201", "Lopez", "Maria", "NULL", True),
    )
    for i, (pidm, last, first, change_ind, current) in enumerate(rows):
        y = table_y + 78 + i * 34
        fill = CORAL_T if current else PAPER
        stroke = CORAL if current else LINE
        sw = 2.0 if current else 1.0
        txt = INK if current else MUTE
        s += rrect(table_x + 18, y, table_w - 36, 28, 8, fill, stroke, sw)
        s += text(table_x + 58, y + 19, pidm, 12.5, txt,
                  weight="700", mono=True)
        s += text(table_x + 158, y + 19, last, 12.5, txt, weight="700")
        s += text(table_x + 362, y + 19, first, 12.5, txt, weight="700")
        s += text(table_x + 500, y + 19, change_ind, 12.5, txt,
                  weight="700", mono=True)
        if current:
            s += pill(table_x + table_w - 64, y + 14, 86, "CURRENT",
                      CORAL, CORAL, CREAM, sw=0, size=11.5, mono=False)

    # Outcome boxes.
    box_y = 278
    s += rrect(40, box_y, 300, 96, 14, AMBER_T, AMBER, 2.2)
    s += text(64, box_y + 34, "!", 28, AMBER_D, weight="900")
    s += text(100, box_y + 30, "without WHERE change_ind IS NULL",
              12.2, AMBER_D, weight="800", mono=True)
    s += text(100, box_y + 58, "-> 3 rows for one person",
              14, INK, weight="800")

    s += rrect(380, box_y, 300, 96, 14, CORAL_T, CORAL, 2.2)
    s += text(404, box_y + 33, "OK", 15, CORAL, weight="900", mono=True)
    s += text(450, box_y + 25, "with WHERE",
              11.2, CORAL, weight="800", mono=True)
    s += text(450, box_y + 42, "spriden_change_ind IS NULL",
              11.2, CORAL, weight="800", mono=True)
    s += text(450, box_y + 66, "-> 1 row, the current name",
              14, INK, weight="800")

    return s + svg_close()


# ===========================================================================
# E3 - PHRHIST disposition
# ===========================================================================
def e3_disp_stack(lang: str = "en") -> str:
    """PHRHIST: one row per pay event; the disposition moves along the row."""
    W, H = 720, 360
    s = svg_open(W, H, "PHRHIST pay events and disposition")

    s += text(38, 32, "One row per pay event; the disposition moves along it",
              15.5, INK, weight="800")
    s += text(38, 53,
              "one employee this year: three final payrolls, one still in the pay cycle",
              11.5, MUTE, italic=True)

    stack_x, stack_y = 150, 84
    row_w, row_h, gap = 380, 44, 12
    rows = (
        ("21", "70", "final", True),
        ("22", "70", "final", True),
        ("23", "70", "final", True),
        ("24", "42", "in progress", False),
    )
    for i, (payno, disp, stage, final) in enumerate(rows):
        y = stack_y + i * (row_h + gap)
        fill, stroke, txt = (CORAL_T, CORAL, CORAL) if final else (AMBER_T, AMBER, AMBER_D)
        s += rrect(stack_x, y, row_w, row_h, 11, fill, stroke, 2.0 if final else 1.6)
        s += text(stack_x + 18, y + 28, f"payno={payno}",
                  12.5, INK, weight="800", mono=True)
        s += text(stack_x + 140, y + 28, f"disp='{disp}'",
                  12.5, txt, weight="900", mono=True)
        s += text(stack_x + 262, y + 28, "gross=$2,150",
                  12.5, INK, weight="800", mono=True)
        s += text(stack_x - 16, y + 28, stage,
                  11.5, txt, anchor="end", weight="800", italic=True)

    last_y = stack_y + 3 * (row_h + gap)
    s += text(stack_x + row_w + 16, last_y + 19, "next week this same row",
              10.5, AMBER_D, weight="800", italic=True)
    s += text(stack_x + row_w + 16, last_y + 35, "reaches the final stage",
              10.5, AMBER_D, weight="800", italic=True)

    box_x, box_y = 556, 96
    s += rrect(box_x, box_y, 140, 58, 12, CORAL_T, CORAL, 1.8)
    s += text(box_x + 70, box_y + 23, "WHERE",
              11, CORAL, anchor="middle", weight="900", mono=True)
    s += text(box_x + 70, box_y + 43, "phrhist_disp >= '60'",
              10.5, CORAL, anchor="middle", weight="900", mono=True)
    s += arrow(box_x, box_y + 29, stack_x + row_w + 6, stack_y + row_h + gap + row_h / 2,
               CORAL, 2.4)

    note_x, note_y = 68, 312
    s += rrect(note_x, note_y, 584, 34, 10, AMBER_T, AMBER, 1.6)
    s += text(W / 2, note_y + 22,
              "Without the filter, payroll 24 is in the total on some days and not others.",
              11.5, AMBER_D, anchor="middle", weight="900", italic=True)
    return s + svg_close()


def e4_overflow_anatomy(lang: str = "en") -> str:
    """LISTAGG overflow against the 4000-byte VARCHAR2 SQL limit."""
    W, H = 720, 320
    s = svg_open(W, H, "LISTAGG overflow anatomy")

    s += text(38, 31, "LISTAGG values against the 4000-byte SQL limit",
              15.5, INK, weight="800")
    s += text(38, 51,
              "values concatenate left to right until the string no longer fits",
              11.5, MUTE, italic=True)

    ruler_x, ruler_y, ruler_w = 54, 92, 520
    s += hline(ruler_x, ruler_y, ruler_w, INK, 2.0)
    tick_labels = ("0", "1000", "2000", "3000", "4000")
    for i, label in enumerate(tick_labels):
        x = ruler_x + i * ruler_w / 4
        s += rrect(x - 1, ruler_y - 9, 2, 18, 1, INK, INK, 0)
        color = CORAL if label == "4000" else MUTE
        s += text(x, ruler_y - 18, label, 10.5, color,
                  anchor="middle", weight="800", mono=True)
    s += text(ruler_x + ruler_w, ruler_y + 28,
              "VARCHAR2 SQL limit",
              10.5, CORAL, anchor="middle", weight="900")

    chip_y = 128
    chip_w, chip_h, chip_gap = 6, 17, 2
    for i in range(60):
        x = ruler_x + i * (chip_w + chip_gap)
        s += rrect(x, chip_y, chip_w, chip_h, 3, CORAL_T, CORAL, 0.7)

    tag_x, tag_y = ruler_x + ruler_w - 82, chip_y + 25
    s += rrect(tag_x, tag_y, 72, 24, 8, CORAL, CORAL, 0)
    s += text(tag_x + 36, tag_y + 16, "...(15)",
              10.5, CREAM, anchor="middle", weight="900", mono=True)
    s += arrow(tag_x + 36, tag_y, tag_x + 36, chip_y + chip_h + 2,
               CORAL, 1.5)

    overflow_x = ruler_x + ruler_w + 10
    for i in range(15):
        x = overflow_x + i * (chip_w + chip_gap)
        fill = AMBER_T if i < 9 else INK_T
        stroke = AMBER if i < 9 else MUTE
        s += rrect(x, chip_y, chip_w, chip_h, 3, fill, stroke, 0.7)
    s += text(overflow_x + 60, chip_y + 42,
              "past the limit",
              10.5, AMBER_D, anchor="middle", weight="800", italic=True)

    s += rrect(68, 244, 584, 42, 12, AMBER_T, AMBER, 1.6)
    s += text(W / 2, 262,
              "Without ON OVERFLOW TRUNCATE: ORA-01489, the whole query fails.",
              11.5, AMBER_D, anchor="middle", weight="900", italic=True)
    s += text(W / 2, 280,
              "With it (Oracle 12.2+): the list ends after a whole value, then ...(15).",
              11.5, AMBER_D, anchor="middle", weight="900", italic=True)
    return s + svg_close()


def e5_soft_delete_anatomy(lang: str = "en") -> str:
    """Three Banner soft-delete table patterns side by side."""
    W, H = 720, 400
    s = svg_open(W, H, "Soft-delete flags in Banner tables")

    s += text(38, 32, "Soft-delete rows stay in the table",
              15.5, INK, weight="800")
    s += text(38, 53,
              "live rows are coral; rows to exclude are amber and struck out",
              11.5, MUTE, italic=True)

    card_y, card_w, card_h = 82, 210, 270
    xs = (24, 255, 486)
    cards = (
        ("SFRSTCR", "registrations",
         ("crn=12345", "rsts_code='RE'", "registered"),
         ("crn=12345", "rsts_code='DD'", "dropped, no grade"),
         "AND rsts_code NOT IN", "('DD','DW')"),
        ("SGBSTDN", "student status",
         ("pidm=38201", "stst_code='AS'", "active student"),
         ("pidm=47828", "stst_code='WD'", "withdrawn"),
         "AND stst_code NOT IN", "('WD','LA')"),
        ("GURACLS", "audit trail",
         ("audit_action='I'", "class added", "insert"),
         ("audit_action='D'", "class removed", "delete"),
         "today's members:", "read GURUCLS"),
    )

    for x, (table, subtitle, live, gone, filter1, filter2) in zip(xs, cards):
        s += rrect(x, card_y, card_w, card_h, 14, PAPER, INK, 1.6)
        s += text(x + card_w / 2, card_y + 26, table,
                  13.5, CORAL, anchor="middle", weight="900", mono=True)
        s += text(x + card_w / 2, card_y + 44, subtitle,
                  10.5, MUTE, anchor="middle", weight="700", italic=True)
        s += hline(x + 14, card_y + 56, card_w - 28)

        row_y = card_y + 74
        for row_i, (vals, fill, stroke, txt, struck) in enumerate((
            (live, CORAL_T, CORAL, INK, False),
            (gone, AMBER_T, AMBER, AMBER_D, True),
        )):
            y = row_y + row_i * 72
            s += rrect(x + 14, y, card_w - 28, 58, 10, fill, stroke, 1.5)
            s += text(x + 24, y + 21, vals[0],
                      10.2, txt, weight="900", mono=True)
            s += text(x + 24, y + 39, vals[1],
                      10.2, txt, weight="900", mono=True)
            s += text(x + card_w - 24, y + 52, vals[2],
                      8.8, txt, anchor="end", weight="800", italic=True)
            if struck:
                s += hline(x + 22, y + 29, card_w - 44, AMBER_D, 1.7)

        filter_y = card_y + 224
        s += rrect(x + 14, filter_y, card_w - 28, 34, 9,
                   CREAM, CORAL, 1.3)
        s += text(x + card_w / 2, filter_y + 15, filter1,
                  9.6, CORAL, anchor="middle", weight="900", mono=True)
        if filter2:
            s += text(x + card_w / 2, filter_y + 29, filter2,
                      9.6, CORAL, anchor="middle", weight="900", mono=True)

    return s + svg_close()


# ===========================================================================
# E6 - Effective-date trap: report period vs run date
# ===========================================================================
def e6_eff_trap_anatomy(lang: str = "en") -> str:
    """One SGBSTDN stack resolves differently when MAX is bounded."""
    W, H = 720, 380
    s = svg_open(W, H, "Effective-date trap: target date changes the row")

    s += text(38, 35, "Same SGBSTDN stack - two target dates - two majors",
              15.5, INK, weight="800")
    s += text(38, 55,
              "the MAX row must be bounded to the report period",
              11.5, MUTE, italic=True)

    stack_x, stack_y = 34, 84
    row_w, row_h, gap = 464, 54, 10
    col_x = (stack_x + 14, stack_x + 104, stack_x + 248)
    rows = (
        ("202410", "Health Sciences", CORAL_T, CORAL, INK),
        ("202210", "Nursing", AMBER_T, AMBER, INK),
        ("202010", "Biology", INK_T, MUTE, MUTE),
    )

    s += text(stack_x, stack_y - 16, "PIDM 38201",
              11.5, MUTE, weight="800", mono=True)
    for i, (term, major, fill, stroke, txt) in enumerate(rows):
        y = stack_y + i * (row_h + gap)
        sw = 2.4 if stroke in (CORAL, AMBER) else 1.2
        s += rrect(stack_x, y, row_w, row_h, 12, fill, stroke, sw)
        s += text(col_x[0], y + 33, "PIDM 38201",
                  11.5, txt, weight="800", mono=True)
        s += text(col_x[1], y + 33, f"term_eff='{term}'",
                  11.5, txt, weight="800", mono=True)
        s += text(col_x[2], y + 33, f"major='{major}'",
                  11.5, txt, weight="800", mono=True)

    top_cy = stack_y + row_h / 2
    mid_cy = stack_y + row_h + gap + row_h / 2
    box_x, box_w, box_h = 526, 158, 62

    s += rrect(box_x, top_cy - box_h / 2, box_w, box_h, 12,
               CORAL_T, CORAL, 1.8)
    s += text(box_x + box_w / 2, top_cy - 9, "target='today'",
              10.5, CORAL, anchor="middle", weight="900", mono=True)
    s += text(box_x + box_w / 2, top_cy + 10, "MAX returns top row",
              10.5, CORAL, anchor="middle", weight="900", mono=True)
    s += arrow(box_x, top_cy, stack_x + row_w + 4, top_cy, CORAL, 2.4)

    s += rrect(box_x, mid_cy - box_h / 2, box_w, box_h, 12,
               AMBER_T, AMBER, 1.8)
    s += text(box_x + box_w / 2, mid_cy - 14, "target='202210'",
              10.5, AMBER_D, anchor="middle", weight="900", mono=True)
    s += text(box_x + box_w / 2, mid_cy + 3, "(Fall 2022)",
              10.5, AMBER_D, anchor="middle", weight="900")
    s += text(box_x + box_w / 2, mid_cy + 21, "MAX bounded",
              10.5, AMBER_D, anchor="middle", weight="900", mono=True)
    s += arrow(box_x, mid_cy, stack_x + row_w + 4, mid_cy, AMBER, 2.4)

    note_y = 292
    s += rrect(38, note_y, 644, 58, 12, PAPER, LINE, 1.4)
    s += text(W / 2, note_y + 23,
              "Same student. Same stack. Two query bounds resolve to two different majors.",
              11.5, INK, anchor="middle", weight="800")
    s += text(W / 2, note_y + 43,
              "Choose the bound to match the report's PERIOD, not the run date.",
              11.5, MUTE, anchor="middle", weight="800", italic=True)

    return s + svg_close()


# ===========================================================================
# E7 - Positive filter trap: originals and reversals
# ===========================================================================
def e7_reversal_pair(lang: str = "en") -> str:
    """A positive payroll filter drops the reversal and inflates SUM(gross)."""
    W, H = 720, 340
    s = svg_open(W, H, "Positive filter trap: reversal rows must net")

    s += text(38, 33, "Original + reversal are one payroll event",
              15.5, INK, weight="800")
    s += text(38, 53,
              "filtering to gross > 0 drops the row that cancels it",
              11.5, MUTE, italic=True)

    row_y, row_w, row_h = 82, 292, 86
    left_x, right_x = 50, 378
    pair = (
        (left_x, CORAL_T, CORAL, CORAL, "original",
         "gross=+$2,150.00", "entered=2026-03-15"),
        (right_x, AMBER_T, AMBER, AMBER_D, "reversal",
         "gross=-$2,150.00", "entered=2026-03-16"),
    )
    for x, fill, stroke, txt, label, gross, entered in pair:
        s += rrect(x, row_y, row_w, row_h, 12, fill, stroke, 2.1)
        s += text(x + 18, row_y + 24, label,
                  11.5, txt, weight="900", spacing="0.6")
        s += text(x + 18, row_y + 47, "pidm=38201  pay_event=PR12",
                  11.2, INK, weight="800", mono=True)
        s += text(x + 18, row_y + 68, gross,
                  11.2, INK, weight="900", mono=True)
        s += text(x + row_w - 18, row_y + 68, entered,
                  10.6, MUTE, anchor="end", weight="800", mono=True)

    line_y = row_y + row_h + 20
    s += hline(left_x + row_w / 2, line_y,
               right_x - left_x, color=CORAL, sw=2.0)
    s += pill(W / 2, line_y, 194, "pairing key: pidm + pay_event",
              PAPER, CORAL, CORAL, sw=1.4, size=10.2, mono=True)

    box_y, box_w, box_h = 218, 306, 82
    s += rrect(38, box_y, box_w, box_h, 12, AMBER_T, AMBER, 2.2)
    s += text(58, box_y + 24, "WRONG",
              11, AMBER_D, weight="900", spacing="0.6")
    s += text(58, box_y + 48, "WHERE gross > 0 -> SUM = $2,150.00",
              11.2, INK, weight="900", mono=True)
    s += text(58, box_y + 68, "drops the reversal - inflates by $2,150",
              10.8, AMBER_D, weight="800", italic=True)

    s += rrect(376, box_y, box_w, box_h, 12, CORAL_T, CORAL, 2.2)
    s += text(396, box_y + 24, "RIGHT",
              11, CORAL, weight="900", spacing="0.6")
    s += text(396, box_y + 48, "(no filter) -> SUM = $0.00",
              11.2, INK, weight="900", mono=True)
    s += text(396, box_y + 68, "positives + negatives net correctly",
              10.8, CORAL, weight="800", italic=True)

    return s + svg_close()


# ===========================================================================
# F1 - Why a warehouse: OLTP vs OLAP comparison
# ===========================================================================
def f1_oltp_vs_olap(lang: str = "en") -> str:
    """Side-by-side comparison of OLTP and OLAP across key dimensions."""
    W, H = 720, 500
    s = svg_open(W, H, "OLTP vs OLAP comparison")

    s += text(40, 44, "OLTP vs OLAP — two databases, two optimizations",
              15.5, INK, weight="800")
    s += text(40, 64, "every design choice that helps one hurts the other",
              11.5, MUTE, italic=True)

    # Column headers
    col_l_x = 40
    col_r_x = 386
    col_w = 294
    header_h = 44

    s += rrect(col_l_x, 82, col_w, header_h, 12, CORAL_T, CORAL, 2.2)
    s += text(col_l_x + col_w / 2, 82 + header_h * 0.62, "OLTP — Banner",
              14.5, CORAL, anchor="middle", weight="800")
    s += rrect(col_r_x, 82, col_w, header_h, 12, INK_T, INK, 2.2)
    s += text(col_r_x + col_w / 2, 82 + header_h * 0.62, "OLAP — Warehouse",
              14.5, INK, anchor="middle", weight="800")

    # Comparison rows
    rows = (
        ("Purpose",
         "Run the college — register,\npost, charge, print",
         "Understand the college — trend,\ncompare, aggregate, forecast"),
        ("Workload",
         "Thousands of small writes\nper second",
         "Dozens of large reads\nper hour"),
        ("Normal form",
         "3NF — no redundancy,\nwrite once",
         "Denormalized — redundancy\nis fine, joins are cheap"),
        ("Indexes",
         "Narrow, few per table —\nfast single-row lookup",
         "Wide covering indexes —\nfast full-scan + GROUP BY"),
        ("Locks",
         "Row-level, held for\nmilliseconds",
         "No write locks —\nthe warehouse is read-only"),
        ("Data age",
         "Real-time — this second",
         "Recent — last night's\nsnapshot"),
    )

    row_h = 52
    y0 = 136
    gap = 6

    for i, (label, left, right) in enumerate(rows):
        y = y0 + i * (row_h + gap)
        # Row label
        s += text(360, y + 20, label, 8.8, MUTE, anchor="middle",
                  weight="700", spacing="0.4")
        # Left cell
        s += rrect(col_l_x, y, col_w, row_h, 10, PAPER, CORAL, 1.2)
        for j, line in enumerate(left.split("\n")):
            s += text(col_l_x + 16, y + 20 + j * 16, line, 12, INK)
        # Right cell
        s += rrect(col_r_x, y, col_w, row_h, 10, PAPER, INK, 1.2)
        for j, line in enumerate(right.split("\n")):
            s += text(col_r_x + 16, y + 20 + j * 16, line, 12, INK)

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "two databases, two purposes — the warehouse does not replace Banner; it complements it")
    return s + svg_close()


def f1_load_schedule(lang: str = "en") -> str:
    """The overnight ETL pipeline: Banner -> Extract -> Transform -> Load -> Warehouse."""
    W, H = 720, 340
    s = svg_open(W, H, "Overnight ETL from Banner to the warehouse")

    s += text(40, 44, "The ETL pipeline — a scheduled freight train, not a live mirror",
              15.5, INK, weight="800")
    s += text(40, 64, "extract from Banner overnight, transform, load — zero impact on business hours",
              11.5, MUTE, italic=True)

    # Timeline bar at the top
    timeline_y = 92
    timeline_x = 40
    timeline_w = W - 80
    s += rrect(timeline_x, timeline_y, timeline_w, 36, 18, PAPER, LINE, 1.4)

    # Business hours segment (left, faded)
    biz_w = timeline_w * 0.58
    s += rrect(timeline_x, timeline_y, biz_w, 36, 18, INK_T, INK_T, 0)
    s += text(timeline_x + biz_w / 2, timeline_y + 23,
              "business hours — Banner serves students",
              11, MUTE, anchor="middle", weight="600")

    # ETL window segment (right, coral)
    etl_x = timeline_x + biz_w
    etl_w = timeline_w - biz_w
    s += rrect(etl_x, timeline_y, etl_w, 36, 18, CORAL_T, CORAL_T, 0)
    s += text(etl_x + etl_w / 2, timeline_y + 23,
              "ETL window — 2 AM to 5 AM",
              11, CORAL, anchor="middle", weight="700")

    # Redraw outline
    s += rrect(timeline_x, timeline_y, timeline_w, 36, 18, "none", INK, 1.6)

    # Clock icon label
    s += text(timeline_x + timeline_w - 50, timeline_y - 14,
              "02:00", 14, CORAL, anchor="middle", weight="900", mono=True)

    # Pipeline steps — sized to fit within the 720px canvas
    step_y = 172
    step_w = 108
    step_h = 52
    step_gap = 16
    steps = (
        ("Extract", "read changed rows\nfrom Banner tables"),
        ("Transform", "reshape into\ndimensional form"),
        ("Load", "write into\nwarehouse tables"),
    )

    # Banner box on the left
    banner_x = 40
    banner_w = 90
    s += rrect(banner_x, step_y, banner_w, step_h, 12, PAPER, INK, 2)
    s += text(banner_x + banner_w / 2, step_y + step_h * 0.55,
              "Banner", 14, INK, anchor="middle", weight="800", mono=True)
    s += text(banner_x + banner_w / 2, step_y + step_h * 0.82,
              "OLTP", 10, MUTE, anchor="middle")

    first_step_x = banner_x + banner_w + step_gap

    for i, (label, desc) in enumerate(steps):
        sx = first_step_x + i * (step_w + step_gap)
        fill = CORAL if i == 1 else PAPER
        stroke = CORAL if i == 1 else INK
        txt_color = CREAM if i == 1 else INK
        desc_color = CREAM if i == 1 else MUTE
        sw = 2.2 if i == 1 else 1.6

        s += rrect(sx, step_y, step_w, step_h, 12, fill, stroke, sw)
        s += text(sx + step_w / 2, step_y + 22, label, 13, txt_color,
                  anchor="middle", weight="800")
        for j, line in enumerate(desc.split("\n")):
            s += text(sx + step_w / 2, step_y + 40 + j * 14, line, 10,
                      desc_color, anchor="middle")

        # Arrow between steps
        if i < 2:
            ax = sx + step_w
            ay = step_y + step_h / 2
            s += arrow(ax, ay, ax + step_gap, ay, INK, 2.0)

    # Arrow from Banner to first step
    s += arrow(banner_x + banner_w, step_y + step_h / 2,
               first_step_x, step_y + step_h / 2, INK, 2.0)

    # Warehouse box on the right — x=618 ends at 710 (fits in 720)
    wh_x = first_step_x + 3 * (step_w + step_gap)
    wh_w = 92
    s += rrect(wh_x, step_y, wh_w, step_h, 12, CORAL_T, CORAL, 2.2)
    s += text(wh_x + wh_w / 2, step_y + step_h * 0.55,
              "Warehouse", 13, CORAL, anchor="middle", weight="800")
    s += text(wh_x + wh_w / 2, step_y + step_h * 0.82,
              "OLAP", 10, MUTE, anchor="middle")

    # Arrow from last step to warehouse
    last_step_x = first_step_x + 2 * (step_w + step_gap)
    s += arrow(last_step_x + step_w, step_y + step_h / 2,
               wh_x, step_y + step_h / 2, INK, 2.0)

    # Bottom note
    s += rrect(40, 260, W - 80, 48, 12, PAPER, LINE, 1.2)
    s += text(W / 2, 278, "Warehouse data is recent, not real-time.",
              13, INK, anchor="middle", weight="700")
    s += text(W / 2, 298, "Yesterday's transactions are there. Today's are not — and that is by design.",
              11.5, MUTE, anchor="middle")

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9, "ETL runs on a schedule so the warehouse never competes with live transactions")
    return s + svg_close()


# ===========================================================================
# F2 - Facts, dimensions, measures: the multidimensional view
# ===========================================================================
def f2_fact_dim(lang: str = "en") -> str:
    """One fact row at the center, surrounded by its dimension tables."""
    W, H = 720, 510
    s = svg_open(W, H, "One fact row with its dimension context")

    s += text(40, 44, "One fact row — every column is a key or a measure",
              15.5, INK, weight="800")
    s += text(40, 64, "the fact is the measurement; the dimensions are the context",
              11.5, MUTE, italic=True)

    # Center fact box
    fx, fy = 288, 210
    fw, fh = 144, 130
    s += rrect(fx, fy, fw, fh, 14, CORAL_T, CORAL, 2.4)
    s += text(fx + fw / 2, fy + 24, "FACT", 11, CORAL, anchor="middle",
              weight="800", spacing="0.6")
    s += text(fx + fw / 2, fy + 46, "fct_position_", 11.5, INK,
              anchor="middle", weight="700", mono=True)
    s += text(fx + fw / 2, fy + 62, "budget", 11.5, INK,
              anchor="middle", weight="700", mono=True)
    s += hline(fx + 16, fy + 74, fw - 32, color=CORAL)
    s += text(fx + fw / 2, fy + 92, "budgeted_amt", 10.5, INK,
              anchor="middle", weight="700", mono=True)
    s += text(fx + fw / 2, fy + 110, "actual_amt", 10.5, INK,
              anchor="middle", weight="700", mono=True)

    # Dimension boxes arranged around the fact in a clean 5-point layout
    dims_clean = (
        # (x, y, w, label, attrs, fk_label, arrow_to_fact, fk_label_pos)
        (40, 96, 164, "dim_date",
         ("full_date", "fiscal_year", "acad_term", "is_holiday"),
         "date_key", (288, fy + 30), (242, 198)),
        (510, 90, 170, "dim_employee",
         ("empl_id", "first_name", "last_name", "dept"),
         "employee_key", (432, fy + 30), (476, 198)),
        (30, 278, 170, "dim_position",
         ("posn_code", "posn_title", "suffix", "status"),
         "position_key", (288, fy + fh / 2), (236, 272)),
        (516, 260, 174, "dim_organization",
         ("org_code", "org_name", "org_level"),
         "org_key", (432, fy + fh / 2 + 10), (486, 252)),
        (150, 388, 166, "dim_fund",
         ("fund_code", "fund_name", "category"),
         "fund_key", (288, fy + fh - 16), (326, 384)),
    )

    for dx, dy, dw, label, attrs, fk_label, (ax, ay), (lx, ly) in dims_clean:
        dh = 34 + len(attrs) * 18
        s += rrect(dx, dy, dw, dh, 10, PAPER, INK, 1.4)
        s += text(dx + dw / 2, dy + 21, label, 12, INK,
                  anchor="middle", weight="800", mono=True)
        for j, attr in enumerate(attrs):
            s += text(dx + 12, dy + 44 + j * 16, attr, 10.5, MUTE, mono=True)

        # Connector line from dimension to fact (no arrowhead — just a line)
        s += (f'  <line x1="{dx + dw / 2}" y1="{dy + dh / 2}" '
              f'x2="{ax}" y2="{ay}" '
              f'stroke="{LINE}" stroke-width="1.2" '
              f'stroke-dasharray="4 3"/>\n')
        # FK labels sit on the spokes, away from dimension attributes.
        s += text(lx, ly, fk_label, 9.5, CORAL,
                  anchor="middle", weight="700", mono=True)

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "every column in the fact is either a foreign key to a dimension or a measure")
    return s + svg_close()


def f2_slice_dice(lang: str = "en") -> str:
    """Three dimensions as orthogonal axes; highlighting one slice intersection."""
    W, H = 900, 420
    s = svg_open(W, H, "Slice and dice: same facts, different dimensions")

    s += text(40, 44, "Slice and dice — same facts, pivoted along different dimensions",
              15.5, INK, weight="800")
    s += text(40, 64, "you do not create new facts; you rearrange the ones you have",
              11.5, MUTE, italic=True)

    # Three horizontal bands representing three dimensions
    band_x = 40
    band_w = 640
    band_h = 62
    band_gap = 16
    bands = (
        ("Organization", ("Academic Affairs", "Student Services",
                          "Finance & Admin", "President's Office"),
         CORAL, CORAL_T),
        ("Date (fiscal year)", ("FY 2022", "FY 2023", "FY 2024", "FY 2025"),
         INK, INK_T),
        ("Fund", ("11001 - General", "22005 - Auxiliary",
                  "33012 - Restricted", "44008 - Grant"),
         MUTE, PAPER),
    )

    band_labels = []
    for i, (dim_name, segments, accent, tint) in enumerate(bands):
        by = 100 + i * (band_h + band_gap)
        # Dimension label on the left
        s += text(band_x, by - 10, dim_name, 11.5, MUTE,
                  anchor="start", weight="700", spacing="0.4")

        seg_w = band_w / len(segments)
        for j, seg_label in enumerate(segments):
            sx = band_x + j * seg_w
            is_highlight = j == 2  # highlight the third segment
            fill = tint if is_highlight else PAPER
            stroke = accent if is_highlight else LINE
            sw = 2.2 if is_highlight else 1.0
            s += rrect(sx + 2, by, seg_w - 4, band_h, 8, fill, stroke, sw)
            txt_color = accent if is_highlight else INK
            s += text(sx + seg_w / 2, by + band_h / 2 + 4, seg_label,
                      11.5, txt_color, anchor="middle", weight="700")
        band_labels.append((band_x, by, band_w, band_h))

    # Highlight stripe — vertical band through the highlighted segments
    # The third segment of each band is highlighted, centered at 40 + 2.5 * seg_w
    stripe_x = band_x + 2.5 * (band_w / 4)
    stripe_w = band_w / 4 - 4

    # Vertical connector showing "this is the slice"
    top_y = 100 + 0 * (band_h + band_gap)
    bot_y = 100 + 2 * (band_h + band_gap) + band_h

    # A vertical coral band connecting the three highlighted segments
    s += rrect(stripe_x, top_y, stripe_w, bot_y - top_y, 10,
               "none", CORAL, 2.4, dash="6 4")

    # Annotation on the right
    annot_x = band_x + band_w + 30
    annot_cy = (top_y + bot_y) / 2
    s += text(annot_x + 16, annot_cy - 8, "the slice:", 10.5, CORAL,
              anchor="start", weight="800", spacing="0.5")
    s += text(annot_x + 16, annot_cy + 10, "Academic Affairs", 11, INK,
              anchor="start", weight="700")
    s += text(annot_x + 16, annot_cy + 26, "FY 2024", 11, INK,
              anchor="start", weight="700")
    s += text(annot_x + 16, annot_cy + 42, "11001 - General", 11, INK,
              anchor="start", weight="700")

    # Result box at the bottom
    s += rrect(40, bot_y + 24, W - 80, 44, 12, CORAL_T, CORAL, 2.0)
    s += text(W / 2, bot_y + 42, "SUM(budgeted_amt)", 12, CORAL,
              anchor="middle", weight="800", mono=True)
    s += text(W / 2, bot_y + 59, "$1,847,200 — one number, sliced by org, year, and fund",
              11.5, INK, anchor="middle")

    s += hline(40, H - 25, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "the same fact table answers every question — only the GROUP BY changes")
    return s + svg_close()


# ===========================================================================
# F3 - Star schema: one fact table, dimensions on spokes
# ===========================================================================
def f3_star_shape(lang: str = "en") -> str:
    """The literal star shape: one fact table consuming five dimension keys."""
    W, H = 720, 480
    s = svg_open(W, H, "The star schema shape")

    hub_x, hub_y = 250, 175
    hub_w, hub_h = 220, 110
    hub_cx, hub_cy = hub_x + hub_w / 2, hub_y + hub_h / 2

    dim_w, dim_h = 166, 72
    dims = (
        ("dim_position", "the slot", 277, 76, 360, 150, hub_cx, hub_y,
         "position_key", 360, 160),
        ("dim_employee", "who fills it", 514, 132, 514, 168, hub_x + hub_w, 218,
         "employee_key", 496, 188),
        ("dim_org", "where it reports", 462, 330, 492, 330, hub_x + hub_w - 34,
         hub_y + hub_h, "org_key", 466, 303),
        ("dim_fund", "who pays", 92, 330, 228, 330, hub_x + 34,
         hub_y + hub_h, "fund_key", 254, 303),
        ("dim_date", "which month", 40, 132, 206, 168, hub_x, 218,
         "date_key", 224, 188),
    )

    # Spokes first; cards and hub sit on top.
    for _, _, _, _, x1, y1, x2, y2, fk, lx, ly in dims:
        s += arrow(x1, y1, x2, y2, CORAL, 2.4)
        s += text(lx, ly, fk, 10.5, MUTE, anchor="middle",
                  weight="700", mono=True, italic=True)

    for name, desc, x, y, *_ in dims:
        s += rrect(x, y, dim_w, dim_h, 12, PAPER, INK, 1.6)
        s += text(x + dim_w / 2, y + 29, name, 12.2, INK,
                  anchor="middle", weight="800", mono=True)
        s += text(x + dim_w / 2, y + 50, desc, 11, MUTE,
                  anchor="middle", italic=True)

    s += rrect(hub_x, hub_y, hub_w, hub_h, 14, CORAL, CORAL, 0)
    s += text(hub_cx, hub_cy - 7, "fct_position_budget", 19, CREAM,
              anchor="middle", weight="900", mono=True)
    s += text(hub_cx, hub_cy + 23, "the central fact", 12, CREAM,
              anchor="middle", weight="600", italic=True)

    s += hline(40, H - 38, W - 80, color=LINE)
    s += text(W / 2, H - 18,
              "five dimensions, one fact, one hop each - that is the star",
              12.5, MUTE, anchor="middle", italic=True)
    return s + svg_close()


def f3_grain(lang: str = "en") -> str:
    """One fct_position_budget row magnified into keys and measures."""
    W, H = 720, 380
    s = svg_open(W, H, "One row of fct_position_budget - the grain")

    # Header strip
    s += rrect(0, 0, W, 72, 0, CREAM, CREAM, 0)
    s += text(40, 31, "One row of", 15.5, INK, weight="800")
    s += text(132, 31, "fct_position_budget", 15.5, CORAL,
              weight="800", mono=True)
    s += text(324, 31, "- the grain", 15.5, INK, weight="800")
    s += text(40, 53,
              "five FKs + two measures = one (position, fund, month) snapshot",
              11.5, MUTE, italic=True)
    s += hline(40, 70, W - 80, color=LINE)

    card_x, card_y = 30, 90
    card_w, card_h = 660, 100
    s += rrect(card_x, card_y, card_w, card_h, 14, PAPER, INK, 2.0)

    col_pad = 14
    gap = 6
    cell_w = (card_w - 2 * col_pad - 6 * gap) / 7
    cell_h = 76
    cell_y = card_y + 12
    x0 = card_x + col_pad

    cells = (
        ("position_key", "100123", "the slot", "itself", CORAL_T, CORAL),
        ("employee_key", "47281", "the person", "filling it", CORAL_T, CORAL),
        ("org_key", "INFO_OPS", "the org it", "reports to", CORAL_T, CORAL),
        ("fund_key", "11-A", "the money", "source", CORAL_T, CORAL),
        ("date_key", "2025-08", "which month", "snapshot", CORAL_T, CORAL),
        ("budgeted_amt", "$8,420", "planned spend,", "dollars", PAPER, INK),
        ("actual_amt", "$8,420", "actual spend,", "dollars", PAPER, INK),
    )

    label_y = cell_y + cell_h + 36
    label_w, label_h = 88, 46

    for i, (col, val, line1, line2, fill, stroke) in enumerate(cells):
        cx = x0 + i * (cell_w + gap)
        center = cx + cell_w / 2
        is_fk = stroke == CORAL
        txt_color = CORAL if is_fk else INK
        val_size = 14 if is_fk else 15

        s += rrect(cx, cell_y, cell_w, cell_h, 8, fill, stroke, 1.6)
        s += text(center, cell_y + 25, col, 11, txt_color,
                  anchor="middle", weight="700", mono=True)
        s += text(center, cell_y + 52, val, val_size, INK,
                  anchor="middle", weight="800", mono=True)

        s += arrow(center, cell_y + cell_h + 2,
                   center, label_y - 3, stroke, 1.6)
        s += rrect(center - label_w / 2, label_y, label_w, label_h, 10,
                   PAPER, MUTE, 1.2, dash="4 3")
        s += text(center, label_y + 20, line1, 11, INK,
                  anchor="middle", weight="700")
        s += text(center, label_y + 36, line2, 11, INK,
                  anchor="middle", weight="700")

    s += hline(40, H - 46, W - 80, color=LINE)
    s += text(W / 2, H - 24,
              "grain: one row = one (position, fund, month)",
              12.5, INK, anchor="middle", weight="700", italic=True)
    return s + svg_close()


# ===========================================================================
# F4 - Slowly changing dimensions: Type 1/2/3 and versioned row joins
# ===========================================================================
def f4_three_types(lang: str = "en") -> str:
    """The same title change rendered as SCD Type 1, Type 2, and Type 3."""
    W, H = 840, 360
    s = svg_open(W, H, "Three slowly changing dimension choices")

    s += text(40, 34, "One source change - three warehouse choices",
              15.5, INK, weight="800")
    s += text(40, 55,
              "position 100123 is retitled from Director of IT to Director of Digital Transformation",
              11.5, MUTE, italic=True)

    panel_y = 82
    panel_w = 260
    panel_h = 232
    gap = 20
    xs = (20, 20 + panel_w + gap, 20 + 2 * (panel_w + gap))

    def panel(x, label, accent, fill):
        out = rrect(x, panel_y, panel_w, panel_h, 14, fill, accent, 1.8)
        out += text(x + panel_w / 2, panel_y + 24, label, 12, accent,
                    anchor="middle", weight="900", spacing="0.6")
        return out

    def row_two(x, y, code, lines, stroke, fill=PAPER):
        row_w = 232
        code_w = 58
        title_w = 160
        row_h = 48 if len(lines) == 1 else 58
        cx = x + 10
        out = rrect(cx, y, row_w, row_h, 8, fill, stroke, 1.4)
        out += rrect(cx + 6, y + 8, code_w, row_h - 16, 6,
                     PAPER, LINE, 1.0)
        out += rrect(cx + 64, y + 8, title_w, row_h - 16, 6,
                     PAPER, LINE, 1.0)
        out += text(cx + 6 + code_w / 2, y + row_h / 2 + 4, code,
                    11, INK, anchor="middle", weight="800", mono=True)
        if len(lines) == 1:
            out += text(cx + 64 + title_w / 2, y + row_h / 2 + 4,
                        lines[0], 11, INK, anchor="middle",
                        weight="800")
        else:
            out += text(cx + 64 + title_w / 2, y + row_h / 2 - 3,
                        lines[0], 10.5, INK, anchor="middle",
                        weight="800")
            out += text(cx + 64 + title_w / 2, y + row_h / 2 + 13,
                        lines[1], 10.5, INK, anchor="middle",
                        weight="800")
        return out

    def type2_row(x, y, key, title_lines, detail, stroke, fill):
        row_w = 232
        row_h = 66
        cx = x + 10
        key_w = 58
        code_w = 52
        title_w = 106
        out = rrect(cx, y, row_w, row_h, 8, fill, stroke, 1.6)
        out += rrect(cx + 6, y + 8, key_w, 34, 6, PAPER, LINE, 1.0)
        out += rrect(cx + 68, y + 8, code_w, 34, 6, PAPER, LINE, 1.0)
        out += rrect(cx + 124, y + 8, title_w, 34, 6, PAPER, LINE, 1.0)
        out += text(cx + 35, y + 27, key, 8.5, stroke,
                    anchor="middle", weight="800", mono=True)
        out += text(cx + 94, y + 27, "100123", 8.5, INK,
                    anchor="middle", weight="800", mono=True)
        out += text(cx + 177, y + 21, title_lines[0], 8.5, INK,
                    anchor="middle", weight="800")
        out += text(cx + 177, y + 33, title_lines[1], 8.5, INK,
                    anchor="middle", weight="800")
        out += text(cx + row_w / 2, y + 55, detail, 9, MUTE,
                    anchor="middle", weight="700", mono=True)
        return out

    # Type 1: overwrite.
    x = xs[0]
    s += panel(x, "TYPE 1", AMBER, AMBER_T)
    s += text(x + 17, 124, "before", 9.5, MUTE, weight="800")
    s += row_two(x, 130, "100123", ("Director of IT",), AMBER)
    s += arrow(x + 74, 181, x + 153, 218, AMBER, 2.2, bow=30)
    s += text(x + panel_w / 2, 206, "history lost", 10, AMBER_D,
              anchor="middle", weight="800", italic=True)
    s += text(x + 17, 238, "after", 9.5, MUTE, weight="800")
    s += row_two(x, 244, "100123",
                 ("Director of Digital", "Transformation"), AMBER)

    # Type 2: retire and insert.
    x = xs[1]
    s += panel(x, "TYPE 2", CORAL, CORAL_T)
    s += type2_row(x, 122, "key=1042", ("Director", "of IT"),
                   "end=2024-08-31  current=F", CORAL, PAPER)
    s += arrow(x + panel_w / 2, 191, x + panel_w / 2, 220, CORAL, 2.0)
    s += text(x + panel_w / 2 + 14, 207, "retire + insert", 9.5, CORAL,
              anchor="start", weight="800")
    s += type2_row(x, 224, "key=1087", ("Director of", "Digital Transf."),
                   "start=2024-09-01  current=T", CORAL, PAPER)

    # Type 3: one row, one previous-value column.
    x = xs[2]
    s += panel(x, "TYPE 3", INK, INK_T)
    row_x, row_y = x + 10, 150
    s += rrect(row_x, row_y, 232, 92, 8, PAPER, INK, 1.5)
    cell_specs = (
        (row_x + 8, 56, ("100123",), "position"),
        (row_x + 70, 100, ("Director of", "Digital Transf."), "title"),
        (row_x + 176, 48, ("Director", "of IT"), "previous"),
    )
    for cx, cw, lines, label in cell_specs:
        s += rrect(cx, row_y + 10, cw, 58, 6, PAPER, LINE, 1.0)
        s += text(cx + cw / 2, row_y + 84, label, 7.5, MUTE,
                  anchor="middle", weight="700", mono=True)
        if len(lines) == 1:
            s += text(cx + cw / 2, row_y + 43, lines[0], 8.5, INK,
                      anchor="middle", weight="800", mono=True)
        else:
            s += text(cx + cw / 2, row_y + 36, lines[0], 8.5, INK,
                      anchor="middle", weight="800")
            s += text(cx + cw / 2, row_y + 50, lines[1], 8.5, INK,
                      anchor="middle", weight="800")
    s += text(x + panel_w / 2, 268, "only one step back", 10, INK,
              anchor="middle", weight="800", italic=True)

    # One-line consequences below each panel. Small but intentionally exact.
    consequences = (
        (xs[0] + panel_w / 2,
         "August report, rerun in October, silently shows new title."),
        (xs[1] + panel_w / 2,
         "August report, rerun in October, still shows old title."),
        (xs[2] + panel_w / 2,
         "Knows the prior title. Forgets the one before that."),
    )
    for cx, line in consequences:
        s += text(cx, 338, line, 7.1, MUTE, anchor="middle", italic=True)

    return s + svg_close()


def f4_versioned_row(lang: str = "en") -> str:
    """One natural position over time, with facts pointing to row versions."""
    W, H = 720, 380
    s = svg_open(W, H, "One position over time as versioned rows")

    s += text(40, 34, "dim_position keeps the chain of versions",
              15.5, INK, weight="800")
    s += text(40, 55,
              "facts store the surrogate position_key for the version current on their date",
              11.5, MUTE, italic=True)

    s += text(40, 78, "dim_position", 11.5, INK,
              weight="900", mono=True)

    row_x = 40
    row_w = 640
    row_h = 38
    row_gap = 8
    col_gap = 4
    col_w = (68, 60, 198, 112, 100, 72)
    headers = ("key", "code", "title", "start", "end", "current")
    rows = (
        (96, ("key=1001", "100123", "Manager of IT Operations",
              "start=2012-06-01", "end=2019-03-14", "current=F"),
         PAPER, LINE, INK),
        (96 + row_h + row_gap,
         ("key=1042", "100123", "Director of IT",
          "start=2019-03-15", "end=2024-08-31", "current=F"),
         PAPER, LINE, INK),
        (96 + 2 * (row_h + row_gap),
         ("key=1087", "100123", "Director of Digital Transf.",
          "start=2024-09-01", "end=NULL", "current=T"),
         CORAL_T, CORAL, CORAL),
    )

    for y, vals, fill, stroke, accent in rows:
        s += rrect(row_x, y, row_w, row_h, 8, fill, stroke, 1.5)
        cx = row_x + 5
        for i, (cw, val) in enumerate(zip(col_w, vals)):
            s += rrect(cx, y + 5, cw, row_h - 10, 5,
                       PAPER, LINE if stroke == CORAL else stroke, 0.9)
            val_color = accent if i == 0 or y == rows[-1][0] else INK
            size = 10.5 if i != 5 else 10
            s += text(cx + cw / 2, y + 25, val, size, val_color,
                      anchor="middle", weight="800", mono=True)
            cx += cw + col_gap

    # Quiet column labels above the first row.
    cx = row_x + 5
    for cw, header in zip(col_w, headers):
        s += text(cx + cw / 2, 92, header, 7.5, MUTE,
                  anchor="middle", weight="700", mono=True)
        cx += cw + col_gap

    s += text(40, 240, "fct_position_budget", 11.5, INK,
              weight="900", mono=True)

    facts = (
        (150, 296, "Apr 2015 - pk=1001", 96, INK),
        (360, 296, "Nov 2022 - pk=1042", 96 + row_h + row_gap, INK),
        (570, 296, "Oct 2024 - pk=1087", 96 + 2 * (row_h + row_gap), CORAL),
    )
    for cx, cy, label, target_y, color in facts:
        s += arrow(cx, cy - 18, cx, target_y + row_h + 3,
                   color, 2.0, bow=-18)
        s += pill(cx, cy, 156, label,
                  CORAL_T if color == CORAL else PAPER,
                  color, color, sw=1.8, size=10.5, mono=True)

    # Bottom time rail.
    rail_x, rail_y, rail_w, rail_h = 60, 340, 600, 22
    s += rrect(rail_x, rail_y, rail_w, rail_h, rail_h / 2,
               AMBER_T, AMBER, 1.4)
    s += arrow(rail_x + 24, rail_y + rail_h / 2,
               rail_x + rail_w - 28, rail_y + rail_h / 2,
               AMBER, 2.0)
    s += text(W / 2, rail_y + 15, "time ->", 11, AMBER_D,
              anchor="middle", weight="900", mono=True)

    s += text(W / 2, 328,
              "the fact's surrogate key resolves the version - no BETWEEN logic in the query",
              11.5, MUTE, anchor="middle", weight="700", italic=True)

    return s + svg_close()


# ===========================================================================
# F7 - Three fact table patterns and the accumulating snapshot revisit pattern
# ===========================================================================
def f7_three_patterns(lang: str = "en") -> str:
    """Same applicant rendered as transaction, periodic, and accumulating facts."""
    W, H = 720, 360
    s = svg_open(W, H, "Three fact table patterns for one applicant")

    s += text(40, 34, "Same applicant - three fact table patterns",
              15.5, INK, weight="800")
    s += text(40, 55, "Maria, applicant 38201, modeled at three different grains",
              11.5, MUTE, italic=True)

    panel_y = 80
    panel_w = 220
    panel_h = 230
    gap = 13
    xs = (17, 17 + panel_w + gap, 17 + 2 * (panel_w + gap))

    def panel(x, label, stroke, fill):
        out = rrect(x, panel_y, panel_w, panel_h, 14, fill, stroke, 1.8)
        out += text(x + panel_w / 2, panel_y + 25, label, 12,
                    stroke, anchor="middle", weight="900", spacing="0.4")
        return out

    x = xs[0]
    s += panel(x, "TRANSACTION", INK, PAPER)
    events = (
        "2026-03-15 09:12 inquiry",
        "2026-04-02 14:31 visit",
        "2026-05-18 11:08 submit",
        "2026-06-30 16:05 decision",
    )
    for i, event in enumerate(events):
        y = panel_y + 52 + i * 32
        s += rrect(x + 16, y, 188, 24, 7, PAPER, LINE, 1.1)
        s += text(x + panel_w / 2, y + 16, event, 10.5, INK,
                  anchor="middle", weight="700", mono=True)
    s += text(x + panel_w / 2, panel_y + panel_h - 34,
              "one row per event,", 10.5, MUTE, anchor="middle",
              italic=True, weight="700")
    s += text(x + panel_w / 2, panel_y + panel_h - 17,
              "append-only.", 10.5, MUTE, anchor="middle",
              italic=True, weight="700")

    x = xs[1]
    s += panel(x, "PERIODIC SNAPSHOT", INK, PAPER)
    months = ("Jan", "Feb", "Mar", "Apr")
    row_x = x + 10
    row_y = panel_y + 50
    row_w = 200
    row_h = 25
    for i, month in enumerate(months):
        y = row_y + i * 30
        s += rrect(row_x, y, row_w, row_h, 7, PAPER, LINE, 1.1)
        parts = (
            (row_x + 4, 78, "entity=38201", INK),
            (row_x + 87, 60, f"month={month}", CORAL if month == "Mar" else INK),
            (row_x + 152, 44, "$58400", INK),
        )
        for cx, cw, label, color in parts:
            s += rrect(cx, y + 5, cw, row_h - 10, 4,
                       CORAL_T if color == CORAL else PAPER,
                       CORAL if color == CORAL else LINE, 0.9)
            s += text(cx + cw / 2, y + 17, label, 9.5, color,
                      anchor="middle", weight="800", mono=True)
    s += text(x + panel_w / 2, panel_y + panel_h - 40,
              "one row per (entity x period),", 9.7, MUTE,
              anchor="middle", italic=True, weight="700")
    s += text(x + panel_w / 2, panel_y + panel_h - 22,
              "taken on schedule.", 10.5, MUTE, anchor="middle",
              italic=True, weight="700")

    x = xs[2]
    s += panel(x, "ACCUMULATING SNAPSHOT", CORAL, CORAL_T)
    s += rrect(x + 14, panel_y + 54, 192, 92, 9, PAPER, CORAL, 1.8)
    s += text(x + panel_w / 2, panel_y + 73, "one applicant row",
              10, CORAL, anchor="middle", weight="900", mono=True)
    acc_cells = (
        (x + 22, panel_y + 85, 62, "inquiry_dt:", "Mar 15", CORAL_T, CORAL),
        (x + 89, panel_y + 85, 48, "app_dt:", "May 18", CORAL_T, CORAL),
        (x + 142, panel_y + 85, 62, "decision_dt:", "___", PAPER, MUTE),
        (x + 22, panel_y + 116, 62, "enrolled_dt:", "___", PAPER, MUTE),
        (x + 89, panel_y + 116, 48, "count:", "1", CORAL_T, CORAL),
    )
    for cx, cy, cw, label, value, fill, stroke in acc_cells:
        s += rrect(cx, cy, cw, 25, 5, fill, stroke, 1.1)
        s += text(cx + cw / 2, cy + 10, label, 7.4, stroke,
                  anchor="middle", weight="800", mono=True)
        s += text(cx + cw / 2, cy + 19, value, 8.8, INK,
                  anchor="middle", weight="800", mono=True)
    s += text(x + panel_w / 2, panel_y + panel_h - 44,
              "one row per entity,", 10.5, CORAL, anchor="middle",
              italic=True, weight="800")
    s += text(x + panel_w / 2, panel_y + panel_h - 27,
              "REVISITED as milestones happen.", 9.6, CORAL,
              anchor="middle", italic=True, weight="900")

    s += hline(40, H - 28, W - 80, color=LINE)
    s += caption(W, H - 11,
                 "transaction rows append; snapshots either repeat on schedule or revisit one row")
    return s + svg_close()


def f7_revisit_pattern(lang: str = "en") -> str:
    """One admissions pipeline row shown filling in over time."""
    W, H = 720, 380
    s = svg_open(W, H, "Accumulating snapshot row revisited over time")

    s += text(40, 30, "One fct_admissions_pipeline row, revisited",
              15.5, INK, weight="800")
    s += text(40, 51,
              "most date_keys are NULL at insert; milestones fill in left to right",
              11.5, MUTE, italic=True)

    axis_x, axis_y, axis_w = 70, 78, 580
    s += hline(axis_x, axis_y, axis_w, color=LINE, sw=1.7)
    ticks = (
        ("2026-03-15", "inquiry"),
        ("2026-04-02", "visit"),
        ("2026-05-18", "submit"),
        ("2026-06-30", "decision"),
        ("2026-08-15", "enrolled"),
    )
    for i, (date, label) in enumerate(ticks):
        x = axis_x + i * (axis_w / 4)
        s += rrect(x - 1.2, axis_y - 6, 2.4, 12, 1.2, INK, INK, 0)
        s += text(x, axis_y - 16, date, 8.8, INK,
                  anchor="middle", weight="800", mono=True)
        s += text(x, axis_y + 23, label, 9.5, MUTE,
                  anchor="middle", weight="700")

    cols = (
        ("applicant_key", 92),
        ("inquiry_dt", 84),
        ("app_dt", 72),
        ("decision_dt", 88),
        ("enrolled_dt", 88),
        ("count", 42),
    )
    row_x = 120
    row_w = sum(w for _, w in cols) + 5 * 5
    row_h = 36
    row_gap = 12
    header_y = 102
    y0 = 140

    s += text(40, header_y + 22, "state", 9.5, MUTE,
              weight="800", mono=True)
    cx = row_x
    for label, cw in cols:
        s += text(cx + cw / 2, header_y + 22, label, 9.2, MUTE,
                  anchor="middle", weight="800", mono=True)
        cx += cw + 5

    rows = (
        ("Mar 15", ("38201", "20260315", "—", "—", "—", "1"), 1),
        ("May 18", ("38201", "20260315", "20260518", "—", "—", "1"), 2),
        ("Jun 30", ("38201", "20260315", "20260518", "20260630", "—", "1"), 3),
        ("Aug 15", ("38201", "20260315", "20260518", "20260630", "20260815", "1"), 4),
    )
    for r, (state, vals, new_idx) in enumerate(rows):
        y = y0 + r * (row_h + row_gap)
        s += text(40, y + 23, state, 10.5, INK, weight="800", mono=True)
        s += rrect(row_x - 7, y - 4, row_w + 14, row_h + 8, 10,
                   PAPER, LINE, 1.2)
        cx = row_x
        for i, ((_, cw), val) in enumerate(zip(cols, vals)):
            if val == "—":
                fill, stroke, txt = PAPER, LINE, MUTE
            elif i == new_idx:
                fill, stroke, txt = CORAL_T, CORAL, CORAL
            else:
                fill, stroke, txt = INK_T, INK, INK
            s += rrect(cx, y, cw, row_h, 6, fill, stroke, 1.2)
            size = 10.5 if val != "—" else 15
            s += text(cx + cw / 2, y + 23, val, size, txt,
                      anchor="middle", weight="800", mono=True)
            cx += cw + 5

    s += rrect(70, 340, 580, 28, 14, CORAL_T, CORAL, 1.5)
    s += text(W / 2, 359, "Same applicant_key. Same row. Revisited as milestones happen.",
              12, CORAL, anchor="middle", weight="900")
    return s + svg_close()


# ===========================================================================
# F8 - Factless facts: event sparsity, coverage density, and artifact counts
# ===========================================================================
def f8_event_vs_coverage(lang: str = "en") -> str:
    """Sparse event-factless rows contrasted with dense coverage rows."""
    W, H = 720, 420
    s = svg_open(W, H, "Event factless versus coverage factless")

    s += text(40, 32, "Factless facts: events are sparse; coverage is dense",
              15.5, INK, weight="800")
    s += text(40, 53,
              "one attendance question, modeled as present-only rows or a complete roster",
              11.5, MUTE, italic=True)

    left_x, right_x = 22, 366
    panel_y, panel_w, panel_h = 78, 332, 284
    for x, title, subtitle in (
        (left_x, "Attendance Events", "event factless"),
        (right_x, "Attendance Coverage Roster", "coverage factless"),
    ):
        s += rrect(x, panel_y, panel_w, panel_h, 14, PAPER, INK, 1.6)
        s += text(x + panel_w / 2, panel_y + 23, title, 12, INK,
                  anchor="middle", weight="900")
        s += text(x + panel_w / 2, panel_y + 40, subtitle, 9.5, MUTE,
                  anchor="middle", weight="800", italic=True)

    students = ("38201", "38202", "38203", "38204")
    dates = ("20260901", "20260902", "20260903", "20260904", "20260905")
    absent = {
        ("38201", "20260903"), ("38201", "20260905"),
        ("38202", "20260902"), ("38202", "20260904"),
        ("38203", "20260901"), ("38203", "20260905"),
        ("38204", "20260903"), ("38204", "20260904"),
    }
    coverage_rows = [
        (student, date, "4287", "Absent" if (student, date) in absent else "Present", "1")
        for student in students
        for date in dates
    ]
    event_rows = [
        (student, date, "4287", "1")
        for student, date, course, status, count in coverage_rows
        if status == "Present"
    ]

    lx = left_x + 15
    ly = panel_y + 58
    left_cols = (66, 72, 68, 88)
    left_headers = ("student_key", "date_key", "course_key", "attendance_count")
    cx = lx
    for header, cw in zip(left_headers, left_cols):
        s += rrect(cx, ly, cw, 20, 4, INK_T, LINE, 0.9)
        s += text(cx + cw / 2, ly + 13, header, 7.5, INK,
                  anchor="middle", weight="800", mono=True)
        cx += cw + 2
    for r, row in enumerate(event_rows):
        y = ly + 24 + r * 13
        cx = lx
        for val, cw in zip(row, left_cols):
            s += rrect(cx, y, cw, 11, 3, PAPER, LINE, 0.7)
            s += text(cx + cw / 2, y + 8.3, val, 7.2, INK,
                      anchor="middle", weight="700", mono=True)
            cx += cw + 2
    s += text(left_x + panel_w / 2, panel_y + panel_h - 22,
              "Sparse. Only events present.", 9.5, MUTE,
              anchor="middle", italic=True, weight="700")
    s += text(left_x + panel_w / 2, panel_y + panel_h - 7,
              "'Who was absent?' needs a roster compare.", 9.2, MUTE,
              anchor="middle", italic=True, weight="700")

    rx = right_x + 14
    ry = panel_y + 58
    right_cols = (58, 58, 58, 62, 64)
    right_headers = ("student_key", "date_key", "course_key", "status_key", "coverage_count")
    cx = rx
    for header, cw in zip(right_headers, right_cols):
        s += rrect(cx, ry, cw, 18, 4, INK_T, LINE, 0.9)
        s += text(cx + cw / 2, ry + 12, header, 6.6, INK,
                  anchor="middle", weight="800", mono=True)
        cx += cw + 2
    for r, row in enumerate(coverage_rows):
        y = ry + 21 + r * 8.6
        cx = rx
        for i, (val, cw) in enumerate(zip(row, right_cols)):
            is_absent = i == 3 and val == "Absent"
            s += rrect(cx, y, cw, 7.8, 2,
                       CORAL_T if is_absent else PAPER,
                       CORAL if is_absent else LINE,
                       0.7)
            s += text(cx + cw / 2, y + 6.0, val, 6.1,
                      CORAL if is_absent else INK,
                      anchor="middle", weight="800" if is_absent else "700",
                      mono=True)
            cx += cw + 2
    s += text(right_x + panel_w / 2, panel_y + panel_h - 22,
              "Dense. Every scope cell present.", 9.5, CORAL,
              anchor="middle", italic=True, weight="800")
    s += text(right_x + panel_w / 2, panel_y + panel_h - 7,
              "'Who was absent?' is one WHERE filter.", 9.2, CORAL,
              anchor="middle", italic=True, weight="800")

    s += hline(40, H - 28, W - 80, color=LINE)
    s += caption(W, H - 11,
                 "same 4 students x 5 days: 12 present events versus 20 coverage rows")
    return s + svg_close()


def f8_count_artifact(lang: str = "en") -> str:
    """A factless fact row with the count artifact highlighted."""
    W, H = 720, 280
    s = svg_open(W, H, "Factless fact row with a count artifact")

    s += text(40, 35, "Factless fact - every column is an FK except the artifact count",
              15.5, INK, weight="800")
    s += text(40, 57,
              "the row records that a registration relationship exists",
              11.5, MUTE, italic=True)

    card_x, card_y = 36, 88
    card_w, card_h = 648, 78
    s += rrect(card_x, card_y, card_w, card_h, 14, PAPER, INK, 1.8)

    col_w = (104, 118, 104, 104, 150)
    labels = (
        "term_key=202610",
        "student_key=38201",
        "course_key=4287",
        "faculty_key=215",
        "registration_count=1",
    )
    cx = card_x + 16
    reg_center = 0
    for i, (cw, label) in enumerate(zip(col_w, labels)):
        is_artifact = i == 4
        s += rrect(cx, card_y + 16, cw, 46, 7,
                   CORAL_T if is_artifact else PAPER,
                   CORAL if is_artifact else LINE,
                   2.2 if is_artifact else 1.1)
        s += text(cx + cw / 2, card_y + 44, label, 10,
                  CORAL if is_artifact else INK,
                  anchor="middle", weight="900" if is_artifact else "800",
                  mono=True)
        if is_artifact:
            reg_center = cx + cw / 2
        cx += cw + 6

    s += arrow(reg_center, card_y + 66, reg_center, 196, CORAL, 2.2)
    s += text(reg_center, 218, "the useful artifact", 13, CORAL,
              anchor="middle", weight="900")
    s += text(reg_center, 236, "SUM(registration_count)",
              10.5, INK, anchor="middle", weight="800", mono=True)
    s += text(reg_center, 252, "is self-documenting;",
              10.5, INK, anchor="middle", weight="700")
    s += text(reg_center, 268, "COUNT(any_key) reads like a riddle.",
              10.2, MUTE, anchor="middle", italic=True)

    s += hline(40, H - 8, W - 80, color=LINE)
    return s + svg_close()


# ===========================================================================
# F5 - ETL from Banner with Windmill: incremental load and schedule
# ===========================================================================
def f5_etl_pipeline(lang: str = "en") -> str:
    """Extract, transform, load, and advance the watermark only on success."""
    W, H = 900, 380
    s = svg_open(W, H, "ETL from Banner with a watermark")

    s += text(40, 34, "Banner to warehouse - incremental ETL",
              15.5, INK, weight="800")
    s += text(40, 55,
              "extract with a watermark, transform in staging, load idempotently",
              11.5, MUTE, italic=True)

    # Text-width audit at mono 9.5:
    # predicate has 32 chars -> 32 * 9.5 * 0.6 = 182.4px; 196px cell fits.
    # fct_position_budget has 19 chars -> 19 * 11 * 0.6 = 125.4px; 150px fits.
    stage_y = 100
    stage_w = 200
    stage_h = 104
    left_x, mid_x, right_x = 50, 350, 650
    cy = stage_y + 55

    # Stage 1: Extract from Banner.
    s += circle_num(left_x + 24, stage_y + 22, "1", CORAL)
    s += rrect(left_x, stage_y, stage_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(left_x + stage_w / 2, stage_y + 25, "EXTRACT",
              11, CORAL, anchor="middle", weight="900", spacing="0.6")
    s += text(left_x + stage_w / 2, stage_y + 49, "BANNER",
              15, INK, anchor="middle", weight="900", mono=True)
    chip_y = stage_y + 77
    for cx, label in ((left_x + 38, "NBBPOSN"),
                      (left_x + 100, "NBRPLBD"),
                      (left_x + 162, "SPRIDEN")):
        s += pill(cx, chip_y, 56, label, CORAL_T, CORAL, CORAL,
                  sw=1.4, size=8.8, mono=True)

    # Stage 2: Transform in staging.
    s += circle_num(mid_x + 24, stage_y + 22, "2", INK)
    s += rrect(mid_x, stage_y, stage_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(mid_x + stage_w / 2, stage_y + 25, "TRANSFORM",
              11, INK, anchor="middle", weight="900", spacing="0.6")
    s += text(mid_x + stage_w / 2, stage_y + 49, "STAGING",
              15, INK, anchor="middle", weight="900", mono=True)
    s += rrect(mid_x + 25, stage_y + 61, 140, 40, 8, PAPER, INK, 1.2)
    s += pill(mid_x + 42, stage_y + 78, 28, "fk",
              CORAL_T, CORAL, CORAL, sw=1.2, size=9.2, mono=True)
    s += text(mid_x + 112, stage_y + 75, "resolve",
              10.2, INK, anchor="middle", weight="800")
    s += text(mid_x + 112, stage_y + 90, "surrogate keys",
              10.2, INK, anchor="middle", weight="800")
    s += arrow(mid_x + stage_w / 2, stage_y + stage_h + 2,
               mid_x + stage_w / 2, stage_y + stage_h + 14,
               INK, 1.8)
    s += text(mid_x + stage_w / 2, stage_y + stage_h + 22,
              "SCD Type 2 lookups", 10.5, MUTE,
              anchor="middle", weight="700", italic=True)

    # Stage 3: Load to warehouse.
    s += circle_num(right_x + 24, stage_y + 22, "3", CORAL)
    s += rrect(right_x, stage_y, stage_w, stage_h, 14, PAPER, INK, 1.8)
    s += text(right_x + stage_w / 2, stage_y + 25, "LOAD",
              11, CORAL, anchor="middle", weight="900", spacing="0.6")
    s += text(right_x + stage_w / 2, stage_y + 49, "WAREHOUSE",
              15, INK, anchor="middle", weight="900", mono=True)
    s += pill(right_x + stage_w / 2, stage_y + 66, 100,
              "dim_position", CORAL_T, CORAL, CORAL,
              sw=1.4, size=10.2, mono=True)
    s += pill(right_x + stage_w / 2, stage_y + 91, 150,
              "fct_position_budget", CORAL_T, CORAL, CORAL,
              sw=1.4, size=10.2, mono=True)

    # Forward flow. Labels are kept wider than their rendered text.
    s += arrow(left_x + stage_w + 3, cy, mid_x - 5, cy, CORAL, 2.6)
    s += pill((left_x + stage_w + mid_x) / 2, 82, 230,
              "WHERE activity_date > :watermark",
              PAPER, CORAL, CORAL, sw=1.6, size=9.0, mono=True)
    s += arrow(mid_x + stage_w + 3, cy, right_x - 5, cy, CORAL, 2.6)
    s += pill((mid_x + stage_w + right_x) / 2, 82, 70, "UPSERT", PAPER, CORAL, CORAL,
              sw=1.6, size=10.5, mono=True)

    # Watermark feedback loop.
    wm_x, wm_y, wm_w, wm_h = 380, 264, 140, 42
    s += rrect(wm_x, wm_y, wm_w, wm_h, 10, AMBER_T, AMBER, 1.8)
    s += text(wm_x + wm_w / 2, wm_y + 26, "etl_watermark",
              11.5, AMBER_D, anchor="middle", weight="900", mono=True)
    s += arrow(right_x + 78, stage_y + stage_h + 8,
               wm_x + wm_w, wm_y + 18, AMBER, 2.0, bow=38)
    s += arrow(wm_x + 20, wm_y + 18,
               left_x + stage_w - 10, stage_y + stage_h + 10,
               AMBER, 2.0, bow=46)
    s += pill(wm_x + wm_w / 2, 240, 132, "advance on success",
              PAPER, AMBER, AMBER_D, sw=1.4, size=10.5, mono=False)

    s += hline(40, H - 40, W - 80, color=LINE)
    s += text(W / 2, H - 18,
              "Each stage is one Windmill step. The watermark is the memory.",
              12.5, AMBER_D, anchor="middle", weight="800")
    return s + svg_close()


def f5_schedule(lang: str = "en") -> str:
    """Seven nightly runs with one retry and watermark advance on success."""
    W, H = 720, 280
    s = svg_open(W, H, "Seven-day Windmill schedule")

    s += text(40, 32, "Nightly 02:00 runs - one retry, no lost watermark",
              15.5, INK, weight="800")
    s += text(40, 53,
              "the watermark advances after successful runs, not after failed attempts",
              11.5, MUTE, italic=True)

    axis_x, axis_w = 70, 580
    day_step = axis_w / 6
    days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    xs = [axis_x + i * day_step for i in range(7)]

    # Top row: day labels and 02:00 annotations.
    s += hline(axis_x, 82, axis_w, color=LINE, sw=1.6)
    for x, day in zip(xs, days):
        s += rrect(x - 1, 78, 2, 8, 1, LINE, LINE, 0)
        s += text(x, 69, day, 11.5, INK, anchor="middle", weight="800")
        s += text(x, 98, "02:00", 9.8, MUTE,
                  anchor="middle", weight="700", mono=True)

    # Middle row: run markers. Thursday fails, then a nearby retry recovers.
    run_top, run_h = 132, 42
    fail_i = 3
    retry_x = xs[fail_i] + 24
    for i, x in enumerate(xs):
        if i == fail_i:
            s += rrect(x - 3, run_top, 6, run_h, 3, AMBER, AMBER, 0)
            s += pill(x, run_top - 11, 24, "x", AMBER_T, AMBER, AMBER_D,
                      sw=1.4, size=10, mono=False)
        else:
            s += rrect(x - 3, run_top, 6, run_h, 3, CORAL, CORAL, 0)
            s += pill(x, run_top - 11, 24, "ok", CORAL, CORAL, CREAM,
                      sw=0, size=7.4, mono=False)

    s += rrect(retry_x - 3, run_top + 5, 6, run_h - 5, 3, CORAL, CORAL, 0)
    s += pill(retry_x + 38, run_top + 24, 76, "recovered",
              PAPER, CORAL, CORAL, sw=1.4, size=10, mono=False)
    s += text(retry_x, run_top - 6, "retry", 9.5, AMBER_D,
              anchor="middle", weight="800")

    # Bottom row: watermark track. It stays flat across the Thursday failure.
    track_x, track_y, track_w = 60, 220, 600
    s += text(track_x, track_y - 24, "watermark", 10.5, INK,
              weight="900", mono=True)
    s += hline(track_x, track_y, track_w, color=LINE, sw=3.0)
    s += rrect(xs[0] - 1.5, 216, 3, track_y - 216, 1.5, CORAL, CORAL, 0)

    events = (
        (xs[0], xs[1], 216, 210, True),
        (xs[1], xs[2], 210, 204, True),
        (xs[2], retry_x, 204, 204, False),
        (retry_x, xs[4], 204, 198, True),
        (xs[4], xs[5], 198, 192, True),
        (xs[5], xs[6], 192, 186, True),
        (xs[6], track_x + track_w, 186, 186, False),
    )
    for x1, x2, y1, y2, notch in events:
        s += hline(x1, y1, x2 - x1, color=CORAL, sw=3.0)
        if notch:
            s += rrect(x2 - 1.5, y2, 3, y1 - y2, 1.5, CORAL, CORAL, 0)

    # Failure annotation points to the flat section before the retry step.
    s += arrow(xs[fail_i] + 8, run_top + run_h + 4,
               xs[fail_i] + 16, 204, AMBER, 1.8, bow=24)
    s += text(xs[fail_i] + 54, 180, "watermark holds", 10.5, AMBER_D,
              weight="800")
    s += text(xs[fail_i] + 54, 195, "until recovery", 10.5, AMBER_D,
              weight="800")

    s += hline(40, H - 26, W - 80, color=LINE)
    s += caption(W, H - 9,
                 "one scheduled run per night; retries advance state only after success")
    return s + svg_close()


# ===========================================================================
# F6 - Semantic layer: warehouse, model, and measure reuse
# ===========================================================================
def f6_layers(lang: str = "en") -> str:
    """The warehouse, semantic model, and BI consumers as stacked layers."""
    W, H = 720, 380
    s = svg_open(W, H, "Three-layer semantic model cake")

    band_x, band_w = 40, 640
    band_h = 92
    chip_w, chip_h, chip_gap = 134, 26, 12
    chip_start = band_x + (band_w - (4 * chip_w + 3 * chip_gap)) / 2

    # Text-width audit:
    # fct_position_budget: 19 * 10.5 * 0.6 = 119.7px; 134px chip fits.
    # Total Budgeted: 14 * 11 * 0.6 = 92.4px; 134px chip fits.
    # dim_organization: 16 * 10.5 * 0.6 = 100.8px; 134px chip fits.
    layers = (
        (30, "BI CONSUMERS — reports & dashboards",
         ("Argos", "Power BI", "Tableau", "Scorecard"),
         "drag-and-drop; never write warehouse SQL directly",
         AMBER_T, AMBER, AMBER_D, False),
        (146, "SEMANTIC MODEL — business names & measures",
         ("Total Budgeted", "Total Actual", "Variance", "Variance %"),
         "one definition per measure, business vocabulary, security",
         CORAL_T, CORAL, CORAL, False),
        (262, "WAREHOUSE — facts & dimensions",
         ("fct_position_budget", "dim_position", "dim_organization",
          "dim_date"),
         "surrogate keys, SCD Type 2, Kimball star",
         INK_T, INK, INK, True),
    )

    for y, title, chips, note, fill, stroke, label_color, mono_chips in layers:
        s += rrect(band_x, y, band_w, band_h, 14, fill, stroke, 2.2)
        s += text(W / 2, y + 24, title, 14.2, label_color,
                  anchor="middle", weight="900")
        chip_y = y + 48
        for i, label in enumerate(chips):
            cx = chip_start + chip_w / 2 + i * (chip_w + chip_gap)
            s += rrect(cx - chip_w / 2, chip_y - chip_h / 2,
                       chip_w, chip_h, 8, PAPER, stroke, 1.3)
            s += text(cx, chip_y + 4, label, 10.5 if mono_chips else 11,
                      INK, anchor="middle", weight="800", mono=mono_chips)
        s += text(W / 2, y + 78, note, 11, MUTE,
                  anchor="middle", weight="700", italic=True)

    # Data flows upward through the stack; questions travel back down.
    for top_y, bottom_y in ((122, 146), (238, 262)):
        s += arrow(332, bottom_y - 3, 332, top_y + 5, CORAL, 2.2)
        s += arrow(388, top_y + 5, 388, bottom_y - 3,
                   AMBER, 1.8, dashed=True)
    s += text(316, 134, "data up", 9.8, CORAL,
              anchor="end", weight="800", italic=True)
    s += text(404, 134, "questions down", 9.8, AMBER_D,
              weight="800", italic=True)
    s += text(316, 250, "data up", 9.8, CORAL,
              anchor="end", weight="800", italic=True)
    s += text(404, 250, "questions down", 9.8, AMBER_D,
              weight="800", italic=True)

    return s + svg_close()


def f6_measure_reuse(lang: str = "en") -> str:
    """One semantic measure definition reused by multiple BI consumers."""
    W, H = 720, 340
    s = svg_open(W, H, "One measure definition reused everywhere")

    s += text(40, 32, "One definition, same value everywhere",
              15.5, INK, weight="800")
    s += text(40, 53,
              "Variance $ is defined once in the semantic model, then reused",
              11.5, MUTE, italic=True)

    source_x, source_y, source_w, source_h = 34, 112, 260, 112
    s += rrect(source_x, source_y, source_w, source_h, 16,
               CORAL_T, CORAL, 2.6)
    s += text(source_x + source_w / 2, source_y + 36,
              "SEMANTIC MODEL — Variance $", 14, CORAL,
              anchor="middle", weight="900")
    s += hline(source_x + 22, source_y + 52, source_w - 44,
               color=CORAL, sw=1.4)
    s += text(source_x + source_w / 2, source_y + 78,
              "= SUM(actual) - SUM(budgeted)", 12, INK,
              anchor="middle", weight="800", mono=True)
    s += text(source_x + source_w / 2, source_y + 98,
              "one canonical business rule", 10.8, MUTE,
              anchor="middle", weight="700", italic=True)

    # Text-width audit at the chosen sizes:
    # SEMANTIC MODEL — Variance $: 27 * 14 * 0.6 = 226.8px; 260px fits.
    # formula: 29 * 12 * 0.6 = 208.8px; 260px fits.
    # longest consumer title: 37 * 10.8 * 0.6 = 239.8px; 285px fits.
    consumer_x, consumer_w, consumer_h = 395, 285, 68
    consumers = (
        (54, "Argos DataBlock — Q3 Variance Report", -30),
        (142, "Power BI Dashboard — Budget vs Actual", 0),
        (230, "Executive Scorecard — Monthly Pulse", 30),
    )
    source_cy = source_y + source_h / 2
    for y, title, bow in consumers:
        cy = y + consumer_h / 2
        s += arrow(source_x + source_w + 4, source_cy,
                   consumer_x - 7, cy, CORAL, 2.4, bow=bow)
        s += rrect(consumer_x, y, consumer_w, consumer_h, 12,
                   PAPER, INK, 1.6)
        s += text(consumer_x + 16, y + 24, title, 10.8, INK,
                  weight="800")
        s += text(consumer_x + 16, y + 51, "Variance: -$24,500",
                  14, CORAL, weight="900", mono=True)

    s += hline(40, 304, W - 80, color=LINE)
    s += text(W / 2, 325,
              "Change the definition once → all three update. That is the point.",
              12.2, AMBER_D, anchor="middle", weight="800", italic=True)
    return s + svg_close()


# ===========================================================================
# G8 / H1-H4 - Second star and consolidation decision figures
# ===========================================================================
def g8_admissions_anatomy(lang: str = "en") -> str:
    """One full-detail admissions accumulating-snapshot row."""
    W, H = 720, 460
    s = svg_open(W, H, "One full-detail fct_admissions_pipeline row")

    s += text(40, 34, "One fct_admissions_pipeline row at full detail",
              15.5, INK, weight="800")
    s += text(40, 55,
              "one applicant row; milestones start unknown, then the same row is updated",
              11.5, MUTE, italic=True)

    card_x, card_y, card_w, card_h = 32, 80, 656, 270
    s += rrect(card_x, card_y, card_w, card_h, 16, PAPER, INK, 1.8)
    s += text(W / 2, card_y + 26, "fct_admissions_pipeline",
              14, INK, anchor="middle", weight="900", mono=True)
    s += hline(card_x + 18, card_y + 42, card_w - 36, color=LINE)

    # Text-width audit: mono cell labels use 6.0-7.0px text. The longest
    # key label is 27 chars at 6.5px ~= 105px; its cell is 164px wide.
    groups = (
        ("GRAIN", CORAL_T, CORAL, 42, 126),
        ("MILESTONE DATE KEYS", AMBER_T, AMBER, 176, 234),
        ("DIMENSIONS + LAGS", INK_T, INK, 418, 176),
        ("ARTIFACT COUNTS", CORAL_T, CORAL, 602, 76),
    )
    for title, fill, stroke, x, w in groups:
        s += rrect(x, card_y + 58, w, 24, 8, fill, stroke, 1.5)
        if title == "ARTIFACT COUNTS":
            s += text(x + w / 2, card_y + 69, "ARTIFACT", 7.2, stroke,
                      anchor="middle", weight="900", spacing="0.5")
            s += text(x + w / 2, card_y + 78, "COUNTS", 7.2, stroke,
                      anchor="middle", weight="900", spacing="0.5")
        else:
            s += text(x + w / 2, card_y + 74, title, 8.8, stroke,
                      anchor="middle", weight="900", spacing="0.5")

    def fact_cell(x, y, w, key, val, fill=PAPER, stroke=LINE,
                  txt=INK, key_size=6.8, val_size=9.0):
        out = rrect(x, y, w, 42, 7, fill, stroke, 1.1)
        out += text(x + w / 2, y + 15, key, key_size, txt,
                    anchor="middle", weight="800", mono=True)
        out += text(x + w / 2, y + 31, val, val_size, INK,
                    anchor="middle", weight="900", mono=True)
        return out

    g1_x, g_y = 52, card_y + 98
    for i, (key, val) in enumerate((
        ("applicant_key", "47821"),
        ("admit_term_key", "20261001"),
    )):
        s += fact_cell(g1_x, g_y + i * 54, 106, key, val,
                       CORAL_T, CORAL, CORAL)

    date_cells = (
        ("inquiry_date_key", "20260315", CORAL_T, CORAL, CORAL),
        ("application_date_key", "20260518", CORAL_T, CORAL, CORAL),
        ("interview_date_key", "-1", INK_T, MUTE, MUTE),
        ("decision_date_key", "-1", INK_T, MUTE, MUTE),
        ("accepted_date_key", "-1", INK_T, MUTE, MUTE),
        ("enrolled_date_key", "-1", INK_T, MUTE, MUTE),
    )
    for i, (key, val, fill, stroke, txt) in enumerate(date_cells):
        x = 186 + (i % 2) * 108
        y = g_y + (i // 2) * 54
        s += fact_cell(x, y, 100, key, val, fill, stroke, txt, 6.5, 8.8)

    lag_cells = (
        ("admissions_decision_key", "-1", INK_T, MUTE, MUTE),
        ("inquiry_to_application_lag", "64", PAPER, LINE, INK),
        ("application_to_decision_lag", "NULL", PAPER, LINE, INK),
        ("decision_to_enrolled_lag", "NULL", PAPER, LINE, INK),
    )
    for i, (key, val, fill, stroke, txt) in enumerate(lag_cells):
        s += fact_cell(428, g_y + i * 44, 156, key, val,
                       fill, stroke, txt, 6.5, 8.5)

    count_cells = (
        ("application_count", "1"),
        ("accepted_count", "0"),
        ("enrolled_count", "0"),
    )
    for i, (key, val) in enumerate(count_cells):
        s += fact_cell(609, g_y + i * 54, 62, key, val,
                       CORAL_T, CORAL, CORAL, 5.2, 9.8)

    note_y = 374
    s += rrect(44, note_y, W - 88, 54, 14, CORAL_T, CORAL, 1.7)
    s += text(W / 2, note_y + 22,
              "Same row will be UPDATED (not re-inserted) as milestones occur.",
              11.2, CORAL, anchor="middle", weight="900")
    s += text(W / 2, note_y + 40,
              "Most date_keys start at -1: the Unknown / Not Yet Occurred dim_date sentinel.",
              10.4, INK, anchor="middle", weight="800")
    return s + svg_close()


def g8_bus_matrix(lang: str = "en") -> str:
    """Two-star bus matrix showing conformed and star-specific dimensions."""
    W, H = 720, 320
    s = svg_open(W, H, "Two-star warehouse bus matrix")

    s += text(36, 32, "Two-star warehouse bus matrix",
              15.5, INK, weight="800")
    s += text(36, 52,
              "coral cells are dimensions used by the star; dim_date and dim_term are conformed",
              10.8, MUTE, italic=True)

    table_x, table_y = 28, 72
    row_head_w, col_w = 154, 64
    head_h, row_h = 58, 58
    dims = (
        ("dim_date",),
        ("dim_term",),
        ("dim_", "position"),
        ("dim_fund",),
        ("dim_", "employee"),
        ("dim_", "organization"),
        ("dim_", "applicant"),
        ("dim_", "admissions", "_decision"),
    )
    row_labels = (
        ("fct_position_budget", "periodic snapshot"),
        ("fct_admissions_pipeline", "accumulating snapshot"),
    )
    uses = (
        (True, True, True, True, True, True, False, False),
        (True, True, False, False, False, False, True, True),
    )

    s += rrect(table_x, table_y, row_head_w + len(dims) * col_w,
               head_h + len(row_labels) * row_h, 12, PAPER, LINE, 1.3)
    s += rrect(table_x, table_y, row_head_w, head_h, 0, INK, INK, 0)
    s += text(table_x + row_head_w / 2, table_y + 34, "STAR",
              12, PAPER, anchor="middle", weight="900")

    for i, parts in enumerate(dims):
        x = table_x + row_head_w + i * col_w
        conformed = i in (0, 1)
        fill = CORAL_T if conformed else INK_T
        stroke = CORAL if conformed else LINE
        s += rrect(x, table_y, col_w, head_h, 0, fill, stroke, 1.0)
        for j, part in enumerate(parts):
            yy = table_y + (25 if len(parts) == 1 else 22 + j * 15)
            s += text(x + col_w / 2, yy, part, 7.7, INK,
                      anchor="middle", weight="900", mono=True)
        if conformed:
            s += text(x + col_w / 2, table_y + 47, "conformed",
                      7.0, CORAL, anchor="middle", weight="800",
                      italic=True)

    for r, (name, subtitle) in enumerate(row_labels):
        y = table_y + head_h + r * row_h
        s += rrect(table_x, y, row_head_w, row_h, 0, INK, INK, 0)
        s += text(table_x + 12, y + 24, name, 9.0, PAPER,
                  weight="900", mono=True)
        s += text(table_x + 12, y + 42, subtitle, 8.5, INK_T,
                  weight="700", italic=True)
        for c, used in enumerate(uses[r]):
            x = table_x + row_head_w + c * col_w
            fill = CORAL_T if used else "#eef1f5"
            stroke = CORAL if used else LINE
            s += rrect(x, y, col_w, row_h, 0, fill, stroke, 0.9)
            if used:
                s += text(x + col_w / 2, y + 37, "✓", 20, CORAL,
                          anchor="middle", weight="900")

    s += text(W / 2, 292,
              "Conformed dimensions (dim_date, dim_term) are the seams. Future stars reuse them without rebuild.",
              10.7, CORAL, anchor="middle", weight="800", italic=True)
    return s + svg_close()


def h1_decision_matrix(lang: str = "en") -> str:
    """Decision matrix for 1:1 versus consolidated DataBlock patterns."""
    W, H = 720, 440
    s = svg_open(W, H, "One-to-one versus consolidated decision matrix")

    x, y = 28, 42
    cols = (166, 253, 245)
    header_h, row_h = 42, 58
    rows = (
        ("Change frequency", ("SQL is stable;", "rare edits"),
         ("business logic shifts often;", "need to propagate quickly")),
        ("Report similarity", ("reports share", "<50% of SQL"),
         ("reports share", ">80% of SQL")),
        ("Performance sensitivity", ("executive dashboards,", "real-time queries"),
         ("monthly batches,", "off-hours")),
        ("Team maturity", ("newer team;", "less test discipline"),
         ("experienced;", "documented change mgmt")),
        ("Governance capacity", ("small catalog", "(<100)"),
         ("large catalog", "(>300)")),
    )

    s += rrect(x, y, sum(cols), header_h + row_h * len(rows),
               12, PAPER, LINE, 1.4)
    headers = (
        ("Decision Criterion", INK, PAPER),
        ("1:1 Favored When...", CORAL, PAPER),
        ("Consolidated Favored When...", AMBER, PAPER),
    )
    cx = x
    for (label, fill, txt), cw in zip(headers, cols):
        s += rrect(cx, y, cw, header_h, 0, fill, fill, 0)
        s += text(cx + cw / 2, y + 27, label, 11.3, txt,
                  anchor="middle", weight="900")
        cx += cw

    for r, (criterion, one, consolidated) in enumerate(rows):
        ry = y + header_h + r * row_h
        base = CREAM if r % 2 == 0 else PAPER
        s += rrect(x, ry, cols[0], row_h, 0, base, LINE, 0.8)
        s += text(x + 14, ry + 33, criterion, 10.7, INK,
                  weight="900")

        c1 = x + cols[0]
        s += rrect(c1, ry, cols[1], row_h, 0, base, LINE, 0.8)
        s += text(c1 + 14, ry + 24, one[0], 10.3, INK, weight="800")
        s += text(c1 + 14, ry + 42, one[1], 10.3, CORAL,
                  weight="900")

        c2 = c1 + cols[1]
        s += rrect(c2, ry, cols[2], row_h, 0, base, LINE, 0.8)
        s += text(c2 + 14, ry + 24, consolidated[0], 10.3, INK,
                  weight="800")
        s += text(c2 + 14, ry + 42, consolidated[1], 10.3, AMBER_D,
                  weight="900")

    s += text(W / 2, 412,
              "Neither pattern is universally correct. The framework asks which criteria dominate at your campus.",
              10.8, MUTE, anchor="middle", weight="800", italic=True)
    return s + svg_close()


def h2_scoring_anatomy(lang: str = "en") -> str:
    """Weighted Jaccard score anatomy as stacked similarity layers."""
    W, H = 720, 480
    s = svg_open(W, H, "Weighted similarity score anatomy")

    def chip(cx, cy, label, overlap=False, w=56, size=7.4):
        fill = CORAL_T if overlap else PAPER
        stroke = CORAL if overlap else LINE
        txt = CORAL if overlap else INK
        return pill(cx, cy, w, label, fill, stroke, txt,
                    sw=1.0, size=size, mono=True)

    def chip_row(x0, y0, items, overlaps, w=56):
        out = ""
        for i, label in enumerate(items):
            cx = x0 + (i % 4) * (w + 6) + w / 2
            cy = y0 + (i // 4) * 25
            out += chip(cx, cy, label, label in overlaps, w=w)
        return out

    layers = (
        ("SQL TOKEN JACCARD", "40% weight", CORAL, CORAL_T,
         ("select", "from", "where", "sfrstcr", "spriden", "pidm", "term", "code"),
         ("select", "from", "where", "sfrstcr", "spriden", "pidm", "major", "level"),
         {"select", "from", "where", "sfrstcr", "spriden", "pidm"}, "x 0.40", 0.75),
        ("TABLE JACCARD", "30% weight", AMBER, AMBER_T,
         ("spriden", "sgbstdn", "sfrstcr"),
         ("spriden", "sgbstdn", "shrgrde"),
         {"spriden", "sgbstdn"}, "x 0.30", 0.67),
        ("FIELD JACCARD", "20% weight", INK, INK_T,
         ("student_id", "last_name", "major"),
         ("student_id", "last_name", "crn"),
         {"student_id", "last_name"}, "x 0.20", 0.67),
        ("PARAM JACCARD", "10% weight", MUTE, "#eef1f5",
         (":main_DD_term",),
         (":main_DD_term",),
         {":main_DD_term"}, "x 0.10", 1.00),
    )

    x, w, layer_h, gap = 28, 664, 82, 8
    for i, (title, weight, stroke, fill, set_a, set_b, overlaps,
            tag, score) in enumerate(layers):
        y = 24 + i * (layer_h + gap)
        s += rrect(x, y, w, layer_h, 12, PAPER, stroke, 1.6)
        s += rrect(x, y, 156, 24, 12, fill, stroke, 1.0)
        s += text(x + 12, y + 16, title, 8.7,
                  stroke if stroke != MUTE else INK,
                  weight="900", spacing="0.3")
        s += text(x + 164, y + 16, weight, 8.5, MUTE,
                  weight="800", italic=True)
        s += text(x + 28, y + 42, "set A", 8.2, MUTE,
                  weight="800", mono=True)
        s += text(x + 300, y + 42, "set B", 8.2, MUTE,
                  weight="800", mono=True)
        if i == 0:
            s += chip_row(x + 58, y + 47, set_a, overlaps, 55)
            s += chip_row(x + 330, y + 47, set_b, overlaps, 55)
        else:
            cw = 80 if i < 3 else 116
            s += chip_row(x + 58, y + 55, set_a, overlaps, cw)
            s += chip_row(x + 330, y + 55, set_b, overlaps, cw)
        s += rrect(x + w - 76, y + 28, 54, 26, 13, fill, stroke, 1.2)
        s += text(x + w - 49, y + 45, tag, 9.8,
                  stroke if stroke != MUTE else INK,
                  anchor="middle", weight="900", mono=True)
        s += text(x + w - 49, y + 67, f"{score:.2f}", 8.5, MUTE,
                  anchor="middle", weight="800", mono=True)

    total_y = 398
    s += rrect(38, total_y, W - 76, 56, 16, CORAL_T, CORAL, 1.8)
    s += text(W / 2, total_y + 21,
              "weighted sum = 0.40 x sql + 0.30 x tbl + 0.20 x fld + 0.10 x par",
              10.3, CORAL, anchor="middle", weight="900", mono=True)
    s += text(W / 2, total_y + 41,
              "= 0.75 x 0.40 + 0.67 x 0.30 + 0.67 x 0.20 + 1.00 x 0.10 = 0.73",
              10.0, INK, anchor="middle", weight="900", mono=True)
    return s + svg_close()


def h3_migration_phases(lang: str = "en") -> str:
    """Five-phase safe consolidation migration timeline."""
    W, H = 720, 420
    s = svg_open(W, H, "Safe consolidation migration phases")

    s += text(W / 2, 34,
              "Every phase has a rollback path. No big-bang cutovers.",
              13.5, INK, anchor="middle", weight="900")

    phase_y, phase_w, phase_h, gap = 72, 124, 226, 12
    xs = [32 + i * (phase_w + gap) for i in range(5)]
    titles = ("1 INVENTORY", "2 SHADOW BUILD", "3 VERIFY",
              "4 CUTOVER", "5 DEPRECATION")
    sublabels = (
        ("list every", "consumer"),
        ("old and new alive", "in parallel"),
        ("outputs must", "be identical"),
        ("one consumer", "per week"),
        ("archive after", "confidence window"),
    )

    for i, x in enumerate(xs):
        stroke = MUTE if i == 4 else CORAL
        fill = "#eef1f5" if i == 4 else CORAL_T
        s += rrect(x, phase_y, phase_w, phase_h, 12, PAPER, stroke, 1.6)
        s += rrect(x, phase_y, phase_w, 28, 12, fill, stroke, 0)
        s += text(x + phase_w / 2, phase_y + 19, titles[i],
                  8.7, stroke if i == 4 else CORAL,
                  anchor="middle", weight="900", spacing="0.3")

    for i in range(4):
        s += arrow(xs[i] + phase_w + 2, phase_y + 110,
                   xs[i + 1] - 4, phase_y + 110, CORAL, 1.8)

    x = xs[0]
    s += rrect(x + 28, phase_y + 54, 68, 78, 6, CREAM, INK, 1.1)
    for yy in (74, 94, 114):
        s += hline(x + 38, phase_y + yy, 48, color=LINE, sw=1.0)
    for yy in (67, 87, 107):
        s += rrect(x + 40, phase_y + yy, 8, 8, 2, CORAL_T, CORAL, 0.9)
    s += text(x + phase_w / 2, phase_y + 166, sublabels[0][0],
              9.5, INK, anchor="middle", weight="800")
    s += text(x + phase_w / 2, phase_y + 181, sublabels[0][1],
              9.5, INK, anchor="middle", weight="800")

    x = xs[1]
    s += text(x + 22, phase_y + 50, "OLD", 8, AMBER_D, weight="900")
    s += rrect(x + 14, phase_y + 58, 42, 96, 7, AMBER_T, AMBER, 1.2)
    for n in range(5):
        s += rrect(x + 20, phase_y + 65 + n * 16, 30, 12, 3,
                   PAPER, AMBER, 0.7)
        s += text(x + 35, phase_y + 74 + n * 16, f"DB{n+1}",
                  6.5, AMBER_D, anchor="middle", weight="900", mono=True)
    s += text(x + 76, phase_y + 50, "NEW", 8, CORAL, weight="900")
    s += rrect(x + 64, phase_y + 82, 48, 48, 7, CORAL_T, CORAL, 1.2)
    s += text(x + 88, phase_y + 101, "consol.", 7.2, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(x + 88, phase_y + 116, "DB", 9, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(x + phase_w / 2, phase_y + 166, sublabels[1][0],
              8.6, INK, anchor="middle", weight="800")
    s += text(x + phase_w / 2, phase_y + 181, sublabels[1][1],
              8.6, INK, anchor="middle", weight="800")

    x = xs[2]
    s += rrect(x + 16, phase_y + 62, 34, 24, 5, AMBER_T, AMBER, 1.0)
    s += text(x + 33, phase_y + 78, "OLD", 7.3, AMBER_D,
              anchor="middle", weight="900")
    s += rrect(x + 16, phase_y + 112, 34, 24, 5, CORAL_T, CORAL, 1.0)
    s += text(x + 33, phase_y + 128, "NEW", 7.3, CORAL,
              anchor="middle", weight="900")
    s += rrect(x + 72, phase_y + 82, 38, 34, 6, CREAM, INK, 1.1)
    s += text(x + 91, phase_y + 102, "DIFF", 7.8, INK,
              anchor="middle", weight="900", mono=True)
    s += arrow(x + 52, phase_y + 74, x + 70, phase_y + 93, CORAL, 1.3)
    s += arrow(x + 52, phase_y + 124, x + 70, phase_y + 105, CORAL, 1.3)
    s += text(x + phase_w / 2, phase_y + 166, sublabels[2][0],
              8.9, INK, anchor="middle", weight="800")
    s += text(x + phase_w / 2, phase_y + 181, sublabels[2][1],
              8.9, INK, anchor="middle", weight="800")

    x = xs[3]
    s += rrect(x + 18, phase_y + 54, 38, 34, 6, AMBER_T, AMBER, 1.0)
    s += text(x + 37, phase_y + 75, "OLD", 7.5, AMBER_D,
              anchor="middle", weight="900")
    s += rrect(x + 72, phase_y + 54, 38, 34, 6, CORAL_T, CORAL, 1.0)
    s += text(x + 91, phase_y + 75, "NEW", 7.5, CORAL,
              anchor="middle", weight="900")
    for n, yy in enumerate((108, 130, 152)):
        s += rrect(x + 9, phase_y + yy, 34, 14, 4, PAPER, LINE, 0.8)
        s += text(x + 26, phase_y + yy + 10, f"R{n+1}", 6.8, INK,
                  anchor="middle", weight="900", mono=True)
        s += arrow(x + 44, phase_y + yy + 7, x + 76, phase_y + yy + 7,
                   CORAL if n == 1 else AMBER, 1.2, dashed=n != 1)
    s += text(x + phase_w / 2, phase_y + 166, sublabels[3][0],
              9.0, INK, anchor="middle", weight="800")
    s += text(x + phase_w / 2, phase_y + 181, sublabels[3][1],
              9.0, INK, anchor="middle", weight="800")

    x = xs[4]
    fades = ((AMBER_T, AMBER), ("#eef1f5", MUTE), ("#f3f4f6", LINE))
    for n, (fill, stroke) in enumerate(fades):
        s += rrect(x + 28 + n * 18, phase_y + 70 + n * 18,
                   56, 34, 6, fill, stroke, 1.0)
        s += text(x + 56 + n * 18, phase_y + 91 + n * 18,
                  "OLD", 7.5, stroke if stroke != LINE else MUTE,
                  anchor="middle", weight="900")
    s += text(x + phase_w / 2, phase_y + 166, sublabels[4][0],
              8.6, INK, anchor="middle", weight="800")
    s += text(x + phase_w / 2, phase_y + 181, sublabels[4][1],
              8.6, INK, anchor="middle", weight="800")

    base_y = 350
    s += arrow(58, base_y, 662, base_y, CORAL, 3.0)
    s += text(W / 2, base_y + 28,
              "weeks to months - pace is per consumer, not per catalog",
              11.5, CORAL, anchor="middle", weight="900", italic=True)
    return s + svg_close()


def h4_specialization_diagram(lang: str = "en") -> str:
    """One-to-one specialization versus consolidated branching shape."""
    W, H = 720, 440
    s = svg_open(W, H, "When one-to-one DataBlocks win")

    left = (34, 48, 290, 326)
    right = (396, 48, 290, 326)
    s += rrect(*left, 14, PAPER, CORAL, 2.0)
    s += rrect(*right, 14, PAPER, AMBER, 2.0)
    s += text(left[0] + left[2] / 2, 76, "1:1 PATTERN",
              13, CORAL, anchor="middle", weight="900")
    s += text(right[0] + right[2] / 2, 76, "CONSOLIDATED PATTERN",
              13, AMBER_D, anchor="middle", weight="900")

    s += rrect(358, 78, 4, 268, 2, LINE, LINE, 0)
    s += text(360, 130, "fewer files ->", 10.5, MUTE,
              anchor="middle", weight="900")
    s += text(360, 292, "<- lower blast radius", 10.5, MUTE,
              anchor="middle", weight="900")

    db_w, db_h = 42, 34
    left_xs = [58 + i * 48 for i in range(5)]
    db_y, report_y = 108, 282
    for i, x in enumerate(left_xs):
        s += rrect(x, db_y, db_w, db_h, 7, CORAL_T, CORAL, 1.3)
        s += text(x + db_w / 2, db_y + 22, f"DB{i+1}", 9, CORAL,
                  anchor="middle", weight="900", mono=True)
        s += rrect(x, report_y, db_w, 26, 6, PAPER, INK, 1.0)
        s += text(x + db_w / 2, report_y + 17, f"R{i+1}", 8.5, INK,
                  anchor="middle", weight="900", mono=True)
        s += arrow(x + db_w / 2, db_y + db_h + 6,
                   x + db_w / 2, report_y - 7, CORAL, 1.3)
    s += text(left[0] + left[2] / 2, 222,
              "5 files - 5 owners - 5 blast radii of 1",
              10.0, CORAL, anchor="middle", weight="900")

    big_x, big_y, big_w, big_h = 430, 104, 222, 136
    s += rrect(big_x, big_y, big_w, big_h, 10, AMBER_T, AMBER, 1.8)
    s += text(big_x + big_w / 2, big_y + 22, "consolidated DB",
              11, AMBER_D, anchor="middle", weight="900", mono=True)
    branches = ("branch A", "branch B", "branch C", "branch D", "branch E")
    for i, label in enumerate(branches):
        by = big_y + 36 + i * 18
        s += rrect(big_x + 18, by, big_w - 36, 14, 4, PAPER, AMBER, 0.8)
        s += text(big_x + big_w / 2, by + 10, label, 7.3, AMBER_D,
                  anchor="middle", weight="900", mono=True)
    s += text(right[0] + right[2] / 2, 264,
              "1 file - 5 owners - 1 blast radius of 5",
              10.0, AMBER_D, anchor="middle", weight="900")
    right_xs = [424 + i * 50 for i in range(5)]
    hub_x = big_x + big_w / 2
    for i, x in enumerate(right_xs):
        s += rrect(x, report_y, 42, 26, 6, PAPER, INK, 1.0)
        s += text(x + 21, report_y + 17, f"R{i+1}", 8.5, INK,
                  anchor="middle", weight="900", mono=True)
        s += arrow(x + 21, report_y - 7, hub_x, big_y + big_h + 6,
                   AMBER, 1.2)

    s += text(W / 2, 404,
              "Both patterns are valid. 1:1 has higher file count and lower per-change blast radius.",
              10.4, MUTE, anchor="middle", weight="800", italic=True)
    s += text(W / 2, 422,
              "Consolidated has fewer files and higher coordination cost per change.",
              10.4, MUTE, anchor="middle", weight="800", italic=True)
    return s + svg_close()


# ---------------------------------------------------------------------------
# H5 - Running Argos Similarity v2.3 (the operational guide)
# ---------------------------------------------------------------------------
def h5_workflow_pipeline(lang: str = "en") -> str:
    """Vertical pipeline: the 6 steps of the recommended workflow.

    Six boxes stacked top-to-bottom with downward arrows. Left margin
    holds a circled step number. Each box has a short title and a
    one-line action. Cost-band coded: orphans are coral (free), low is
    coral (cheap), medium is amber, high is amber dashed (avoid),
    mega-cluster is INK dashed (special case). The vertical sequence
    reads as the order to execute.
    """
    W, H = 880, 720
    s = svg_open(W, H, "H5 - Argos Similarity workflow")
    # Header band.
    s += caption(W, 32, "RECOMMENDED WORKFLOW - top to bottom")
    # Box geometry.
    box_x, box_w = 130, 620
    box_h = 78
    gap = 22
    y = 64
    steps = [
        ("1", "Orphans first",
         "Zero Report consumers - retire after live-catalog confirm",
         CORAL_T, CORAL),
        ("2", "Low-cost CLUSTERS",
         "Sort clusters CSV by cost_band asc - work cluster by cluster",
         CORAL_T, CORAL),
        ("3", "Low-cost PAIRS not in low clusters",
         "Pairs CSV cost_band=low - individual safe drops",
         CORAL_T, CORAL),
        ("4", "Medium - judgment call",
         "Read SQL side by side - merge when it aligns with current work",
         AMBER_T, AMBER),
        ("5", "High - usually do NOT touch",
         "Many Reports / aliases / calc orphans / filter divergence",
         AMBER_T, AMBER_D),
        ("6", "Mega-cluster trap",
         "Cluster size 50+ with alias_core=0 - raise threshold to 0.70",
         INK_T, INK),
    ]
    centers = []
    for (num, title, action, fill, stroke) in steps:
        s += rrect(box_x, y, box_w, box_h, 12, fill, stroke, sw=2.0)
        s += circle_num(box_x - 32, y + box_h / 2, num, color=stroke)
        s += text(box_x + 18, y + 28, title, size=15.5, fill=INK,
                  weight="700")
        s += text(box_x + 18, y + 52, action, size=12.8, fill=MUTE,
                  weight="400")
        centers.append((box_x + box_w / 2, y + box_h))
        y += box_h + gap
    # Down arrows between boxes.
    for (cx, cy), (_, ny) in zip(centers[:-1],
                                  [(c, y0 - gap) for (c, y0) in
                                   [(centers[i + 1][0], centers[i + 1][1])
                                    for i in range(len(centers) - 1)]]):
        s += arrow(cx, cy + 3, cx, cy + gap - 3, color=MUTE, sw=2.2)
    # Footer.
    s += text(W / 2, H - 14,
              "Re-run after every Argos export - duplicates accumulate.",
              size=11.5, fill=MUTE, anchor="middle", italic=True)
    return s + svg_close()


def h5_cost_bands(lang: str = "en") -> str:
    """Three horizontal bars - low / medium / high cost bands.

    Each bar shows its threshold range, the canonical interpretation,
    and a sanitized example pair. The formula header explains the
    four signals that feed merge_cost. The chart reads left-to-right
    in cost magnitude and top-to-bottom in safety.
    """
    W, H = 880, 480
    s = svg_open(W, H, "H5 - Cost bands and formula")
    # Formula header on a cream pill.
    fy = 40
    s += rrect(60, fy - 16, W - 120, 42, 10, PAPER, LINE, sw=1.5)
    s += text(W / 2, fy + 4,
              "merge_cost  =  1.0 x consumers  +  0.5 x aliasdelta"
              "  +  2.5 x calc_at_risk  +  5.0 x filter_div",
              size=13.5, fill=INK, anchor="middle", mono=True,
              weight="600")
    s += text(W / 2, fy + 22,
              "(filter_div = max(0, select_sim - where_sim) when "
              "select_sim >= 0.7)",
              size=10.8, fill=MUTE, anchor="middle", italic=True)
    # Three band rows.
    bar_x, bar_w = 200, 540
    band_h = 78
    gap = 24
    y = 110
    bands = [
        ("LOW",     "< 5",      "Cheap - confirm with owner, retire",
         "Year-End Raise Staff <-> Faculty   (cost 7.00 -> wait, sel/whr divergence)",
         "Report Security <-> - HR   (cost 1.00, 1 consumer, no risk)",
         CORAL_T, CORAL),
        ("MEDIUM",  "5 - 19",   "Judgment call - read SQL, decide later",
         "Open and Closed POs <-> Open Standing POs   (cost 9.50, sel=1.0/whr=0.0)",
         None, AMBER_T, AMBER),
        ("HIGH",    ">= 20",    "Usually do NOT touch - plan as project",
         "Class Roster by Campus <-> Section Inventory   (calc_at_risk 6/0)",
         None, AMBER_T, AMBER_D),
    ]
    for (label, rng, action, example, alt_example, fill, stroke) in bands:
        # Coloured band card.
        s += rrect(bar_x - 130, y, 120, band_h, 14, fill, stroke, sw=2.0)
        s += text(bar_x - 70, y + 32, label, size=18, fill=INK,
                  anchor="middle", weight="800")
        s += text(bar_x - 70, y + 54, rng, size=13, fill=stroke,
                  anchor="middle", mono=True, weight="700")
        # Main card.
        s += rrect(bar_x, y, bar_w, band_h, 14, PAPER, LINE, sw=1.5)
        s += text(bar_x + 18, y + 28, action, size=14, fill=INK,
                  weight="700")
        s += text(bar_x + 18, y + 52, "e.g.  " + example,
                  size=11.5, fill=MUTE, mono=True)
        if alt_example:
            s += text(bar_x + 18, y + 68, "     " + alt_example,
                      size=11.5, fill=MUTE, mono=True)
        y += band_h + gap
    s += text(W / 2, H - 16,
              "Bands are heuristic - tune compute_pair_cost() weights "
              "for your shop's failure modes.",
              size=11, fill=MUTE, anchor="middle", italic=True)
    return s + svg_close()


# ===========================================================================
# Track I - Ethos & the integration layer
# Placeholder builders. Refine via wiki/briefs/codex_i_svgs.md when ready.
# Functional and won't crash the build; visually obvious they are stubs.
# ===========================================================================
def _i_placeholder(figure_id: str, slug: str, label: str,
                   sketch_lines: list[str]) -> str:
    """Minimal-intentional SVG card: a 'Diagram outline' header + the
    sketch_lines as left-aligned content. Reads as an intentional sketch,
    not as a WIP placeholder. Replace with a richer builder when time
    allows; the article still teaches with this in place."""
    W = 880
    pad = 28
    line_h = 28
    H = 80 + line_h * len(sketch_lines) + 36
    s = svg_open(W, H, label)
    s += rrect(pad, pad, W - 2 * pad, H - 2 * pad, 14, PAPER, INK_T, 2.0)
    s += text(pad + 28, pad + 34, "DIAGRAM OUTLINE", size=11,
              fill=MUTE, anchor="start", weight="700", spacing="2")
    s += hline(pad + 28, pad + 48, W - 2 * pad - 56, color=LINE, sw=1)
    y = pad + 80
    for line in sketch_lines:
        s += text(pad + 36, y, line, size=14, fill=INK, anchor="start")
        y += line_h
    return s + svg_close()


def i1_product_taxonomy(lang: str = "en") -> str:
    W, H = 880, 520
    s = svg_open(W, H, "Ethos product taxonomy")

    s += text(60, 42, "External systems", 12.5, MUTE,
              weight="800", spacing="0.6")
    hints = ("CRM", "Slate", "Workday", "Argos", "partners")
    for i, label in enumerate(hints):
        x = 180 + i * 118
        s += rrect(x, 24, 92, 30, 15, PAPER, LINE, 1.2)
        s += text(x + 46, 44, label, 11.5, MUTE,
                  anchor="middle", weight="700")

    card_y, card_h, card_w, gap = 112, 118, 246, 18
    xs = [60, 60 + card_w + gap, 60 + 2 * (card_w + gap)]
    cards = (
        ("Ethos Integration", "cargo terminal", "iPaaS"),
        ("Ethos Identity", "customs", "WSO2 federation"),
        ("Ethos Data", "dashboard", "analytics warehouse"),
    )
    for x, (title, sub1, sub2) in zip(xs, cards):
        s += rrect(x, card_y, card_w, card_h, 14, PAPER, CORAL, 2.0)
        s += text(x + card_w / 2, card_y + 34, title, 16, INK,
                  anchor="middle", weight="800")
        s += text(x + card_w / 2, card_y + 62, sub1, 12.5, CORAL,
                  anchor="middle", weight="800")
        s += text(x + card_w / 2, card_y + 84, sub2, 11.5, MUTE,
                  anchor="middle", weight="600")

    s += arrow(226, 62, xs[1] + card_w / 2, card_y - 4, INK, 1.7)
    s += arrow(344, 62, xs[0] + card_w / 2, card_y - 4, INK, 1.7)
    s += arrow(462, 62, xs[0] + card_w / 2 + 24, card_y - 4, INK, 1.7)
    s += arrow(580, 62, xs[1] + card_w / 2 + 18, card_y - 4, INK, 1.7)

    s += (f'  <line x1="60" y1="252" x2="820" y2="252" '
          f'stroke="{MUTE}" stroke-width="1.4" '
          f'stroke-dasharray="7 6"/>\n')
    s += text(820, 246, "contract boundary", 10.5, MUTE,
              anchor="end", italic=True)

    spec_y, spec_h = 272, 72
    s += rrect(60, spec_y, 760, spec_h, 14, AMBER_T, AMBER, 1.5)
    s += text(W / 2, spec_y + 29, "EEDM specification", 18,
              AMBER_D, anchor="middle", weight="800")
    s += text(W / 2, spec_y + 53,
              "Canonical JSON schemas - the data contract",
              12.5, MUTE, anchor="middle", italic=True)

    banner_y, banner_h = 382, 78
    s += rrect(60, banner_y, 760, banner_h, 16, INK_T, INK, 1.8)
    s += text(W / 2, banner_y + 34, "Banner", 22, INK,
              anchor="middle", weight="800")
    s += text(W / 2, banner_y + 58,
              "Oracle schemas - PIDM - 7-letter tables",
              12.5, MUTE, anchor="middle", weight="600")

    ix = xs[0] + card_w / 2
    s += arrow(ix - 12, card_y + card_h + 4, ix - 12, banner_y - 8,
               CORAL, 2.6)
    s += arrow(ix + 16, banner_y - 8, ix + 16, card_y + card_h + 4,
               CORAL, 2.6)
    s += text(ix + 32, 321, "reads + writes", 12, CORAL, weight="800")

    return s + svg_close()


def i1_rebrand_evolution(lang: str = "en") -> str:
    W, H = 880, 480
    s = svg_open(W, H, "2026 rebrand: brand moved, surface did not")

    def mini_pill(x, y, w, label, fill, stroke, txt=INK, size=10.5):
        out = rrect(x, y, w, 24, 12, fill, stroke, 1.2)
        out += text(x + w / 2, y + 16, label, size, txt,
                    anchor="middle", weight="800")
        return out

    left_x, right_x, card_y = 38, 512, 52
    card_w, card_h, header_h = 332, 252, 54
    s += rrect(left_x, card_y, card_w, card_h, 14, PAPER, LINE, 1.5)
    s += rrect(left_x, card_y, card_w, header_h, 14, INK_T, INK_T, 0)
    s += text(left_x + 18, card_y + 23, "Pre-2026", 12.5, MUTE,
              weight="800", spacing="0.6")
    s += text(left_x + 18, card_y + 43, "Ellucian Ethos Platform",
              17, INK, weight="800")

    s += mini_pill(left_x + 18, card_y + 78, 132, "Ethos Integration",
                   CORAL_T, CORAL, CORAL, 9.8)
    s += mini_pill(left_x + 160, card_y + 78, 112, "Ethos Identity",
                   CORAL_T, CORAL, CORAL, 9.8)
    s += mini_pill(left_x + 18, card_y + 112, 92, "Ethos Data",
                   CORAL_T, CORAL, CORAL, 9.8)
    s += text(left_x + 18, card_y + 168, "data spec: HEDM", 11.5,
              MUTE, weight="700")
    s += text(left_x + 18, card_y + 193,
              "live URL: /solutions/ellucian-ethos", 11.2, MUTE,
              mono=True)
    s += text(left_x + 18, card_y + 218,
              "live page: /ethos-connected-partners", 11.2, MUTE,
              mono=True)

    s += rrect(right_x, card_y, card_w, card_h, 14, PAPER, LINE, 1.5)
    s += rrect(right_x, card_y, card_w, header_h, 14, CORAL_T, CORAL_T, 0)
    s += text(right_x + 18, card_y + 23, "As of 2026", 12.5, MUTE,
              weight="800", spacing="0.6")
    s += text(right_x + 18, card_y + 43, "Ellucian Platform",
              17, INK, weight="800")

    s += mini_pill(right_x + 18, card_y + 78, 126, "Central Workspace",
                   AMBER_T, AMBER, AMBER_D, 9.2)
    s += mini_pill(right_x + 154, card_y + 78, 146,
                   "Reporting & Analytics", AMBER_T, AMBER, AMBER_D, 8.8)
    s += mini_pill(right_x + 18, card_y + 112, 190,
                   "Business Process Automation", AMBER_T, AMBER,
                   AMBER_D, 8.6)
    s += mini_pill(right_x + 218, card_y + 112, 142,
                   "Low-Code Integrations", AMBER_T, AMBER, AMBER_D, 8.8)
    s += text(right_x + 18, card_y + 168,
              "data spec: EEDM (formerly HEDM)", 11.5, MUTE,
              weight="700")
    s += text(right_x + 18, card_y + 193, "same URL, new page",
              11.2, MUTE, mono=True)
    s += text(right_x + 18, card_y + 218,
              "/ethos-connected-partners -> 404", 11.2, MUTE,
              mono=True)

    s += arrow(left_x + card_w + 14, 164, right_x - 18, 164,
               AMBER, 2.8)
    s += text(W / 2, 137, "rebrand", 13.5, AMBER_D,
              anchor="middle", weight="900")
    s += text(W / 2, 184, "the surface did not change", 11.5,
              MUTE, anchor="middle", italic=True)

    strip_y = 344
    s += rrect(38, strip_y, 806, 94, 16, INK_T, INK, 1.5)
    s += text(60, strip_y + 28, "What did not change", 15,
              INK, weight="800")
    mono_lines = (
        "integrate.elluciancloud.com/api/...  |  Bearer JWT auth",
        "vnd.hedtech.integration.v{N}+json  |  github.com/ellucianEthos",
        "github.com/ellucian-developer  |  training: Intro to Ellucian Ethos Platform",
    )
    for i, line in enumerate(mono_lines):
        s += text(60, strip_y + 51 + i * 18, line, 10.8,
                  INK, mono=True, weight="700")

    return s + svg_close()


def i3_guid_anatomy(lang: str = "en") -> str:
    W, H = 880, 460
    s = svg_open(W, H, "GUID anatomy - 36 chars, RFC 4122")
    guid = "c2a8e5f3-9d7e-4b18-a4c2-7e1f8b3c9d12"

    s += text(W / 2, 82, guid, 26, INK, anchor="middle",
              weight="800", mono=True)

    start = 158
    group_w = [125, 62, 62, 62, 187]
    hy = 16
    labels = ("8 hex", "4 hex", "4 hex", "4 hex", "12 hex")
    x = start
    for i, gw in enumerate(group_w):
        y = 116
        s += (f'  <line x1="{x}" y1="{y}" x2="{x + gw}" y2="{y}" '
              f'stroke="{CORAL}" stroke-width="2"/>\n')
        s += (f'  <line x1="{x}" y1="{y}" x2="{x}" y2="{y - 9}" '
              f'stroke="{CORAL}" stroke-width="2"/>\n')
        s += (f'  <line x1="{x + gw}" y1="{y}" x2="{x + gw}" '
              f'y2="{y - 9}" stroke="{CORAL}" stroke-width="2"/>\n')
        s += text(x + gw / 2, 141, labels[i], 11.5, CORAL,
                  anchor="middle", weight="800", mono=True)
        x += gw + (hy if i < 4 else 0)

    s += text(W / 2, 174,
              "36 chars total - RFC 4122 - globally unique by construction",
              12.5, MUTE, anchor="middle", italic=True)

    cards = (
        (48, 282, 228, 104, "Column on entity table",
         ("XYZ_GUID", "SOMETHING_GUID"), CORAL, CORAL_T),
        (305, 282, 210, 104, "Shadow table",
         ("GORICCR_GUID", "beside GORICCR"), CORAL, PAPER),
        (545, 264, 286, 138, "GORGUID (catch-all)",
         ("resource type + key", "most common in Banner"), CORAL, CORAL_T),
    )
    for x, y, w, h, title, lines, stroke, fill in cards:
        s += rrect(x, y, w, h, 14, fill, stroke, 2.0)
        s += text(x + w / 2, y + 30, title, 14.5, INK,
                  anchor="middle", weight="800")
        s += text(x + w / 2, y + 59, lines[0], 12, CORAL,
                  anchor="middle", weight="800", mono=True)
        s += text(x + w / 2, y + 82, lines[1], 11.5, MUTE,
                  anchor="middle", weight="700",
                  mono=(title != "GORGUID (catch-all)"))

    s += arrow(W / 2, 188, 680, 260, CORAL, 2.8, bow=25)
    s += text(612, 226, "usually lands here", 11.5, CORAL,
              weight="800", italic=True)

    return s + svg_close()


def i3_gorguid_columns(lang: str = "en") -> str:
    W, H = 880, 420
    s = svg_open(W, H, "GORGUID - the three working columns")

    s += text(42, 42, "general.GORGUID", 18, INK, weight="800",
              mono=True)
    s += text(42, 64,
              "Three columns identify the resource, the Banner row, and the GUID.",
              12, MUTE, italic=True)

    cols = (
        ("SURR_ID", 46, False),
        ("LDM_NAME", 92, True),
        ("DOMAIN_KEY", 96, True),
        ("GUID", 220, True),
        ("USER_ID", 52, False),
        ("ACT_DATE", 68, False),
        ("DATA_ORIGIN", 74, False),
        ("VPDI", 42, False),
        ("VER", 38, False),
        ("APP_ID", 48, False),
        ("BOOK_2", 48, False),
    )
    table_x, y, h1, h2 = 42, 104, 42, 72
    x = table_x
    for label, cw, working in cols:
        fill = CORAL_T if working else INK_T
        stroke = CORAL if working else LINE
        txt = INK if working else MUTE
        s += rrect(x, y, cw, h1, 0, fill, stroke, 1.0)
        size = 8.8 if cw < 55 else 9.6
        s += text(x + cw / 2, y + 26, label, size, txt,
                  anchor="middle", weight="900", mono=True)
        row_fill = PAPER if working else "#eef1f5"
        s += rrect(x, y + h1, cw, h2, 0, row_fill, stroke, 1.0)
        if label == "LDM_NAME":
            s += text(x + cw / 2, y + h1 + 43, "persons", 11.5,
                      INK, anchor="middle", weight="800", mono=True)
        elif label == "DOMAIN_KEY":
            s += text(x + cw / 2, y + h1 + 43, "50321", 11.5,
                      INK, anchor="middle", weight="800", mono=True)
        elif label == "GUID":
            s += text(x + cw / 2, y + h1 + 43,
                      "c2a8e5f3-9d7e-4b18-a4c2-7e1f8b3c9d12",
                      9.8, INK, anchor="middle", weight="800", mono=True)
        else:
            s += text(x + cw / 2, y + h1 + 43, "...", 11.5,
                      MUTE, anchor="middle", weight="700", mono=True)
        x += cw

    s += text(226, 252, "which resource type", 11.2, CORAL,
              anchor="middle", weight="800")
    s += text(324, 252, "Banner business key", 11.2, CORAL,
              anchor="middle", weight="800")
    s += text(530, 252, "36-char ID", 11.2, CORAL,
              anchor="middle", weight="800")

    s += rrect(50, 310, 264, 38, 19, INK_T, LINE, 1.0, dash="6 5")
    s += text(182, 334, "bookkeeping columns", 12, MUTE,
              anchor="middle", weight="800", italic=True)
    s += text(342, 334,
              "The middle three are the lookup you use in reports.",
              12.5, INK, weight="800")

    return s + svg_close()


def i3_join_pattern(lang: str = "en") -> str:
    W, H = 880, 640
    s = svg_open(W, H, "Ethos GUID to Banner PIDM join pattern")

    box_x, box_w, box_h = 150, 580, 126
    y1, y2, y3 = 48, 250, 458

    s += rrect(box_x, y1, box_w, box_h, 16, AMBER_T, AMBER, 1.8)
    s += text(box_x + 24, y1 + 31, "Ethos JSON payload", 16,
              AMBER_D, weight="800")
    s += text(box_x + 42, y1 + 61, "{", 13, INK, mono=True,
              weight="700")
    s += text(box_x + 62, y1 + 84,
              '"id": "c2a8e5f3-9d7e-...",', 13, INK,
              mono=True, weight="700")
    s += text(box_x + 62, y1 + 107, '"names": [...]', 13, INK,
              mono=True, weight="700")
    s += text(box_x + 42, y1 + 127, "}", 13, INK, mono=True,
              weight="700")

    s += arrow(W / 2, y1 + box_h + 10, W / 2, y2 - 14, INK, 2.3)
    s += text(W / 2 + 28, 210, "filter LDM_NAME='persons'", 12,
              MUTE, weight="800", mono=True)

    s += rrect(box_x, y2, box_w, box_h, 16, CORAL_T, CORAL, 1.8)
    s += text(box_x + 24, y2 + 31, "general.GORGUID", 16,
              INK, weight="800", mono=True)
    s += pill(box_x + 204, y2 + 66, 330,
              "GORGUID_GUID = '<the GUID from payload>'",
              PAPER, CORAL, CORAL, size=10.2, mono=True)
    s += pill(box_x + 204, y2 + 101, 258,
              "GORGUID_LDM_NAME = 'persons'",
              PAPER, CORAL, CORAL, size=10.5, mono=True)
    s += arrow(box_x + box_w + 8, y2 + 74, 815, y2 + 74,
               CORAL, 2.2)
    s += text(820, y2 + 79, "DOMAIN_KEY = '50321'", 11.5,
              CORAL, weight="800", anchor="end", mono=True)

    s += arrow(W / 2, y2 + box_h + 10, W / 2, y3 - 14, INK, 2.3)
    s += text(W / 2 + 28, 418,
              "TO_NUMBER cast + CHANGE_IND filter", 12, MUTE,
              weight="800")

    s += rrect(box_x, y3, box_w, 144, 16, INK_T, INK, 1.8)
    s += text(box_x + 24, y3 + 31, "saturn.SPRIDEN", 16,
              INK, weight="800", mono=True)
    sql = (
        "JOIN spriden s",
        "  ON s.spriden_pidm = TO_NUMBER(g.gorguid_domain_key)",
        " AND s.spriden_change_ind IS NULL",
    )
    for i, line in enumerate(sql):
        s += text(box_x + 42, y3 + 64 + i * 24, line, 12.5,
                  INK, mono=True, weight="700")

    return s + svg_close()


def i2_auth_flow(lang: str = "en") -> str:
    W, H = 880, 420
    s = svg_open(W, H, "Two-step bearer auth flow")

    key_x, auth_x, api_x = 40, 320, 590
    y = 110
    s += rrect(key_x, y, 210, 166, 16, INK_T, INK, 1.6)
    s += (f'  <path d="M82,157 v-16 q0,-25 25,-25 q25,0 25,25 v16" '
          f'fill="none" stroke="{INK}" stroke-width="7" '
          f'stroke-linecap="round"/>\n')
    s += rrect(75, 151, 80, 58, 10, INK, INK, 0)
    s += text(145, y + 42, "API key", 18, INK,
              anchor="middle", weight="800")
    s += text(145, y + 66, "(passport)", 12.5, MUTE,
              anchor="middle", weight="800")
    for i, line in enumerate(("long-lived", "portal-issued", "kept secret")):
        s += text(key_x + 74, y + 98 + i * 19, line, 11.2,
                  INK, weight="700")
    s += text(key_x + 32, y + 151, "ABC123...DEF", 12.5,
              INK, mono=True, weight="800")

    s += rrect(auth_x, y - 10, 200, 186, 18, CORAL_T, CORAL, 2.0)
    s += text(auth_x + 100, y + 42, "POST /auth", 23, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(auth_x + 100, y + 76, "exchange", 13, INK,
              anchor="middle", weight="800")
    s += text(auth_x + 100, y + 101, "no JSON envelope", 11.5,
              MUTE, anchor="middle", weight="700")
    s += text(auth_x + 100, y + 124, "raw JWT in body", 11.5,
              MUTE, anchor="middle", weight="700")

    s += rrect(api_x, y - 30, 250, 226, 18, AMBER_T, AMBER, 2.0)
    s += pill(api_x + 192, y - 32, 88, "~5 min TTL",
              PAPER, AMBER, AMBER_D, size=10.5, mono=False)
    s += text(api_x + 125, y + 36, "/api/* calls", 22,
              AMBER_D, anchor="middle", weight="900", mono=True)
    s += text(api_x + 125, y + 72, "many calls reuse", 12.5,
              INK, anchor="middle", weight="800")
    s += text(api_x + 125, y + 99, "Bearer ${JWT}", 14,
              INK, anchor="middle", weight="800", mono=True)
    s += text(api_x + 125, y + 130, "until the token expires",
              11.5, MUTE, anchor="middle", weight="700")

    s += arrow(key_x + 210 + 8, y + 83, auth_x - 8, y + 83,
               CORAL, 2.8)
    s += text(285, y + 66, "API key", 11.5, CORAL,
              anchor="middle", weight="800", mono=True)
    s += arrow(auth_x + 200 + 8, y + 83, api_x - 8, y + 83,
               AMBER, 2.8)
    s += text(558, y + 66, "JWT", 12.5, AMBER_D,
              anchor="middle", weight="900")
    s += text(558, y + 102, "(boarding pass)", 10.5, MUTE,
              anchor="middle", italic=True)

    s += arrow(api_x + 160, y - 38, auth_x + 118, y - 16,
               AMBER, 2.0, dashed=True, bow=-86)
    s += text(560, 58, "401 on expired -> re-call /auth", 11.5,
              AMBER_D, anchor="middle", weight="800")

    return s + svg_close()


def i2_endpoint_shape(lang: str = "en") -> str:
    W, H = 880, 480
    s = svg_open(W, H, "Ethos endpoint shape")

    s += text(52, 48, "One HTTP call, exploded", 18, INK,
              weight="800")
    s += text(52, 70, "URL anatomy", 12, MUTE,
              weight="800", spacing="0.6")

    y = 112
    url_parts = (
        (78, 250, "https://integrate.elluciancloud.com", INK_T, INK, INK),
        (338, 76, "/api/", CORAL_T, CORAL, CORAL),
        (424, 104, "persons", CORAL, CORAL, CREAM),
        (552, 196, "?offset=0&limit=100", AMBER_T, AMBER, AMBER_D),
    )
    for x, w, label, fill, stroke, txt in url_parts:
        s += rrect(x, y - 18, w, 38, 19, fill, stroke, 1.4)
        s += text(x + w / 2, y + 6, label, 12.2, txt,
                  anchor="middle", weight="800", mono=True)
    s += text(204, y + 45, "host", 10.5, MUTE,
              anchor="middle", italic=True)
    s += text(376, y + 45, "canonical prefix", 10.5, MUTE,
              anchor="middle", italic=True)
    s += text(476, y + 45, "resource", 10.5, MUTE,
              anchor="middle", italic=True)
    s += text(650, y + 45, "pagination", 10.5, MUTE,
              anchor="middle", italic=True)

    def header_card(y0, name, value, highlight=None):
        s2 = rrect(70, y0, 740, 58, 12, PAPER, CORAL, 1.6)
        s2 += rrect(70, y0, 162, 58, 12, CORAL_T, CORAL_T, 0)
        s2 += text(92, y0 + 36, name, 13, CORAL,
                   weight="900", mono=True)
        if not highlight:
            s2 += text(250, y0 + 36, value, 13, INK,
                       weight="800", mono=True)
        else:
            before, hi, after = highlight
            x0 = 250
            s2 += text(x0, y0 + 36, before, 12.5, INK,
                       weight="800", mono=True)
            s2 += text(x0 + 312, y0 + 36, hi, 12.5, CORAL,
                       weight="900", mono=True)
            s2 += text(x0 + 337, y0 + 36, after, 12.5, INK,
                       weight="800", mono=True)
        return s2

    s += text(52, 198, "Headers", 12, MUTE, weight="800", spacing="0.6")
    s += header_card(218, "Authorization", "Bearer <JWT>")
    s += header_card(
        292, "Accept", "",
        ("application/vnd.hedtech.integration.", "v12", "+json"),
    )

    s += rrect(70, 386, 740, 50, 12, PAPER, LINE, 1.2)
    s += text(92, 416,
              "Version is per-resource: persons v12, sections v16.1, courses v16. Pin per call.",
              12.2, MUTE, italic=True)

    return s + svg_close()


def i4_decision_matrix(lang: str = "en") -> str:
    W, H = 880, 560
    s = svg_open(W, H, "Six workloads x three factors")

    x, y = 28, 54
    widths = (275, 105, 90, 80, 242)
    header_h, row_h = 46, 70
    headers = ("Workload", "Endpoints", "Deploy", "Horizon", "Tool")
    cx = x
    for label, cw in zip(headers, widths):
        s += rrect(cx, y, cw, header_h, 0, INK, INK, 0)
        s += text(cx + cw / 2, y + 29, label, 12.5,
                  CREAM, anchor="middle", weight="900")
        cx += cw

    rows = (
        (("Security audit", "GURACLS, GOBEACC"), "inside", "on-prem",
         "short", "Direct SQL / Argos", "Ethos if SaaS"),
        (("Ad-hoc analytical report", "10+ table joins"), "inside",
         "on-prem", "short", "Direct SQL / Argos", "Ethos if SaaS"),
        (("Transcript import", "external -> Banner"), "outside",
         "SaaS", "long", "Ethos", "write via API"),
        (("CRM sync", "Banner -> Salesforce/Slate"), "outside",
         "SaaS", "long", "Ethos", "border crossing"),
        (("Real-time event", "subscription"), "outside",
         "SaaS", "long", "Ethos", "push event path"),
        (("Transfer-credit", "articulation"), "outside",
         "SaaS", "long", "Ethos", "maintenance APIs"),
    )

    def chip(cx0, cy0, label):
        if label == "inside":
            return pill(cx0, cy0, 72, label, CORAL_T, CORAL, CORAL,
                        size=10.5, mono=False)
        if label == "outside":
            return pill(cx0, cy0, 78, label, AMBER_T, AMBER, AMBER_D,
                        size=10.5, mono=False)
        if label == "on-prem":
            return pill(cx0, cy0, 76, label, INK_T, INK, INK,
                        size=10.0, mono=False)
        if label == "SaaS":
            return pill(cx0, cy0, 64, label, AMBER_T, AMBER, AMBER_D,
                        size=10.5, mono=False)
        if label == "short":
            return pill(cx0, cy0, 62, label, INK_T, INK, INK,
                        size=10.5, mono=False)
        return pill(cx0, cy0, 58, label, AMBER_T, AMBER, AMBER_D,
                    size=10.5, mono=False)

    for r, (work, endp, dep, horiz, rec, note) in enumerate(rows):
        ry = y + header_h + r * row_h
        fill = PAPER if r % 2 else CREAM
        cx = x
        for cw in widths:
            s += rrect(cx, ry, cw, row_h, 0, fill, LINE, 0.9)
            cx += cw
        s += text(x + 16, ry + 28, work[0], 13.2, INK,
                  weight="800")
        s += text(x + 16, ry + 49, work[1], 11.2, MUTE,
                  weight="700")
        s += chip(x + widths[0] + widths[1] / 2, ry + 36, endp)
        s += chip(x + widths[0] + widths[1] + widths[2] / 2,
                  ry + 36, dep)
        s += chip(x + widths[0] + widths[1] + widths[2] + widths[3] / 2,
                  ry + 36, horiz)
        rec_x = x + sum(widths[:-1])
        rec_fill = CORAL_T if "Direct" in rec else AMBER_T
        rec_stroke = CORAL if "Direct" in rec else AMBER
        rec_txt = CORAL if "Direct" in rec else AMBER_D
        s += rrect(rec_x + 18, ry + 13, widths[-1] - 36, 34, 17,
                   rec_fill, rec_stroke, 1.4)
        s += text(rec_x + widths[-1] / 2, ry + 35, rec, 12.5,
                  rec_txt, anchor="middle", weight="900")
        s += text(rec_x + widths[-1] / 2, ry + 58, note, 10.5,
                  MUTE, anchor="middle", italic=True)

    div_y = y + header_h + 2 * row_h
    s += (f'  <line x1="{x}" y1="{div_y}" x2="{x + sum(widths)}" '
          f'y2="{div_y}" stroke="{MUTE}" stroke-width="2" '
          f'stroke-dasharray="8 6"/>\n')
    s += text(W / 2, H - 22,
              "Above stays inside Banner when on-prem. Below crosses a border, so Ethos wins.",
              12, MUTE, anchor="middle", weight="800", italic=True)

    return s + svg_close()


def i4_workload_examples(lang: str = "en") -> str:
    W, H = 880, 600
    s = svg_open(W, H, "The same task done two ways")

    left_x, right_x, top_y = 40, 450, 48
    card_w, card_h = 390, 284
    s += rrect(left_x, top_y, card_w, card_h, 16, CORAL_T, CORAL, 1.8)
    s += text(left_x + 22, top_y + 34, "Direct SQL", 17,
              CORAL, weight="900")
    sql = (
        "SELECT s.sfrstcr_pidm, p.spriden_id, r.rprawrd_fund_code",
        "  FROM sfrstcr s",
        "  JOIN spriden p ON p.spriden_pidm = s.sfrstcr_pidm",
        "  JOIN rprawrd r ON r.rprawrd_pidm = s.sfrstcr_pidm",
    )
    for i, line in enumerate(sql):
        s += text(left_x + 24, top_y + 76 + i * 26, line,
                  10.0, INK, mono=True, weight="700")
    s += pill(left_x + card_w / 2, top_y + card_h - 34, 296,
              "~80 ms - 1 query - 6,900-table surface",
              PAPER, CORAL, CORAL, size=10.2, mono=False)

    s += rrect(right_x, top_y, card_w, card_h, 16, AMBER_T, AMBER, 1.8)
    s += text(right_x + 22, top_y + 34, "Ethos REST equivalent",
              17, AMBER_D, weight="900")
    bullets = (
        "list /api/section-registrations, paginated",
        "list /api/financial-aid-awards, paginated",
        "intersect by GUID",
        "fetch /api/persons for names",
    )
    for i, line in enumerate(bullets):
        cy = top_y + 76 + i * 42
        s += circle_num(right_x + 30, cy - 6, str(i + 1), AMBER)
        s += text(right_x + 55, cy, line, 12.0, INK,
                  weight="800")
    s += pill(right_x + card_w / 2, top_y + card_h - 34, 318,
              "3 round trips/page - 10-50 rows/sec - client join",
              PAPER, AMBER, AMBER_D, size=9.5, mono=False)

    bottom_y = 382
    s += rrect(40, bottom_y, 800, 134, 16, INK_T, INK, 1.8)
    s += text(64, bottom_y + 36, "Real-time CRM sync", 17,
              INK, weight="900")
    s += text(64, bottom_y + 66,
              "Banner change -> Salesforce in 5 minutes", 15,
              INK, weight="800")
    s += text(64, bottom_y + 94,
              "Ethos Subscription = the only viable path. Banner SaaS has no polling job to write.",
              12.5, MUTE, weight="700")
    s += pill(678, bottom_y + 36, 222, "no SQL alternative in SaaS",
              AMBER_T, AMBER, AMBER_D, size=10.6, mono=False)

    return s + svg_close()


def i5_import_workflow(lang: str = "en") -> str:
    W, H = 880, 640
    s = svg_open(W, H, "Transfer import check-then-write loop")

    s += text(42, 42, "External source", 12, MUTE,
              weight="800", spacing="0.6")
    s += rrect(260, 54, 360, 92, 16, INK_T, INK, 1.5)
    s += text(440, 88, "External SIS / transfer tool", 16,
              INK, anchor="middle", weight="800")
    for i in range(4):
        px = 318 + i * 18
        s += rrect(px, 104 - i * 2, 38, 24, 5, PAPER, LINE, 1.0)
        s += hline(px + 7, 112 - i * 2, 24, LINE, 1.0)
        s += hline(px + 7, 119 - i * 2, 24, LINE, 1.0)
    s += text(420, 126, "courses on a transcript", 11.5,
              MUTE, weight="700")

    s += arrow(440, 150, 262, 210, INK, 2.0, bow=18)
    s += arrow(440, 150, 668, 210, INK, 2.0, bow=18)

    mid_y, mid_h = 210, 230
    left_x, right_x, col_w = 45, 505, 330
    s += text(42, 194, "Ethos", 12, MUTE, weight="800", spacing="0.6")
    s += rrect(left_x, mid_y, col_w, mid_h, 16, AMBER_T, AMBER, 1.8)
    s += text(left_x + col_w / 2, mid_y + 34, "/qapi/ family",
              17, AMBER_D, anchor="middle", weight="900", mono=True)
    s += text(left_x + col_w / 2, mid_y + 58, "QUERY (read-only)",
              11.5, AMBER_D, anchor="middle", weight="900")
    qapi = (
        "qapi/transfer-course-articulation",
        "qapi/transfer-course-detail-maint",
        "qapi/transfer-equivalent-course",
    )
    for i, label in enumerate(qapi):
        s += pill(left_x + col_w / 2, mid_y + 98 + i * 42,
                  284, label, PAPER, AMBER, AMBER_D,
                  size=9.2, mono=True)

    s += rrect(right_x, mid_y, col_w, mid_h, 16, CORAL_T, CORAL, 1.8)
    s += text(right_x + col_w / 2, mid_y + 34,
              "/api/transfer-*", 17, CORAL,
              anchor="middle", weight="900", mono=True)
    s += text(right_x + col_w / 2, mid_y + 58, "REGISTER (writes)",
              11.5, CORAL, anchor="middle", weight="900")
    api = (
        "api/transfer-maintenance",
        "api/transfer-course-detail-maint",
        "api/transfer-equivalent-course",
    )
    for i, label in enumerate(api):
        s += pill(right_x + col_w / 2, mid_y + 98 + i * 42,
                  284, label, PAPER, CORAL, CORAL,
                  size=9.2, mono=True)

    s += arrow(left_x + col_w + 12, mid_y + 116, right_x - 12,
               mid_y + 116, CORAL, 2.6, bow=-24)
    s += text(W / 2, mid_y + 93, "if not found", 12,
              CORAL, anchor="middle", weight="900")

    s += (f'  <path d="M430,462 C240,500 82,468 82,334 '
          f'C82,224 175,196 352,196" fill="none" stroke="{INK}" '
          f'stroke-width="2.0" stroke-dasharray="7 6" '
          f'marker-end="url(#ah-ink)"/>\n')
    s += text(248, 484, "for each course on the transcript", 12,
              INK, anchor="middle", weight="800", italic=True)

    s += text(42, 514, "Banner tables", 12, MUTE,
              weight="800", spacing="0.6")
    table_y = 548
    tables = (("SHRTRIT", 220), ("SHRTRCR", 440), ("SHRTRCE", 660))
    for label, cx in tables:
        s += pill(cx, table_y, 126, label, CORAL_T, CORAL,
                  CORAL, size=13, mono=True)
    s += arrow(right_x + 140, mid_y + mid_h + 6, 220, table_y - 20,
               INK, 1.7)
    s += arrow(right_x + 165, mid_y + mid_h + 6, 440, table_y - 20,
               INK, 1.7)
    s += arrow(right_x + 190, mid_y + mid_h + 6, 660, table_y - 20,
               INK, 1.7)

    return s + svg_close()


def i5_endpoint_map(lang: str = "en") -> str:
    W, H = 880, 600
    s = svg_open(W, H, "Transfer endpoint families")

    def endpoint_row(x, y, w, label, fill, stroke="none", txt=INK):
        out = rrect(x, y, w, 28, 14, fill, stroke, 1.1)
        out += text(x + 14, y + 19, label, 11.0, txt,
                    mono=True, weight="800")
        return out

    groups = (
        ("Intake (GET)", INK, INK_T, 54,
         ("GET /api/term-codes",
          "GET /api/level-codes",
          "GET /api/transfer-institution-number",
          "GET /api/transfer-attendance-period",
          "GET /api/source-background-institution-codes")),
        ("Query (/qapi/ POST)", AMBER_D, AMBER_T, 220,
         ("POST /qapi/transfer-course-articulation",
          "POST /qapi/transfer-course-detail-maintenance",
          "POST /qapi/transfer-equivalent-course-maintenance")),
        ("Register (/api/ POST)", CORAL, CORAL_T, 366,
         ("POST /api/transfer-maintenance",
          "POST /api/transfer-course-detail-maintenance",
          "POST /api/transfer-equivalent-course-maintenance")),
    )
    for title, color, fill, gy, endpoints in groups:
        group_h = 136 if len(endpoints) == 5 else 112
        s += rrect(44, gy, 602, group_h, 16, PAPER, LINE, 1.2)
        s += text(66, gy + 30, title, 15, color, weight="900")
        for i, ep in enumerate(endpoints):
            row_x = 66 + (i % 2) * 284
            row_y = gy + 48 + (i // 2) * 36
            row_w = 266 if i % 2 == 0 else 252
            if len(ep) > 42:
                row_w = 544
                row_x = 66
                row_y = gy + 48 + i * 24
            s += endpoint_row(row_x, row_y, row_w, ep, fill,
                              "none", color if color != AMBER_D else AMBER_D)

    ann = (
        (414, "-> SHRTRIT"),
        (450, "-> SHRTRCR"),
        (486, "-> SHRTRCE"),
    )
    for y0, label in ann:
        s += text(676, y0 + 19, label, 13, CORAL,
                  weight="900", mono=True)
        s += arrow(646, y0 + 14, 668, y0 + 14, CORAL, 1.6)

    s += rrect(44, 532, 792, 40, 14, PAPER, LINE, 1.2)
    s += text(66, 557,
              "/api/academic-credentials is NOT in this family; it is absent from public transfer docs.",
              11.8, MUTE, italic=True)

    return s + svg_close()


# ===========================================================================
# Runner - write every diagram to assets/concepts/<slug>/<id>.svg
# ===========================================================================
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "concepts"

# ===========================================================================
# J1 - How we built BSS (builders drafted by Codex, 2026-11-04)
# ===========================================================================
def j1_architecture(lang: str = "en") -> str:
    """Two rows connect dictionary extracts to a self-contained browser app."""
    W, H = 880, 1172
    s = svg_open(W, H, "How BSS is built")
    s += caption(W, 32,
                 "HOW BSS IS BUILT: THREE QUERIES, ONE PYTHON BUILD, ONE HTML FILE")

    # Card groups retain explicit boundaries for Chromium getBBox() checks.
    s += '<g data-card="database">\n'
    s += rrect(28, 76, 380, 348, 16, INK_T, LINE, 1.5)
    s += text(44, 108, "Your Banner database", 17, weight="800")
    queries = (
        (126, 80, ("ALL_TAB_COMMENTS",), "table_info.txt",
         "tables + descriptions"),
        (218, 80, ("ALL_COL_COMMENTS",), "field_info.txt",
         "columns + descriptions"),
        (310, 98, ("ALL_CONSTRAINTS", "+ ALL_CONS_COLUMNS"),
         "relationships.txt", "declared foreign keys"),
    )
    for y, height, views, filename, label in queries:
        s += '<g data-card="query">\n'
        s += rrect(44, y, 348, height, 10, PAPER, LINE, 1.2)
        for i, view in enumerate(views):
            s += text(58, y + 25 + 18 * i, view, 12.5,
                      mono=True, weight="700")
        file_y = y + 45 + 18 * (len(views) - 1)
        s += text(58, file_y, "-> " + filename, 12.5, CORAL,
                  mono=True, weight="700")
        s += text(58, file_y + 19, label, 12.5, MUTE)
        s += '</g>\n'
    s += '</g>\n'

    s += '<g data-card="knowledge">\n'
    s += rrect(28, 444, 380, 132, 16, PAPER, LINE, 1.5, dash="6 5")
    s += text(44, 474, "Knowledge you write", 16, weight="800")
    for i, label in enumerate(("business_cases.txt", "security_cases.txt",
                               "reports/*.sql")):
        s += text(44, 499 + 23 * i, label, 13, mono=True)
    s += '</g>\n'

    s += '<g data-card="build">\n'
    s += rrect(472, 76, 380, 500, 16, PAPER, CORAL, 2)
    s += text(488, 108, "build.py (Python)", 18, weight="800")
    s += hline(488, 120, 348)
    steps = (
        ("Parse", ("pipe-delimited files, multi-line comments",)),
        ("Categorize", ("name prefix -> 14 Banner modules",)),
        ("Index", ("BM25 + Banner synonyms + trigrams",)),
        ("Relate", ("declared FKs + 62 naming rules",
                    "(_PIDM -> SPRIDEN)")),
        ("Validate", ("every builder column exists",)),
        ("Render", ("Jinja2 embeds it all as JSON",)),
    )
    for i, (heading, lines) in enumerate(steps):
        y = 148 + 69 * i
        s += circle_num(501, y, i + 1)
        s += text(528, y + 5, heading, 15, weight="800")
        for j, line in enumerate(lines):
            s += text(528, y + 25 + 18 * j, line, 12.5)
    s += '</g>\n'

    # Inputs enter build.py through the open column gap.
    s += arrow(420, 250, 460, 250, CORAL, 2.2)
    s += arrow(420, 510, 460, 510, CORAL, 2.2)
    # The compiled file follows a clear corridor between the two rows.
    s += (f'  <path d="M662,584 V612 H218 V630" fill="none" '
          f'stroke="{CORAL}" stroke-width="2.2" '
          f'stroke-linejoin="round"/>\n')
    s += arrow(218, 630, 218, 644, CORAL, 2.2)

    s += '<g data-card="html">\n'
    s += rrect(28, 656, 380, 410, 16, CORAL_T, CORAL, 1.5)
    s += text(44, 688, "index.html", 18, weight="800", mono=True)
    s += text(44, 716, "one self-contained file,", 13)
    s += text(44, 735, "about 20 MB", 13, weight="700")
    s += hline(44, 752, 348, CORAL, 1)
    for i, label in enumerate(("schema: every table and column", "search index",
                               "relationships", "cases + reports",
                               "the app (JavaScript)")):
        y = 768 + 56 * i
        s += '<g data-card="embedded-content">\n'
        s += rrect(44, y, 348, 44, 9, PAPER, "none", 0)
        s += text(58, y + 28, label, 13, weight="600")
        s += '</g>\n'
    s += '</g>\n'

    s += arrow(420, 852, 460, 852, CORAL, 2.2)
    s += '<g data-card="browser">\n'
    s += rrect(472, 656, 380, 238, 16, PAPER, LINE, 1.5)
    s += text(488, 688, "Any browser", 18, weight="800")
    s += hline(488, 704, 348)
    for i, label in enumerate(("Search", "SQL Explainer + validator",
                               "Banner Lego query builder", "Ready-to-run reports",
                               "Security scorecard")):
        s += text(488, 735 + 35 * i, label, 13, weight="600")
        if i < 4:
            s += hline(488, 749 + 35 * i, 348, LINE, 1)
    s += '</g>\n'

    s += arrow(662, 906, 662, 946, AMBER, 2.2, dashed=True)
    s += '<g data-card="optional-ai">\n'
    s += rrect(472, 958, 380, 108, 14, AMBER_T, AMBER, 1.5)
    s += text(488, 986, "AI provider", 15, AMBER_D, weight="800")
    s += text(488, 1007, "(optional, your key)", 12.5, AMBER_D)
    s += text(488, 1030, "gets schema context only,", 12.5)
    s += text(488, 1049, "never rows", 12.5, weight="700")
    s += '</g>\n'

    s += hline(28, 1104, W - 56)
    s += caption(W, 1128,
                 "No server. No database connection when people use it.")
    s += caption(W, 1150,
                 "Refresh the three files after a Banner upgrade and rebuild.")
    return s + svg_close()


def j1_search_pipeline(lang: str = "en") -> str:
    """Six search stages, read left to right on each of three rows."""
    W, H = 880, 712
    s = svg_open(W, H, "What happens when you type a question")
    # Remove the unused amber definition so the SVG contains no amber at all.
    s = re.sub(r'  <marker id="ah-amber".*?</marker>\n', '', s, flags=re.S)
    s += caption(W, 32, "WHAT HAPPENS WHEN YOU TYPE A QUESTION")
    s += '<g data-card="query-pill">\n'
    s += rrect(330, 48, 220, 44, 22, PAPER, CORAL, 1.5)
    s += text(W / 2, 75, "employee hire date", 13, anchor="middle",
              mono=True, weight="700")
    s += '</g>\n'

    stages = (
        ("Tokenize + stem", ("lowercase, split, drop stop words",),
         "employee  hire  date"),
        ("Banner synonyms", ("81 Banner-aware entries, weight 0.4",),
         "+empl  +emp  +pebempl"),
        ("BM25 lookup", ("every table and every column is",
                         "a document (k1 1.5, b 0.75)"),
         "FIRST_HIRE_DATE scores 13.8"),
        ("Name boosts", ("exact table or column name +15,", "partial +3 to +4"),
         "type SPRIDEN: it ranks first"),
        ("Fuzzy rescue", ("only for unknown words: trigram",
                          "similarity > 0.25, half weight"),
         "emplyee -> employee"),
        ("Rank", ("tables and columns, best first",),
         "PEBEMPL.PEBEMPL_FIRST_HIRE_DATE"),
    )
    for i, (heading, lines, example) in enumerate(stages):
        row, col = divmod(i, 2)
        x, y = 28 + col * 444, 112 + row * 186
        highlighted = i == 5
        s += f'<g data-card="stage-{i + 1}" xml:space="preserve">\n'
        s += rrect(x, y, 380, 142, 14, CORAL_T if highlighted else PAPER,
                   CORAL if highlighted else LINE, 2 if highlighted else 1.5)
        s += circle_num(x + 29, y + 29, i + 1)
        s += text(x + 56, y + 34, heading, 15.5, weight="800")
        for j, line in enumerate(lines):
            s += text(x + 18, y + 64 + j * 20, line, 13)
        s += text(x + 18, y + 116, example, 13, mono=True, weight="700")
        s += '</g>\n'

    for row in range(3):
        s += arrow(420, 183 + 186 * row, 460, 183 + 186 * row, CORAL, 2.2)
    # Each row continues through the clear gap into the next row's first card.
    for row in range(2):
        y = 112 + 186 * row
        s += (f'  <path d="M662,{y + 148} V{y + 164} H218" '
              f'fill="none" stroke="{CORAL}" stroke-width="2.2" '
              f'stroke-linejoin="round"/>\n')
        s += arrow(218, y + 164, 218, y + 180, CORAL, 2.2)

    s += hline(28, 662, W - 56)
    s += caption(W, 687,
                 "All of it runs in the browser in milliseconds. "
                 "No AI is involved unless you turn it on.")
    return s + svg_close()



# ===========================================================================
# K1_argosexport_opened - the .argosexport envelope and its escaping layers.
# Text widths sized before the boxes: mono ~0.6 x size, sans ~0.55-0.6 x size.
# ===========================================================================
def _mono_w(s: str, size: float) -> float:
    return len(s) * size * 0.6


def k1_envelope(lang: str = "en") -> str:
    """Nested containers of an export, with the two parses marked on the right."""
    W, H = 760, 622
    s = svg_open(W, H, "Inside an .argosexport: the envelope and the payload")
    s += text(24, 32, "Inside an .argosexport", 15.5, INK, weight="800")
    s += text(24, 52, "plain XML outside; a second XML document inside every <Data>",
              11.5, MUTE, italic=True)

    # envelope
    s += rrect(24, 68, 600, 502, 12, PAPER, INK, 1.6)
    s += text(38, 88, "<ArgosObjects>", 12, INK, weight="800", mono=True)
    s += rrect(40, 98, 568, 34, 8, CREAM, LINE, 1.2)
    s += text(52, 120, "<Information>", 11, INK, weight="700", mono=True)
    s += text(190, 120, "FileVersion 1.1, Date of the export", 11, MUTE)

    # folder
    s += rrect(40, 144, 568, 412, 10, PAPER, INK, 1.3)
    s += text(52, 164, '<Folder Name="...">', 12, INK, weight="800", mono=True)
    x = 52
    for label in ("MaxRevisions", "RevisionControl", "WebView"):
        w = _mono_w(label, 10.5) + 16
        s += pill(x + w / 2, 186, w, label, CREAM, LINE, INK, sw=1.2, size=10.5)
        x += w + 8
    sec = "<Securities> (optional)"
    s += pill(x + 6 + (_mono_w(sec, 10.5) + 16) / 2, 186, _mono_w(sec, 10.5) + 16, sec,
              PAPER, MUTE, MUTE, sw=1.2, dash="4 3", size=10.5)

    # folder children
    s += rrect(52, 210, 544, 334, 9, CREAM, LINE, 1.2)
    s += text(64, 228, "<Children>", 11, MUTE, weight="700", mono=True)

    # datablock
    s += rrect(64, 238, 520, 294, 9, PAPER, INK, 1.3)
    s += text(76, 258, '<DataBlock Name="...">', 12, INK, weight="800", mono=True)
    x = 76
    for label in ("Author", "Connection", "Create_Date", "LastRunDate", "ModifiedBy", "Modify_Date"):
        w = _mono_w(label, 10) + 16
        s += pill(x + w / 2, 280, w, label, CREAM, LINE, INK, sw=1.2, size=10)
        x += w + 6
    sec2 = "<Securities> by name"
    w2 = _mono_w(sec2, 10.5) + 16
    s += pill(76 + w2 / 2, 310, w2, sec2, PAPER, MUTE, MUTE, sw=1.2, dash="4 3", size=10.5)

    # the payload
    s += rrect(76, 332, 496, 104, 9, PAPER, CORAL, 2.0)
    s += text(88, 352, "<Data>", 12, CORAL, weight="800", mono=True)
    s += text(140, 352, "a second XML document, stored as text", 11, INK, italic=True)
    s += rrect(88, 362, 472, 64, 8, CORAL_T, CORAL, 1.2)
    s += text(100, 380, "<datablock>", 11, CORAL, weight="800", mono=True)
    x = 100
    for label in ("query + Sql", "Forms (the parameter form)", "parameter queries"):
        w = _mono_w(label, 10.5) + 16
        s += pill(x + w / 2, 404, w, label, PAPER, CORAL, INK, sw=1.2, size=10.5)
        x += w + 8

    # reports
    s += rrect(76, 446, 496, 76, 9, CREAM, LINE, 1.2)
    s += text(88, 464, "<Children>", 11, MUTE, weight="700", mono=True)
    for rx, kind, note in ((88, "Banded", "base64 Delphi layout"), (332, "CSV", "fields, filter, sort")):
        s += rrect(rx, 472, 228, 42, 7, PAPER, INK, 1.2)
        s += text(rx + 10, 489, f'<Report Type="{kind}">', 10.5, INK, weight="800", mono=True)
        s += text(rx + 10, 506, "<Data>", 9.5, CORAL, weight="800", mono=True)
        s += text(rx + 56, 506, note, 10, MUTE)

    # the two parses
    for y1, y2, color, l1, l2 in ((68, 326, INK, "parse 1", "the envelope"),
                                  (332, 436, CORAL, "parse 2", "the payload")):
        s += f'  <line x1="640" y1="{y1}" x2="640" y2="{y2}" stroke="{color}" stroke-width="2"/>\n'
        s += f'  <line x1="634" y1="{y1}" x2="640" y2="{y1}" stroke="{color}" stroke-width="2"/>\n'
        s += f'  <line x1="634" y1="{y2}" x2="640" y2="{y2}" stroke="{color}" stroke-width="2"/>\n'
        mid = (y1 + y2) / 2
        s += text(652, mid - 2, l1, 11.5, color, weight="800")
        s += text(652, mid + 14, l2, 11, MUTE)

    s += text(W / 2, 600, "Permissions, connection and dates live in the envelope; query and form live in <Data>.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()


def _k1_value(x, y, before, token, after, color, size=15) -> str:
    return (f'  <text x="{x}" y="{y}" font-size="{size}" fill="{INK}" font-weight="700" '
            f'font-family="{MONO}">{esc(before)}<tspan fill="{color}" font-weight="900">{esc(token)}</tspan>'
            f'{esc(after)}</text>\n')


def k1_escaping(lang: str = "en") -> str:
    """One less-than sign at the three layers of an export, plus the three line-break conventions."""
    W, H = 760, 470
    s = svg_open(W, H, "One character, three spellings")
    s += text(40, 32, "One character, three spellings", 15.5, INK, weight="800")
    s += text(40, 52, "the same less-than sign at each layer of an export", 11.5, MUTE, italic=True)

    rows = (
        (74, "In the designer (what you typed)", "<", CORAL, PAPER, INK),
        (170, "Inside the payload", "&lt;", CORAL, PAPER, INK),
        (266, "On disk (.argosexport)", "&amp;lt;", AMBER, AMBER_T, AMBER),
    )
    for y, label, token, color, fill, stroke in rows:
        s += rrect(40, y, 680, 52, 10, fill, stroke, 1.5)
        s += text(56, y + 31, label, 11.5, MUTE, weight="700")
        s += _k1_value(300, y + 32, "WHERE seats ", token, " capacity", color)

    for y, label in ((126, "stored inside the <datablock> document: escaped once"),
                     (222, "the payload is text inside <Data>: escaped again")):
        s += arrow(120, y + 4, 120, y + 40, INK, 2.2)
        s += text(140, y + 27, label, 11.5, INK, italic=True)

    s += rrect(40, 330, 680, 34, 8, AMBER_T, AMBER, 1.2)
    s += text(W / 2, 352, 'A search for "<" finds nothing: parse twice, or search for &amp;lt;',
              11.5, AMBER_D, anchor="middle", weight="700")

    s += hline(40, 382, 680)
    for cx, label in ((160, "envelope line: CRLF"), (380, "payload line: &#xD; + LF"),
                      (600, "banded layout: base64")):
        w = _mono_w(label, 10.5) + 16
        s += pill(cx, 408, w, label, PAPER, INK, INK, sw=1.2, size=10.5)
    s += text(W / 2, 446, "Three line-break conventions in one file.", 11.5, MUTE, anchor="middle", italic=True)
    return s + svg_close()



def k2_anatomy(lang: str = "en") -> str:
    """The six payload parts and the two kinds of query."""
    W, H = 760, 524
    s = svg_open(W, H, "The DataBlock payload, part by part")
    s += text(24, 32, "The payload, part by part", 15.5, INK, weight="800")
    s += text(24, 52, "every <datablock> has these six children, in this order", 11.5, MUTE, italic=True)

    parts = (("information", "builder version, company, date", False),
             ("query", "free SQL or a designer model", True),
             ("parameter_queries", "hidden variables (about 2%)", False),
             ("Pictures", "empty in every DataBlock measured", None),
             ("Forms", "the parameter form (see K3)", False),
             ("ExecutionOrder", "empty in every DataBlock measured", None))
    for i, (name, note, hot) in enumerate(parts):
        y = 72 + i * 48
        stroke = CORAL if hot else (LINE if hot is None else INK)
        fill = CORAL_T if hot else PAPER
        s += rrect(24, y, 240, 40, 8, fill, stroke, 1.6 if hot else 1.2)
        s += text(36, y + 18, name, 12, CORAL if hot else (MUTE if hot is None else INK), weight="800", mono=True)
        s += text(36, y + 33, note, 10, MUTE)

    # free SQL
    s += rrect(300, 72, 436, 196, 10, PAPER, CORAL, 1.8)
    s += text(314, 96, "Free SQL (84%)", 13, CORAL, weight="800")
    s += text(314, 120, '<query FreeType="True" ExpectRecordSet="True">', 10.5, INK, weight="700", mono=True)
    x = 314
    for label in ("visible_field: one per column", "Sql: the statement"):
        w = _mono_w(label, 10.5) + 16
        s += pill(x + w / 2, 146, w, label, CREAM, INK, INK, sw=1.2, size=10.5)
        x += w + 8
    s += text(314, 182, "lines inside the SQL that Argos itself reads:", 10.5, MUTE, italic=True)
    x = 314
    for label in ("--$addfilter", "--$newfilter", "--$beginorder", "--$endorder"):
        w = _mono_w(label, 10.5) + 16
        s += pill(x + w / 2, 206, w, label, AMBER_T, AMBER, AMBER_D, sw=1.2, size=10.5)
        x += w + 6
    s += text(314, 248, "searchable as text; the markers are where each report adds its filter", 10.5, INK)

    # designer model
    s += rrect(300, 288, 436, 150, 10, PAPER, INK, 1.4)
    s += text(314, 312, "Designer model (15%)", 13, INK, weight="800")
    s += text(314, 336, "<query>   no FreeType, no <Sql>", 10.5, INK, weight="700", mono=True)
    x = 314
    for label in ("table", "Conditional_Group", "orderby_field", "visible_field"):
        w = _mono_w(label, 10) + 16
        s += pill(x + w / 2, 362, w, label, CREAM, INK, INK, sw=1.2, size=10)
        x += w + 6
    s += rrect(314, 384, 408, 40, 8, AMBER_T, AMBER, 1.2)
    s += text(326, 402, "Argos builds the SQL at run time:", 10.5, AMBER_D, weight="700")
    s += text(326, 417, "a text search over the export misses these", 10.5, AMBER_D)

    s += text(300, 462, "Other (2%): dashboards and blocks made only of hidden queries.", 10.5, MUTE, italic=True)

    s += arrow(264, 136, 296, 160, CORAL, 2.0, bow=-6)
    s += arrow(264, 146, 296, 352, INK, 2.0, bow=10)

    s += text(W / 2, 502, "Treat the SQL as the truth; keep the --$ lines; the model kind must run to become SQL.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def k3_form_map(lang: str = "en") -> str:
    """Screen vs file: only VariableName crosses to the SQL."""
    W, H = 760, 452
    s = svg_open(W, H, "The parameter form as data")
    s += text(24, 32, "One property crosses to the SQL", 15.5, INK, weight="800")
    s += text(24, 52, "what the user sees, and what the file keeps for it", 11.5, MUTE, italic=True)

    # on screen
    s += rrect(24, 72, 304, 236, 10, PAPER, INK, 1.3)
    s += text(36, 92, "On screen", 12, MUTE, weight="800")
    s += text(40, 124, "Enter Term Code:", 12, INK)
    s += rrect(214, 108, 98, 26, 4, "#ffffff", INK, 1.1)
    s += text(224, 126, "202610", 12, INK, mono=True)
    s += text(40, 164, "Enter Subject (optional):", 12, INK)
    s += rrect(214, 148, 98, 26, 4, "#ffffff", INK, 1.1)
    s += rrect(40, 188, 14, 14, 3, "#ffffff", INK, 1.1)
    s += text(62, 200, "Only sections with open seats", 12, INK)
    s += rrect(40, 222, 272, 26, 4, "#ffffff", INK, 1.1)
    s += text(50, 240, "202610 - Spring 2026", 12, INK)
    s += f'  <path d="M292,231 L302,231 L297,238 z" fill="{INK}"/>\n'
    s += text(40, 284, "captions are Label controls of their own,", 10.5, MUTE, italic=True)
    s += text(40, 298, "tied to their box only by position", 10.5, MUTE, italic=True)

    # in the file
    cards = (
        (80, "Label", "Text = Enter Term Code:", "Left, Top, Font, AutoSize: screen only", None),
        (146, "Edit", "VariableName = main_EB_term_code", "Left 196, Top 168, Width 129, Tahoma 10", CORAL),
        (212, "CheckBox", "VariableName = main_CB_open_only", "CheckedValue 1, no UnCheckedValue", CORAL),
        (278, "DropDown", "ShowField: shown / ChooseField: bound", "Choices = a list query of its own", None),
    )
    for y, kind, l1, l2, hot in cards:
        s += rrect(360, y, 376, 58, 8, PAPER, hot or INK, 1.6 if hot else 1.1)
        s += text(372, y + 21, kind, 11, INK, weight="800", mono=True)
        s += text(452, y + 21, l1, 10.5, hot or INK, weight="700", mono=True)
        s += text(372, y + 43, l2, 10.5, MUTE)
    for y1, y2 in ((121, 109), (161, 175), (195, 241), (235, 307)):
        s += f'  <line x1="328" y1="{y1}" x2="358" y2="{y2}" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="4 3"/>\n'

    # the SQL
    s += rrect(360, 352, 376, 46, 8, CORAL_T, CORAL, 1.8)
    s += text(372, 380, "WHERE ss.ssbsect_term_code = :main_EB_term_code", 10.5, INK, weight="700", mono=True)
    s += (f'  <path d="M736,175 L750,175 L750,375 L740,375" fill="none" stroke="{CORAL}" '
          f'stroke-width="2" marker-end="url(#ah-coral)"/>\n')
    s += text(24, 340, "The SQL reads only the spelling of the name:", 11.5, INK, weight="700")
    s += text(24, 358, "rename the variable and the bind asks for the old one;", 11, MUTE)
    s += text(24, 374, "leave a control behind and users fill it in for nothing.", 11, MUTE)

    s += text(W / 2, 430, "Captions, pixels and fonts are for the screen. Only the VariableName reaches the SQL.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



# ===== K6 builders (merged 2026-11-16 from request/Wiki_ArgosInside/k6_builders.py) =====

def _k6_w(s: str, size: float, mono: bool = True) -> float:
    return len(s) * size * (0.6 if mono else 0.6)


def _k6_state_pill(cx, cy, label, value):
    w = _k6_w(f"{label}={value}", 10.5) + 16
    fill, stroke, txt = {"A": (CORAL_T, CORAL, CORAL), "D": (AMBER_T, AMBER, AMBER_D)}.get(value, (PAPER, LINE, MUTE))
    return pill(cx + w / 2, cy, w, f"{label}={value}", fill, stroke, txt, sw=1.3, size=10.5), w


# (name, kind, grants that apply to this person, resolved Read, resolved Execute, note)
_K6_WALK = (
    ("(root)", "folder", [], "-", "-", ""),
    ("Live", "folder", ["group Everyone Read=A Execute=D"], "A", "D", ""),
    ("Student", "folder", [], "A", "D", "nothing here: keep what came from above"),
    ("Registrar", "folder", ["group Everyone Read=D", "group Registrar-Staff Read=A Execute=A"], "A", "A",
     "same level: Allow wins over Deny"),
    ("Restricted", "folder", ["group Registrar-Staff Execute=D", "user jdiaz (by name) Execute=A"], "A", "A",
     "same level: the by-name Allow wins"),
    ("Grade Changes", "DataBlock", [], "A", "A", ""),
    ("Grade Changes - CSV", "report", [], "A", "A", "Execute=A at the end: the run is allowed"),
)


def k6_walk(lang: str = "en") -> str:
    """One person's walk from the root to a report, as the engine prints it."""
    W, H = 760, 560
    s = svg_open(W, H, "The walk from the root to the report")
    s += text(24, 32, "jdiaz runs Grade Changes - CSV", 15.5, INK, weight="800")
    s += text(24, 52, "the engine's walk on the invented model, level by level, top to bottom", 11.5, MUTE, italic=True)
    s += text(36, 80, "Level", 11, MUTE, weight="800")
    s += text(212, 80, "Grants that apply to this person", 11, MUTE, weight="800")
    s += text(566, 80, "Resolved so far", 11, MUTE, weight="800")
    y = 92
    row_h = 60
    for i, (name, kind, grants, rd, ex, note) in enumerate(_K6_WALK):
        conflict = note.startswith("same level")
        s += rrect(24, y, 712, row_h - 8, 9, CORAL_T if conflict else PAPER, CORAL if conflict else LINE,
                   1.6 if conflict else 1.1)
        s += text(36, y + 20, name, 12, INK, weight="800")
        s += text(36, y + 36, kind, 10, MUTE)
        if grants:
            for j, g in enumerate(grants):
                s += text(212, y + 18 + j * 14, g, 10.5, INK, mono=True)
        else:
            s += text(212, y + 18, "no grant for this person", 10.5, MUTE, italic=True)
        if note:
            s += text(212, y + 45 if grants and len(grants) > 1 else y + 36, note, 10, CORAL if conflict else MUTE,
                      italic=True, weight="700" if conflict else "400")
        p1, w1 = _k6_state_pill(566, y + 26, "Read", rd)
        p2, _ = _k6_state_pill(566 + w1 + 8, y + 26, "Execute", ex)
        s += p1 + p2
        if i < len(_K6_WALK) - 1:
            s += arrow(150, y + row_h - 8, 150, y + row_h, INK, 1.4)
        y += row_h
    s += text(W / 2, y + 18, "At each level: any Allow wins, else any Deny, else keep what came from above.",
              11.5, INK, anchor="middle", weight="700")
    s += text(W / 2, y + 36, "A privilege uses its own value, or Full when its own is not set.",
              11, MUTE, anchor="middle", italic=True)
    return s + svg_close()


def k6_trap(lang: str = "en") -> str:
    """The folder-Execute trap and its least-privilege fix, from the engine's answers for gwong."""
    W, H = 760, 380
    s = svg_open(W, H, "The folder-Execute trap")
    s += text(24, 32, "The folder-Execute trap", 15.5, INK, weight="800")
    s += text(24, 52, "goal: let Budget-Viewers run Budget Summary, and nothing else", 11.5, MUTE, italic=True)

    def panel(x0, title, title_color, finance_grant, budget_grant, payroll_result):
        out = rrect(x0, 70, 348, 250, 12, PAPER, title_color, 1.6)
        out += text(x0 + 16, 94, title, 12.5, title_color, weight="800")
        rows = ((110, 16, "Live", "folder"), (150, 36, "Finance", "folder"), (190, 56, "Budget Summary", "DataBlock"),
                (230, 56, "Payroll", "folder"), (270, 76, "Payroll Register", "DataBlock"))
        for y, dx, name, kind in rows:
            out += text(x0 + dx, y + 16, name, 12, INK, weight="800" if kind == "DataBlock" else "600")
            out += text(x0 + dx, y + 30, kind, 9.5, MUTE)
        # grant on Finance
        w = _k6_w(finance_grant, 10.5) + 16
        out += pill(x0 + 200, 162, w, finance_grant, CREAM, INK, INK, sw=1.2, size=10.5)
        if budget_grant:
            wb = _k6_w(budget_grant, 10.5) + 16
            out += pill(x0 + 200, 202, wb, budget_grant, CREAM, INK, INK, sw=1.2, size=10.5)
        out += pill(x0 + 300, 202, _k6_w("runs", 10.5) + 16, "runs", CORAL_T, CORAL, CORAL, sw=1.3, size=10.5)
        label, fill, stroke, txt = payroll_result
        out += pill(x0 + 300, 282, _k6_w(label, 10.5) + 16, label, fill, stroke, txt, sw=1.3, size=10.5)
        return out

    s += panel(24, "Granted on the folder", AMBER, "View + Execute", None, ("runs too", AMBER_T, AMBER, AMBER_D))
    s += panel(388, "Least privilege", CORAL, "View only", "Execute", ("denied", PAPER, LINE, MUTE))
    s += text(W / 2, 346, "A grant on a folder reaches every DataBlock below it, including DataBlocks added there later.",
              11.5, INK, anchor="middle", weight="700")
    s += text(W / 2, 364, "Give View on the path, Execute on the object.", 11, MUTE, anchor="middle", italic=True)
    return s + svg_close()


# ===== K7 builders (merged 2026-11-16 from request/Wiki_ArgosInside/k7_builders.py) =====

_K7_SLUG = "K7_running_from_outside"


def _k7_tw(s: str, size: float, mono: bool = False, bold: bool = False) -> float:
    return len(s) * size * (0.6 if (mono or bold) else 0.55)


def _k7_fit(s: str, size: float, room: float, mono: bool = False, bold: bool = False) -> None:
    need = _k7_tw(s, size, mono, bold) + 16
    assert need <= room, f"{s!r} needs {need:.0f} px, has {room:.0f}"


def k7_request_path(lang: str = "en") -> str:
    """A Datablock.Run call, step by step, with the four places it fails quietly."""
    W, H = 760, 560
    s = svg_open(W, H, "A Datablock.Run call, step by step")
    s += text(40, 32, "A Datablock.Run call, step by step", 15.5, INK, weight="800")
    s += text(40, 52, "the same server path a Web Viewer run takes, minus the screen", 11.5, MUTE, italic=True)

    steps = (
        ("1. Your call", "path + Inputs + maxRecords + format"),
        ("2. MAPS login", "HTTP Basic, an ordinary Argos account"),
        ("3. The DataBlock, by path", "Folder.Subfolder.Name, spaces as +"),
        ("4. The form's binding", "each input name = a bind in the SQL"),
        ("5. The SQL, on its own connection", "the connection the DataBlock carries"),
        ("6. Rows back as JSON", '{"rows": [ {column: value}, ... ]}'),
    )
    bx, bw, bh, y0, step = 40, 340, 50, 72, 72
    for i, (title, sub) in enumerate(steps):
        y = y0 + i * step
        _k7_fit(title, 12.5, bw, bold=True)
        _k7_fit(sub, 10.5, bw, mono=(i == 5))
        s += rrect(bx, y, bw, bh, 9, PAPER, INK, 1.4)
        s += text(bx + 14, y + 21, title, 12.5, INK, weight="800")
        s += text(bx + 14, y + 39, sub, 10.5, MUTE, mono=(i == 5))
        if i < len(steps) - 1:
            s += arrow(bx + 40, y + bh + 2, bx + 40, y + step - 3, INK, 2.0)

    callouts = (
        (1, INK_T, LINE, INK, ("No login: 401, and a plain-text body", "under a JSON content type")),
        (2, AMBER_T, AMBER, AMBER_D, ("Every run by path updates the", "DataBlock's last-run date")),
        (3, AMBER_T, AMBER, AMBER_D, ("A list sent as a string, or an empty", "list: rows:[] with HTTP 200")),
        (5, AMBER_T, AMBER, AMBER_D, ("Exactly maxRecords rows back:", "treat it as truncated")),
    )
    cx, cw = 410, 310
    for i, fill, stroke, ink, lines in callouts:
        y = y0 + i * step
        for ln in lines:
            _k7_fit(ln, 11, cw, bold=True)
        s += rrect(cx, y, cw, bh, 9, fill, stroke, 1.3)
        s += text(cx + 12, y + 21, lines[0], 11, ink, weight="700")
        s += text(cx + 12, y + 38, lines[1], 11, ink, weight="700")
        s += f'  <line x1="{bx + bw}" y1="{y + bh / 2}" x2="{cx}" y2="{y + bh / 2}" stroke="{stroke}" ' \
             f'stroke-width="1.5" stroke-dasharray="4 3"/>\n'

    foot = "A quiet failure still answers 200: check the row count, never only the status."
    _k7_fit(foot, 11.5, W - 40, bold=True)
    s += text(W / 2, H - 18, foot, 11.5, INK, anchor="middle", weight="600")
    return s + svg_close()


def k7_two_gates(lang: str = "en") -> str:
    """SQL-level QA gates the conversion; Datablock.Run gates the deployment."""
    W, H = 760, 330
    s = svg_open(W, H, "Two gates: the SQL and the deployed DataBlock")
    s += text(40, 32, "Two gates, two different questions", 15.5, INK, weight="800")
    s += text(40, 52, "one proves the new SQL, the other proves what users will run", 11.5, MUTE, italic=True)

    boxes = (
        (40, "Changed SQL", ("not deployed yet",), PAPER, INK, INK),
        (178, "Gate 1: SQL harness", ("old SQL vs new SQL,", "same values, read-only DB"), CORAL_T, CORAL, CORAL),
        (388, "Import / paste", ("into the environment",), PAPER, INK, INK),
        (538, "Gate 2: Datablock.Run", ("the deployed DataBlock,", "before vs after"), CORAL_T, CORAL, CORAL),
    )
    widths = {40: 120, 178: 190, 388: 130, 538: 190}
    for x, title, subs, fill, stroke, ink in boxes:
        w = widths[x]
        _k7_fit(title, 11.5, w, bold=True)
        for sub in subs:
            _k7_fit(sub, 10, w)
        s += rrect(x, 80, w, 74, 10, fill, stroke, 1.6)
        s += text(x + w / 2, 104, title, 11.5, ink, anchor="middle", weight="800")
        for j, sub in enumerate(subs):
            s += text(x + w / 2, 124 + j * 15, sub, 10, INK, anchor="middle")
    for x1, x2 in ((161, 176), (369, 386), (519, 536)):
        s += arrow(x1, 117, x2, 117, INK, 2.0)

    cols = (
        (40, 330, "The SQL harness catches", ("a join rewrite that changes rows", "a column whose values moved",
                                             "a different row count")),
        (390, 330, "Only the deployed run catches", ("a form control renamed (binds nothing)",
                                                   "the wrong connection after an import",
                                                   "a list query or form default that broke")),
    )
    for x, w, head, items in cols:
        _k7_fit(head, 11.5, w, bold=True)
        s += rrect(x, 176, w, 118, 10, PAPER, LINE, 1.2)
        s += text(x + 14, 198, head, 11.5, INK, weight="800")
        for j, it in enumerate(items):
            _k7_fit("- " + it, 10.5, w)
            s += text(x + 14, 222 + j * 22, "- " + it, 10.5, INK)
    foot = "Gate 1 can run before anything is deployed; gate 2 can only run what is deployed."
    _k7_fit(foot, 11, W - 40)
    s += text(W / 2, H - 14, foot, 11, MUTE, anchor="middle", italic=True)
    return s + svg_close()


# ===== K8 builders (merged 2026-11-16 from request/Wiki_ArgosInside/k8_builders.py) =====

def _k8_mono_w(s: str, size: float) -> float:
    return len(s) * size * 0.6


def _k8_sans_w(s: str, size: float) -> float:
    return len(s) * size * 0.58


def k8_pipeline(lang: str = "en") -> str:
    """Spec to file: validate (refuse or note), emit by construction, import and look; the round trip below."""
    W, H = 760, 470
    s = svg_open(W, H, "From a spec to a file Argos accepts")
    s += text(24, 32, "From a spec to a file Argos accepts", 15.5, INK, weight="800")
    s += text(24, 52, "nothing is written until every silent failure has been ruled out", 11.5, MUTE, italic=True)

    steps = (
        ("spec.json", ("query, controls,", "report columns"), INK, PAPER),
        ("validate", ("refuse or note",), AMBER, PAPER),
        ("emit", ("payload escaped,", "line endings kept"), CORAL, PAPER),
        (".argosexport", ("deterministic,", "same in a browser"), INK, PAPER),
        ("import + look", ("the only test", "of the painting"), CORAL, CORAL_T),
    )
    bw, gap, x0, y0, bh = 124, 22, 24, 72, 78
    for i, (title, lines, color, fill) in enumerate(steps):
        x = x0 + i * (bw + gap)
        s += rrect(x, y0, bw, bh, 10, fill, color, 1.8)
        s += text(x + bw / 2, y0 + 24, title, 12.5, INK, anchor="middle", weight="800",
                  mono=title.startswith(("spec", ".argos")))
        for j, line in enumerate(lines):
            s += text(x + bw / 2, y0 + 46 + j * 15, line, 10.5, MUTE, anchor="middle")
        if i < len(steps) - 1:
            s += arrow(x + bw + 3, y0 + bh / 2, x + bw + gap - 3, y0 + bh / 2, INK, 2.0)

    # three boxes under validate / emit
    boxes = (
        (16, "REFUSE (Argos gives no message)", AMBER, AMBER_T, AMBER_D,
         ("control not used in the SQL", "report field the query lacks", "Enabled gate that can't be false",
          "filter on a bind with no control", "control under the info panel")),
        (264, "NOTE (builds anyway)", INK, PAPER, INK,
         (":name inside a SQL comment", "an older build listed it as", "a prompt; current may not")),
        (512, "BY CONSTRUCTION (no option)", CORAL, CORAL_T, CORAL,
         ("DataAware from the label text", "captions measured with stored", "Tahoma metrics, not a browser",
          "payload escaped twice")),
    )
    by, bh2, bw2 = 196, 128, 232
    for x, title, stroke, fill, tcol, lines in boxes:
        s += rrect(x, by, bw2, bh2, 10, fill, stroke, 1.5)
        s += text(x + 12, by + 20, title, 10.5, tcol, weight="800")
        for j, line in enumerate(lines):
            s += text(x + 12, by + 42 + j * 17, line, 10.5, INK)
    vx = x0 + 1 * (bw + gap) + bw / 2
    ex = x0 + 2 * (bw + gap) + bw / 2
    s += arrow(vx, y0 + bh + 2, 16 + bw2 / 2, by - 4, AMBER, 1.8)
    s += arrow(vx, y0 + bh + 2, 264 + bw2 / 2, by - 4, INK, 1.8)
    s += arrow(ex, y0 + bh + 2, 512 + bw2 / 2, by - 4, CORAL, 1.8)

    # the round trip strip
    ry = 368
    s += text(W / 2, ry - 12, "Proving the reader and writer: the round trip", 11.5, INK, anchor="middle",
              weight="800")
    chain = ("real export", "read", "write", "compare trees", "count markers")
    widths = [max(_k8_mono_w(c, 10.5) + 20, 64) for c in chain]
    gap2 = 30
    total = sum(widths) + gap2 * (len(chain) - 1)
    x = (W - total) / 2
    centers = []
    for c, w in zip(chain, widths):
        s += pill(x + w / 2, ry + 18, w, c, PAPER, INK, INK, sw=1.3, size=10.5)
        centers.append((x, x + w))
        x += w + gap2
    for (a0, a1), (b0, b1) in zip(centers, centers[1:]):
        s += arrow(a1 + 3, ry + 18, b0 - 3, ry + 18, INK, 1.6)
    # loop back from the last pill to the first
    first_mid = (centers[0][0] + centers[0][1]) / 2
    last_mid = (centers[-1][0] + centers[-1][1]) / 2
    s += (f'  <path d="M{last_mid},{ry + 32} Q{last_mid},{ry + 62} {(first_mid + last_mid) / 2},{ry + 62} '
          f'Q{first_mid},{ry + 62} {first_mid},{ry + 36}" fill="none" stroke="{CORAL}" stroke-width="1.6" '
          f'stroke-dasharray="5 4" marker-end="url(#ah-coral)"/>\n')
    s += text(W / 2, ry + 80, "several thousand real objects: 0 differing as trees", 10.5, CORAL, anchor="middle",
              weight="700")
    return s + svg_close()


def k8_two_proofs(lang: str = "en") -> str:
    """Same tree, different bytes: a naive rewrite against a writer that keeps Argos's byte shape."""
    W, H = 760, 330
    s = svg_open(W, H, "Same tree, different bytes")
    s += text(24, 32, "Same tree, different bytes", 15.5, INK, weight="800")
    s += text(24, 52, "two real DataBlocks and their three reports, read and written back two ways", 11.5, MUTE,
              italic=True)

    cols = (("", 250), ("original", 150), ("naive rewrite", 150), ("careful writer", 150))
    x0, y0, rh = 24, 70, 40
    xs = [x0]
    for _, w in cols:
        xs.append(xs[-1] + w)
    # header
    for (label, w), x in zip(cols, xs):
        if label:
            s += rrect(x + 4, y0, w - 8, 30, 8, INK_T if label != "naive rewrite" else AMBER_T,
                       INK if label != "naive rewrite" else AMBER, 1.2)
            s += text(x + w / 2, y0 + 20, label, 11.5, INK, anchor="middle", weight="800")
    rows = (
        ("objects with the same tree", ("5 of 5", INK), ("5 of 5", INK), ("5 of 5", INK)),
        ("payload CRs written as &#xD;", ("60", INK), ("0", AMBER_D), ("60", CORAL)),
        ("envelope lines ending in CRLF", ("all", INK), ("none", AMBER_D), ("all", CORAL)),
        ("space before />", ("0", INK), ("10", AMBER_D), ("0", CORAL)),
    )
    for i, (label, *vals) in enumerate(rows):
        y = y0 + 38 + i * (rh + 6)
        s += rrect(x0, y, sum(w for _, w in cols), rh, 8, PAPER, LINE, 1.0)
        s += text(x0 + 12, y + 25, label, 11.5, INK, weight="700", mono=label.startswith(("payload", "space")))
        for (v, color), x, (_, w) in zip(vals, xs[1:], cols[1:]):
            s += text(x + w / 2, y + 26, v, 13, color, anchor="middle", weight="800", mono=True)
    s += text(W / 2, 300, "A tree comparison calls all three equal. Only the marker counts show what the naive "
              "rewrite lost.", 11, MUTE, anchor="middle", italic=True)
    return s + svg_close()



def k5_travels(lang: str = "en") -> str:
    """What travels with an import file, what stays with the target, what Argos changes."""
    W, H = 760, 432
    s = svg_open(W, H, "What travels on import")
    s += text(24, 32, "What travels on import, and what does not", 15.5, INK, weight="800")
    s += text(24, 52, "replacing a live DataBlock with the one in the file", 11.5, MUTE, italic=True)
    cols = (
        (24, "Travels with the file", CORAL, CORAL_T, (
            ("the query and the form", None),
            ("reports and their layouts", None),
            ("descriptions and revisions", None),
            ("the connection, by NAME", "a test connection comes along too"),
            ("its own grants, by NAME", "resolved on the target server"))),
        (266, "Stays with the target", INK, INK_T, (
            ("folder grants", "not in a single-object file"),
            ("grants added on the live object", "after your copy: lost on replace"),
            ("a Deny that lived only there", "lost, so the folder's Allow wins"),
            ("server-side API ids", "not in the file at all"),
            ("", None))),
        (508, "Argos changes on arrival", AMBER, AMBER_T, (
            ("new Guids on every report", "match by path and name"),
            ("new MAPS ids", "run history starts again"),
            ("sometimes a copy named (2)", "the original stays in use"),
            ("sometimes a new creation date", None),
            ("the active revision", "stays put until set by hand"))),
    )
    for x, head, color, tint, items in cols:
        s += rrect(x, 70, 228, 300, 10, PAPER, color, 1.6)
        s += rrect(x, 70, 228, 34, 10, tint, color, 1.6)
        s += text(x + 114, 92, head, 12.5, AMBER_D if color == AMBER else color, anchor="middle", weight="800")
        y = 118
        for line, sub in items:
            if not line:
                continue
            s += f'  <circle cx="{x + 16}" cy="{y + 9}" r="3.5" fill="{color}"/>\n'
            s += text(x + 28, y + 13, line, 11, INK, weight="700")
            if sub:
                s += text(x + 28, y + 28, sub, 10.5, MUTE, italic=True)
            y += 50
    s += text(W / 2, 400, "Build the file from a same-day export of the target; prove the result with a fresh export.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def k4_banded(lang: str = "en") -> str:
    """A Banded report: base64 -> Delphi form -> bands -> three by-name bindings."""
    W, H = 760, 470
    s = svg_open(W, H, "Inside a Banded report")
    s += text(24, 32, "Inside a Banded report", 15.5, INK, weight="800")
    s += text(24, 52, "base64 that decodes to a Delphi form; every link to the data is a name written as text",
              11.5, MUTE, italic=True)
    x = 24
    for i, label in enumerate(("<Banded><Data>", "base64, no '=' padding", "Delphi form text, CRLF lines")):
        w = _mono_w(label, 10.5) + 16
        s += pill(x + w / 2, 80, w, label, CORAL_T if i == 2 else CREAM, CORAL if i == 2 else INK, INK, sw=1.2, size=10.5)
        if i < 2:
            s += arrow(x + w + 4, 80, x + w + 26, 80, INK, 1.8)
        x += w + 30

    bands = (("Pageheader", "TQRDesignBand  rbPageHeader", 34, None),
             ("Columnheader", "TQRDesignBand  rbColumnHeader", 34, None),
             ("Group_Header_Subject", "TQRDesignGroup  ArgosData.SUBJECT", 34, None),
             ("Detailband", "TQRDesignBand  rbDetail", 58, "detail"),
             ("Band2 (loop band)", "TQRDesignLoopband  Height = 1", 34, "loop"),
             ("Group_Footer_Subject", "TQRDesignBand  rbGroupFooter", 34, None))
    y = 110
    ys = {}
    for name, cls, h, kind in bands:
        fill, stroke = (AMBER_T, AMBER) if kind == "loop" else (PAPER, INK)
        s += rrect(24, y, 380, h, 6, fill, stroke, 1.2)
        s += text(34, y + 15, name, 11, AMBER_D if kind == "loop" else INK, weight="800")
        s += text(34, y + 28, cls, 9.5, MUTE, mono=True)
        if kind == "detail":
            px = 34
            for col in ("TERM", "SUBJECT", "COURSE", "SEATS_OPEN"):
                w = _mono_w(col, 9.5) + 14
                s += pill(px + w / 2, y + 45, w, col, CORAL_T, CORAL, INK, sw=1.0, size=9.5)
                px += w + 6
        ys[kind or name] = y + h / 2
        y += h + 6

    cards = ((110, 62, "DataField = 'SEATS_OPEN'", ("print this column",), INK, PAPER),
             (182, 62, "Expression = 'Sum(ArgosData.SEATS_OPEN)'", ("an Argos expression over the data",), INK, PAPER),
             (254, 76, "SETFONTCOLOR('QRDBText4', ...)", ("an Argos function; names a component", "as text; mark it CanPrint = False"), AMBER, AMBER_T))
    for cy, h, l1, rest, stroke, fill in cards:
        s += rrect(430, cy, 306, h, 8, fill, stroke, 1.3)
        s += text(442, cy + 22, l1, 10.5, AMBER_D if stroke == AMBER else INK, weight="800", mono=True)
        for k, line in enumerate(rest):
            s += text(442, cy + 40 + k * 15, line, 10.5, MUTE)
    for y1, y2 in ((ys["detail"], 141), (ys["Group_Footer_Subject"], 213), (ys["loop"], 292)):
        s += (f'  <line x1="404" y1="{y1}" x2="428" y2="{y2}" stroke="{LINE}" stroke-width="1.5" '
              f'stroke-dasharray="4 3"/>\n')

    s += rrect(430, 346, 306, 44, 8, CORAL_T, CORAL, 1.6)
    s += text(442, 373, "query columns: TERM, SUBJECT, COURSE, SEATS_OPEN", 9.5, INK, weight="700", mono=True)
    s += arrow(583, 332, 583, 344, CORAL, 2.0)

    s += text(W / 2, 446, "Rename a column and every name that pointed at it points at nothing, without a message.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def _k9_sans_w(label: str, size: float) -> float:
    return len(label) * size * 0.56


def _k9_canvas(width, height, title, subtitle, note):
    width = math.ceil(max(width, _k9_sans_w(title, 15.5) + 48,
                          _k9_sans_w(subtitle, 11.5) + 48, _k9_sans_w(note, 11) + 48))
    s = svg_open(width, height, title)
    s += text(24, 32, title, 15.5, INK, weight="800")
    s += text(24, 52, subtitle, 11.5, MUTE, italic=True)
    s += hline(24, height - 46, width - 48)
    s += text(width / 2, height - 22, note, 11, MUTE, anchor="middle")
    return width, s


def k9_click_path(lang: str = "en") -> str:
    """Trace the clicked category to its consumers and the event to its form."""
    chart = "Chart_Category"
    value = ":Chart_Category.Series1.CATEGORY"
    event = "<OnClick><ActivateForm>Detail</ActivateForm>"
    consumers = ("dataset SQL: WHERE category = ...", "card text: Chart_Category.Series1.CATEGORY")
    detail = "Detail (another tab)"
    chart_x = 24
    chart_w = max(118, _mono_w(chart, 11.5) + 24)
    path_x = chart_x + chart_w + 42
    value_w = _mono_w(value, 11) + 18
    event_w = _mono_w(event, 11) + 18
    card_w = max(_mono_w(label, 10.5) for label in consumers) + 20
    tab_w = _k9_sans_w(detail, 12) + 24
    width, s = _k9_canvas(
        max(760, path_x + value_w + 40 + card_w + 24, path_x + event_w + 40 + tab_w + 24),
        360, "One click, two jobs",
        "the clicked point becomes a variable; an OnClick event can open another form",
        "chart, then series, then a column of the dataset that series reads (272 of 272 uses)")

    s += rrect(chart_x, 98, chart_w, 174, 8, PAPER, INK, 1.3)
    s += text(chart_x + chart_w / 2, 121, chart, 11.5, INK, anchor="middle", mono=True, weight="700")
    s += hline(chart_x, 133, chart_w)
    for i, height in enumerate((44, 86, 61, 72)):
        bar_x = chart_x + 14 + 24 * i
        s += rrect(bar_x, 251 - height, 16, height, 2, CORAL if i == 1 else INK_T)
    s += hline(chart_x + 10, 251, chart_w - 20, MUTE, 1)
    # The tip of the pointer sits inside the second bar.
    s += f'  <path d="M71,177 l2,17 4,-5 5,7 3,-2 -5,-7 7,-1 z" fill="{INK}" stroke="{PAPER}"/>\n'

    for y, heading, label, w, stroke, fill in (
        (134, "1. the value", value, value_w, CORAL, CORAL_T),
        (244, "2. the navigation", event, event_w, INK, INK_T),
    ):
        heading_x = path_x + (w - _k9_sans_w(heading, 12)) / 2
        s += text(heading_x, y - 27, heading, 12, stroke, weight="800")
        s += arrow(chart_x + chart_w + 2, y, path_x - 4, y, stroke, 1.8)
        s += pill(path_x + w / 2, y, w, label, fill, stroke, INK, sw=1.4, size=11)

    card_x = width - 24 - card_w
    for y, label in zip((108, 160), consumers):
        s += arrow(path_x + value_w + 2, 134, card_x - 4, y, CORAL, 1.6)
        s += rrect(card_x, y - 17, card_w, 34, 6, PAPER, CORAL, 1.2)
        s += text(card_x + 10, y + 4, label, 10.5, INK, mono=True)

    tab_x = width - 24 - (card_w + tab_w) / 2
    s += arrow(path_x + event_w + 2, 244, tab_x - 4, 244, INK, 1.8)
    s += rrect(tab_x, 223, tab_w, 42, 6, PAPER, INK, 1.3)
    s += text(tab_x + tab_w / 2, 248, detail, 12, INK, anchor="middle", weight="700")
    return s + svg_close()


def k9_offset(lang: str = "en") -> str:
    """Horizontal bars before and after a parameter cut: a click still counts the first render's rows.

    A horizontal bar chart draws the first row at the bottom. Measured in the web viewers (Argos 6.13):
    after 18 -> 15 rows, the top bar selects nothing and the bottom bar selects Item 04, as if the k-th
    bar from the top were counted as row (18 - k + 1) of the current rows: the top three land past the
    last row, every other bar reads the bar three places above it, and the bottom three rows are unreachable.
    """
    before, after = 18, 15
    missing = before - after
    headings = ("First run: 18 bars", "After the parameter: 15 bars")
    col_head = "a click reads"
    lost = "rows no click can reach"
    items = [f"Item {i:02d}" for i in range(1, before + 1)]
    label_w = max(_mono_w(label, 10) for label in items)
    tag_w = max(_k9_sans_w("nothing", 10.5), label_w) + 16
    col_w = max(_k9_sans_w(col_head, 10.5), tag_w)
    gap = 16
    panel_w = max((780 - 48 - gap) / 2,
                  max(_k9_sans_w(label, 13) for label in headings) + col_w + 44)
    _, s = _k9_canvas(
        48 + 2 * panel_w + gap, 570, "Eighteen bars, then fifteen",
        "web viewers, horizontal bars: after a parameter cuts the rows, a click still counts 18 rows from the top",
        "the miss equals 18 - 15 = 3; the desktop client, vertical bars and pies read the right row")

    row_h = 22
    rows_top = 114
    clicked = {1: "1", 4: "2", after: "3"}          # rows from the top that the figure clicks
    for panel, heading in enumerate(headings):
        x = 24 + panel * (panel_w + gap)
        drawn = after if panel else before
        bar_x = x + 14 + label_w + 12
        col_x = x + panel_w - 14 - col_w
        col_cx = col_x + col_w / 2
        max_bar = col_x - 12 - bar_x
        s += rrect(x, 72, panel_w, 446, 9, PAPER, LINE, 1.3)
        s += text(x + 14, 95, heading, 13, INK, weight="800")
        s += text(x + panel_w - 14, 95, col_head, 10.5, MUTE, anchor="end", italic=True)
        s += hline(x, 105, panel_w)
        axis_end = rows_top + drawn * row_h
        s += f'  <line x1="{bar_x}" y1="{rows_top}" x2="{bar_x}" y2="{axis_end}" stroke="{MUTE}" stroke-width="1"/>\n'
        if panel:
            s += rrect(x + 10, axis_end + 6, col_x - 8 - (x + 10), missing * row_h - 8, 5,
                       AMBER_T, AMBER, 1.3, dash="5 4")
            s += text((x + 10 + col_x - 8) / 2, axis_end + missing * row_h / 2 + 4, lost,
                      10.5, AMBER_D, anchor="middle", italic=True)

        for row in range(1, before + 1):            # row 1 = top
            cy = rows_top + (row - 0.5) * row_h
            old = items[before - row]                # row counted with the first render's total, from the top
            if row <= drawn:
                item = drawn - row + 1               # the bar drawn on this row
                bar_w = 30 + (item - 1) * (max_bar - 30) / (before - 1)
                s += text(bar_x - 8, cy + 3.5, items[item - 1], 10, INK, anchor="end", mono=True)
                s += rrect(bar_x, cy - 4, bar_w, 8, 2, INK_T)
                if panel and row in clicked:
                    s += circle_num(bar_x + bar_w + 18, cy, clicked[row], AMBER_D)
            reads = "nothing" if panel and row <= missing else old
            color = AMBER_D if panel and row <= drawn else MUTE
            if row in clicked and row <= drawn:
                fill, stroke = (AMBER_T, AMBER) if panel else (CORAL_T, CORAL)
                s += rrect(col_cx - tag_w / 2, cy - 9, tag_w, 18, 6, fill, stroke, 1.1)
                color = INK
            s += text(col_cx, cy + 3.5, reads, 10 if reads != "nothing" else 10.5, color,
                      anchor="middle", mono=reads != "nothing", italic=reads == "nothing")
    return s + svg_close()


def l1_tables(lang: str = "en") -> str:
    """The MAPS Data Warehouse tables the who-can-run query reads, and how they join."""
    W, H = 760, 470
    s = svg_open(W, H, "MAPS Data Warehouse tables for access")
    s += text(24, 32, "Twelve tables answer who can run what", 15.5, INK, weight="800")
    s += text(24, 52, "objects, grants and people in the MAPS Data Warehouse (SQLite)", 11.5, MUTE, italic=True)

    def table(x, y, w, name, cols, stroke=INK, fill=PAPER):
        h = 26 + 15 * len(cols)
        out = rrect(x, y, w, h, 7, fill, stroke, 1.3)
        out += text(x + 10, y + 18, name, 11, stroke if stroke != INK else INK, weight="800", mono=True)
        for i, ccol in enumerate(cols):
            out += text(x + 10, y + 36 + 15 * i, ccol, 9.5, MUTE, mono=True)
        return out, h

    # objects
    s += text(24, 82, "Objects", 12, INK, weight="800")
    t, h1 = table(24, 92, 168, "Folder", ["Id", "Folder_Id (parent)", "Path"])
    s += t
    t, h2 = table(24, 192, 168, "DataBlock", ["Id", "Folder_Id", "Path"])
    s += t
    t, h3 = table(24, 292, 168, "Report", ["Id", "DataBlock_Id"])
    s += t
    s += arrow(108, 192, 108, 165, INK, 1.6)
    s += arrow(108, 292, 108, 265, INK, 1.6)
    s += text(116, 182, "up to the root", 9.5, MUTE, italic=True)

    # grants
    s += text(262, 82, "Grants (A, D or empty)", 12, CORAL, weight="800")
    rows = (("FolderSecurity", 92), ("DataBlockSecurity", 192), ("ReportSecurity", 292))
    for name, y in rows:
        t, h = table(262, y, 200, name, ["Folder/DataBlock/Report_Id".split("/")[0] if False else "Id, <object>_Id", "FullPriv, ReadPriv", "ExecutePriv, ..."], CORAL, CORAL_T)
        s += t
        s += arrow(262, y + 30, 194, y + 30, CORAL, 1.4)
    s += text(262, 392, "each with two link tables:", 10, MUTE, italic=True)
    s += text(262, 408, "<name>_Group (Group_Id)", 10, INK, mono=True, weight="700")
    s += text(262, 424, "<name>_User  (User_Id)", 10, INK, mono=True, weight="700")

    # people
    s += text(540, 82, "People", 12, INK, weight="800")
    t, _ = table(540, 92, 196, "SysUser", ["Id  (key on this)", "Logon (can repeat)", "Name"])
    s += t
    t, _ = table(540, 192, 196, "User_Group", ["Group_Id", "User_Id"])
    s += t
    t, _ = table(540, 272, 196, "SysGroup", ["Id", "Name"])
    s += t
    s += arrow(638, 192, 638, 167, INK, 1.6)
    s += arrow(638, 248, 638, 270, INK, 1.6)
    s += (f'  <path d="M466,424 L748,424 L748,128 L740,128" fill="none" stroke="{CORAL}" stroke-width="1.4" '
          f'stroke-dasharray="4 3" marker-end="url(#ah-coral)"/>\n')
    s += (f'  <path d="M466,408 L700,408 L700,332" fill="none" stroke="{CORAL}" stroke-width="1.4" '
          f'stroke-dasharray="4 3" marker-end="url(#ah-coral)"/>\n')
    s += text(540, 360, "Everyone is an ordinary", 10, MUTE, italic=True)
    s += text(540, 374, "membership in User_Group", 10, MUTE, italic=True)

    s += text(W / 2, 456, "Walk the objects up, cross to the grants, come back to the person and their groups.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def _verdict_pill(cx, cy, ok, sub):
    w = 92
    fill, stroke, txt = (CORAL_T, CORAL, CORAL) if ok else (AMBER_T, AMBER, AMBER_D)
    out = pill(cx, cy, w, "right" if ok else "WRONG", fill, stroke, txt, sw=1.2, size=10.5)
    out += text(cx, cy + 24, sub, 9.5, MUTE, anchor="middle", italic=True)
    return out


def l2_trail(lang: str = "en") -> str:
    """Three class memberships over time, judged by the live table, a UNION and a rebuild from the trail."""
    W, H = 760, 380
    s = svg_open(W, H, "GURUCLS, GURACLS and three memberships")
    s += text(24, 32, "The board, the guest book, and three memberships", 15.5, INK, weight="800")
    s += text(24, 52, "is the person in the class today? three ways to answer", 11.5, MUTE, italic=True)
    heads = ((498, "GURUCLS"), (598, "UNION both"), (698, "rebuild from trail"))
    for cx, h in heads:
        s += text(cx, 84, h, 10.5, INK, anchor="middle", weight="800", mono=True)
    rows = (
        ("kept", ("I", None), ((True, "listed"), (True, "listed"), (True, "listed"))),
        ("revoked, D logged", ("I", "D"), ((True, "absent"), (False, "listed"), (True, "absent"))),
        ("revoked, no D logged", ("I", "x"), ((True, "absent"), (False, "listed"), (False, "listed"))),
    )
    for i, (label, events, verdicts) in enumerate(rows):
        y = 100 + i * 82
        s += rrect(24, y, 420, 64, 8, PAPER, LINE, 1.2)
        s += text(36, y + 22, label, 11.5, INK, weight="800")
        s += text(36, y + 40, "one user, one class", 10, MUTE)
        s += hline(190, y + 38, 230, INK, 1.6)
        s += f'  <circle cx="210" cy="{y + 38}" r="7" fill="{CORAL}"/>\n'
        s += text(210, y + 22, "I", 10.5, CORAL, anchor="middle", weight="800", mono=True)
        if events[1] == "D":
            s += f'  <circle cx="350" cy="{y + 38}" r="7" fill="{INK}"/>\n'
            s += text(350, y + 22, "D", 10.5, INK, anchor="middle", weight="800", mono=True)
        elif events[1] == "x":
            s += (f'  <line x1="343" y1="{y + 31}" x2="357" y2="{y + 45}" stroke="{AMBER}" stroke-width="3"/>\n'
                  f'  <line x1="357" y1="{y + 31}" x2="343" y2="{y + 45}" stroke="{AMBER}" stroke-width="3"/>\n')
            s += text(350, y + 60, "deleted, no D in the trail", 9.5, AMBER_D, anchor="middle", italic=True)
        else:
            s += text(410, y + 22, "still live", 9.5, MUTE, anchor="end", italic=True)
        for (cx, _), (ok, sub) in zip(heads, verdicts):
            s += _verdict_pill(cx, y + 30, ok, sub)
    s += text(W / 2, 362, "Only the live table is right about all three. Use the trail to date a grant, never to list one.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()


def l3_switch(lang: str = "en") -> str:
    """INB_ACTIVE_TO as a two-position switch and what the usual filter drops."""
    W, H = 760, 360
    s = svg_open(W, H, "INB_ACTIVE_TO is a switch")
    s += text(24, 32, "Three possible values, two in use", 15.5, INK, weight="800")
    s += text(24, 52, "GURLOGN_INB_ACTIVE_TO where nobody schedules an end date", 11.5, MUTE, italic=True)
    boxes = ((24, "empty (NULL)", "login on", "grants attached", INK, PAPER, None),
             (270, "a past date", "login switched off", "grants STILL attached", AMBER, AMBER_T, None),
             (516, "a future date", "a scheduled end", "none in the instance measured", MUTE, PAPER, "5 4"))
    for x, head, l1, l2, stroke, fill, dash in boxes:
        s += rrect(x, 74, 220, 96, 10, fill, stroke, 1.5, dash)
        s += text(x + 14, 100, head, 12.5, AMBER_D if stroke == AMBER else INK, weight="800")
        s += text(x + 14, 124, l1, 11, INK)
        s += text(x + 14, 146, l2, 11, AMBER_D if stroke == AMBER else MUTE, weight="700" if stroke == AMBER else "400")
    s += rrect(24, 204, 712, 40, 8, CREAM, INK, 1.2)
    s += text(W / 2, 229, "AND (gurlogn_inb_active_to IS NULL OR gurlogn_inb_active_to >= SYSDATE)", 11, INK,
              anchor="middle", weight="700", mono=True)
    s += arrow(134, 172, 134, 202, CORAL, 2)
    s += arrow(380, 246, 380, 282, AMBER, 2)
    s += text(134, 264, "kept: every login that is on", 11, CORAL, anchor="middle", weight="700")
    s += text(380, 300, "dropped: every login switched off,", 11, AMBER_D, anchor="middle", weight="700")
    s += text(380, 316, "with every grant it still holds", 11, AMBER_D, anchor="middle", weight="700")
    s += text(W / 2, 346, "Report the switch as a column; never filter on it.", 11.5, INK, anchor="middle", weight="600")
    return s + svg_close()


def l4_like(lang: str = "en") -> str:
    """What LIKE 'BAN_%' matches, escaped or not, and where a module's objects really come from."""
    W, H = 760, 400
    s = svg_open(W, H, "Two traps in one LIKE")
    s += text(24, 32, "Two traps in one LIKE", 15.5, INK, weight="800")
    s += text(24, 52, "the underscore is a wildcard; the first letter is a guess", 11.5, MUTE, italic=True)
    s += rrect(24, 70, 420, 280, 10, PAPER, INK, 1.3)
    s += text(262, 96, "LIKE 'BAN_%'", 10.5, INK, anchor="middle", weight="800", mono=True)
    s += text(392, 96, "'BAN\\_%' ESCAPE", 10.5, INK, anchor="middle", weight="800", mono=True)
    names = (("BAN_FINAID_C", "a class", True, True), ("BAN_STUDENT_C", "a class", True, True),
             ("BANINST1", "schema account", True, False), ("BANJOBS", "schema account", True, False),
             ("BANSECR", "schema account", True, False))
    for i, (n, kind, m1, m2) in enumerate(names):
        y = 128 + i * 42
        s += text(38, y, n, 11, INK, weight="800", mono=True)
        s += text(38, y + 15, kind, 9.5, AMBER_D if kind != "a class" else MUTE, italic=True)
        for cx, ok in ((262, m1), (392, m2)):
            bad = ok and kind != "a class"
            label = "matches" if ok else "no"
            if bad:
                fill, stroke, txt = AMBER_T, AMBER, AMBER_D
            elif ok:
                fill, stroke, txt = CORAL_T, CORAL, CORAL
            else:
                fill, stroke, txt = PAPER, LINE, MUTE
            s += pill(cx, y - 4, 76, label, fill, stroke, txt, sw=1.1, size=10)
    s += text(234, 340, "schema accounts counted as classes drop out of the direct grants", 9.5, AMBER_D,
              anchor="middle", italic=True)
    s += rrect(464, 70, 272, 280, 10, PAPER, INK, 1.3)
    s += text(478, 96, "Scope by GURAOBJ_SYSI_CODE", 11, INK, weight="800")
    codes = (("R", "Financial Aid", False), ("M", "Micro-Faids interface (FA)", True),
             ("S", "Student", False), ("local", "custom forms, any letter", True))
    for i, (c, desc, missed) in enumerate(codes):
        y = 132 + i * 50
        s += pill(500, y, 56, c, AMBER_T if missed else CREAM, AMBER if missed else INK, AMBER_D if missed else INK,
                  sw=1.1, size=10.5)
        s += text(538, y + 4, desc, 10.5, INK)
        if missed:
            s += text(538, y + 19, "missed by a first-letter rule", 9.5, AMBER_D, italic=True)
    s += text(W / 2, 384, "Ask GUVUACC how a grant was earned, and scope by system code, not by name.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def l7_matrix(lang: str = "en") -> str:
    """Documented or not, measured or not: the four squares of Argos security knowledge."""
    W, H = 760, 446
    s = svg_open(W, H, "The manual and the runs, side by side")
    s += text(24, 32, "Two witnesses, four squares", 15.5, INK, weight="800")
    s += text(24, 52, "what Evisions documents, and what a month of runs at one college measured", 11.5, MUTE, italic=True)
    s += text(277, 84, "Documented by Evisions", 12, INK, anchor="middle", weight="800")
    s += text(587, 84, "Not documented", 12, INK, anchor="middle", weight="800")
    s += text(24, 175, "Measured", 12, INK, weight="800")
    s += text(24, 191, "in the runs", 10.5, MUTE, italic=True)
    s += text(24, 335, "Not measured", 12, INK, weight="800")
    s += text(24, 351, "here", 10.5, MUTE, italic=True)
    cells = (
        (126, 96, CORAL, CORAL_T, "Rely on it",
         ("groups accumulate: any Allow wins", "objects inherit from the parent", "Full = Deny denies everything",
          "Execute on a folder flows down")),
        (436, 96, INK, PAPER, "Rely on it at this version",
         ("a deeper grant overrides, both ways", "View is not needed to run", "re-measure after an upgrade")),
        (126, 260, INK, PAPER, "Follow the manual",
         ("a Deny by name always wins", "Modify also allows execute", "Change Permissions = Full")),
        (436, 260, AMBER, AMBER_T, "An open question",
         ("how an API-enabled report", "authorizes a run: nearly a third", "of those runs had no grant", "to the identity, at any level")),
    )
    for x, y, stroke, fill, head, lines in cells:
        s += rrect(x, y, 302, 154, 10, fill, stroke, 1.6)
        s += text(x + 14, y + 24, head, 12.5, AMBER_D if stroke == AMBER else (CORAL if stroke == CORAL else INK), weight="800")
        for i, line in enumerate(lines):
            s += text(x + 14, y + 50 + i * 22, line, 11, INK)
    s += text(W / 2, 436, "Read both: agreement is the strongest claim; silence on either side is where to look next.",
              11.5, INK, anchor="middle", weight="600")
    return s + svg_close()



def l8_paths(lang: str = "en") -> str:
    """Four paths from a person to a Banner object, and GUVUACC resolving them."""
    W, H = 760, 420
    s = svg_open(W, H, "Four ways into a Banner object")
    s += text(24, 32, "Four ways in", 15.5, INK, weight="800")
    s += text(24, 52, "from a person to a form, and the tables each path crosses", 11.5, MUTE, italic=True)
    s += rrect(24, 74, 96, 268, 10, PAPER, INK, 1.5)
    s += text(72, 204, "person", 12, INK, anchor="middle", weight="800")
    s += rrect(640, 74, 96, 268, 10, CORAL_T, CORAL, 1.5)
    s += text(688, 196, "object", 12, CORAL, anchor="middle", weight="800")
    s += text(688, 212, "+ role", 10.5, CORAL, anchor="middle")
    lanes = (
        (104, "Class", ("GURUCLS", "class", "GURUOBJ")),
        (170, "Direct", ("GURUOBJ",)),
        (236, "Group Class", ("GURUGRP", "group", "GURCGRP", "class", "GURUOBJ")),
        (302, "Group Direct", ("GURUGRP", "group", "GUROGRP")),
    )
    for y, label, nodes in lanes:
        s += hline(120, y, 520, LINE, 1.4)
        s += text(136, y - 14, label, 10.5, INK, weight="800", italic=True)
        widths = [_mono_w(n, 10) + 16 for n in nodes]
        total = sum(widths) + 18 * (len(nodes) - 1)
        x = 380 - total / 2 + 60
        for n, w in zip(nodes, widths):
            table = n.isupper()
            s += pill(x + w / 2, y, w, n, PAPER if table else CREAM, INK if table else LINE, INK if table else MUTE,
                      sw=1.2, size=10, mono=True)
            x += w + 18
        s += arrow(626, y, 638, y, CORAL, 1.6)
    s += rrect(24, 356, 712, 40, 8, CORAL_T, CORAL, 1.5)
    s += text(W / 2, 381, "GUVUACC: one row per person, object and path, the path in GUVUACC_TYPE", 11.5, INK,
              anchor="middle", weight="700")
    s += text(W / 2, 412, "A report that reads only GURUCLS and GURUOBJ misses both group paths.", 11, MUTE,
              anchor="middle", italic=True)
    return s + svg_close()



def l9_columns(lang: str = "en") -> str:
    """Twelve access-review columns and the five Banner sources they come from."""
    W, H = 760, 478
    s = svg_open(W, H, "Twelve columns, five sources")
    s += text(24, 32, "Twelve columns, five sources", 15.5, INK, weight="800")
    s += text(24, 52, "one sheet per Banner area; every column has one right source", 11.5, MUTE, italic=True)
    rows = (
        ("GUVUACC", "the grant, by any of four paths",
         ("BANNER_USER", "SCREEN_OR_JOB", "ACCESS_LEVEL", "GRANTED_VIA", "THROUGH_CLASS_OR_GROUP"), False),
        ("GURAOBJ + GTVSYSI", "which part of Banner", ("BANNER_AREA",), False),
        ("GOBEACC + SPRIDEN", "the login becomes a person", ("BANNER_ID", "LAST_NAME", "FIRST_NAME"), False),
        ("PEBEMPL", "still employed?", ("EMPLOYMENT_STATUS", "TERM_DATE"), False),
        ("GURLOGN + DBA_USERS", "two doors: Banner and Oracle", ("ACCOUNT_STATUS",), True),
    )
    y = 76
    for source, gloss, cols, doors in rows:
        tall = len(cols) > 3
        h = 64 if tall else 46
        stroke = AMBER if doors else INK
        s += rrect(24, y, 236, h, 8, AMBER_T if doors else PAPER, stroke, 1.4)
        s += text(38, y + h / 2 - 3, source, 11, INK, weight="800", mono=True)
        s += text(38, y + h / 2 + 13, gloss, 10.5, AMBER_D if doors else MUTE, italic=True)
        s += arrow(264, y + h / 2, 286, y + h / 2, CORAL, 1.5)
        x, line_y = 296, (y + 20 if tall else y + h / 2)
        for c in cols:
            w = _mono_w(c, 10) + 16
            if x + w > 736:
                x, line_y = 296, line_y + 26
            s += pill(x + w / 2, line_y, w, c, CORAL_T, CORAL, INK, sw=1.2, size=10, mono=True)
            x += w + 10
        y += h + 12
    s += rrect(24, y + 4, 712, 52, 8, CREAM, AMBER, 1.4)
    s += text(38, y + 24, "Never a source", 11.5, AMBER_D, weight="800")
    s += text(38, y + 43, "GURACLS (history)  |  any _USER_ID column (the last editor)  |  a filter on INB_ACTIVE_TO",
              11, INK, mono=True)
    return s + svg_close()



_L5_W = 760


def _l5_w(s: str, size: float, mono: bool = True, bold: bool = False) -> float:
    """Text width estimate: mono 0.6 x size; sans 0.55, or 0.6 when bold."""
    return len(s) * size * (0.6 if (mono or bold) else 0.55)


def _l5_fits(s: str, size: float, room: float, mono: bool = False, bold: bool = False) -> str:
    need = _l5_w(s, size, mono, bold)
    assert need <= room, f"text too wide ({need:.0f} > {room:.0f}): {s!r}"
    assert s.isascii(), f"non-ASCII label: {s!r}"
    return s


def _l5_chip(x, cy, label, fill, stroke, txt, room):
    """A chip whose LEFT edge is at x; returns (svg, width). Width = text + 16 px padding."""
    w = _l5_w(label, 10.5) + 16
    assert w <= room, f"chip too wide ({w:.0f} > {room:.0f}): {label!r}"
    assert label.isascii(), f"non-ASCII label: {label!r}"
    return pill(x + w / 2, cy, w, label, fill, stroke, txt, sw=1.3, size=10.5), w


# request 1 of l5_run.js: rpike asks for two DataBlocks
_L5_TARGETS = ("Section Seats by Term", "Exam Schedule by Term")
_L5_OPT1 = {"group": "Scheduling-Office", "members": 3,
         "extras": (("Course Roster", True), ("Cross-Listed Sections", False), ("Room Use by Term", False))}
_L5_PLAN = (("Section Seats by Term", "Academic-Staff", "standard: holds 18 of the 19 who can run it (95%)"),
         ("Exam Schedule by Term", "Exam-Planners", "no group holds 90% of its 11: fewest extras, +0"))
_L5_PLAN_EXTRAS = ("Course Catalog Summary", "Enrollment by Program", "Room Use by Term", "Term Calendar")


def l5_plan(lang: str = "en") -> str:
    """Option 1 (one group for both targets) against the plan (one group per target), from the engine's answers."""
    H = 458
    PW, PH, PY = 348, 324, 70        # panel width, height, top
    inner = PW - 32                   # 16 px padding each side
    s = svg_open(_L5_W, H, "Two DataBlocks for a dean, two ways")
    s += text(24, 32, _l5_fits("Two DataBlocks for a dean, two ways", 15.5, _L5_W - 48, bold=True), 15.5, INK, weight="800")
    s += text(24, 52, _l5_fits("the engine's answers on the invented model: same person, same two targets", 11.5, _L5_W - 48),
              11.5, MUTE, italic=True)

    # ---- left: option 1, one group for both ----
    x0 = 24
    s += rrect(x0, PY, PW, PH, 12, PAPER, AMBER, 1.6)
    s += text(x0 + 16, PY + 24, _l5_fits("One group for both targets", 12.5, inner, bold=True), 12.5, AMBER_D, weight="800")
    s += text(x0 + 16, PY + 42, _l5_fits("option 1: the single group with the fewest extras", 10, inner), 10, MUTE,
              italic=True)
    chip, cw = _l5_chip(x0 + 16, PY + 70, _L5_OPT1["group"], CREAM, INK, INK, inner)
    s += chip
    s += text(x0 + 16 + cw + 10, PY + 74, _l5_fits(f"{_L5_OPT1['members']} members", 11, inner - cw - 10), 11, MUTE)
    s += text(x0 + 16, PY + 106, _l5_fits("gives both targets", 10.5, inner, bold=True), 10.5, MUTE, weight="700")
    for i, t in enumerate(_L5_TARGETS):
        chip, _ = _l5_chip(x0 + 16, PY + 126 + i * 30, t, CORAL_T, CORAL, INK, inner)
        s += chip
    s += text(x0 + 16, PY + 192, _l5_fits(f"and {len(_L5_OPT1['extras'])} more DataBlocks", 10.5, inner, bold=True), 10.5,
              MUTE, weight="700")
    for i, (name, sensitive) in enumerate(_L5_OPT1["extras"]):
        fill, stroke, txt = (AMBER_T, AMBER, AMBER_D) if sensitive else (CREAM, LINE, INK)
        chip, cw = _l5_chip(x0 + 16, PY + 212 + i * 30, name, fill, stroke, txt, inner)
        s += chip
        if sensitive:
            s += text(x0 + 16 + cw + 10, PY + 216 + i * 30, _l5_fits("sensitive: a student roster", 10, inner - cw - 10),
                      10, AMBER_D, italic=True, weight="700")
    s += text(x0 + 16, PY + PH - 12, _l5_fits("the fewest extras, and the wrong kind", 10.5, inner), 10.5, AMBER_D,
              italic=True, weight="700")

    # ---- right: the plan, one group per target ----
    x0 = 388
    s += rrect(x0, PY, PW, PH, 12, PAPER, CORAL, 1.6)
    s += text(x0 + 16, PY + 24, _l5_fits("One group per target", 12.5, inner, bold=True), 12.5, CORAL, weight="800")
    s += text(x0 + 16, PY + 42, _l5_fits("the plan: the standard group, else the fewest extras", 10, inner), 10, MUTE,
              italic=True)
    for i, (target, group, note) in enumerate(_L5_PLAN):
        cy = PY + 70 + i * 60
        chip, tw = _l5_chip(x0 + 16, cy, target, CORAL_T, CORAL, INK, inner)
        s += chip
        ax = x0 + 16 + tw
        gw = _l5_w(group, 10.5) + 16
        assert tw + 34 + gw <= inner, f"row too wide: {target} -> {group}"
        s += arrow(ax + 6, cy, ax + 28, cy, INK, 1.4)
        chip, _ = _l5_chip(ax + 34, cy, group, CREAM, INK, INK, inner)
        s += chip
        s += text(x0 + 16, cy + 26, _l5_fits(note, 10, inner), 10, MUTE, italic=True)
    s += text(x0 + 16, PY + 192, _l5_fits(f"and {len(_L5_PLAN_EXTRAS)} more DataBlocks, none sensitive", 10.5, inner,
                                       bold=True), 10.5, MUTE, weight="700")
    for i, name in enumerate(_L5_PLAN_EXTRAS):
        row, col = divmod(i, 2)
        if col == 0:
            left = x0 + 16
        chip, cw = _l5_chip(left, PY + 212 + row * 30, name, CREAM, LINE, INK, inner)
        s += chip
        left += cw + 8
        assert left - 8 <= x0 + 16 + inner, f"extras row too wide at {name!r}"
    s += text(x0 + 16, PY + 284, _l5_fits("what every Academic-Staff member already runs", 10, inner), 10, MUTE,
              italic=True)
    s += text(x0 + 16, PY + PH - 12, _l5_fits("more extras, and the kind peers already hold", 10.5, inner), 10.5, CORAL,
              italic=True, weight="700")

    # ---- footer ----
    s += text(_L5_W / 2, PY + PH + 26,
              _l5_fits("Count the kind of access and who else holds it, not only the number of extras.", 11.5, _L5_W - 48,
                    bold=True), 11.5, INK, anchor="middle", weight="700")
    s += text(_L5_W / 2, PY + PH + 44,
              _l5_fits("When a grant must be written: View on the folders of the path, Execute on the DataBlock, never "
                    "on a folder.", 11, _L5_W - 48), 11, MUTE, anchor="middle", italic=True)
    return s + svg_close()



_L6_PAD = 16


def _l6_w(s: str, size: float, mono: bool = False) -> float:
    """Text width budget: mono 0.6 x size, sans 0.6 x size (the wide end of 0.55-0.6)."""
    return len(s) * size * 0.6


def _l6_fit(s: str, size: float, room: float, mono: bool = False) -> str:
    """Refuse a label that would not fit its box (width + 16 px padding)."""
    need = _l6_w(s, size, mono) + _L6_PAD
    if need > room:
        raise ValueError(f"label too wide: {s!r} needs {need:.0f} px, has {room:.0f}")
    return s


# (share of all Report.Execute rows, label inside the bar, fill, stroke, text color)
_L6_BAR = (
    (0.778, "people: about 4 rows in 5", CORAL_T, CORAL, CORAL),
    (0.214, "service: 1 in 5", AMBER_T, AMBER, AMBER_D),
    (0.008, "", INK_T, MUTE, MUTE),
)
_L6_PEOPLE = (
    ("98.4%", "explained by today's grants", "the model of K6 holds", CORAL_T, CORAL, CORAL),
    ("1.3%", "report path gone", "renamed, moved or deleted", PAPER, LINE, MUTE),
    ("0.3%", "not explained today", "mostly ran before a replace", AMBER_T, AMBER, AMBER_D),
)
_L6_SERVICE = (
    ("about 2/3", "allowed by its grants", "same rules as people", CORAL_T, CORAL, CORAL),
    ("about 1/3", "no grant allows it", "ran anyway: API door", AMBER_T, AMBER, AMBER_D),
)


def _l6_card(x, y, w, h, stroke, title, subs, rows, pill_w):
    s = rrect(x, y, w, h, 12, PAPER, stroke, 1.6)
    s += text(x + 12, y + 24, _l6_fit(title, 13, w - 8), 13, INK, weight="800")
    yy = y + 42
    for sub in subs:
        s += text(x + 12, yy, _l6_fit(sub, 10.5, w - 8), 10.5, MUTE, italic=True)
        yy += 16
    yy += 14
    tx = x + 12 + pill_w + 10
    room = x + w - 12 - tx + _L6_PAD          # free text after a pill: no box of its own, so no padding owed
    for value, label, sub, fill, st, txt in rows:
        s += pill(x + 12 + pill_w / 2, yy + 6, pill_w, _l6_fit(value, 11, pill_w, mono=True), fill, st, txt, sw=1.3, size=11)
        s += text(tx, yy + 4, _l6_fit(label, 11.5, room), 11.5, INK, weight="700")
        s += text(tx, yy + 19, _l6_fit(sub, 10.5, room), 10.5, MUTE, italic=True)
        yy += 44
    return s


def l6_sorted(lang: str = "en") -> str:
    """One month of Report.Execute rows, split by who ran them, and what each part proves."""
    W, H = 760, 446
    s = svg_open(W, H, "A month of audit rows, sorted by who ran them")
    s += text(24, 32, _l6_fit("A month of Report.Execute rows, sorted by who ran them", 15.5, 712), 15.5, INK, weight="800")
    s += text(24, 52, _l6_fit("one installation, Argos 6.13, the 30 days its warehouse kept; shares only", 11.5, 712),
              11.5, MUTE, italic=True)
    # the stacked bar
    x, y0, bw, bh = 24, 68, 712, 34
    seg = []
    for share, label, fill, stroke, txt in _L6_BAR:
        w = max(round(bw * share), 6)
        s += rrect(x, y0, w, bh, 4, fill, stroke, 1.3)
        if label:
            s += text(x + w / 2, y0 + 22, _l6_fit(label, 12, w), 12, txt, anchor="middle", weight="800")
        seg.append((x, w))
        x += w
    # three cards
    cy, ch = 150, 214
    (_, pw), (sx, sw_), (ax, aw) = seg
    s += arrow(174, y0 + bh + 4, 174, cy - 6, CORAL, 1.6)                   # people: the card sits under its segment
    s += arrow(sx + sw_ / 2, y0 + bh + 4, 466, cy - 6, AMBER, 1.6)          # service segment -> its card
    s += arrow(ax + aw / 2, y0 + bh + 4, 672, cy - 6, INK, 1.6)             # administrators -> their card
    s += _l6_card(24, cy, 300, ch, CORAL, "People", ("a run proves they had Execute", "replayed against today's grants"),
               _L6_PEOPLE, 62)
    s += _l6_card(336, cy, 260, ch, AMBER, "One local service identity",
               ("1 row in 5, 1 run in 3", "every run on an API-enabled report"), _L6_SERVICE, 80)
    s += rrect(608, cy, 128, ch, 12, PAPER, MUTE, 1.6)
    s += text(620, cy + 24, _l6_fit("Administrators", 12, 128), 12, INK, weight="800")
    for i, line in enumerate(("under 1% of rows", "not bound by", "grants, so their", "runs prove", "nothing")):
        s += text(620, cy + 46 + i * 17, _l6_fit(line, 10.5, 128), 10.5, MUTE, italic=i > 0)
    s += text(W / 2, 394, _l6_fit("Replay people and service identities separately. A run proves access; no run proves nothing.",
                               11.5, 712), 11.5, INK, anchor="middle", weight="700")
    s += text(W / 2, 414, _l6_fit("Count runs, not rows: a run from the web viewer writes two Report.Execute rows.", 10.5, 712),
              10.5, MUTE, anchor="middle", italic=True)
    return s + svg_close()


# ===========================================================================
# D5_ledger_balances - posting totals, sign rules, and reconciliation checks.
# ===========================================================================
def _d5_label_w(parts, size):
    return sum(_mono_w(label, size) if mono else _k9_sans_w(label, size)
               for label, mono in parts)


def _d5_label(x, y, parts, size, fill=INK, anchor="start", weight="400", italic=False):
    """Keep mixed-font labels in a single text element so they anchor together."""
    spans = "".join(f'<tspan font-family="{MONO}">{esc(label)}</tspan>' if mono else esc(label)
                    for label, mono in parts)
    style = ' font-style="italic"' if italic else ""
    return (f'  <text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{style}>{spans}</text>\n')


def _d5_canvas(height, title, subtitle, note):
    width = math.ceil(max(780, _k9_sans_w(title, 15.5) + 48,
                          _d5_label_w(subtitle, 11.5) + 48, _d5_label_w(note, 11) + 48))
    s = svg_open(width, height, title)
    s += text(24, 32, title, 15.5, weight="800")
    s += _d5_label(24, 52, subtitle, 11.5, MUTE, italic=True)
    s += hline(24, height - 46, width - 48)
    s += _d5_label(width / 2, height - 22, note, 11, MUTE, anchor="middle")
    return width, s


def d5_three_ledgers(lang: str = "en") -> str:
    """Roll the posting register up to the monthly and year-to-date balances."""
    width, s = _d5_canvas(
        430, "One account, three records",
        (("FGBTRND", True), (", summed, must give ", False),
         ("FGBGENL", True), (" and ", False), ("FGBOPAL", True)),
        (("measured on one Banner installation: every key tied, two fiscal years", False),),
    )
    cards = (
        ("FGBGENL", "the monthly statement", (
            (("one row per fund, account, period", False),),
            (("period 00 = beginning balance", False),),
            (("SUM_PERIODIC_DR", True), (", ", False), ("SUM_PERIODIC_CR", True)),
        )),
        ("FGBOPAL", "the year-to-date sheet", (
            (("one row per fund, orgn, account, program", False),),
            (("00_YTD_ACTV ... 14_YTD_ACTV", True),),
            (("column of period N = ending balance", False),),
        )),
        ("FGBTRND", "the register", (
            (("one row per posting", False),),
            (("ledger ", False), ("G", True), (": amount + ", False),
             ("D", True), (" or ", False), ("C", True)),
            (("ledger ", False), ("O", True), (", field 03: amount already signed", False)),
        )),
    )
    card_w = max(312, math.ceil(max(
        max(_mono_w(name, 15), _k9_sans_w(tag, 11), *(_d5_label_w(line, 11.5) for line in lines))
        for name, tag, lines in cards
    )) + 28)
    upper_y, lower_y, card_h = 70, 253, 122
    left_x, right_x = 24, width - 24 - card_w
    for (name, tag, lines), (x, y) in zip(cards, (
        (left_x, upper_y), (right_x, upper_y), ((width - card_w) / 2, lower_y),
    )):
        s += rrect(x, y, card_w, card_h, 8, PAPER, INK, 1.3)
        s += text(x + 14, y + 24, name, 15, weight="800", mono=True)
        s += text(x + 14, y + 41, tag, 11, MUTE, italic=True)
        s += hline(x + 14, y + 51, card_w - 28)
        for offset, line in enumerate(lines):
            s += _d5_label(x + 14, y + 70 + 17 * offset, line, 11.5)

    tie = "= every key"
    tie_w = math.ceil(_k9_sans_w(tie, 11.5)) + 20
    arrow_tip_y = upper_y + card_h + 4
    for side, card_x, label in (
        (-1, left_x, "sum by fund, account, period"),
        (1, right_x, "sum by fund, orgn, account, program"),
    ):
        tip_x = card_x + card_w / 2
        s += arrow(width / 2 + side * 73, lower_y - 2, tip_x, arrow_tip_y, CORAL, 2.0)
        s += pill(tip_x + side * (tie_w / 2 + 12), arrow_tip_y + 13, tie_w, tie,
                  CORAL_T, CORAL, INK, sw=1.3, size=11.5, mono=False)
        label_w = _k9_sans_w(label, 11.5)
        label_x = 36 if side < 0 else width - 36 - label_w
        s += text(label_x, lower_y - 11, label, 11.5)
    return s + svg_close()


def d5_sign_two_ways(lang: str = "en") -> str:
    """Read the general ledger indicator and keep the operating ledger sign."""
    width, s = _d5_canvas(
        400, "Same column, two rules",
        (("FGBTRND_TRANS_AMT", True), (" read with ", False), ("FGBTRND_DR_CR_IND", True)),
        (("invented amounts. Applied again, about one operating key in five stopped tying to ", False),
         ("FGBOPAL", True)),
    )
    headers = ("LEDGER_IND", "DR_CR_IND", "TRANS_AMT")
    rows = (
        (141, "General ledger", ("G", "C", "500.00")),
        (252, "Operating ledger", ("O", "-", "-500.00")),
    )
    label_w = math.ceil(max(_k9_sans_w(label, 13) for _, label, _ in rows)) + 24
    cell_widths = [
        math.ceil(max(_mono_w(header, 11), *(_mono_w(cells[i], 13) for _, _, cells in rows))) + 24
        for i, header in enumerate(headers)
    ]
    row_x, row_h = 24, 58
    row_w = label_w + sum(cell_widths)
    cell_x = row_x + label_w
    for header, cell_w in zip(headers, cell_widths):
        s += text(cell_x + cell_w / 2, 94, header, 11, MUTE,
                  anchor="middle", weight="700", mono=True)
        cell_x += cell_w
    for y, label, cells in rows:
        s += rrect(row_x, y - row_h / 2, row_w, row_h, 8, PAPER, LINE, 1.2)
        s += text(row_x + 12, y + 4, label, 13, weight="800")
        cell_x = row_x + label_w
        for value, cell_w in zip(cells, cell_widths):
            s += (f'  <line x1="{cell_x}" y1="{y - 19}" x2="{cell_x}" y2="{y + 19}" '
                  f'stroke="{LINE}" stroke-width="1"/>\n')
            s += text(cell_x + cell_w / 2, y + 4, value, 13, anchor="middle",
                      weight="700", mono=True)
            cell_x += cell_w

    results = (
        (rows[0][0], 141, "apply the indicator: ", "-500.00", CORAL, CORAL_T, False),
        (rows[1][0], 222, "read as stored: ", "-500.00", CORAL, CORAL_T, True),
        (rows[1][0], 282, "apply it again: ", "+500.00", AMBER, AMBER_T, False),
    )
    tag_widths = [math.ceil(_d5_label_w(((label, False), (amount, True)), 12)) + 24
                  + (18 if checked else 0)
                  for _, _, label, amount, _, _, checked in results]
    tag_x = width - 24 - max(tag_widths)
    for (start_y, y, label, amount, color, tint, checked), tag_w in zip(results, tag_widths):
        s += arrow(row_x + row_w + 5, start_y, tag_x - 5, y, color, 2.0)
        s += rrect(tag_x, y - 15, tag_w, 30, 15, tint, color, 1.4)
        s += _d5_label(tag_x + 12, y + 4, ((label, False), (amount, True)), 12,
                       AMBER_D if color == AMBER else INK, weight="700")
        if checked:
            check_x = tag_x + tag_w - 23
            s += (f'  <path d="M{check_x},{y} l3,3 6,-7" fill="none" stroke="{CORAL}" '
                  f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>\n')
    note = "turned around"
    note_w = _k9_sans_w(note, 11)
    s += text(tag_x + (tag_widths[-1] - note_w) / 2, 313, note, 11, AMBER_D, italic=True)
    return s + svg_close()


def d5_proof_chain(lang: str = "en") -> str:
    """Show the five independent balance and report comparisons."""
    width, s = _d5_canvas(
        470, "Five checks, zero differences",
        (("each one against a number computed somewhere else", False),),
        (("measured on one Banner installation, read only; 0 differences in every check", False),),
    )
    rows = (
        ((("FGBTRND", True), (" ledger G", False)),
         (("FGBGENL", True), (" debits, credits", False)), "every key, 2 years"),
        ((("FGBTRND", True), (" ledger O, field 03", False)),
         (("FGBOPAL_14_YTD_ACTV", True),), "every key, 2 years"),
        ((("debits", False),), (("credits, within each fund", False),), "every fund, 3 years"),
        ((("Transactions, periods 01..N", False),), (("Balances ACTIVITY", False),), "every key, 5 cases"),
        ((("Banded section, grand totals", False),), (("the cards, the two CSVs", False),), "5 cases"),
    )
    pill_size, tag_size, eq_size = 12, 11.5, 16
    pill_widths = [(math.ceil(_d5_label_w(left, pill_size)) + 24,
                    math.ceil(_d5_label_w(right, pill_size)) + 24) for left, right, _ in rows]
    eq_w = _k9_sans_w("=", eq_size)
    left_x = 70
    eq_x = left_x + max(w for w, _ in pill_widths) + 16 + eq_w / 2
    right_x = eq_x + eq_w / 2 + 16
    for number, ((left, right, tag), (left_w, right_w)) in enumerate(zip(rows, pill_widths), 1):
        y = 100 + 68 * (number - 1)
        assert _k9_sans_w(str(number), 15) + 12 <= 26  # circle_num has a fixed diameter.
        s += circle_num(37, y, number, INK)
        for x, label, pill_w in ((left_x, left, left_w), (right_x, right, right_w)):
            s += rrect(x, y - 13, pill_w, 26, 13, PAPER, INK, 1.3)
            s += _d5_label(x + pill_w / 2, y + pill_size * 0.34, label, pill_size,
                           anchor="middle", weight="700")
        s += text(eq_x, y + 5, "=", eq_size, anchor="middle", weight="800")
        tag_w = math.ceil(_k9_sans_w(tag, tag_size)) + 20
        s += pill(width - 24 - tag_w / 2, y, tag_w, tag, CORAL_T, CORAL, INK,
                  sw=1.3, size=tag_size, mono=False)
    return s + svg_close()


FIGURES = {
    ("A1_pidm", "pidm_ring"): a1_pidm_ring,
    ("K1_argosexport_opened", "envelope"): k1_envelope,
    ("K1_argosexport_opened", "escaping"): k1_escaping,
    ("K2_datablock_payload", "anatomy"): k2_anatomy,
    ("K3_form_as_data", "form_map"): k3_form_map,
    ("K4_reports_inside", "banded"): k4_banded,
    ("K5_what_travels", "travels"): k5_travels,
    ("L1_who_can_run_sql", "tables"): l1_tables,
    ("L2_guracls_is_history", "trail"): l2_trail,
    ("L3_inb_active_to_switch", "switch"): l3_switch,
    ("L4_like_ban_trap", "like"): l4_like,
    ("L5_least_privilege", "plan"): l5_plan,
    ("L6_audit_as_evidence", "sorted"): l6_sorted,
    ("L7_manual_vs_runs", "matrix"): l7_matrix,
    ("L8_banner_access_paths", "paths"): l8_paths,
    ("L9_access_review_columns", "columns"): l9_columns,
    ("K6_access_algorithm", "walk"): k6_walk,
    ("K6_access_algorithm", "trap"): k6_trap,
    ("K7_running_from_outside", "request_path"): k7_request_path,
    ("K7_running_from_outside", "two_gates"): k7_two_gates,
    ("K8_round_trip", "pipeline"): k8_pipeline,
    ("K8_round_trip", "two_proofs"): k8_two_proofs,
    ("K9_chart_clicks", "click_path"): k9_click_path,
    ("K9_chart_clicks", "offset"): k9_offset,
    ("A2_table_names", "prefix_anatomy"): a2_prefix_anatomy,
    ("A3_validation_tables", "validation_join"): a3_validation_join,
    ("A4_schemas", "schema_map"): a4_schema_map,
    ("A5_effective_dating", "effective_stack"): a5_effective_stack,
    ("A6_argos_xrayed", "anatomy"): a6_anatomy,
    ("A7_term_codes", "term_anatomy"): a7_term_anatomy,
    ("A7_term_codes", "term_sort"): a7_term_sort,
    ("B1_join_by_pidm", "join_pattern"): b1_join_pattern,
    ("B2_term_crn", "compound_join"): b2_compound_join,
    ("B4_double_spriden", "two_aliases"): b4_two_aliases,
    ("B5_security_join", "security_chain"): b5_security_chain,
    ("B6_catalog_vs_section", "catalog_section"): b6_catalog_section,
    ("B3_effective_max", "max_subquery"): b3_max_subquery,
    ("C1_oracle_idioms", "dialect_table"): c1_dialect_table,
    ("C2_sqlserver_to_oracle", "translation_table"): c2_translation_table,
    ("C3_oracle_to_postgres", "migration_table"): c3_migration_table,
    ("C4_legacy_joins", "join_translation"): c4_join_translation,
    ("D1_argos_parameters", "variable_anatomy"): d1_variable_anatomy,
    ("D2_argos_assembles", "substitution"): d2_substitution,
    ("D2_argos_assembles", "where_assembly"): d2_where_assembly,
    ("D3_seven_patterns", "pattern_card"): d3_pattern_card,
    ("D4_shared_datablocks", "union_anatomy"): d4_union_anatomy,
    ("D5_ledger_balances", "three_ledgers"): d5_three_ledgers,
    ("D5_ledger_balances", "sign_two_ways"): d5_sign_two_ways,
    ("D5_ledger_balances", "proof_chain"): d5_proof_chain,
    ("E2_spriden_change_ind", "change_ind_stack"): e2_change_ind_stack,
    ("E3_phrhist_disp", "disp_stack"): e3_disp_stack,
    ("E4_listagg_overflow", "overflow_anatomy"): e4_overflow_anatomy,
    ("E5_soft_deletes", "soft_delete_anatomy"): e5_soft_delete_anatomy,
    ("E6_effective_date_trap", "eff_trap_anatomy"): e6_eff_trap_anatomy,
    ("E7_positive_filter_trap", "reversal_pair"): e7_reversal_pair,
    ("E1_phantom_inner_join", "left_join"): e1_left_join,
    ("E1_phantom_inner_join", "three_values"): e1_three_values,
    ("E1_phantom_inner_join", "argos"): e1_argos,
    ("F0_what_a_college_reports", "top_tables"): f0_top_tables,
    ("F0_what_a_college_reports", "domains"): f0_domains,
    ("F1_why_a_warehouse", "oltp_vs_olap"): f1_oltp_vs_olap,
    ("F1_why_a_warehouse", "load_schedule"): f1_load_schedule,
    ("F2_facts_dimensions", "fact_dim"): f2_fact_dim,
    ("F2_facts_dimensions", "slice_dice"): f2_slice_dice,
    ("F3_star_schema", "star_shape"): f3_star_shape,
    ("F3_star_schema", "grain"): f3_grain,
    ("F4_slowly_changing", "three_types"): f4_three_types,
    ("F4_slowly_changing", "versioned_row"): f4_versioned_row,
    ("F5_etl_from_banner", "pipeline"): f5_etl_pipeline,
    ("F5_etl_from_banner", "schedule"): f5_schedule,
    ("F6_semantic_layer", "layers"): f6_layers,
    ("F6_semantic_layer", "measure_reuse"): f6_measure_reuse,
    ("F7_three_fact_types", "three_patterns"): f7_three_patterns,
    ("F7_three_fact_types", "revisit_pattern"): f7_revisit_pattern,
    ("F8_factless_facts", "event_vs_coverage"): f8_event_vs_coverage,
    ("F8_factless_facts", "count_artifact"): f8_count_artifact,
    ("G1_pick_a_process", "criteria"): g1_criteria,
    ("G1_pick_a_process", "scope"): g1_scope,
    ("G2_declare_the_grain", "candidates"): g2_grain_candidates,
    ("G2_declare_the_grain", "dissected"): g2_grain_dissected,
    ("G3_date_dimension", "anatomy"): g3_date_anatomy,
    ("G3_date_dimension", "calendars"): g3_calendar_overlay,
    ("G4_position_dimension", "scd_type2"): g4_scd_type2,
    ("G4_position_dimension", "anatomy"): g4_position_anatomy,
    ("G5_position_budget_fact", "fact_anatomy"): g5_fact_anatomy,
    ("G5_position_budget_fact", "load_flow"): g5_load_flow,
    ("G6_etl_with_windmill", "flow_anatomy"): g6_flow_anatomy,
    ("G6_etl_with_windmill", "full_flow"): g6_full_flow,
    ("G6_etl_with_windmill", "schedule_pattern"): g6_schedule_pattern,
    ("G7_validate", "reconciliation_cycle"): g7_reconciliation_cycle,
    ("G7_validate", "discrepancy_diagnosis"): g7_discrepancy_diagnosis,
    ("G8_second_star", "admissions_anatomy"): g8_admissions_anatomy,
    ("G8_second_star", "bus_matrix"): g8_bus_matrix,
    ("H1_one_to_one_vs_consolidated", "decision_matrix"): h1_decision_matrix,
    ("H2_finding_consolidation_candidates", "scoring_anatomy"): h2_scoring_anatomy,
    ("H3_safe_consolidation_migration", "migration_phases"): h3_migration_phases,
    ("H4_when_one_to_one_wins", "specialization_diagram"): h4_specialization_diagram,
    ("H5_running_argos_similarity", "workflow_pipeline"): h5_workflow_pipeline,
    ("H5_running_argos_similarity", "cost_bands"): h5_cost_bands,
    ("I1_what_is_ethos", "product_taxonomy"): i1_product_taxonomy,
    ("I1_what_is_ethos", "rebrand_evolution"): i1_rebrand_evolution,
    ("I2_eedm_rest_mechanics", "auth_flow"): i2_auth_flow,
    ("I2_eedm_rest_mechanics", "endpoint_shape"): i2_endpoint_shape,
    ("I3_guids_vs_pidm", "guid_anatomy"): i3_guid_anatomy,
    ("I3_guids_vs_pidm", "gorguid_columns"): i3_gorguid_columns,
    ("I3_guids_vs_pidm", "join_pattern"): i3_join_pattern,
    ("I4_when_ethos_when_sql", "decision_matrix"): i4_decision_matrix,
    ("I4_when_ethos_when_sql", "workload_examples"): i4_workload_examples,
    ("I5_transcript_import_pattern", "import_workflow"): i5_import_workflow,
    ("I5_transcript_import_pattern", "endpoint_map"): i5_endpoint_map,
    ("J1_how_we_built_bss", "architecture"): j1_architecture,
    ("J1_how_we_built_bss", "search_pipeline"): j1_search_pipeline,
}


def main() -> None:
    print("Banner & Argos Feynman Wiki - figures")
    print("-" * 52)
    for (slug, fid), fn in sorted(FIGURES.items()):
        out = ASSETS / slug / f"{fid}.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fn("en"), encoding="utf-8")
        print(f"  wrote {out.relative_to(ROOT).as_posix()}")
    print("-" * 52)
    slice1_count = 5
    base_count = len(FIGURES) - slice1_count
    print(f"  {base_count} + {slice1_count} = "
          f"{len(FIGURES)} figures written")


if __name__ == "__main__":
    main()

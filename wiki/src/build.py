#!/usr/bin/env python3
"""
Banner & Argos Feynman Wiki - build script.

Reads every article in data/concepts/*.md, renders the seven beats, inlines
the SVG diagrams and raster illustrations, and writes ONE self-contained
single-page site to docs/index.html. No server, opens by double-click.

    python src/build.py

Dependency: pyyaml  (pip install pyyaml)

The CONFIG block at the top is the only per-wiki part. Everything below it is
the reusable engine - the same code can build any Feynman Wiki by swapping
this block. (Wiki #1, Windmill, is the sibling that proved it.)
"""
from __future__ import annotations

import base64
import html as html_mod
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("This build needs pyyaml.  ->  pip install pyyaml")

# search.py lives next to build.py - allow direct import when run from
# the wiki root via `python src/build.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from search import build_search_index  # noqa: E402

# ===========================================================================
# PER-WIKI CONFIG  -  the only part that changes between wikis
# ===========================================================================
SITE_TITLE = "Banner &amp; Argos, explained simply"
SITE_TAGLINE = ("Plain-English, diagram-rich explanations of how Banner "
                "and Argos actually work.")
SITE_KICKER = "Banner &amp; Argos Feynman Wiki"
SITE_FOOTER = ("Banner &amp; Argos Feynman Wiki &middot; the learning "
               "companion to <a href=\"https://bss.peopleworksservices.com/\">"
               "Banner Schema Search</a> &middot; text and code under the "
               "MIT License &middot; created by Pedro Hern&aacute;ndez &middot; "
               "<a href=\"https://github.com/peopleworks\" target=\"_blank\" "
               "rel=\"noopener\">GitHub</a> &middot; "
               "<a href=\"https://www.linkedin.com/in/pedrohernandez2020/\" "
               "target=\"_blank\" rel=\"noopener\">LinkedIn</a>")

# "Start here" doors on the landing page: (label, slug, one line).
START_DOORS = [
    ("New to Banner?", "A1_pidm",
     "Start with the number behind every person, and every join after it."),
    ("Writing reports in Argos?", "E1_phantom_inner_join",
     "The quiet bug that turns a LEFT JOIN into an INNER JOIN."),
    ("Want to build your own?", "J1_how_we_built_bss",
     "Three dictionary queries and a short Python build."),
]

# Public URL the wiki is hosted at - used for share links and OpenGraph.
# Leave empty to fall back to the visitor's current location at runtime.
CANONICAL_BASE = "https://bsswiki.peopleworksservices.com/"
SHARE_SUFFIX = "Banner & Argos, explained simply"

TRACKS = {
    "A": "What is it, really",
    "B": "The canonical joins",
    "C": "From generic SQL to Banner",
    "D": "The craft of Argos",
    "E": "Where intuition fails",
    "F": "From Banner to a warehouse",
    "G": "Building a college warehouse",
    "H": "DataBlock architecture & engineering decisions",
    "I": "Beyond direct SQL — Ethos & the integration layer",
    "J": "Under the hood: build your own",
    "K": "Argos inside and out",
    "L": "Argos security, measured",
}

# Tracks whose articles form an ordered playbook (read step-by-step) instead
# of an unordered card grid. Guide articles carry `type: guide` and `order: N`
# in their frontmatter and get Step N-of-M kickers + prev/next navigation.
GUIDE_TRACKS = {"G"}

THEME = {
    "coral": "#e64a7a",
    "ink": "#1e293b",
    "cream": "#fdf6ec",
    "amber": "#f59e0b",
    "coral_t": "#f9dfe8",
    "amber_t": "#fbe9c9",
    "paper": "#fffdf8",
    "mute": "#6b7280",
    "line": "#e2ddd0",
}

# A tiny self-contained favicon: a coral tile with a cream "B".
# Mirrors the Windmill wiki's "W" tile so the sister sites are visibly
# the same family in browser tabs and bookmarks.
_FAVICON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
                '<rect width="64" height="64" rx="14" fill="#e64a7a"/>'
                '<text x="32" y="45" font-family="Georgia,serif" '
                'font-size="40" font-weight="700" fill="#fdf6ec" '
                'text-anchor="middle">B</text></svg>')

# ===========================================================================
# PATHS
# ===========================================================================
ROOT = Path(__file__).resolve().parent.parent
CONCEPTS = ROOT / "data" / "concepts"
ASSETS = ROOT / "assets" / "concepts"
DOCS = ROOT / "docs"

# slug -> short title, filled in main() before rendering (for [[xref]] links)
TITLES: dict[str, str] = {}


# ===========================================================================
# PARSING
# ===========================================================================
def parse_article(path: Path) -> dict:
    """Split an article file into frontmatter (dict) + body (str)."""
    raw = path.read_text(encoding="utf-8")
    if not raw.lstrip().startswith("---"):
        raise ValueError(f"{path.name}: missing frontmatter")
    _, fm, body = raw.split("---", 2)
    meta = yaml.safe_load(fm) or {}
    meta["body"] = body.strip()
    meta["figures"] = meta.get("figures") or []
    # YAML parses a bare `null`/`~` as None - coerce list items to clean str.
    meta["tags"] = [str(t) for t in (meta.get("tags") or []) if t is not None]
    meta["related"] = [str(r) for r in (meta.get("related") or [])
                       if r is not None]
    # Article type: 'concept' (default, 7 beats) or 'guide' (playbook step).
    meta["type"] = (meta.get("type") or "concept").strip().lower()
    # Step order within a guide track. Missing -> sorts last.
    meta["order"] = meta.get("order")
    return meta


def slice_beats(body: str) -> list[tuple[str, str]]:
    """Split a body into (beat_name, raw_text) pairs on '## ' headings."""
    beats: list[tuple[str, str]] = []
    name, lines = None, []
    for line in body.splitlines():
        if line.startswith("## "):
            if name is not None:
                beats.append((name, "\n".join(lines).strip()))
            name, lines = line[3:].strip(), []
        elif name is not None:
            lines.append(line)
    if name is not None:
        beats.append((name, "\n".join(lines).strip()))
    return beats


# ===========================================================================
# RENDERING
# ===========================================================================
def esc(s) -> str:
    return html_mod.escape(str(s))


def pretty_slug(slug: str) -> str:
    """E2_spriden_change_ind -> 'spriden change ind' (for unwritten xrefs)."""
    return re.sub(r"^[A-Z]\d+_", "", slug).replace("_", " ")


def is_guide(meta: dict) -> bool:
    """Guide articles are playbook steps - ordered, with prev/next nav."""
    return (meta.get("track") in GUIDE_TRACKS
            or meta.get("type") == "guide")


def guide_sort_key(meta: dict):
    """Sort guide articles by `order`; unordered items fall to the end."""
    o = meta.get("order")
    return (o is None, o if o is not None else 0, meta.get("slug", ""))


def guide_steps(articles: list[dict], track: str) -> list[dict]:
    """All guide articles in one track, sorted into step order."""
    in_track = [a for a in articles if a.get("track") == track]
    return sorted(in_track, key=guide_sort_key)


def guide_neighbors(meta: dict, articles: list[dict]):
    """Return (prev_meta, next_meta, step_n, step_total) for a guide article."""
    steps = guide_steps(articles, meta.get("track", ""))
    slugs = [s.get("slug") for s in steps]
    try:
        idx = slugs.index(meta.get("slug"))
    except ValueError:
        return (None, None, None, len(steps))
    prev_m = steps[idx - 1] if idx > 0 else None
    next_m = steps[idx + 1] if idx + 1 < len(steps) else None
    return (prev_m, next_m, idx + 1, len(steps))


def render_inline(s: str) -> str:
    """Inline markup: `code`, **bold**, *italic*, [[xref]].

    Code spans are set aside first, so bold or italic can wrap them
    (**`SPRIDEN_CHANGE_IND IS NULL` is mandatory.**) and markers inside
    code stay literal.
    """
    codes: list[str] = []

    def _stash(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    out = []
    for part in [re.sub(r"`([^`]+)`", _stash, s)]:
        t = esc(part)
        # Bold may contain a lone * (STV* tables); italic needs a word-boundary *
        # on both sides, so a * right after a name (STV*) never opens one.
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t, flags=re.S)
        t = re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", t)

        def _xref(m):
            slug = m.group(1)
            if slug in TITLES:
                return (f'<a class="xref" href="#/{slug}">'
                        f"{esc(TITLES[slug])}</a>")
            return (f'<span class="xref-soon" title="article coming soon">'
                    f"{esc(pretty_slug(slug))}</span>")

        t = re.sub(r"\[\[([\w-]+)\]\]", _xref, t)
        # Standard markdown links: [text](url). Lets articles author a
        # TOC linking to in-page beat anchors (#beat-foo). The url is
        # NOT escaped further — author is trusted (this is internal
        # content). Avoid colliding with the [[xref]] regex by running
        # AFTER it.
        t = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>',
            t,
        )
        out.append(t)
    html_out = "".join(out)
    return re.sub(r"\x00(\d+)\x00",
                  lambda m: f"<code>{esc(codes[int(m.group(1))])}</code>", html_out)


def plain_md(s: str) -> str:
    """Markdown to plain text for cards and search snippets (no tags)."""
    t = re.sub(r"\[\[([\w-]+)\]\]", lambda m: TITLES.get(m.group(1), pretty_slug(m.group(1))), str(s))
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", t)
    t = t.replace("**", "")
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", t)
    return t.replace("`", "")


def make_svg_responsive(svg: str) -> str:
    """Drop the fixed width/height so the inlined SVG scales to its column."""
    return re.sub(r'width="[\d.]+"\s+height="[\d.]+"',
                  'width="100%" height="auto"', svg, count=1)


def embed_figure(fig: dict, slug: str) -> str:
    """Inline one figure: SVG verbatim, raster as base64, or a placeholder."""
    fid = fig.get("id", "")
    cap = fig.get("caption", "")
    figcap = f'<figcaption>{render_inline(cap)}</figcaption>' if cap else ""

    if fig.get("kind") == "svg":
        path = ASSETS / slug / f"{fid}.svg"
        if path.exists():
            svg = make_svg_responsive(path.read_text(encoding="utf-8"))
            return f'<figure class="fig fig-svg zoomable">{svg}{figcap}</figure>'
        return (f'<figure class="fig fig-ph"><div class="ph">'
                f'<span class="ph-k">diagram</span>'
                f'<p>{esc(fid)} &mdash; run <code>src/figures.py</code></p>'
                f"</div>{figcap}</figure>")

    # raster - prefer compressed formats (jpg/webp) over png when both exist,
    # so a converted hero.jpg beats a leftover hero.png backup
    for ext, mime in (("jpg", "image/jpeg"), ("jpeg", "image/jpeg"),
                      ("webp", "image/webp"), ("png", "image/png")):
        path = ASSETS / slug / f"{fid}.{ext}"
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            return (f'<figure class="fig fig-raster zoomable">'
                    f'<img src="data:{mime};base64,{b64}" alt="{esc(cap)}">'
                    f"{figcap}</figure>")
    return (f'<figure class="fig fig-ph"><div class="ph">'
            f'<span class="ph-k">illustration</span>'
            f'<p>{esc(cap or fid)}</p>'
            f'<span class="ph-note">raster &mdash; to be generated</span>'
            f"</div></figure>")


_H3_RE = re.compile(r"^(#{3,4})\s+(.+)$")
_BULLET_RE = re.compile(r"^[\-\*]\s+\S")
_NUMBERED_RE = re.compile(r"^\d+\.\s+\S")
_TABLE_ROW_RE = re.compile(r"^\|.*\|\s*$")
_TABLE_SEP_RE = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")


def render_beat_body(raw: str, figures: list, slug: str) -> str:
    """Render one beat: paragraphs, fenced code, figures, h3/h4, lists, tables.

    Block-level Markdown supported (added 2026-06):
      - `### foo` / `#### foo` headings inside a beat
      - Unordered lists (`-`/`*` + space)
      - Ordered lists (digit + `.` + space)
      - Pipe tables with `|---|---|` separator
    Everything else is collapsed into paragraphs (legacy behavior).
    """
    out: list[str] = []
    para: list[str] = []
    lines = raw.split("\n")

    def flush():
        if para:
            txt = " ".join(p.strip() for p in para).strip()
            if txt:
                out.append(f"<p>{render_inline(txt)}</p>")
            para.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Fenced code block.
        if stripped.startswith("```"):
            flush()
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append(f'<pre class="code"><code>{esc(chr(10).join(code))}'
                       f"</code></pre>")
            i += 1
            continue

        # Figure token.
        fig_match = re.match(r"\{\{figure:([\w-]+)\}\}$", stripped)
        if fig_match:
            flush()
            fid = fig_match.group(1)
            fig = next((f for f in figures if f.get("id") == fid), None)
            if fig:
                out.append(embed_figure(fig, slug))
            i += 1
            continue

        # H3 / H4 subsection heading inside a beat.
        h_match = _H3_RE.match(stripped)
        if h_match:
            flush()
            level = len(h_match.group(1))
            body_text = h_match.group(2).strip().rstrip("#").strip()
            out.append(f"<h{level}>{render_inline(body_text)}</h{level}>")
            i += 1
            continue

        # Markdown pipe table — header row + |---| separator + data rows.
        if (_TABLE_ROW_RE.match(stripped)
                and i + 1 < len(lines)
                and _TABLE_SEP_RE.match(lines[i + 1].strip())):
            flush()
            header_cells = [c.strip()
                            for c in stripped.strip("|").split("|")]
            i += 2  # skip header + separator
            body_rows: list[list[str]] = []
            while i < len(lines) and _TABLE_ROW_RE.match(
                    lines[i].strip()):
                cells = [c.strip()
                         for c in lines[i].strip().strip("|").split("|")]
                body_rows.append(cells)
                i += 1
            thead = "".join(
                f"<th>{render_inline(c)}</th>" for c in header_cells)
            tbody = "".join(
                "<tr>"
                + "".join(f"<td>{render_inline(c)}</td>" for c in row)
                + "</tr>"
                for row in body_rows)
            out.append(
                f'<table class="md-table">'
                f"<thead><tr>{thead}</tr></thead>"
                f"<tbody>{tbody}</tbody></table>")
            continue

        # Unordered list — consecutive `- foo` / `* foo` lines.
        if _BULLET_RE.match(stripped):
            flush()
            items: list[str] = []
            while i < len(lines):
                st = lines[i].strip()
                if _BULLET_RE.match(st):
                    items.append(re.sub(r"^[\-\*]\s+", "", st))
                elif (items and st and lines[i][:1] in (" ", "\t")
                      and not _NUMBERED_RE.match(st)):
                    items[-1] += " " + st  # indented continuation of the item
                else:
                    break
                i += 1
            out.append(
                "<ul>"
                + "".join(f"<li>{render_inline(it)}</li>" for it in items)
                + "</ul>")
            continue

        # Ordered list — consecutive `N. foo` lines.
        if _NUMBERED_RE.match(stripped):
            flush()
            items = []
            # Items split by blank lines become separate lists: keep the written number so they do not all show "1."
            first = int(stripped.split(".", 1)[0])
            while i < len(lines):
                st = lines[i].strip()
                if _NUMBERED_RE.match(st):
                    items.append(re.sub(r"^\d+\.\s+", "", st))
                elif (items and st and lines[i][:1] in (" ", "\t")
                      and not _BULLET_RE.match(st)):
                    items[-1] += " " + st  # indented continuation of the item
                else:
                    break
                i += 1
            out.append(
                ("<ol>" if first == 1 else f'<ol start="{first}">')
                + "".join(f"<li>{render_inline(it)}</li>" for it in items)
                + "</ol>")
            continue

        # Blank line ends the current paragraph.
        if stripped == "":
            flush()
        else:
            para.append(line)
        i += 1

    flush()
    return "\n".join(out)


# Share-bar icons (single-path SVGs, tinted by currentColor). Same set as the
# Windmill wiki, so the sister sites share one look.
SHARE_ICONS = {
    "x": '<svg viewBox="0 0 24 24" width="17" height="17" '
         'fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 '
         '11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 '
         '2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>'
         '</svg>',
    "linkedin": '<svg viewBox="0 0 24 24" width="17" height="17" '
                'fill="currentColor"><path d="M19 0H5C2.239 0 0 2.239 0 '
                '5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 '
                '5-5V5c0-2.761-2.238-5-5-5zM8 19H5V8h3v11zM6.5 6.732c-.966 '
                '0-1.75-.79-1.75-1.764S5.534 3.204 6.5 3.204s1.75.79 1.75 '
                '1.764S7.466 6.732 6.5 6.732zM20 19h-3v-5.604c0-3.368-4-3.113'
                '-4 0V19h-3V8h3v1.765c1.396-2.586 7-2.777 7 2.476V19z"/></svg>',
    "reddit": '<svg viewBox="0 0 24 24" width="17" height="17" '
              'fill="currentColor"><path d="M12 0a12 12 0 1 0 0 24 12 12 0 0 '
              '0 0-24zm5.01 4.744c.688 0 1.25.561 1.25 1.249a1.25 1.25 0 0 '
              '1-2.498.056l-2.597-.547-.8 3.747c1.824.07 3.48.632 4.674 '
              '1.488.308-.309.73-.491 1.207-.491a1.755 1.755 0 0 1 1.754 '
              '1.754c0 .716-.435 1.333-1.01 1.614.028.172.043.345.043.52 0 '
              '2.694-3.13 4.87-7.004 4.87s-7.004-2.176-7.004-4.87c0-.183.015'
              '-.366.043-.534A1.749 1.749 0 0 1 4.028 12a1.755 1.755 0 0 1 '
              '1.754-1.754c.463 0 .898.196 1.207.49 1.207-.883 2.878-1.43 '
              '4.744-1.487l.885-4.182a.342.342 0 0 1 .14-.197.349.349 0 0 1 '
              '.238-.042l2.906.617c.207-.442.654-.701 1.108-.701zM9.25 '
              '12c-.689 0-1.25.562-1.25 1.25s.561 1.248 1.25 1.248c.687 0 '
              '1.248-.561 1.248-1.249 0-.687-.561-1.249-1.249-1.249zm5.5 '
              '0c-.687 0-1.248.561-1.248 1.25 0 .687.561 1.248 1.249 '
              '1.248.688 0 1.249-.561 1.249-1.249 0-.687-.562-1.249-1.25'
              '-1.249zm-5.466 3.99a.327.327 0 0 0-.231.094.33.33 0 0 0 0 '
              '.463c.842.842 2.484.913 2.961.913.477 0 2.105-.056 2.961-.913a'
              '.361.361 0 0 0 .029-.463.33.33 0 0 0-.464 0c-.547.533-1.684.73'
              '-2.512.73-.828 0-1.979-.196-2.512-.73a.326.326 0 0 0-.232'
              '-.095z"/></svg>',
    "hn": '<svg viewBox="0 0 24 24" width="17" height="17" '
          'fill="currentColor"><path d="M5 4h3.2l3.8 6.8L15.8 4H19l-5.4 '
          '9.3V20h-3.2v-6.7z"/></svg>',
    "email": '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" '
             'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round"><rect x="2" y="4" width="20" '
             'height="16" rx="2"/><path d="m22 7-10 5L2 7"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 '
            '5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54'
            '-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
}


def share_bar(slug: str, title: str) -> str:
    """The per-article share bar: networks + copy link (links filled by JS)."""
    nets = [("x", "Share on X"), ("linkedin", "Share on LinkedIn"),
            ("reddit", "Share on Reddit"), ("hn", "Share on Hacker News"),
            ("email", "Share by email")]
    btns = "".join(
        f'<a class="share-btn" data-net="{n}" target="_blank" '
        f'rel="noopener noreferrer" aria-label="{lbl}" title="{lbl}">'
        f'{SHARE_ICONS[n]}</a>' for n, lbl in nets)
    return (
        f'<div class="share" data-slug="{esc(slug)}" data-title="{esc(title)}">'
        f'<span class="share-label">Share this article</span>{btns}'
        f'<button class="share-copy" type="button" title="Copy link">'
        f'{SHARE_ICONS["copy"]}<span>Copy link</span></button></div>')


def render_article(meta: dict, all_articles: list[dict]) -> str:
    """Build the full <article> view for one concept or guide step."""
    slug = meta["slug"]
    track = meta.get("track", "")
    track_name = TRACKS.get(track, meta.get("track_name", ""))
    words = len(re.findall(r"\w+", meta["body"]))
    minutes = max(1, round(words / 200))
    diff = int(meta.get("difficulty", 1))
    dots = "".join('<span class="dot on"></span>' if n <= diff
                   else '<span class="dot"></span>' for n in range(1, 4))
    tags = "".join(f'<span class="tag">{esc(t)}</span>'
                   for t in meta.get("tags", []))

    beats_html = []
    for name, raw in slice_beats(meta["body"]):
        is_takeaway = "takeaway" in name.lower()
        cls = "beat takeaway" if is_takeaway else "beat"
        body = render_beat_body(raw, meta.get("figures", []), slug)
        # Slug-ify the beat name into an in-page anchor. Lowercase,
        # collapse non-word runs to '-'. Lets articles author a TOC
        # at the top with [Title](#beat-foo) markdown links.
        beat_id = re.sub(r"\W+", "-", name.lower()).strip("-") or "beat"
        beats_html.append(
            f'<section class="{cls}" id="beat-{beat_id}">'
            f'<div class="beat-k">{esc(name)}</div>{body}</section>')

    related = []
    for rel in meta.get("related", []):
        if rel in TITLES:
            related.append(f'<a class="rel" href="#/{rel}">'
                            f"{esc(TITLES[rel])}</a>")
    related_html = (f'<div class="related"><div class="related-k">'
                    f"Related</div>{''.join(related)}</div>"
                    if related else "")

    # Guide-mode extras: Step N of M kicker + prev/next playbook nav.
    kicker = (f'<div class="a-kicker">Track {esc(track)} &middot; '
              f"{esc(track_name)}</div>")
    step_nav = ""
    back_label = "All concepts"
    if is_guide(meta):
        prev_m, next_m, n, total = guide_neighbors(meta, all_articles)
        if n is not None:
            kicker = (f'<div class="a-kicker">Track {esc(track)} &middot; '
                      f"Step {n} of {total} &middot; {esc(track_name)}</div>")
        back_label = "All steps"
        prev_html = ""
        next_html = ""
        if prev_m:
            prev_html = (
                f'<a class="step-prev" href="#/{esc(prev_m["slug"])}">'
                f'<span class="step-arrow">&larr;</span>'
                f'<span class="step-cap">Previous step</span>'
                f'<span class="step-ttl">{esc(prev_m.get("title", ""))}</span>'
                f"</a>")
        else:
            prev_html = '<span class="step-prev step-edge"></span>'
        if next_m:
            next_html = (
                f'<a class="step-next" href="#/{esc(next_m["slug"])}">'
                f'<span class="step-arrow">&rarr;</span>'
                f'<span class="step-cap">Next step</span>'
                f'<span class="step-ttl">{esc(next_m.get("title", ""))}</span>'
                f"</a>")
        else:
            next_html = '<span class="step-next step-edge"></span>'
        step_nav = (f'<nav class="step-nav">{prev_html}{next_html}</nav>')

    return (
        f'<article class="article" id="article-{esc(slug)}">'
        f'<a class="back" href="#/">&larr; {back_label}</a>'
        f"{kicker}"
        f'<h1 class="a-title">{esc(meta.get("title", slug))}</h1>'
        f'<p class="a-hook">{render_inline(meta.get("hook_en", ""))}</p>'
        f'<div class="a-meta">{dots}'
        f'<span class="m-sep"></span><span>{minutes} min read</span>'
        f'<span class="m-sep"></span><span class="tags">{tags}</span></div>'
        f'<div class="a-body">{"".join(beats_html)}</div>'
        f"{step_nav}"
        f"{share_bar(slug, str(meta.get('title', slug)))}"
        f"{related_html}</article>"
    )


def first_svg(meta: dict) -> str | None:
    """The first SVG figure id for an article - used as the catalog thumb."""
    for fig in meta.get("figures", []):
        if fig.get("kind") == "svg":
            path = ASSETS / meta["slug"] / f"{fig.get('id')}.svg"
            if path.exists():
                return make_svg_responsive(path.read_text(encoding="utf-8"))
    return None


def render_card(meta: dict) -> str:
    """Build one catalog card."""
    slug = meta["slug"]
    track = meta.get("track", "")
    track_name = TRACKS.get(track, "")
    thumb = first_svg(meta)
    thumb_html = (f'<div class="thumb">{thumb}</div>' if thumb
                  else '<div class="thumb thumb-empty"></div>')
    tags = "".join(f'<span class="tag">{esc(t)}</span>'
                   for t in meta.get("tags", [])[:3])
    search = " ".join([meta.get("title", ""), plain_md(meta.get("hook_en", "")),
                       track_name, " ".join(meta.get("tags", []))]).lower()
    return (
        f'<a class="card" href="#/{esc(slug)}" '
        f'data-track="{esc(track)}" data-search="{esc(search)}">'
        f"{thumb_html}"
        f'<div class="card-body">'
        f'<div class="card-k">Track {esc(track)} &middot; '
        f"{esc(track_name)}</div>"
        f'<div class="card-title">{esc(meta.get("title", slug))}</div>'
        f'<p class="card-hook">{esc(plain_md(meta.get("hook_en", "")))}</p>'
        f'<div class="tags">{tags}</div>'
        f"</div></a>"
    )


def render_step(meta: dict, n: int, total: int) -> str:
    """Build one numbered step row for a guide track."""
    slug = meta["slug"]
    track = meta.get("track", "")
    track_name = TRACKS.get(track, "")
    tags = "".join(f'<span class="tag">{esc(t)}</span>'
                   for t in meta.get("tags", [])[:3])
    search = " ".join([meta.get("title", ""), plain_md(meta.get("hook_en", "")),
                       track_name, " ".join(meta.get("tags", []))]).lower()
    return (
        f'<li class="step-li"><a class="step" href="#/{esc(slug)}" '
        f'data-track="{esc(track)}" data-search="{esc(search)}">'
        f'<span class="step-num">{n}</span>'
        f'<span class="step-body">'
        f'<span class="step-kicker">Step {n} of {total}</span>'
        f'<span class="step-title">{esc(meta.get("title", slug))}</span>'
        f'<span class="step-hook">{esc(plain_md(meta.get("hook_en", "")))}</span>'
        f'<span class="tags">{tags}</span>'
        f"</span></a></li>"
    )


def render_catalog(articles: list[dict]) -> str:
    """Build the landing page: track filter + cards (or steps) per track."""
    chips = ['<button class="chip on" data-track="all">All</button>']
    for letter, name in TRACKS.items():
        if not any(a.get("track") == letter for a in articles):
            continue                      # no published article in this track
        chips.append(f'<button class="chip" data-track="{letter}">'
                     f"{letter} &middot; {esc(name)}</button>")

    groups = []
    for letter, name in TRACKS.items():
        in_track = [a for a in articles if a.get("track") == letter]
        if not in_track:
            continue
        if letter in GUIDE_TRACKS:
            ordered = sorted(in_track, key=guide_sort_key)
            total = len(ordered)
            items = "".join(render_step(a, i + 1, total)
                            for i, a in enumerate(ordered))
            groups.append(
                f'<section class="track-group track-guide" '
                f'data-track="{letter}">'
                f'<h2 class="track-h"><span class="track-l">{letter}</span>'
                f"{esc(name)}<span class=\"track-tag\">playbook</span></h2>"
                f'<ol class="steps">{items}</ol></section>')
        else:
            cards = "".join(render_card(a) for a in
                            sorted(in_track, key=lambda m: m["slug"]))
            groups.append(
                f'<section class="track-group" data-track="{letter}">'
                f'<h2 class="track-h"><span class="track-l">{letter}</span>'
                f"{esc(name)}</h2>"
                f'<div class="grid">{cards}</div></section>')

    published = {a["slug"] for a in articles}
    doors = "".join(
        f'<a class="door" href="#/{esc(slug)}">'
        f'<span class="door-k">{esc(label)}</span>'
        f'<span class="door-t">{esc(TITLES.get(slug, slug))}</span>'
        f'<span class="door-s">{esc(line)}</span></a>'
        for label, slug, line in START_DOORS if slug in published)
    start_band = (
        f'<div class="start-band"><div class="start-h">Start here</div>'
        f'<div class="doors">{doors}</div>'
        f'<div class="start-tool">Looking for a specific table or column? '
        f'<a href="https://bss.peopleworksservices.com/">Banner Schema Search</a> '
        f'finds it, checks your SQL and builds the join.</div></div>'
    ) if doors else ""

    count = len(articles)
    return (
        f'<div class="catalog" id="catalog">'
        f'<div class="search-wrap">'
        f'<input id="search" type="search" '
        f'placeholder="Search {count} concept'
        f'{"" if count == 1 else "s"} &mdash; tables, joins, gotchas, patterns..."'
        f' autocomplete="off" aria-label="Search the wiki">'
        f'<button id="search-clear" type="button" hidden '
        f'aria-label="Clear search">&times;</button>'
        f'</div>'
        f'<div class="kbd-hint">press <code>/</code> to search &middot; '
        f'<code>esc</code> to clear &middot; <code>&uarr;</code> '
        f'<code>&darr;</code> to navigate results</div>'
        f'<div id="browse">'
        f'{start_band}'
        f'<div class="chips">{"".join(chips)}</div>'
        f'<div class="count" id="count">{count} article'
        f'{"" if count == 1 else "s"}</div>'
        f'<div id="groups">{"".join(groups)}</div>'
        f'<div class="no-hits" id="no-hits">No article matches that.</div>'
        f"</div>"
        f'<div id="search-results" hidden></div>'
        f"</div>"
    )


# ===========================================================================
# PAGE SHELL  -  CSS + JS + assembly
# ===========================================================================
# Faint drawing behind the home page: raw Banner with its traps on the left (amber),
# the explanation on the right (coral). Shown on the catalog only, hidden while searching.
HOME_BACKDROP = '<div class="home-backdrop" aria-hidden="true"><svg class="bd-side bd-in" viewBox="0 0 760 1000" preserveAspectRatio="xMinYMin slice" focusable="false"><rect class="t" x="40" y="40" width="300" height="152" rx="3"/><line class="t" x1="40" y1="70" x2="340" y2="70"/><text class="n" x="54" y="61">SGBSTDN</text><text x="54" y="92">sgbstdn_stst_code</text><text x="54" y="114">sgbstdn_styp_code</text><text x="54" y="136">sgbstdn_term_code_eff</text><text x="54" y="158">sgbstdn_majr_code_1</text><line class="f" x1="40" y1="164" x2="340" y2="164"/><text x="54" y="184">what is STST? STYP?</text><rect class="t" x="60" y="260" width="260" height="30" rx="3"/><text x="74" y="280">term_code_eff=202310  BIOL</text><rect class="t" x="60" y="300" width="260" height="30" rx="3"/><text x="74" y="320">term_code_eff=202420  NURS</text><rect class="t" x="60" y="340" width="260" height="30" rx="3"/><text x="74" y="360">term_code_eff=202610  NURS</text><text x="60" y="396">which row is current?</text><text class="q" x="48" y="470">SELECT s.spriden_id, a.spraddr_city</text><text class="q" x="48" y="500">FROM   spriden s</text><text class="q" x="48" y="530">LEFT JOIN spraddr a</text><text class="q" x="48" y="560">       ON a.spraddr_pidm = s.spriden_pidm</text><text class="q" x="48" y="590">WHERE  a.spraddr_atyp_code = \'MA\'</text><text class="q" x="48" y="620">-- 4,812 rows yesterday, 3,977 today?</text><text x="48" y="690">ORA-00942: table or view does not exist</text><text x="48" y="714">ORA-01489: result of string concatenation is too long</text><rect class="t" x="40" y="760" width="300" height="130" rx="3"/><line class="t" x1="40" y1="790" x2="340" y2="790"/><text class="n" x="54" y="781">PHRHIST</text><text x="54" y="812">phrhist_pidm</text><text x="54" y="834">phrhist_payno</text><text x="54" y="856">phrhist_disp</text><line class="f" x1="40" y1="862" x2="340" y2="862"/><text x="54" y="882">disp = \'42\'? \'70\'?</text><rect class="t" x="400" y="60" width="220" height="108" rx="3"/><line class="t" x1="400" y1="90" x2="620" y2="90"/><text class="n" x="414" y="81">STVRSTS</text><text x="414" y="112">RE  registered</text><text x="414" y="134">DD  dropped</text><text x="414" y="156">DW  withdrawn</text></svg><svg class="bd-side bd-out" viewBox="0 0 760 1000" preserveAspectRatio="xMaxYMin slice" focusable="false"><rect class="t" x="400" y="40" width="340" height="250" rx="8"/><text class="n" x="418" y="68">E1  The Phantom Inner Join</text><line class="f" x1="400" y1="80" x2="740" y2="80"/><circle class="t" cx="428" cy="100" r="9"/><text x="424" y="104">1</text><text x="446" y="104">The hook</text><circle class="t" cx="428" cy="125" r="9"/><text x="424" y="129">2</text><text x="446" y="129">The everyday analogy</text><circle class="t" cx="428" cy="150" r="9"/><text x="424" y="154">3</text><text x="446" y="154">What it really is</text><circle class="t" cx="428" cy="175" r="9"/><text x="424" y="179">4</text><text x="446" y="179">See it: the diagram</text><circle class="t" cx="428" cy="200" r="9"/><text x="424" y="204">5</text><text x="446" y="204">Show me the code</text><circle class="t" cx="428" cy="225" r="9"/><text x="424" y="229">6</text><text x="446" y="229">Where intuition fails</text><circle class="t" cx="428" cy="250" r="9"/><text x="424" y="254">7</text><text x="446" y="254">The one-sentence takeaway</text><circle class="s" cx="530" cy="390" r="64"/><circle class="t" cx="530" cy="390" r="64"/><circle class="t" cx="610" cy="390" r="64"/><text x="494" y="394">spriden</text><text x="616" y="394">spraddr</text><text x="452" y="482">keep every person, even with no address</text><text class="q" x="400" y="540">LEFT JOIN spraddr a</text><text class="q" x="400" y="570">       ON a.spraddr_pidm = s.spriden_pidm</text><text class="q" x="400" y="600">      AND a.spraddr_atyp_code = \'MA\'</text><path class="t" d="M402 636 L408 642 L420 628"/><text x="430" y="642">same rows every day</text><rect class="t" x="400" y="680" width="340" height="120" rx="8"/><text class="n" x="418" y="708">The takeaway</text><text x="418" y="736">A LEFT JOIN promises to keep the row;</text><text x="418" y="758">a WHERE on the right table breaks</text><text x="418" y="780">that promise in silence.</text><rect class="t" x="400" y="830" width="160" height="34" rx="17"/><text x="418" y="852">A  What is it</text><rect class="t" x="572" y="830" width="168" height="34" rx="17"/><text x="588" y="852">E  Intuition fails</text><rect class="t" x="400" y="876" width="160" height="34" rx="17"/><text x="418" y="898">B  The joins</text><rect class="t" x="572" y="876" width="168" height="34" rx="17"/><text x="588" y="898">F  Warehouse</text></svg></div>'


def css() -> str:
    t = THEME
    return f""":root{{
  --coral:{t['coral']}; --ink:{t['ink']}; --cream:{t['cream']};
  --amber:{t['amber']}; --coral-t:{t['coral_t']}; --amber-t:{t['amber_t']};
  --paper:{t['paper']}; --mute:{t['mute']}; --line:{t['line']};
}}
*{{box-sizing:border-box;margin:0;padding:0;}}
html{{scroll-behavior:smooth;}}
body{{background:var(--cream);color:var(--ink);
  font-family:"Segoe UI",system-ui,-apple-system,Helvetica,Arial,sans-serif;
  line-height:1.65;-webkit-font-smoothing:antialiased;}}
code,pre{{font-family:Consolas,Menlo,Monaco,"Courier New",monospace;}}
a{{color:inherit;}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 24px;}}

/* header */
.masthead{{text-align:center;padding:60px 24px 30px;}}
.mast-k{{font-size:12px;font-weight:700;letter-spacing:.16em;
  text-transform:uppercase;color:var(--coral);}}
.mast-t{{font-size:clamp(30px,5vw,46px);font-weight:800;
  letter-spacing:-.02em;margin:14px 0 10px;}}
.mast-s{{font-size:17px;color:var(--mute);max-width:620px;margin:0 auto;}}

/* catalog */
.search-wrap{{max-width:560px;margin:6px auto 18px;}}
#search{{width:100%;padding:13px 18px;border-radius:30px;
  border:1.5px solid var(--line);background:var(--paper);
  font-size:15px;font-family:inherit;color:var(--ink);outline:none;}}
#search:focus{{border-color:var(--coral);}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;
  margin-bottom:14px;}}
.chip{{padding:6px 14px;border-radius:20px;border:1.5px solid var(--line);
  background:var(--paper);color:var(--mute);font-size:12.5px;
  font-weight:600;font-family:inherit;cursor:pointer;transition:.15s;}}
.chip:hover{{border-color:var(--coral);color:var(--ink);}}
.chip.on{{background:var(--ink);border-color:var(--ink);color:#fff;}}
.count{{text-align:center;font-size:12.5px;color:var(--mute);
  margin-bottom:26px;}}
.track-group{{margin-bottom:40px;}}
.track-h{{display:flex;align-items:center;gap:12px;font-size:18px;
  font-weight:800;margin-bottom:16px;}}
.track-l{{display:inline-flex;align-items:center;justify-content:center;
  width:30px;height:30px;border-radius:9px;background:var(--coral);
  color:#fff;font-size:15px;}}
.grid{{display:grid;gap:18px;
  grid-template-columns:repeat(auto-fill,minmax(290px,1fr));}}
.start-band{{max-width:1100px;margin:0 auto 26px;}}
.start-h{{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
  color:var(--coral);text-align:center;margin-bottom:10px;}}
.doors{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;}}
.door{{display:flex;flex-direction:column;gap:4px;background:var(--paper);
  border:1.5px solid var(--line);border-radius:14px;padding:14px 16px;
  text-decoration:none;color:var(--ink);transition:.16s;}}
.door:hover{{transform:translateY(-2px);border-color:var(--coral);}}
.door-k{{font-size:12px;font-weight:800;color:var(--coral);}}
.door-t{{font-size:15.5px;font-weight:800;line-height:1.3;}}
.door-s{{font-size:13.5px;color:var(--mute);line-height:1.5;}}
.start-tool{{text-align:center;font-size:14px;color:var(--mute);margin-top:12px;}}
.start-tool a{{color:var(--coral);font-weight:700;}}
.card{{display:flex;flex-direction:column;background:var(--paper);
  border:1.5px solid var(--line);border-radius:14px;overflow:hidden;
  text-decoration:none;transition:.16s;}}
.card:hover{{transform:translateY(-3px);border-color:var(--coral);
  box-shadow:0 10px 26px -14px rgba(30,41,59,.35);}}
.thumb{{background:var(--cream);border-bottom:1.5px solid var(--line);
  padding:14px 14px 8px;}}
.thumb svg{{display:block;max-height:168px;}}
.thumb-empty{{height:120px;
  background:repeating-linear-gradient(45deg,var(--cream),
  var(--cream) 10px,var(--paper) 10px,var(--paper) 20px);}}
.card-body{{padding:14px 16px 16px;}}
.card-k{{font-size:11px;font-weight:700;letter-spacing:.05em;
  text-transform:uppercase;color:var(--coral);}}
.card-title{{font-size:16.5px;font-weight:800;line-height:1.3;
  margin:5px 0 7px;}}
.card-hook{{font-size:13.5px;color:var(--mute);line-height:1.55;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;
  overflow:hidden;}}
.tags{{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;}}
.tag{{font-size:10.5px;font-weight:600;padding:3px 9px;border-radius:11px;
  background:var(--cream);border:1px solid var(--line);color:var(--mute);}}
.no-hits{{display:none;text-align:center;color:var(--mute);
  padding:50px 0;font-size:15px;}}

/* article */
.article{{display:none;max-width:760px;margin:0 auto;
  padding:14px 24px 90px;}}
.article.on{{display:block;}}
.back{{display:inline-block;font-size:13px;font-weight:600;
  color:var(--mute);text-decoration:none;margin:8px 0 26px;}}
.back:hover{{color:var(--coral);}}
.a-kicker{{font-size:12.5px;font-weight:700;letter-spacing:.06em;
  text-transform:uppercase;color:var(--coral);}}
.a-title{{font-size:clamp(27px,4.4vw,38px);font-weight:800;
  letter-spacing:-.02em;line-height:1.18;margin:10px 0 14px;}}
.a-hook{{font-size:19px;color:var(--mute);line-height:1.5;}}
.a-meta{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;
  margin:20px 0 6px;padding-bottom:22px;border-bottom:1.5px solid var(--line);
  font-size:12.5px;color:var(--mute);}}
.dot{{display:inline-block;width:8px;height:8px;border-radius:50%;
  background:var(--line);margin-right:4px;}}
.dot.on{{background:var(--coral);}}
.m-sep{{width:1px;height:13px;background:var(--line);}}
.a-body{{margin-top:8px;}}
.beat{{margin-top:34px;}}
.beat-k{{font-size:12px;font-weight:700;letter-spacing:.07em;
  text-transform:uppercase;color:var(--coral);margin-bottom:10px;}}
.beat p{{margin:0 0 16px;font-size:16.5px;}}
.beat p code,.a-hook code{{background:var(--cream);border:1px solid var(--line);
  border-radius:5px;padding:.07em .36em;font-size:.86em;}}
.beat strong{{font-weight:700;}}
.beat h3{{font-size:18.5px;font-weight:700;margin:28px 0 10px;
  color:var(--ink);}}
.beat h4{{font-size:14px;font-weight:700;margin:22px 0 8px;
  color:var(--ink);text-transform:uppercase;letter-spacing:.05em;}}
.beat ul,.beat ol{{margin:0 0 16px;padding-left:1.5em;font-size:16.5px;
  line-height:1.55;}}
.beat li{{margin:0 0 7px;}}
.beat li > code{{background:var(--cream);border:1px solid var(--line);
  border-radius:5px;padding:.07em .36em;font-size:.86em;}}
.beat table.md-table{{width:100%;border-collapse:collapse;margin:20px 0;
  font-size:14.5px;border:1px solid var(--line);border-radius:10px;
  overflow:hidden;}}
.beat table.md-table th{{background:var(--cream);text-align:left;
  padding:11px 14px;font-weight:700;color:var(--ink);
  border-bottom:1.5px solid var(--line);font-size:13.5px;}}
.beat table.md-table td{{padding:10px 14px;vertical-align:top;
  border-top:1px solid var(--line);line-height:1.45;}}
.beat table.md-table tr:first-child td{{border-top:none;}}
.beat table.md-table td code,
.beat table.md-table th code{{background:var(--cream);
  border:1px solid var(--line);border-radius:5px;
  padding:.05em .3em;font-size:.86em;}}
.fig{{margin:24px 0;}}
.fig svg{{display:block;width:100%;height:auto;border-radius:14px;
  border:1.5px solid var(--line);}}
.fig img{{display:block;width:100%;border-radius:14px;
  border:1.5px solid var(--line);}}
figcaption{{font-size:13px;color:var(--mute);font-style:italic;
  text-align:center;margin-top:9px;}}
.fig-ph .ph{{border:1.6px dashed var(--coral);border-radius:14px;
  background:var(--paper);padding:34px 24px;text-align:center;}}
.ph-k{{font-size:11px;font-weight:700;letter-spacing:.1em;
  text-transform:uppercase;color:var(--coral);}}
.ph p{{font-size:15px;margin:8px 0 0;}}
.ph-note{{display:block;font-size:11.5px;color:var(--mute);margin-top:6px;}}
pre.code{{background:var(--ink);color:#e8edf4;border-radius:12px;
  padding:18px 20px;overflow-x:auto;margin:18px 0;font-size:13.5px;
  line-height:1.7;}}
pre.code code{{background:none;border:none;padding:0;color:inherit;}}
.beat.takeaway{{background:var(--coral-t);border:1.5px solid var(--coral);
  border-radius:16px;padding:22px 26px;margin-top:38px;}}
.beat.takeaway .beat-k{{margin-bottom:6px;}}
.beat.takeaway p{{font-size:19px;font-weight:600;margin:0;line-height:1.5;}}
.xref{{color:var(--coral);font-weight:600;text-decoration:none;
  border-bottom:1.5px solid var(--coral-t);}}
.xref:hover{{border-bottom-color:var(--coral);}}
.xref-soon{{font-weight:600;color:var(--mute);
  border-bottom:1.5px dotted var(--line);cursor:help;}}
.related{{margin-top:40px;padding-top:22px;
  border-top:1.5px solid var(--line);}}
.related-k{{font-size:12px;font-weight:700;letter-spacing:.07em;
  text-transform:uppercase;color:var(--mute);margin-bottom:10px;}}
.rel{{display:inline-block;font-size:14px;font-weight:600;color:var(--coral);
  text-decoration:none;background:var(--coral-t);border-radius:8px;
  padding:6px 12px;margin:0 8px 8px 0;}}

/* share bar: network links + copy link (same look as the Windmill wiki) */
.share{{display:flex;align-items:center;flex-wrap:wrap;gap:9px;
  margin:34px 0 0;padding:20px 0 2px;border-top:1.5px solid var(--line);}}
.share-label{{font-size:11px;font-weight:800;letter-spacing:.7px;
  text-transform:uppercase;color:var(--mute);margin-right:4px;}}
.share-btn{{display:inline-flex;align-items:center;justify-content:center;
  width:38px;height:38px;border-radius:11px;color:var(--ink);
  background:var(--cream);border:1px solid var(--line);cursor:pointer;
  text-decoration:none;transition:.15s;}}
.share-btn:hover{{background:var(--coral);color:#fff;border-color:var(--coral);
  transform:translateY(-2px);}}
.share-copy{{display:inline-flex;align-items:center;gap:7px;margin-left:auto;
  padding:9px 16px;border:1px solid var(--line);border-radius:11px;
  background:var(--paper);color:var(--ink);font-family:inherit;
  font-size:13px;font-weight:700;cursor:pointer;transition:.15s;}}
.share-copy:hover{{background:var(--coral);color:#fff;border-color:var(--coral);}}
.wiki-toast{{position:fixed;left:50%;bottom:26px;
  transform:translateX(-50%) translateY(18px);background:var(--ink);
  color:#fff;padding:11px 22px;border-radius:999px;font-family:inherit;
  font-size:13px;font-weight:700;
  box-shadow:0 14px 34px -10px rgba(30,41,59,.5);opacity:0;
  pointer-events:none;transition:.2s;z-index:9999;}}
.wiki-toast.show{{opacity:1;transform:translateX(-50%) translateY(0);}}
@media(max-width:560px){{
  .share-copy{{margin-left:0;width:100%;justify-content:center;}}
}}

/* guide-mode: numbered playbook in catalog + prev/next in article */
.track-tag{{font-size:10.5px;font-weight:700;letter-spacing:.08em;
  text-transform:uppercase;color:var(--coral);background:var(--coral-t);
  border-radius:8px;padding:3px 9px;margin-left:8px;
  vertical-align:middle;}}
.steps{{list-style:none;margin:0;padding:0;display:flex;
  flex-direction:column;gap:12px;}}
.step-li{{margin:0;padding:0;list-style:none;}}
.step{{display:flex;align-items:flex-start;gap:18px;
  background:var(--paper);border:1.5px solid var(--line);border-radius:14px;
  padding:18px 22px;text-decoration:none;color:inherit;transition:.16s;}}
.step:hover{{transform:translateY(-2px);border-color:var(--coral);
  box-shadow:0 8px 22px -16px rgba(30,41,59,.35);}}
.step-num{{flex:0 0 44px;height:44px;border-radius:12px;
  background:var(--ink);color:#fff;font-size:18px;font-weight:800;
  display:inline-flex;align-items:center;justify-content:center;}}
.step-body{{display:flex;flex-direction:column;gap:5px;flex:1;}}
.step-kicker{{font-size:11px;font-weight:700;letter-spacing:.07em;
  text-transform:uppercase;color:var(--coral);}}
.step-title{{font-size:17px;font-weight:800;line-height:1.3;color:var(--ink);}}
.step-hook{{font-size:13.5px;color:var(--mute);line-height:1.55;}}
.step .tags{{margin-top:4px;}}

.step-nav{{display:grid;grid-template-columns:1fr 1fr;gap:12px;
  margin-top:46px;padding-top:24px;border-top:1.5px solid var(--line);}}
.step-prev,.step-next{{display:flex;flex-direction:column;gap:4px;
  background:var(--paper);border:1.5px solid var(--line);border-radius:12px;
  padding:14px 18px;text-decoration:none;color:inherit;transition:.16s;
  min-height:64px;}}
.step-prev:hover,.step-next:hover{{border-color:var(--coral);}}
.step-next{{text-align:right;align-items:flex-end;}}
.step-edge{{visibility:hidden;}}
.step-arrow{{font-size:14px;color:var(--coral);font-weight:800;}}
.step-cap{{font-size:11px;font-weight:700;letter-spacing:.07em;
  text-transform:uppercase;color:var(--mute);}}
.step-ttl{{font-size:14.5px;font-weight:700;color:var(--ink);line-height:1.35;}}

/* footer */
.foot{{text-align:center;font-size:12px;color:var(--mute);
  padding:34px 24px 50px;border-top:1.5px solid var(--line);
  margin-top:20px;}}
@media(max-width:560px){{
  .masthead{{padding:40px 18px 22px;}}
  .grid{{grid-template-columns:1fr;}}
}}

/* zoom-on-click for figures */
.fig.zoomable{{cursor:zoom-in;}}
.fig.zoomable svg,.fig.zoomable img{{transition:transform .12s ease-out;
  pointer-events:none;}}
.fig.zoomable figcaption{{pointer-events:auto;}}
.fig.zoomable:hover svg,.fig.zoomable:hover img{{transform:scale(1.005);}}
.zoom-modal{{position:fixed;top:0;right:0;bottom:0;left:0;
  background:rgba(15,23,42,.94);display:none;z-index:9999;
  align-items:center;justify-content:center;padding:24px;
  cursor:zoom-out;}}
.zoom-modal.on{{display:flex;}}
.zoom-modal-wrap{{width:min(96vw,1400px);max-height:94vh;
  display:flex;flex-direction:column;align-items:center;
  cursor:default;}}
.zoom-modal-content{{background:var(--paper);border-radius:12px;
  padding:24px;box-shadow:0 20px 60px rgba(0,0,0,.5);
  overflow:auto;width:100%;max-height:82vh;
  display:flex;align-items:center;justify-content:center;}}
.zoom-modal-content svg{{width:100%;height:auto;max-height:78vh;
  display:block;}}
/* rasters: never upscale past native pixels (preserves sharpness).
   The image shows at its natural width up to the modal width, then
   downscales gracefully for very large originals. */
.zoom-modal-content img{{max-width:100%;width:auto;height:auto;
  max-height:78vh;display:block;margin:0 auto;}}
.zoom-modal-cap{{margin-top:12px;font-size:14px;color:#e5e7eb;
  font-style:italic;text-align:center;padding:0 16px;
  line-height:1.5;}}
.zoom-modal-close{{position:fixed;top:14px;right:20px;
  background:rgba(0,0,0,.4);border:0;color:#fff;font-size:32px;
  cursor:pointer;line-height:1;padding:4px 14px 8px;
  font-family:inherit;border-radius:50%;width:46px;height:46px;
  display:flex;align-items:center;justify-content:center;}}
.zoom-modal-close:hover{{background:var(--coral);}}
@media(max-width:560px){{
  .zoom-modal{{padding:8px;}}
  .zoom-modal-content{{padding:12px;}}
}}

/* ---- search: "in space" cosmic feel ---- */
/* home backdrop (same technique as the BSS home) */
body{{isolation:isolate;}}
.home-backdrop{{--bd-in:color-mix(in srgb,var(--amber) 10%,var(--cream));
  --bd-out:color-mix(in srgb,var(--coral) 8%,var(--cream));
  --bd-grid:color-mix(in srgb,var(--line) 70%,transparent);
  position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none;
  background-image:linear-gradient(var(--bd-grid) 1px,transparent 1px),
    linear-gradient(90deg,var(--bd-grid) 1px,transparent 1px);
  background-size:40px 40px;background-position:center top;
  opacity:0;visibility:hidden;transition:opacity .4s ease,visibility 0s linear .4s;}}
body.on-home .home-backdrop{{opacity:1;visibility:visible;transition:opacity .4s ease;}}
body.on-home.searching .home-backdrop{{opacity:0;}}
.home-backdrop::before,.home-backdrop::after{{content:"";position:absolute;
  inset-block:0;width:50%;}}
.home-backdrop::before{{left:0;background:linear-gradient(90deg,var(--bd-in),transparent 92%);}}
.home-backdrop::after{{right:0;background:linear-gradient(270deg,var(--bd-out),transparent 92%);}}
.bd-side{{position:absolute;top:0;height:100%;width:50%;z-index:1;}}
.bd-in{{left:0;color:#b45309;
  -webkit-mask-image:linear-gradient(90deg,#000 0,#000 26%,rgba(0,0,0,.3) 38%,rgba(0,0,0,.12) 62%,transparent 92%);
  mask-image:linear-gradient(90deg,#000 0,#000 26%,rgba(0,0,0,.3) 38%,rgba(0,0,0,.12) 62%,transparent 92%);}}
.bd-out{{right:0;color:var(--coral);
  -webkit-mask-image:linear-gradient(270deg,#000 0,#000 26%,rgba(0,0,0,.3) 38%,rgba(0,0,0,.12) 62%,transparent 92%);
  mask-image:linear-gradient(270deg,#000 0,#000 26%,rgba(0,0,0,.3) 38%,rgba(0,0,0,.12) 62%,transparent 92%);}}
.bd-side *{{vector-effect:non-scaling-stroke;}}
.bd-side .t{{fill:none;stroke:currentColor;stroke-width:1.1;opacity:.22;}}
.bd-side .f{{fill:none;stroke:currentColor;stroke-width:.8;opacity:.16;}}
.bd-side .s{{fill:currentColor;opacity:.1;}}
.bd-side text{{fill:currentColor;font-family:Consolas,Menlo,monospace;font-size:12px;
  opacity:.26;white-space:pre;font-variant-ligatures:none;}}
.bd-side text.n{{font-weight:700;opacity:.36;}}
.bd-side text.q{{font-size:13px;opacity:.28;}}
@media(max-width:900px){{.bd-side{{opacity:.5;}}.bd-side text.q{{display:none;}}}}
@media print{{.home-backdrop{{display:none!important;}}}}

.starfield{{position:fixed;inset:0;pointer-events:none;z-index:0;
  opacity:0;transition:opacity .55s ease;
  background-image:
    radial-gradient(1.5px 1.5px at 12% 18%, var(--coral) 0%, transparent 100%),
    radial-gradient(1px 1px at 28% 62%, var(--amber) 0%, transparent 100%),
    radial-gradient(1.5px 1.5px at 47% 28%, var(--coral) 0%, transparent 100%),
    radial-gradient(1px 1px at 62% 84%, var(--amber) 0%, transparent 100%),
    radial-gradient(2px 2px at 78% 14%, var(--coral) 0%, transparent 100%),
    radial-gradient(1px 1px at 88% 56%, var(--amber) 0%, transparent 100%),
    radial-gradient(1.5px 1.5px at 18% 88%, var(--amber) 0%, transparent 100%),
    radial-gradient(1px 1px at 41% 71%, var(--coral) 0%, transparent 100%),
    radial-gradient(1.5px 1.5px at 73% 44%, var(--amber) 0%, transparent 100%),
    radial-gradient(1px 1px at 6% 51%, var(--coral) 0%, transparent 100%);
  background-size: 100% 100%;
  animation: twinkle 7s ease-in-out infinite;}}
@keyframes twinkle{{
  0%, 100% {{ opacity: 0.18; }}
  50% {{ opacity: 0.42; }}
}}
body.searching .starfield{{opacity:1;}}
body.searching{{background:
  radial-gradient(ellipse at center,
    var(--cream) 0%, #f3e9d4 75%, #e6d8b5 100%);}}
body.searching #browse{{opacity:0.18;pointer-events:none;
  filter:saturate(0.4);transition:opacity .3s, filter .3s;}}

.search-wrap{{max-width:640px;margin:6px auto 10px;
  position:relative;z-index:10;}}
#search{{width:100%;padding:16px 48px 16px 22px;border-radius:30px;
  border:1.5px solid var(--line);background:var(--paper);
  font-size:16px;font-family:inherit;color:var(--ink);outline:none;
  transition:box-shadow .25s, border-color .25s;}}
#search:focus{{border-color:var(--coral);
  box-shadow:0 0 0 4px rgba(230,74,122,.12),
             0 0 36px rgba(230,74,122,.18);}}
body.searching #search:focus{{
  box-shadow:0 0 0 4px rgba(230,74,122,.22),
             0 0 60px rgba(230,74,122,.40),
             0 0 120px rgba(245,158,11,.20);}}
#search-clear{{position:absolute;right:14px;top:50%;
  transform:translateY(-50%);background:var(--ink);border:0;
  color:#fff;width:26px;height:26px;border-radius:50%;
  cursor:pointer;font-size:16px;line-height:1;display:flex;
  align-items:center;justify-content:center;padding:0;
  font-family:inherit;transition:background .15s;}}
#search-clear:hover{{background:var(--coral);}}
.kbd-hint{{text-align:center;font-size:11.5px;color:var(--mute);
  margin:0 auto 22px;letter-spacing:.02em;}}
.kbd-hint code{{background:var(--cream);padding:1px 6px;
  border-radius:4px;border:1px solid var(--line);font-size:11px;
  font-family:Consolas,Menlo,monospace;color:var(--ink);}}

#search-results{{max-width:880px;margin:0 auto 60px;
  position:relative;z-index:5;}}
.sr-head{{padding:14px 18px;color:var(--mute);font-size:14px;
  border-bottom:1px solid var(--line);
  display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;}}
.sr-head b{{color:var(--coral);font-weight:800;font-size:18px;}}
.sr-also{{font-style:italic;font-size:12.5px;}}
.sr-also em{{color:var(--ink);font-style:normal;font-weight:600;
  background:var(--coral-t);padding:1px 5px;border-radius:3px;
  margin:0 2px;}}
.sr-empty{{padding:36px 18px;text-align:center;color:var(--mute);
  font-style:italic;}}
.sr-row{{display:flex;align-items:stretch;gap:18px;
  padding:20px 16px;border-bottom:1px solid var(--line);
  cursor:pointer;transition:background .15s, transform .15s,
  box-shadow .15s;background:transparent;
  outline:none;text-decoration:none;color:inherit;}}
.sr-row:hover, .sr-row:focus{{background:rgba(230,74,122,.05);
  transform:translateX(3px);
  box-shadow:0 0 0 1px rgba(230,74,122,.18),
             0 4px 22px rgba(230,74,122,.10);
  border-radius:8px;}}
.sr-main{{flex:1;min-width:0;}}
.sr-track{{font-size:11.5px;letter-spacing:.08em;
  text-transform:uppercase;color:var(--coral);font-weight:700;
  margin-bottom:4px;}}
.sr-main h3{{margin:2px 0 6px;font-size:18px;font-weight:800;
  color:var(--ink);line-height:1.3;}}
.sr-snippet{{color:var(--mute);font-size:14px;line-height:1.55;
  word-break:break-word;}}
.sr-snippet mark{{background:var(--coral-t);color:var(--ink);
  padding:1px 3px;border-radius:2px;font-weight:600;}}
.sr-rel{{width:7px;background:var(--line);border-radius:4px;
  position:relative;align-self:stretch;min-height:60px;
  overflow:hidden;}}
.sr-rel span{{position:absolute;bottom:0;left:0;right:0;
  background:linear-gradient(to top, var(--coral) 0%,
                                       var(--amber) 100%);
  border-radius:4px;box-shadow:0 0 12px rgba(230,74,122,.35);}}
.sr-rank{{flex:0 0 32px;font-size:12px;color:var(--mute);
  font-weight:700;text-align:right;padding-top:24px;
  font-family:Consolas,Menlo,monospace;}}

@media(max-width:560px){{
  #search-results{{padding:0 8px;}}
  .sr-row{{padding:14px 8px;gap:12px;}}
  .sr-rank{{display:none;}}
}}
"""


def javascript() -> str:
    return """
(function(){
  // both concept cards and guide-step items are filterable
  var items = Array.prototype.slice.call(
      document.querySelectorAll('.card, .step'));
  var groups = Array.prototype.slice.call(
      document.querySelectorAll('.track-group'));
  var articles = Array.prototype.slice.call(
      document.querySelectorAll('.article'));
  var catalog = document.getElementById('catalog');
  var browse = document.getElementById('browse');
  var resultsBox = document.getElementById('search-results');
  var search = document.getElementById('search');
  var clearBtn = document.getElementById('search-clear');
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var noHits = document.getElementById('no-hits');
  var countEl = document.getElementById('count');
  var track = 'all';

  function setItemDisplay(it, vis){
    var li = it.parentElement && it.parentElement.tagName === 'LI'
        ? it.parentElement : it;
    li.style.display = vis ? '' : 'none';
  }

  // ---- chip filter: works only in browse mode (no active search) ----
  function applyBrowseFilter(){
    var shown = 0;
    items.forEach(function(c){
      var okT = track === 'all' || c.getAttribute('data-track') === track;
      setItemDisplay(c, okT);
      if(okT) shown++;
    });
    groups.forEach(function(g){
      var any = g.querySelectorAll('.card, .step');
      var v = false;
      Array.prototype.slice.call(any).forEach(function(c){
        var li = c.parentElement && c.parentElement.tagName === 'LI'
            ? c.parentElement : c;
        if(li.style.display !== 'none') v = true;
      });
      g.style.display = v ? '' : 'none';
    });
    if(noHits) noHits.style.display = shown ? 'none' : 'block';
    if(countEl) countEl.textContent =
      shown + (shown === 1 ? ' article' : ' articles');
  }
  chips.forEach(function(ch){
    ch.addEventListener('click', function(){
      chips.forEach(function(x){ x.classList.remove('on'); });
      ch.classList.add('on');
      track = ch.getAttribute('data-track');
      applyBrowseFilter();
    });
  });

  // ---- BM25 search: typing replaces browse with ranked results ----
  var SW = new Set((window.SEARCH && SEARCH.stopwords) || []);
  function sStem(w){
    if(w.length<=3) return w;
    if(w.length>5 && w.slice(-4)==='tion') return w.slice(0,-3);
    if(w.length>5 && w.slice(-4)==='sion') return w.slice(0,-3);
    if(w.length>5 && w.slice(-4)==='ment') return w.slice(0,-4);
    if(w.length>5 && w.slice(-4)==='ness') return w.slice(0,-4);
    if(w.length>5 && w.slice(-3)==='ing') return w.slice(0,-3);
    if(w.length>4 && w.slice(-2)==='ed') return w.slice(0,-2);
    if(w.length>4 && w.slice(-2)==='ly') return w.slice(0,-2);
    if(w.length>4 && w.slice(-2)==='er') return w.slice(0,-2);
    if(w.length>4 && w.slice(-2)==='es') return w.slice(0,-2);
    if(w.length>3 && w.slice(-1)==='s' && w.slice(-2)!=='ss')
      return w.slice(0,-1);
    return w;
  }
  function sRaw(text){
    return ((text||'').toLowerCase().match(/[a-z0-9]+/g)||[])
      .filter(function(t){ return t.length>=2 && !SW.has(t); });
  }
  function sTrigrams(w){
    if(w.length<3) return [w];
    var p='$$'+w+'$$', r=[];
    for(var i=0;i<p.length-2;i++) r.push(p.slice(i,i+3));
    return r;
  }
  function sFuzzy(tok){
    var tg=sTrigrams(tok), hit={};
    tg.forEach(function(g){
      (SEARCH.trigrams[g]||[]).forEach(function(t){
        hit[t]=(hit[t]||0)+1;
      });
    });
    var out=[];
    Object.keys(hit).forEach(function(t){
      var ov=hit[t]/Math.max(tg.length, sTrigrams(t).length);
      if(ov>=0.55) out.push([t,ov]);
    });
    out.sort(function(a,b){ return b[1]-a[1]; });
    return out.slice(0,3).map(function(x){ return x[0]; });
  }
  function runSearch(q){
    var raw=sRaw(q);
    if(!raw.length) return null;
    var terms=[], expansions=[];
    raw.forEach(function(r){
      terms.push([sStem(r),1.0]);
      ((SEARCH.synonyms[r])||[]).forEach(function(s){
        terms.push([sStem(s),0.5]);
        expansions.push(s);
      });
    });
    raw.forEach(function(r){
      var st=sStem(r);
      if(!SEARCH.index[st]) sFuzzy(st).forEach(function(c){
        terms.push([c,0.4]);
      });
    });
    var scores={};
    terms.forEach(function(tw){
      var post=SEARCH.index[tw[0]];
      if(post) post.forEach(function(p){
        scores[p[0]]=(scores[p[0]]||0)+p[1]*tw[1];
      });
    });
    var qstems=raw.map(sStem);
    Object.keys(scores).forEach(function(id){
      var strong=SEARCH.docs[id].strong, n=0;
      qstems.forEach(function(s){ if(strong.indexOf(s)>=0) n++; });
      scores[id] += n*1.7;
    });
    var results=Object.keys(scores).map(function(id){
      return { doc: SEARCH.docs[id], score: scores[id] };
    }).sort(function(a,b){ return b.score-a.score; });
    var seen={}, exp=[];
    expansions.forEach(function(e){
      if(!seen[e]){ seen[e]=1; exp.push(e); }
    });
    return { results: results, expansions: exp, raw: raw };
  }
  function escapeHtml(s){
    return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  function sHighlight(text, raw){
    var safe=escapeHtml(text);
    raw.forEach(function(r){
      if(r.length<2) return;
      var re=new RegExp('('+r.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')
        +'[a-z0-9]*)','ig');
      safe=safe.replace(re,'<mark>$1</mark>');
    });
    return safe;
  }
  function sSnippet(slug, raw){
    var el=document.getElementById('article-'+slug);
    var src=el ? (el.querySelector('.a-body') || el.querySelector('.a-hook') || el) : null;
    var txt=src ? src.textContent.replace(/\\s+/g,' ').trim() : '';
    if(!txt) return null;
    var low=txt.toLowerCase(), pos=-1;
    raw.forEach(function(r){
      var i=low.indexOf(r);
      if(i>=0 && (pos<0 || i<pos)) pos=i;
    });
    if(pos<0) return null;
    var a=txt.lastIndexOf(' ', Math.max(0,pos-60));
    a=(a<0)?0:a+1;
    var z=txt.indexOf(' ', pos+130);
    if(z<0) z=txt.length;
    return (a>0?'… ':'') + sHighlight(txt.slice(a,z), raw)
      + (z<txt.length?' …':'');
  }
  function renderSearch(){
    if(!search || !resultsBox || !browse) return;
    var q=search.value;
    var on=q.trim().length>0;
    if(clearBtn) clearBtn.hidden=!on;
    if(!on){
      resultsBox.hidden=true;
      resultsBox.innerHTML='';
      browse.style.display='';
      document.body.classList.remove('searching');
      return;
    }
    browse.style.display='none';
    resultsBox.hidden=false;
    document.body.classList.add('searching');
    var r=runSearch(q);
    if(!r || !r.results.length){
      resultsBox.innerHTML='<div class="sr-head"><b>0</b> concepts for &ldquo;'
        + escapeHtml(q) + '&rdquo;</div>'
        + '<div class="sr-empty">Nothing matched. Try: pidm, effective dating, '
        + 'phantom join, listagg, accumulating, datablock, windmill, watermark…'
        + '</div>';
      return;
    }
    var html='<div class="sr-head"><b>'+r.results.length+'</b> concept'
      + (r.results.length===1?'':'s') + ' for &ldquo;'
      + escapeHtml(q) + '&rdquo;';
    if(r.expansions.length){
      html += '<span class="sr-also">also searched <em>'
        + r.expansions.slice(0,6).map(escapeHtml).join('</em>, <em>')
        + '</em></span>';
    }
    html += '</div>';
    var max=r.results[0].score||1;
    r.results.forEach(function(it, idx){
      var d=it.doc;
      var sn=sSnippet(d.slug, r.raw) || escapeHtml(d.hook);
      var rel=Math.max(12, Math.round(100*it.score/max));
      html += '<a class="sr-row" data-slug="' + escapeHtml(d.slug)
        + '" href="#/' + escapeHtml(d.slug) + '" tabindex="0">'
        + '<div class="sr-rank">'+(idx+1)+'</div>'
        + '<div class="sr-main">'
        + '<div class="sr-track">Track ' + escapeHtml(d.track)
        + ' &middot; ' + escapeHtml(d.track_name) + '</div>'
        + '<h3>' + escapeHtml(d.title) + '</h3>'
        + '<p class="sr-snippet">' + sn + '</p>'
        + '</div>'
        + '<div class="sr-rel"><span style="height:' + rel + '%"></span></div>'
        + '</a>';
    });
    resultsBox.innerHTML=html;
  }
  if(search) search.addEventListener('input', renderSearch);
  if(clearBtn) clearBtn.addEventListener('click', function(){
    search.value='';
    renderSearch();
    search.focus();
  });
  // global keyboard: '/' focuses search; ESC clears+blurs when focused
  document.addEventListener('keydown', function(e){
    var zoomOpen = document.getElementById('zoom-modal')
      && document.getElementById('zoom-modal').classList.contains('on');
    if(e.key === '/' && document.activeElement !== search && !zoomOpen){
      var tag = (document.activeElement && document.activeElement.tagName)||'';
      if(tag !== 'INPUT' && tag !== 'TEXTAREA'){
        e.preventDefault();
        if(search) search.focus();
      }
    }
    if(e.key === 'Escape' && document.activeElement === search){
      search.value='';
      renderSearch();
      search.blur();
    }
  });
  // arrow-key navigation through results
  if(search) search.addEventListener('keydown', function(e){
    if(e.key !== 'ArrowDown') return;
    var f = resultsBox && resultsBox.querySelector('.sr-row');
    if(f){ e.preventDefault(); f.focus(); }
  });
  if(resultsBox) resultsBox.addEventListener('keydown', function(e){
    if(e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    var rows = Array.prototype.slice.call(
      resultsBox.querySelectorAll('.sr-row'));
    var cur = rows.indexOf(document.activeElement);
    e.preventDefault();
    var next = e.key === 'ArrowDown'
      ? Math.min(cur+1, rows.length-1)
      : Math.max(cur-1, 0);
    if(rows[next]) rows[next].focus();
  });

  function route(){
    var h = location.hash.replace(/^#\\/?/, '');
    var target = null;
    if(h){
      target = document.getElementById('article-' + h);
    }
    articles.forEach(function(a){ a.classList.remove('on'); });
    document.body.classList.toggle('on-home', !target);
    if(target){
      catalog.style.display = 'none';
      target.classList.add('on');
      window.scrollTo(0, 0);
    } else {
      catalog.style.display = '';
      window.scrollTo(0, 0);
    }
  }
  window.addEventListener('hashchange', route);
  route();

  // zoom-on-click for figures: clone svg/img into modal, ESC or click outside to close
  var modal = document.getElementById('zoom-modal');
  var modalContent = modal && modal.querySelector('.zoom-modal-content');
  var modalCap = modal && modal.querySelector('.zoom-modal-cap');
  function closeZoom(){
    if(!modal) return;
    modal.classList.remove('on');
    modalContent.innerHTML = '';
    modalCap.textContent = '';
  }
  if(modal){
    modal.addEventListener('click', function(e){
      if(e.target === modal ||
         e.target.classList.contains('zoom-modal-close') ||
         e.target.classList.contains('zoom-modal-wrap')){
        closeZoom();
      }
    });
    document.addEventListener('keydown', function(e){
      if(e.key === 'Escape' && modal.classList.contains('on')) closeZoom();
    });
  }
  Array.prototype.slice.call(document.querySelectorAll('.fig.zoomable'))
    .forEach(function(f){
      f.addEventListener('click', function(e){
        // ignore clicks on figcaption (text selection)
        if(e.target.tagName === 'FIGCAPTION' ||
           e.target.closest && e.target.closest('figcaption')) return;
        var src = f.querySelector('svg, img');
        if(!src || !modal) return;
        // use outerHTML to avoid SVG-cloning edge cases in some browsers
        modalContent.innerHTML = src.outerHTML;
        var cap = f.querySelector('figcaption');
        modalCap.textContent = cap ? cap.textContent : '';
        modal.classList.add('on');
        // prevent body scroll behind modal
        document.body.style.overflow = 'hidden';
      });
    });
  // restore body scroll on close
  var origCloseZoom = closeZoom;
  closeZoom = function(){
    origCloseZoom();
    document.body.style.overflow = '';
  };

  // share bar: each article links to its own #/slug on the public site
  function wikiToast(msg){
    var t = document.querySelector('.wiki-toast');
    if(!t){ t = document.createElement('div'); t.className = 'wiki-toast';
      document.body.appendChild(t); }
    t.textContent = msg; void t.offsetWidth; t.classList.add('show');
    clearTimeout(wikiToast._t);
    wikiToast._t = setTimeout(function(){ t.classList.remove('show'); }, 2100);
  }
  function shareBase(){
    return (window.WIKI_CANONICAL || (location.origin + location.pathname))
      .replace(/#.*$/, '');
  }
  function copyText(text){
    if(navigator.clipboard && navigator.clipboard.writeText)
      return navigator.clipboard.writeText(text);
    return new Promise(function(res, rej){
      try{
        var ta = document.createElement('textarea'); ta.value = text;
        ta.style.position = 'fixed'; ta.style.opacity = '0';
        document.body.appendChild(ta); ta.focus(); ta.select();
        var ok = document.execCommand('copy'); document.body.removeChild(ta);
        if(ok){ res(); } else { rej(); }
      }catch(e){ rej(); }
    });
  }
  Array.prototype.slice.call(document.querySelectorAll('.share'))
    .forEach(function(bar){
      var url = shareBase() + '#/' + bar.dataset.slug;
      var u = encodeURIComponent(url);
      var t = encodeURIComponent((bar.dataset.title || '') + ' | '
        + (window.WIKI_SUFFIX || ''));
      var hrefs = {
        x: 'https://twitter.com/intent/tweet?url=' + u + '&text=' + t,
        linkedin: 'https://www.linkedin.com/sharing/share-offsite/?url=' + u,
        reddit: 'https://www.reddit.com/submit?url=' + u + '&title=' + t,
        hn: 'https://news.ycombinator.com/submitlink?u=' + u + '&t=' + t,
        email: 'mailto:?subject=' + t + '&body=' + u
      };
      Array.prototype.slice.call(bar.querySelectorAll('.share-btn'))
        .forEach(function(a){ a.href = hrefs[a.dataset.net] || '#'; });
      var cp = bar.querySelector('.share-copy');
      if(cp) cp.addEventListener('click', function(){
        copyText(url).then(
          function(){ wikiToast('Link copied to clipboard'); },
          function(){ wikiToast('Could not copy: select the address bar'); });
      });
    });
})();
"""


def build_page(articles: list[dict], search_index: dict) -> str:
    catalog = render_catalog(articles)
    article_views = "".join(render_article(a, articles) for a in articles)
    search_json = json.dumps(search_index, separators=(",", ":"),
                             ensure_ascii=False)
    favicon = ("data:image/svg+xml;base64,"
               + base64.b64encode(_FAVICON_SVG.encode()).decode())
    canonical_json = json.dumps(CANONICAL_BASE)
    suffix_json = json.dumps(SHARE_SUFFIX)
    og_url = (f'\n<meta property="og:url" content="{CANONICAL_BASE}">'
              f'\n<link rel="canonical" href="{CANONICAL_BASE}">'
              if CANONICAL_BASE else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_TITLE}</title>
<meta name="description" content="{SITE_TAGLINE}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_KICKER}">
<meta property="og:title" content="{SITE_TITLE}">
<meta property="og:description" content="{SITE_TAGLINE}">{og_url}
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{SITE_TITLE}">
<meta name="twitter:description" content="{SITE_TAGLINE}">
<link rel="icon" href="{favicon}">
<style>{css()}</style>
</head>
<body>
{HOME_BACKDROP}
<div class="starfield" aria-hidden="true"></div>
<header class="masthead">
  <div class="mast-k">{SITE_KICKER}</div>
  <h1 class="mast-t">{SITE_TITLE}</h1>
  <p class="mast-s">{SITE_TAGLINE}</p>
</header>
<main class="wrap">
{catalog}
{article_views}
</main>
<footer class="foot">{SITE_FOOTER}</footer>
<div class="zoom-modal" id="zoom-modal" aria-hidden="true">
  <button class="zoom-modal-close" type="button" aria-label="Close">&times;</button>
  <div class="zoom-modal-wrap">
    <div class="zoom-modal-content"></div>
    <div class="zoom-modal-cap"></div>
  </div>
</div>
<script>window.SEARCH={search_json};window.WIKI_CANONICAL={canonical_json};window.WIKI_SUFFIX={suffix_json};</script>
<script>{javascript()}</script>
</body>
</html>
"""


# ===========================================================================
# MAIN
# ===========================================================================
def main() -> None:
    print("Banner & Argos Feynman Wiki - build")
    print("-" * 52)
    if not CONCEPTS.exists():
        sys.exit(f"  no concepts folder at {CONCEPTS}")

    files = sorted(p for p in CONCEPTS.glob("*.md")
                   if not p.name.startswith("_"))
    if not files:
        sys.exit("  no articles found in data/concepts/")

    #  Only finished articles are published. Drafts stay in data/concepts/ and show with --drafts.
    include_drafts = "--drafts" in sys.argv
    articles = []
    for path in files:
        meta = parse_article(path)
        if meta.get("status") != "written" and not include_drafts:
            print(f"  skipped {path.name}  ({meta.get('status', '?')}, not published)")
            continue
        articles.append(meta)
        TITLES[meta["slug"]] = meta.get("title", meta["slug"])
        print(f"  parsed {path.name}  ({meta.get('status', '?')})")

    #  --out PATH writes a preview elsewhere (a --drafts build must never land in docs/, which is what gets uploaded)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else DOCS / "index.html"
    if include_drafts and out.resolve() == (DOCS / "index.html").resolve():
        sys.exit("  --drafts needs --out PATH: docs/index.html is the published page")
    out.parent.mkdir(parents=True, exist_ok=True)
    search_index = build_search_index(articles)
    out.write_text(build_page(articles, search_index), encoding="utf-8")

    kb = out.stat().st_size / 1024
    print("-" * 52)
    print(f"  {len(articles)} article(s) -> {out.as_posix()}"
          f"  ({kb:.0f} KB)")


if __name__ == "__main__":
    main()

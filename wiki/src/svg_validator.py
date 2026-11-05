"""Mechanical validator for SVG figures.

Scans every SVG under assets/concepts/ and flags figures with:
  - Text elements OUTSIDE the viewBox (clipped by canvas)
  - Text-on-text bounding-box overlaps
  - Empty <text> elements (probably a bug)
  - Suspicious near-edge labels (within 4px of canvas border)

Each check is a heuristic — false positives happen. Use the report
as a TRIAGE list, not a verdict. Pair with the contact sheet for
visual judgment.

Usage:
    python src/svg_validator.py
    python src/svg_validator.py --threshold 0.3  # report only obvious issues
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "concepts"
OUT = ROOT / "briefs" / "svg_validator_report.md"

NS = "{http://www.w3.org/2000/svg}"


@dataclass
class TextBox:
    text: str
    x: float
    y: float
    font_size: float
    anchor: str
    mono: bool
    width_est: float
    height_est: float

    @property
    def left(self) -> float:
        if self.anchor == "middle":
            return self.x - self.width_est / 2
        if self.anchor == "end":
            return self.x - self.width_est
        return self.x

    @property
    def right(self) -> float:
        return self.left + self.width_est

    @property
    def top(self) -> float:
        # SVG <text> y is the baseline; bbox top is roughly y - font_size * 0.8
        return self.y - self.font_size * 0.80

    @property
    def bottom(self) -> float:
        return self.y + self.font_size * 0.20

    def overlaps(self, other: "TextBox") -> bool:
        return not (self.right < other.left or other.right < self.left
                    or self.bottom < other.top or other.bottom < self.top)

    def area(self) -> float:
        return max(self.width_est, 1) * max(self.height_est, 1)


@dataclass
class FigureReport:
    slug: str
    fid: str
    path: Path
    viewbox: tuple[float, float, float, float] = (0, 0, 720, 360)
    n_text: int = 0
    out_of_canvas: list[str] = field(default_factory=list)
    overlaps: list[str] = field(default_factory=list)
    empty_text: list[str] = field(default_factory=list)
    near_edge: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (self.out_of_canvas or self.overlaps
                    or self.empty_text)


def parse_viewbox(root: ET.Element) -> tuple[float, float, float, float]:
    vb = root.get("viewBox") or root.get("viewbox") or ""
    parts = vb.replace(",", " ").split()
    if len(parts) == 4:
        try:
            return tuple(float(p) for p in parts)  # type: ignore
        except ValueError:
            pass
    w = float(root.get("width", "720") or "720")
    h = float(root.get("height", "360") or "360")
    return (0.0, 0.0, w, h)


def text_box(elem: ET.Element) -> TextBox | None:
    txt = "".join(elem.itertext()).strip()
    try:
        x = float(elem.get("x") or "0")
        y = float(elem.get("y") or "0")
    except ValueError:
        return None
    fs = float(elem.get("font-size") or elem.get("style-font-size") or "12")
    style = elem.get("style") or ""
    m = re.search(r"font-size:([\d.]+)", style)
    if m:
        fs = float(m.group(1))
    anchor = elem.get("text-anchor", "start")
    family = (elem.get("font-family") or "").lower()
    mono = ("mono" in family) or ("consolas" in family) or ("menlo" in family)
    char_w = fs * 0.60 if mono else fs * 0.52
    width_est = max(1.0, len(txt)) * char_w
    return TextBox(text=txt, x=x, y=y, font_size=fs, anchor=anchor,
                   mono=mono, width_est=width_est, height_est=fs * 1.05)


def collect_texts(root: ET.Element) -> list[TextBox]:
    boxes: list[TextBox] = []
    for elem in root.iter(f"{NS}text"):
        if elem.get("opacity") == "0":
            continue
        tb = text_box(elem)
        if tb is None:
            continue
        boxes.append(tb)
    return boxes


def validate(svg_path: Path, slug: str, fid: str,
             edge_padding: float = 2.0,
             overlap_min_area: float = 30.0) -> FigureReport:
    rep = FigureReport(slug=slug, fid=fid, path=svg_path)
    try:
        tree = ET.parse(svg_path)
    except ET.ParseError as e:
        rep.out_of_canvas.append(f"PARSE ERROR: {e}")
        return rep
    root = tree.getroot()
    vb = parse_viewbox(root)
    rep.viewbox = vb
    vx, vy, vw, vh = vb
    texts = collect_texts(root)
    rep.n_text = len(texts)

    # Out-of-canvas + empty
    for tb in texts:
        if not tb.text:
            rep.empty_text.append("(empty <text> element)")
            continue
        if (tb.left < vx - 1 or tb.right > vx + vw + 1
                or tb.top < vy - 1 or tb.bottom > vy + vh + 1):
            rep.out_of_canvas.append(
                f"'{tb.text[:50]}' bbox "
                f"({tb.left:.0f},{tb.top:.0f},{tb.right:.0f},{tb.bottom:.0f}) "
                f"outside viewBox ({vx:.0f},{vy:.0f},{vx+vw:.0f},{vy+vh:.0f})"
            )
        elif (tb.left < vx + edge_padding or tb.right > vx + vw - edge_padding
              or tb.top < vy + edge_padding or tb.bottom > vy + vh - edge_padding):
            rep.near_edge.append(f"'{tb.text[:40]}' within "
                                 f"{edge_padding}px of canvas edge")

    # Text-on-text overlap (pairwise)
    for i, a in enumerate(texts):
        if not a.text:
            continue
        for b in texts[i + 1:]:
            if not b.text:
                continue
            if a.overlaps(b):
                # Filter out near-duplicates that are intentional layered effects
                # (rare) by requiring meaningful overlap area
                ox = min(a.right, b.right) - max(a.left, b.left)
                oy = min(a.bottom, b.bottom) - max(a.top, b.top)
                if ox * oy >= overlap_min_area:
                    rep.overlaps.append(
                        f"'{a.text[:35]}' overlaps '{b.text[:35]}' "
                        f"({ox:.0f}x{oy:.0f}px)"
                    )
    return rep


def write_report(reports: list[FigureReport]) -> None:
    lines: list[str] = []
    L = lines.append
    n_total = len(reports)
    n_clean = sum(1 for r in reports if r.clean)
    n_issues = n_total - n_clean

    L("# SVG validator report")
    L("")
    L(f"Scanned **{n_total}** SVG figures. **{n_clean}** clean, "
      f"**{n_issues}** with potential issues.")
    L("")
    L("## How to read this report")
    L("")
    L("- **out-of-canvas** — text element falls outside the viewBox. "
      "Hard error: the label is clipped.")
    L("- **text overlap** — two text bounding boxes intersect by "
      "more than 30px². Often a real bug.")
    L("- **empty text** — a `<text>` element with no content. Usually "
      "leftover from a builder.")
    L("- **near edge** — text within 2px of the canvas border. Soft "
      "warning; may be intentional (caption strips).")
    L("")
    L("Bounding boxes are estimated from font-size and string length "
      "(mono char = 0.60×fs; proportional = 0.52×fs). False positives "
      "are possible. Pair with the contact sheet for visual judgment.")
    L("")

    if n_issues == 0:
        L("## ✅ All clean")
        OUT.write_text("\n".join(lines), encoding="utf-8")
        return

    L("## Figures with issues (sorted by severity)")
    L("")
    L("| Severity | Figure | Issues |")
    L("|---|---|---|")

    def sev(r: FigureReport) -> int:
        return (3 * len(r.out_of_canvas) + 2 * len(r.overlaps)
                + 1 * len(r.empty_text))

    bad = sorted([r for r in reports if not r.clean],
                 key=sev, reverse=True)
    for r in bad:
        issues = []
        if r.out_of_canvas:
            issues.append(f"**{len(r.out_of_canvas)}** out-of-canvas")
        if r.overlaps:
            issues.append(f"**{len(r.overlaps)}** overlap")
        if r.empty_text:
            issues.append(f"{len(r.empty_text)} empty text")
        L(f"| {sev(r)} | `{r.slug}/{r.fid}` | {', '.join(issues)} |")
    L("")
    L("## Detail per figure")
    L("")
    for r in bad:
        L(f"### `{r.slug}/{r.fid}` ({r.n_text} text elements)")
        L("")
        if r.out_of_canvas:
            L("**Out of canvas:**")
            for x in r.out_of_canvas[:10]:
                L(f"- {x}")
            if len(r.out_of_canvas) > 10:
                L(f"- ...and {len(r.out_of_canvas)-10} more")
            L("")
        if r.overlaps:
            L("**Text overlap:**")
            for x in r.overlaps[:15]:
                L(f"- {x}")
            if len(r.overlaps) > 15:
                L(f"- ...and {len(r.overlaps)-15} more")
            L("")
        if r.empty_text:
            L(f"**Empty <text>:** {len(r.empty_text)} occurrences")
            L("")

    # Also show near-edge soft warnings at the bottom
    nearly = [r for r in reports if r.near_edge and r.clean]
    if nearly:
        L("## Soft warnings (near-edge only — likely intentional)")
        L("")
        for r in nearly:
            L(f"- `{r.slug}/{r.fid}` — {len(r.near_edge)} near-edge texts")

    OUT.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--overlap-area", type=float, default=30.0,
                    help="min overlap area (px²) to report (default 30)")
    args = ap.parse_args()

    if not ASSETS.is_dir():
        sys.exit(f"  no assets folder at {ASSETS}")
    OUT.parent.mkdir(parents=True, exist_ok=True)

    reports: list[FigureReport] = []
    for slug_dir in sorted(ASSETS.iterdir()):
        if not slug_dir.is_dir():
            continue
        for svg_path in sorted(slug_dir.glob("*.svg")):
            reports.append(validate(svg_path, slug_dir.name, svg_path.stem,
                                    overlap_min_area=args.overlap_area))

    write_report(reports)
    n_clean = sum(1 for r in reports if r.clean)
    n_issues = len(reports) - n_clean
    print(f"  scanned {len(reports)} SVGs · {n_clean} clean · "
          f"{n_issues} with potential issues")
    print(f"  wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

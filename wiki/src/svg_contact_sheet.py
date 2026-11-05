"""Generate a single HTML page that tiles every SVG figure as thumbnails.

The output (`briefs/svg_contact_sheet.html`) lets you scan all 70+
figures at a glance and spot the ones that need rework. Click any
thumbnail to open it at full size in a new tab.

Usage:
    python src/svg_contact_sheet.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "concepts"
OUT = ROOT / "briefs" / "svg_contact_sheet.html"


def main() -> int:
    if not ASSETS.is_dir():
        sys.exit(f"  no assets folder at {ASSETS}")
    OUT.parent.mkdir(parents=True, exist_ok=True)

    entries: list[tuple[str, str, str]] = []  # (slug, figid, svg_text)
    for slug_dir in sorted(ASSETS.iterdir()):
        if not slug_dir.is_dir():
            continue
        for svg_path in sorted(slug_dir.glob("*.svg")):
            try:
                svg = svg_path.read_text(encoding="utf-8")
            except Exception:
                continue
            entries.append((slug_dir.name, svg_path.stem, svg))

    if not entries:
        sys.exit("  no SVG files found in assets/concepts/*/")

    cells = []
    for slug, fid, svg in entries:
        # Force the inline svg to fill its tile by stripping fixed
        # width/height (preserving viewBox).
        import re
        svg_fit = re.sub(r'width="[\d.]+"\s+height="[\d.]+"',
                         'width="100%" height="100%" '
                         'preserveAspectRatio="xMidYMid meet"',
                         svg, count=1)
        # Open-in-new-tab href = the asset path so user can inspect
        rel = f"../assets/concepts/{slug}/{fid}.svg"
        cells.append(f"""
<a class="cell" href="{rel}" target="_blank" title="{slug} / {fid}">
  <div class="thumb">{svg_fit}</div>
  <div class="label">{slug}</div>
  <div class="fid">{fid}</div>
</a>""")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SVG contact sheet — {len(entries)} figures</title>
<style>
  :root {{
    --coral: #e64a7a; --ink: #1e293b; --cream: #fdf6ec;
    --paper: #fffdf8; --mute: #6b7280; --line: #e2ddd0;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--cream); color: var(--ink); padding: 24px;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  }}
  h1 {{ font-size: 22px; margin-bottom: 6px; }}
  .sub {{ color: var(--mute); font-size: 14px; margin-bottom: 24px; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 16px;
  }}
  .cell {{
    background: var(--paper); border: 1.5px solid var(--line);
    border-radius: 10px; padding: 10px; text-decoration: none;
    color: inherit; transition: border-color .12s, box-shadow .12s,
                                 transform .12s;
    display: block;
  }}
  .cell:hover {{
    border-color: var(--coral);
    box-shadow: 0 6px 24px rgba(230,74,122,.12);
    transform: translateY(-2px);
  }}
  .thumb {{
    aspect-ratio: 16 / 10; background: var(--cream);
    border-radius: 6px; overflow: hidden; display: flex;
    align-items: center; justify-content: center;
    margin-bottom: 8px;
  }}
  .thumb svg {{ display: block; }}
  .label {{
    font-size: 12px; font-weight: 700; color: var(--ink);
    word-break: break-word; line-height: 1.3;
  }}
  .fid {{
    font-size: 11px; color: var(--coral); font-weight: 600;
    margin-top: 2px;
    font-family: Consolas, Menlo, monospace;
  }}
  .hint {{
    margin: 18px 0 24px; padding: 12px 16px; background: var(--paper);
    border: 1px solid var(--line); border-radius: 8px;
    font-size: 13px; color: var(--mute);
  }}
  .hint code {{
    background: var(--cream); padding: 1px 5px; border-radius: 3px;
    font-family: Consolas, Menlo, monospace;
  }}
</style>
</head>
<body>
  <h1>SVG contact sheet</h1>
  <div class="sub">{len(entries)} figures across {len({s for s, _, _ in entries})}
   articles — scan for any that look off; click to open at full size.</div>
  <div class="hint">
    <strong>Hunt for:</strong> text overflowing its container, labels
    overlapping each other, broken layouts (wrong z-order, missing
    elements, weird centering), arrows crossing through unrelated
    cards, color usage that breaks the CORAL/AMBER/INK palette.
    Each thumbnail opens the raw <code>.svg</code> in a new tab —
    use browser zoom there to inspect detail.
  </div>
  <div class="grid">{"".join(cells)}</div>
</body>
</html>"""

    OUT.write_text(html, encoding="utf-8")
    print(f"  wrote {OUT.relative_to(ROOT)}")
    print(f"  {len(entries)} figures tiled across "
          f"{len({s for s, _, _ in entries})} articles")
    print()
    print("Open it:")
    print(f"  start {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

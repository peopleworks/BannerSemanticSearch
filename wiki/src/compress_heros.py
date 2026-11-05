"""Convert every hero.png in assets/concepts/ to hero.jpg (quality 85).

Painterly raster heroes don't need PNG transparency or lossless
compression. JPEG at quality 85 produces visually indistinguishable
output at ~10% of the file size, which keeps the single-file wiki
HTML under ~10 MB even with 38 heroes.

The original PNGs stay on disk as backup. The build engine prefers
hero.jpg over hero.png when both exist (see embed_figure in build.py).

Usage:
    pip install pillow
    python src/compress_heros.py            # convert all heroes
    python src/compress_heros.py --quality 80  # tighter compression
    python src/compress_heros.py --keep-png    # default; explicit
    python src/compress_heros.py --delete-png  # remove PNG backups
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow not installed.  ->  pip install pillow")

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "concepts"


def fmt_kb(size_bytes: int) -> str:
    return f"{size_bytes / 1024:.1f} KB"


def convert_one(png_path: Path, quality: int,
                delete_png: bool) -> tuple[int, int]:
    """Return (png_size, jpg_size) bytes."""
    jpg_path = png_path.with_suffix(".jpg")
    png_size = png_path.stat().st_size

    img = Image.open(png_path)
    if img.mode in ("RGBA", "P", "LA"):
        # JPEG cannot hold alpha; flatten over cream background to match
        # the wiki's CREAM canvas color (#fdf6ec) for any near-edge
        # transparency.
        bg = Image.new("RGB", img.size, (253, 246, 236))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA")
                 else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    img.save(
        jpg_path,
        format="JPEG",
        quality=quality,
        optimize=True,
        progressive=True,
        subsampling=2,  # 4:2:0 — most efficient for painterly art
    )
    jpg_size = jpg_path.stat().st_size

    if delete_png:
        png_path.unlink()

    return png_size, jpg_size


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quality", type=int, default=85,
                    help="JPEG quality 1-100 (default 85)")
    ap.add_argument("--delete-png", action="store_true",
                    help="remove PNG after successful JPG write")
    args = ap.parse_args()

    if not ASSETS.is_dir():
        sys.exit(f"  no assets folder at {ASSETS}")

    pngs = sorted(ASSETS.glob("*/hero.png"))
    if not pngs:
        print("  no hero.png files found in assets/concepts/*/")
        return 0

    print(f"Converting {len(pngs)} hero.png "
          f"-> hero.jpg (quality={args.quality})")
    print("-" * 64)

    total_png = total_jpg = 0
    for png in pngs:
        slug = png.parent.name
        try:
            ps, js = convert_one(png, args.quality, args.delete_png)
        except Exception as e:
            print(f"  ! {slug}: {e}")
            continue
        total_png += ps
        total_jpg += js
        pct = (1 - js / ps) * 100
        print(f"  {slug:35} {fmt_kb(ps):>10} -> {fmt_kb(js):>10}  "
              f"({pct:5.1f}% smaller)")

    print("-" * 64)
    overall_pct = (1 - total_jpg / total_png) * 100 if total_png else 0
    print(f"  TOTAL {' ' * 32} {fmt_kb(total_png):>10} -> "
          f"{fmt_kb(total_jpg):>10}  ({overall_pct:5.1f}% smaller)")
    if not args.delete_png:
        print("  PNG backups kept. Rerun with --delete-png to remove.")
    print()
    print("Next: rebuild and verify size drop:")
    print("  python src/build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Banner & Argos — Feynman Wiki

Plain-English, diagram-rich explanations of how Banner and Argos actually
work. This is **wiki #2** built on the Feynman Wiki engine — the learning
companion to Banner Semantic Search.

It lives inside the BannerSemanticSearch repo as a **separate site** under
`wiki/`. BSS answers *"find it, check it, build it."* This wiki answers
*"understand it."* The two cross-link: a pitfall flagged by the BSS SQL
Explainer links to the wiki article that teaches it; an article that names a
table links into BSS so the reader can look it up.

## Layout

```
wiki/
├── data/concepts/      Markdown articles — the content
│   ├── _README.md      the full 27-article catalog + the seven-beat method
│   ├── _TEMPLATE.md    copy this to start a new article
│   └── E1_*.md         the articles
├── src/figures.py      code-generated SVG diagram toolkit + builders
└── assets/concepts/    per-article figures: generated SVG + raster PNG
```

## Status

- [x] **Catalog** — 27 articles mapped across 5 tracks (`data/concepts/_README.md`)
- [x] **First article** — `E1_phantom_inner_join` (written; 3 diagrams built)
- [x] **Figure toolkit** — `src/figures.py` (toolkit + the 3 E1 builders)
- [ ] **Build engine** — `src/build.py`, which assembles every `.md` + its
      figures into one self-contained `docs/index.html` — **the next step.**

## Build (once `build.py` lands)

```
python src/figures.py    # (re)generate the SVG diagrams into assets/
python src/build.py      # assemble docs/index.html — the wiki site
```

`build.py` can be adapted from the Windmill wiki's build script: the same
engine, minus the Windmill-specific bits, plus a small per-wiki config.

See `data/concepts/_README.md` for the article catalog, the seven-beat
structure, and which articles to write first (Slice 1).

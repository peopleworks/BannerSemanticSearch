# CLAUDE.md — Banner &amp; Argos Feynman Wiki (wiki #2)

> **Build brief for Claude Code.** Place this file at `wiki/CLAUDE.md` inside
> the BannerSemanticSearch repo. Claude Code loads `CLAUDE.md` automatically as
> standing context. It is also the human-readable project documentation: it
> holds the whole plan, so work can continue without the original chat.

---

## 0. The project in one paragraph

This is **Feynman Wiki #2**: *Banner, the Data Warehouse, and BI — explained
simply.* Plain-English, diagram-rich, 7-beat articles plus a step-by-step build
playbook. It lives inside the BannerSemanticSearch repo at `wiki/`, as a
**separate site** — the learning companion to Banner Semantic Search (BSS).
Three audiences, one artifact set: the team, the higher-ed community, and
**the college's own Data Warehouse initiative** (the school has long wanted a
warehouse — Track G *is* that project's plan, written as a guide).

---

## 1. The ecosystem — how the pieces connect

The whole project follows the journey of the data:

```
Banner (source)  ->  Windmill (ETL)  ->  Data Warehouse  ->  BI
 the OLTP system     loads + orchestrates  dimensional model    cubes, reports,
                                           (star schemas)        dashboards
```

Three sibling repos, one shared philosophy
(curated knowledge + deterministic engines beat AI for 95%; AI is opt-in BYOK):

- **`BannerSemanticSearch\`** — the flagship. Maps the Banner *source*: schema
  search, SQL Explainer, Argos cheatsheet, Banner Lego, security reports. This
  wiki lives inside it at `wiki\`.
- **`WindmillExplainer\`** — Feynman Wiki **#1**, teaches **Windmill**. Windmill
  is the college's data-loading / orchestration tool — it is the **ETL engine**
  that loads the warehouse. Its `build.py` / `figures.py` are the sibling
  origin of this wiki's engine; read them when in doubt.
- **`BannerSemanticSearch\wiki\`** — this project, Feynman Wiki **#2**.

**Key decision:** the warehouse's ETL is built on **Windmill**. Track G's
load/transform steps are Windmill flows, and Track G cross-links into wiki #1.
Reach the school "through what they like" — and they use Windmill.

---

## 2. Current state — what already exists in `wiki/`

```
wiki/
├── CLAUDE.md                     this brief
├── README.md                     folder orientation
├── requirements.txt              pyyaml
├── data/concepts/
│   ├── _README.md                the article catalog (Tracks A–E) + method
│   ├── _TEMPLATE.md              7-beat concept-article template
│   └── E1_phantom_inner_join.md  article #1 — WRITTEN
├── src/
│   ├── figures.py                SVG toolkit + the 3 E1 builders
│   └── build.py                  the build engine -> docs/index.html
├── assets/concepts/E1_phantom_inner_join/
│   ├── left_join.svg  three_values.svg  argos.svg
└── docs/index.html               generated site (1 article so far)
```

**Done:** the engine (`figures.py` + `build.py`), the catalog for Tracks A–E
(27 articles mapped), the templates, and one fully written article (`E1`) with
its 3 diagrams. The build runs end-to-end.

**Not done:** the rest of the articles, Tracks F and G, and the "guide mode"
engine extension (section 6).

---

## 3. How the engine works

### 3.1 Article format — `data/concepts/<SLUG>.md`

YAML frontmatter between `---` fences, then a body of seven `## ` sections.
Files starting with `_` (`_README.md`, `_TEMPLATE.md`) are **not** articles and
are skipped by the build. Copy `_TEMPLATE.md` to start a new article.

Frontmatter fields: `slug, track, track_name, title, title_es, difficulty
(1–3), tags[], related[] (other slugs), hook_en, hook_es, takeaway_en,
takeaway_es, figures[], status (planned|drafted|written), author, created`.

Each entry in `figures[]` is `{id, kind (svg|raster), beat, caption}` plus
`builder` (svg) or `aspect`/`text_in_image`/`scene` (raster).

Body markup: `**bold**`, `*italic*`, `` `code` ``, fenced ```` ```sql ````
blocks, `{{figure:id}}` on its own line to place a figure, and `[[slug]]` to
cross-link another article. **Gotcha:** never write a bare `null` in YAML — it
parses as the null value; quote it (`"null"`).

### 3.2 `figures.py` — code-generated SVG diagrams

Two parts: a **toolkit** (reusable — `svg_open`, `svg_close`, `rrect`, `text`,
`arrow`, `hline`, `circle_num`, `pill`, `caption`, `esc`, theme colors) and the
**builders** — one function per diagram, named `<slug-prefix>_<figure_id>`
(e.g. `e1_left_join`). Register each in the `FIGURES` dict; `python src/
figures.py` writes them to `assets/concepts/<slug>/<id>.svg`.

Theme (flat, no gradients): `CORAL #e64a7a` = the protected / correct element;
`AMBER #f59e0b` = the trap / anomaly / warning; `INK #1e293b` = structure &amp;
text; `CREAM #fdf6ec` = canvas; plus tints. Every builder takes `lang="en"`.

**Raster figures** (the `hero` analogy image) are NOT built here — they are
generated outside the repo with an image model from the figure's `scene:`
prompt, and dropped in as `assets/concepts/<slug>/hero.png`. `build.py` shows a
tasteful placeholder until the PNG exists. Claude Code: build the **SVG**
builders; leave rasters to the user.

### 3.3 `build.py` — assembles `docs/index.html`

Reads every `data/concepts/*.md`, renders the beats, inlines the SVGs and
rasters, resolves `[[xref]]`, and writes one self-contained `docs/index.html`
(catalog + article views, hash routing, search). The `CONFIG` block at the top
(`SITE_*`, `TRACKS`, `THEME`) is the only per-wiki part — everything below is
the reusable engine.

### 3.4 Build commands

```
pip install -r requirements.txt
python src/figures.py     # (re)generate the SVG diagrams
python src/build.py       # assemble docs/index.html
```

Always run both and open `docs/index.html` to verify after changes.

---

## 4. The seven-beat method (concept articles)

Every concept article body is exactly these seven `## ` sections:

1. **The hook** — one provocative line.
2. **The everyday analogy** — a physical, familiar thing; carries the article.
3. **What it really is** — the mechanism, in plain words.
4. **See it — the diagram** — the structural picture.
5. **Show me the code** — the smallest real example, in actual Banner objects.
6. **Where intuition fails** — the gotcha. The beat readers remember.
7. **The one-sentence takeaway** — equals `takeaway_en`.

House rules: body in **English**, `_es` frontmatter fields in Spanish; 3–5
figures per article placed at the beat they serve; real Banner objects
(`spriden`, `sfrstcr`, `gobeacc`…); SQL comments in English; every article
ends written, builds clean, and cross-links its neighbors.

---

## 5. The full catalog

### Tracks A–E — Banner &amp; Argos — 27 articles

Already mapped in full in `data/concepts/_README.md`. The five tracks:
**A** What is it, really · **B** The canonical joins · **C** From generic SQL
to Banner · **D** The craft of Argos · **E** Where intuition fails.

**Banner Slice 1 (write these first):** `E1_phantom_inner_join` (done),
`A1_pidm`, `A5_effective_dating`, `B3_effective_max`, `D1_argos_parameters`,
`E2_spriden_change_ind`.

### Track F — From Banner to a Warehouse — concept articles (7-beat)

| Slug | Article | Seeded from |
|---|---|---|
| `F1_why_a_warehouse` | Why a warehouse? OLTP vs OLAP | BI-101 Part 2; Kimball |
| `F2_facts_dimensions` | Facts, dimensions, measures — the multidimensional view | BI-101 Part 2 |
| `F3_star_schema` | The star schema — one fact, many dimensions, and the grain | BI-101 Part 3 |
| `F4_slowly_changing` | Slowly-changing dimensions — keeping history. Links `A5` | BI-101 Part 2 |
| `F5_etl_from_banner` | ETL from Banner — moving data on a schedule, with Windmill | wiki #1 |
| `F6_semantic_layer` | The semantic layer — where Argos, Power BI &amp; dashboards sit | — |

### Track G — Building a college warehouse, step by step — a guide

A **sequenced playbook** (see section 6). Track G's ETL steps are **Windmill
flows** — cross-link wiki #1 (WindmillExplainer) freely.

| Slug | Step | Notes |
|---|---|---|
| `G1_pick_a_process` | Start with one business process — the first star | course registration |
| `G2_declare_the_grain` | Declare the grain | one row = one student-course-term |
| `G3_date_dimension` | Build the Date dimension | with the academic calendar |
| `G4_student_dimension` | Build the Student dimension from `SPRIDEN`/`SGBSTDN` | with SCD; links `F4` |
| `G5_registration_fact` | Build the Registration fact from `SFRSTCR` | grain, measures, FKs |
| `G6_etl_with_windmill` | The ETL job — extract from Banner, load, schedule | a Windmill flow |
| `G7_validate` | Validate against Banner — does the warehouse agree? | reconciliation |
| `G8_second_star` | The second star &amp; the bus matrix | conformed dimensions |

---

## 6. Engine extension — "guide mode" for Track G

Track G is a *path*, read in order — not an unordered catalog. This needs a
**small, well-bounded** change (not a new engine):

1. **Frontmatter:** add `type: guide` (default `concept`) and `order: N` (the
   step number) to guide articles.
2. **`build.py` CONFIG:** add `GUIDE_TRACKS = {"G"}`.
3. **Catalog rendering:** a guide track renders as an **ordered numbered list**
   (sorted by `order`) — "Step N — Title" — instead of the card grid.
4. **Article view:** a guide article shows "Step N of M" and **prev/next**
   links to the adjacent steps (computed from `order` within the track).
5. The guide article *body* uses free `## ` sections — suggested:
   `## Goal`, `## Before you start`, `## Build it`, `## Verify against Banner`,
   `## Watch out`. `build.py` already renders arbitrary `## ` headings, so the
   body needs no parser change.
6. Add `data/concepts/_TEMPLATE_GUIDE.md` modeled on `_TEMPLATE.md`.

Everything else — figures, `[[xref]]`, the toolkit — is reused unchanged.

---

## 7. Build sequence — do this, in order

Vertical slices. **Do not** write all ~41 articles at once. After each item,
run the build and open `docs/index.html`.

1. **Finish Banner Slice 1** — `A1`, `A5`, `B3`, `D1`, `E2`: write each `.md`
   (7 beats) and its `figures.py` builders.
2. **Track F (F1–F6)** — concept articles; fits the current engine as-is.
3. **Implement guide mode** — the section 6 extension; test on one stub step.
4. **Track G (G1–G8)** — the warehouse playbook; ETL steps as Windmill flows.
5. **Update `data/concepts/_README.md`** — add the Track F and G rows so the
   catalog doc matches reality.
6. Then continue the remaining A–E articles as time allows.

---

## 8. References &amp; sources

- **BI / dimensional modeling:** the *datafriends* "Business Intelligence 101"
  series — Part 1 (BI overview), Part 2 (DW vs OLTP; facts/dimensions/measures/
  SCD), Part 3 (star &amp; snowflake schemas). Kimball-flavored. Back it with the
  Kimball *Data Warehouse Toolkit* canon (star schema, grain, conformed
  dimensions, the bus matrix, SCD types 1/2/3).
- **Banner content seeds:** BSS already encodes most of Tracks A–E tersely —
  the SQL Explainer pitfall rules, the Argos Cheatsheet, the Banner Lego join
  recipes, the security reports. Distill those into taught articles.
- **Windmill content:** the WindmillExplainer repo (wiki #1) — for Track G's
  ETL steps and F5.

---

## 9. Definition of done (per article)

- [ ] Frontmatter complete; `status: written`; `null` and other YAML traps quoted.
- [ ] Seven `## ` beats (concept) or the guide sections (Track G).
- [ ] 3–5 figures declared; every `{{figure:id}}` has a matching entry.
- [ ] SVG builders added to `figures.py` and registered in `FIGURES`.
- [ ] `python src/figures.py` then `python src/build.py` both run clean.
- [ ] `docs/index.html` opens; the article renders; cross-links resolve.
- [ ] Body in English; real Banner objects; SQL comments in English.

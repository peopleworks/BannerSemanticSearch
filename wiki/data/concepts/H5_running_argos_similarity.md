---
slug: H5_running_argos_similarity
track: H
track_name: "DataBlock Architecture & Engineering Decisions"
title: "Running Argos Similarity v2.3 — the operational guide"
title_es: "Ejecutando Argos Similarity v2.3 — la guía operacional"
difficulty: 2
tags: [argos, datablock, consolidation, similarity, tooling, guide, tf-idf, clustering, cost-score, calc-fields]
related: [H1_one_to_one_vs_consolidated, H2_finding_consolidation_candidates, H3_safe_consolidation_migration, H4_when_one_to_one_wins, D4_shared_datablocks]
hook_en: "H2 explains the architecture. This article tells you how to actually use the tool — what to run, what to read first, what to ignore, and what the tool quietly cannot see. Follow the recommended workflow (orphans first, low clusters next, low pairs after that, most high-cost pairs never) and the tool's output becomes a backlog you can act on in a single sprint instead of a thousand-row spreadsheet that nobody opens."
hook_es: "H2 explica la arquitectura. Este artículo le dice cómo usar la herramienta — qué ejecutar, qué leer primero, qué ignorar, y qué la herramienta silenciosamente no puede ver. Siga el flujo recomendado (huérfanos primero, clusters low después, pares low luego, la mayoría de los high jamás) y la salida se vuelve un backlog accionable de un sprint."
takeaway_en: "Run the tool, read the orphan list, then sort clusters by cost_band ascending and work through low first. The cost score is a heuristic — it captures the four expensive failure modes (Reports affected, alias renames needed, calc-field dependencies orphaned, filter divergence pushing logic to the Report side) but cannot see Report-side calc fields, conditional print sections, or groupings. Always read the SQL of every candidate before consolidating, and re-run after every Argos export."
takeaway_es: "Ejecute la herramienta, lea la lista de huérfanos, luego ordene clusters por cost_band ascendente y trabaje los low primero. El cost score es heurístico — captura los cuatro modos de falla caros pero no puede ver calc fields, conditional print sections, ni groupings del Report. Siempre lea el SQL antes de consolidar, y vuelva a ejecutar después de cada export."
figures:
  - id: hero
    kind: raster
    beat: "Goal"
    aspect: "16:9"
    text_in_image: none
    caption: "A person at a Kanban board labeled 'Argos Consolidation' with three columns: 'Cheap wins' (green stickies tagged 'low'), 'Maybe' (yellow stickies tagged 'medium'), 'Do not touch' (red stickies tagged 'high'). The image conveys the cost-band workflow: sort low to high, act."
    scene: >-
      Warm end-of-afternoon light in a quiet office. A wall-mounted
      Kanban board reads "Argos Consolidation Backlog" in hand-lettered
      marker. Three columns: "Cheap wins" with five small coral sticky
      notes each annotated "low" and a tiny cost number (2.0, 3.5, 4.0);
      "Maybe" with three amber sticky notes annotated "medium" (7.0,
      11.5, 14.0); "Do not touch" with two deeper amber sticky notes
      annotated "high" (23+). On the floor beside the board: a printed
      CSV spreadsheet face-up, a coral pen, a coffee mug. The back of a
      person's shoulder visible at the right edge — mid-motion moving a
      coral sticky from the print-out onto the "Cheap wins" column. Deep
      navy office shadows, amber lamp light pooling on the desk and
      board. No faces. Painterly, modern-office aesthetic. Conveys: the
      v2.3 workflow is "look at the cost score, sort low to high, act."
  - id: workflow_pipeline
    kind: svg
    beat: "The recommended workflow"
    builder: h5_workflow_pipeline
    caption: "The 6-step workflow as a vertical pipeline. Orphans (step 1) and low-cost clusters (step 2) are coral — cheap wins. Medium (step 4) is amber — judgment calls. High-cost (step 5) is dark amber — usually do not touch. The mega-cluster trap (step 6) calls for raising the threshold and re-running."
  - id: cost_bands
    kind: svg
    beat: "What each cost band actually means"
    builder: h5_cost_bands
    caption: "The cost formula and the three bands. LOW (< 5) are cheap consolidations. MEDIUM (5–19) need a judgment call. HIGH (≥ 20) usually do not touch. Examples in each band are sanitized pairs from a real run."
status: written
author: "Pedro Hernández"
created: 2026-06-02
---

## Contents

- [Goal](#beat-goal)
- [Before you start](#beat-before-you-start)
- [Run it](#beat-run-it)
- [The recommended workflow](#beat-the-recommended-workflow)
- [What you'll see in the CSV — a real row](#beat-what-you-ll-see-in-the-csv-a-real-row)
- [Reading the columns](#beat-reading-the-columns)
- [What each cost band actually means](#beat-what-each-cost-band-actually-means)
- [Gotchas](#beat-gotchas)
- [A worked example](#beat-a-worked-example)
- [When NOT to consolidate](#beat-when-not-to-consolidate)
- [The one-sentence takeaway](#beat-the-one-sentence-takeaway)

## Goal

{{figure:hero}}

You have an Argos catalog with hundreds of DataBlocks. You suspect there are duplicates and near-duplicates accumulated over years of "just copy this one and change the WHERE clause." You want a ranked, ACTIONABLE list of consolidation candidates — a workflow you can run on a Monday and finish a backlog by Friday, not a soup of similarity scores.

[[H2_finding_consolidation_candidates]] explains the architecture. THIS article is the operational guide: what to run, the workflow that turns the output into action, every column explained, and the limitations the tool will not warn you about. When you finish you should have: an orphan list ready to retire, a short list of `cost_band = low` clusters as your cheap-wins backlog, a medium-cost backlog for judgment calls, a clear "do not touch" set with reasons, and a re-run cadence so duplicates do not accumulate again.

## Before you start

What must already exist:

- A **fresh Argos export** at `argos_tool/ArgosDoc/ai_data/*.json`. The tool reads ONLY this directory; it never touches the live catalog or the database.
- The JSON must include `reports`, `visible_fields`, and `calculated_fields` keys. The 2026 export format has these; older formats may leave v2 cost signals empty.
- **Python 3.x**, standard library only. No external dependencies.

You do NOT need: database access, Argos running, or any network connection.

A first-run sanity check:

```text
python wiki/src/argos_similarity.py --self-check
```

Runs internal property tests (jaccard math, containment, TF-IDF rare-vs-common, union-find clustering, calc-field reverse-index, clause split respecting parens, cost band thresholds). Under a second; prints `[OK] argos_similarity v2.3 self-check passed`.

## Run it

```text
python wiki/src/argos_similarity.py
```

Default: `--threshold 0.50`, `--top 200`. Right starting point.

Expected stdout (your numbers will differ):

```text
Loading DataBlocks from .../argos_tool/ArgosDoc/ai_data ...
  loaded 670 DataBlocks
  orphan DataBlocks (zero consumers): 6
  consumer distribution: max 11, mean 1.6
  calc_fields: 465 across 220 DataBlocks (288 total frozen-column references)
Computing TF-IDF over SQL token corpus ...
Scoring pairs (threshold=0.5, min_tables=2) ...
  found 728 pairs above threshold
Building transitive clusters ...
  formed 73 clusters of size >= 2
  pair cost bands:    high=146, low=48, medium=534
  cluster cost bands: high=20, low=8, medium=45
  pairs CSV    -> .../briefs/argos_similarity_candidates.csv
  clusters CSV -> .../briefs/argos_similarity_clusters.csv
  summary MD   -> .../briefs/argos_similarity_summary.md
```

Three files in `wiki/briefs/`:

- **`argos_similarity_candidates.csv`** — one row per pair above threshold. 30 columns. Sortable.
- **`argos_similarity_clusters.csv`** — one row per transitive cluster of size ≥ 2. 14 columns. **Start here.**
- **`argos_similarity_summary.md`** — human-readable narrative: orphan list, top-20 clusters, top-200 pairs, suggested workflow, caveats.

For higher confidence on a second pass: `--threshold 0.70`. Drops pair count ~60–70% and breaks hub-formed mega-clusters apart.

## The recommended workflow

{{figure:workflow_pipeline}}

Six steps in order. Finish each before moving to the next.

### Step 1 — Orphans first (free wins)

Summary MD has a "Bonus: orphan DataBlocks" section. Each name there has ZERO Report consumers in the export.

**Action**: confirm in the live Argos catalog (the export can lag), then retire. No alias work, no calc porting, no SQL reading. Just delete.

### Step 2 — Low-cost clusters

Open `argos_similarity_clusters.csv`. Sort by `cost_band` ascending, then by `max_pair_cost` ascending within the band.

Low-cost clusters are size 2 or 3, tightly bound, few consumers, no calc orphans, no filter divergence. The classic "we kept copying this DataBlock and renaming it" cases.

**Per cluster**: read the `.dbk` of each member, confirm the SQL bodies are nearly identical, pick the keeper (newest / cleanest), repoint each retiree's Report consumers, run each repointed Report once pre- and post-merge, archive the retiree. One sprint usually retires 10–20 DataBlocks with no Report breakage.

### Step 3 — Low-cost pairs not already in low clusters

Open `argos_similarity_candidates.csv`. Sort by `cost_band` ascending. Skip rows whose `cluster_id` you already handled in step 2.

The remaining `cost_band = low` pairs are individual safe merges that happen to live inside otherwise medium clusters. The `subsumption` column is your friend: rows tagged `"A superset of B"` with `alias_b_only = 0` AND `b_calc_at_risk = 0` are the safest — B is a strict subset of A, so consumers can repoint without renames or calc-field porting.

### Step 4 — Medium-cost: judgment call

Real consolidation territory. Read the SQL of both DataBlocks side by side. The cost is medium because at least one of: 5–15 Reports affected, 5–15 aliases need harmonizing, filters diverge (consolidation requires pushing logic to Report side via discriminator — see [[D4_shared_datablocks]]), or a handful of calc fields need expression migration.

Pick the candidates that align with current work; defer the rest to backlog.

### Step 5 — High-cost: usually do not touch

The tool already says this is expensive. Business value of consolidation rarely beats the cost. When you DO need to touch one, plan it as a project: parallel testing, owner engagement, days of work. See [[H3_safe_consolidation_migration]].

### Step 6 — The mega-cluster trap

If `clusters.csv` shows a cluster of 50+ DataBlocks with `alias_core = 0`, that is NOT a refactor. The union-find is chaining pairwise links through a hub table (usually `SPRIDEN` or `SGBSTDN`). Re-run with `--threshold 0.70`; the hub-only links drop out and the mega-cluster fragments into the real candidates.

If it persists at 0.85+, your catalog has genuine convergence around those tables — a project, not hygiene.

## What you'll see in the CSV — a real row

Before listing every column, here is one **real (sanitized) row** so the shape is concrete. This is the kind of pair the workflow's step 2 catches first:

```text
rank          | 7
score         | 0.996
cost_band     | low
merge_cost    | 2.05
cluster_id    | 13
datablock_a   | Faculty Type-A Report
datablock_b   | Faculty Type-B Report
sql_sim       | 0.99
select_sim    | 1.00
where_sim     | 0.98
order_sim     | 1.00
table_jaccard | 1.00      table_cont    | 1.00
field_jaccard | 1.00      field_cont    | 1.00
param_jaccard | 1.00
a_tables      | 13        b_tables      | 13      common_tables | 13
a_consumers   | 1         b_consumers   | 1       total_consumers | 2
alias_shared  | 27        alias_a_only  | 0       alias_b_only  | 0
a_calc_fields | 2         b_calc_fields | 2
a_calc_at_risk| 0         b_calc_at_risk| 0
subsumption   | equivalent tables (13)
```

**How to read this row**: identical SQL shape (`sql_sim` 0.99), identical SELECT/ORDER (1.00), tiny WHERE difference (0.98 — the type-code filter). Same source tables, same alias contract (no renames needed), same calc fields with all dependencies on both sides. Only 2 Reports affected total. `cost_band = low`, `merge_cost = 2.05` — below the 5 threshold.

**Action**: confirm with both Report owners that one consolidated DataBlock with a `type_code` parameter (or a discriminator column per [[D4_shared_datablocks]]) would serve both, then retire one. The pair-level cost analysis says this is safe; the SQL read confirms it; the Report-owner conversation closes it.

## Reading the columns

### Pair CSV — `argos_similarity_candidates.csv`

| Column | Meaning |
|---|---|
| `rank`, `score` | Position in score-sorted list; weighted similarity 0..1 |
| `cluster_id` | Transitive cluster this pair belongs to |
| `merge_cost`, `cost_band` | Combined cost score; `low` / `medium` / `high` |
| `datablock_a`, `datablock_b` | The two DataBlock names |
| `sql_sim` | TF-IDF cosine on full SQL token bag |
| `select_sim`, `where_sim`, `order_sim` | Clause-split sub-similarities. High select + low where = same shape, different population |
| `table_jaccard`, `table_cont` | Jaccard + containment on source tables (containment ≈ 1.0 = subset) |
| `field_jaccard`, `field_cont` | Same on output fields |
| `param_jaccard` | Jaccard on Argos parameter names |
| `a_tables`, `b_tables`, `common_tables` | Source-table counts |
| `a_consumers`, `b_consumers`, `total_consumers` | Argos Reports per side + union = blast radius |
| `alias_shared`, `alias_a_only`, `alias_b_only` | Visible-field overlap + exclusives |
| `a_calc_fields`, `b_calc_fields` | Calc field counts |
| `a_calc_at_risk`, `b_calc_at_risk` | Frozen columns present ONLY on that side; non-zero = dropping that side orphans calc fields |
| `subsumption` | Tag: `equivalent tables (N)` or `A superset of B` |

### Cluster CSV — `argos_similarity_clusters.csv`

| Column | Meaning |
|---|---|
| `cluster_id`, `size`, `pair_count` | Identity and shape |
| `avg_score`, `max_score` | Pair score stats within cluster |
| `total_consumers` | UNION across all members — true blast radius for any merge in this cluster |
| `alias_universe` | Distinct aliases across members (harmonization surface) |
| `alias_core` | Aliases EVERY member has (the safe shared contract) |
| `total_calc_fields` | Sum of calc field counts |
| `frozen_universe` | Distinct frozen columns across members |
| `avg_pair_cost`, `max_pair_cost` | Pair cost stats |
| `cost_band` | Band based on `max_pair_cost` — one bad pair can push the whole cluster to high |
| `datablocks` | Pipe-separated member names |

## What each cost band actually means

{{figure:cost_bands}}

### `low` (cost < 5)

Cheap. Few Reports affected (typically ≤ 3), no calc-field constraint, no filter divergence beyond cosmetic. Usually: obvious twin DataBlocks, version pairs (`Report (Rev YYYYMMDD)`), or subsumption cases. **Action**: confirm with the Report owner; retire the redundant one.

### `medium` (5 ≤ cost < 20)

Judgment call. At least one of: 5–15 Reports, meaningful alias delta, filter divergence (consolidation needs Report-side filtering), or a handful of calc dependencies. **Action**: read the SQL of both sides. Often the answer is "later, when one is being touched anyway."

### `high` (cost ≥ 20)

Usually do not touch. Many Reports, many aliases, calc dependencies that would orphan logic, or sharp filter divergence. **Action**: leave it. If business reasons force consolidation, run [[H3_safe_consolidation_migration]] as a full project.

## Gotchas

Six things the tool cannot tell you. Read these before acting.

### 1. The tool reads the EXPORT, not the live catalog

A "zero-consumer orphan" may have been wired into a Report yesterday. **Re-export before acting on the orphan list.** Minutes vs. broken Reports.

### 2. Calc-field index covers DataBlock-side calc fields ONLY

Reports ALSO have their own calc fields, conditional print sections, groupings, and sort orders — and all bind to DataBlock column names by string. None is in the JSON. A column the script flags "safe to rename" (in `alias_shared`, not referenced by any DataBlock calc) may still be wired into a Report's `PRINT WHEN` expression or a group break. `risk A/B = 0/0` is necessary, not sufficient.

### 3. TF-IDF is corpus-dependent

Add 50 new DataBlocks and every token's IDF shifts. **Do not compare scores across runs of different exports.** Only relative ranking within one run is stable.

### 4. Cost band thresholds are heuristic

The formula weights calc_at_risk × 2.5 and filter_div × 5 because at our college those are the catastrophic failure modes (silent loss of business logic, re-architecting Reports). Another shop may want to retune `compute_pair_cost` in the source.

### 5. Mega-clusters via hub tables

A cluster of 50+ DataBlocks with `alias_core = 0` and hundreds of consumers is the union-find chaining links through `SPRIDEN` / `SGBSTDN` / `STVTERM`. NOT a consolidation conversation. Raise `--threshold` to 0.70 or 0.80 and re-run. If it persists at 0.85+, the convergence is structural — bigger project than this tool.

### 6. Re-run cadence

**Quarterly**: re-export + re-run; work through new low-cost clusters. Duplicates accumulate one Report at a time. **Annually**: threshold sweep (0.30, 0.50, 0.70, 0.85) — track pair counts as a "duplicate accumulation" health metric. A rising count signals copy-and-modify replacing [[D4_shared_datablocks]] consolidation.

## A worked example

Numbers from a real production run on a community college catalog (~670 DataBlocks, names sanitized):

- **6 orphans** found and verified — retired in week 1, zero Report breakage
- **8 low-cost clusters** worked through in weeks 2–3 → ~15 redundant DataBlocks retired
- **48 low-cost pairs** worked through over the following month
- **20 high-cost clusters** documented in a "do-not-touch backlog" with reasons
- **One mega-cluster of 121 DataBlocks** at threshold 0.50; fragmented cleanly at threshold 0.70 into 6 real consolidation conversations

Patterns seen most often in the low band:

- **Type-split** — same report shape duplicated for two employee classes (adjunct vs. full-time, FT vs. PT). Same SQL, same tables, one `WHERE` filter different. The textbook [[D4_shared_datablocks]] candidate with a discriminator column.
- **Old vs. revised** — `Report (Rev YYYYMMDD)` annotation on the newer one, original left in place "in case someone still uses it." `total_consumers` is usually 0 or 1 on the old; retire it.
- **Domain trio** — three DataBlocks for two business domains plus a base version of the same kind of report, differing only by a domain filter. Three-way consolidation with a domain discriminator.

## When NOT to consolidate

Even when cost is `low`, governance can argue against merging. See [[H4_when_one_to_one_wins]]. Common cases: different department owners want separate permissions; audit trail per flavor is a compliance requirement; planned divergence (one DataBlock is about to add new columns) makes the merge premature; different release cadences would couple unrelated consumers.

The tool gives architectural opportunity. "Should we?" lives with the Report owners.

## The one-sentence takeaway

Run the tool, read the orphan list, then sort clusters by cost_band ascending and work through low first; the cost score is a heuristic that captures the four expensive failure modes (Reports affected, alias renames needed, calc-field dependencies orphaned, filter divergence pushing logic to the Report side) but cannot see Report-side calc fields, conditional print sections, or groupings — so always read the SQL of every candidate before consolidating, and re-run after every Argos export.

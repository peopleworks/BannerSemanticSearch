---
slug: H2_finding_consolidation_candidates
track: H
track_name: "DataBlock Architecture & Engineering Decisions"
title: "Finding Consolidation Candidates — Programmatic Similarity Across the Catalog"
title_es: "Encontrando candidatos a consolidación — similitud programática a través del catálogo"
difficulty: 2
tags: [argos, datablock, consolidation, similarity, jaccard, tooling, catalog]
related: [H1_one_to_one_vs_consolidated, D4_shared_datablocks, D1_argos_parameters, D2_argos_assembles, H3_safe_consolidation_migration]
hook_en: "Our college's Argos catalog has ~670 DataBlocks. Some of them are near-duplicates of each other — same SQL shape, same tables, same fields, one filter different. Finding them by hand means eyeballing 670 × 669 / 2 ≈ 224,000 pairs. A similarity tool can scan the whole catalog in seconds and surface the top candidates ranked by what matters. Here is how it works, what it found, and what to do with the list."
hook_es: "El catálogo de Argos de nuestra institución tiene ~670 DataBlocks. Algunos son casi duplicados entre sí — misma forma SQL, mismas tablas, mismos campos, un filtro diferente. Encontrarlos a mano significa revisar 670 × 669 / 2 ≈ 224,000 pares. Una herramienta de similitud puede escanear todo el catálogo en segundos y mostrar los mejores candidatos ordenados por lo que importa. Aquí está cómo funciona, qué encontró y qué hacer con la lista."
takeaway_en: "A weighted Jaccard similarity tool (sql_jaccard × 0.40 + table_jaccard × 0.30 + field_jaccard × 0.20 + param_jaccard × 0.10) scans the Argos catalog and ranks DataBlock pairs by architectural similarity. SQL token overlap is the strongest signal — two DataBlocks with the same query shape almost certainly do the same kind of work. The output is a ranked shortlist for human review, NOT an automatic merge plan. Every candidate pair needs eyes on the actual SQL before consolidation work begins. Re-run after every major Argos export to catch newly accumulated duplicates."
takeaway_es: "Una herramienta de similitud Jaccard ponderada (sql_jaccard × 0.40 + table_jaccard × 0.30 + field_jaccard × 0.20 + param_jaccard × 0.10) escanea el catálogo de Argos y ordena pares de DataBlocks por similitud arquitectónica. El solapamiento de tokens SQL es la señal más fuerte — dos DataBlocks con la misma forma de consulta casi seguro hacen el mismo tipo de trabajo. El resultado es una lista corta para revisión humana, NO un plan de fusión automático. Cada par candidato necesita ojos sobre el SQL real antes de comenzar el trabajo de consolidación. Vuelve a ejecutar después de cada exportación mayor de Argos para detectar duplicados recién acumulados."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A phone screen showing a 'duplicate photos' suggestion panel with stacks of near-identical images, each pair marked with a similarity percentage and a 'Review' button; on the desk beside the phone, a printout of an Argos DataBlock similarity CSV showing parallel pair listings."
    scene: >-
      A wooden desk at warm afternoon light, a smartphone resting screen-up
      showing a "Suggestions / Duplicates" panel of a photo app. Three stacks
      of near-identical photos are visible on the screen — a sunset shot in
      burst mode, a screenshot saved three times, a portrait from two angles.
      Each stack is annotated with a small coral similarity badge ("98%",
      "100%", "94%") and a "Review" button. Beside the phone, a printed CSV
      spreadsheet lies face-up on the desk, ruled into columns showing pairs of
      DataBlock names with similarity scores ("Adjunct Faculty Degree Info | FT
      Faculty Degree Info | 0.986", "Argos Report Security-HR | Argos Report
      Security | 1.000"). A coral pen and a reading lamp at the corner. Deep
      navy office shadows, amber lamp light pooling on the desk. No people.
      Painterly, modern-office aesthetic. Conveys: the same "rank similar
      items, surface for human review" pattern works on photos and on Argos
      DataBlocks.
  - id: scoring_anatomy
    kind: svg
    beat: "what it really is"
    builder: h2_scoring_anatomy
    caption: "The four similarity dimensions stacked vertically as a weighted layer cake: sql_jaccard (40%), table_jaccard (30%), field_jaccard (20%), param_jaccard (10%). Each dimension shows two example sets with the intersection highlighted coral. Total score at the bottom."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Our college's Argos catalog has ~670 DataBlocks. Some of them are near-duplicates of each other — same SQL shape, same tables, same fields, one filter different. Finding them by hand means eyeballing 670 × 669 / 2 ≈ 224,000 pairs. A similarity tool can scan the whole catalog in seconds and surface the top candidates ranked by what matters. Here is how it works, what it found, and what to do with the list.

## The everyday analogy

Open your photo library on a modern phone. The app has a "Suggestions" or "Duplicates" section. It shows you stacks of near-identical photos with a "Merge?" button — the burst of 12 photos you took of the same sunset, the screenshot saved three times, the family photo captured from two phones at the same scene. The app does NOT silently delete duplicates. It surfaces ranked candidates and lets you decide which to keep, which to merge, which were actually different — the two sunset photos that look identical but are from different trips.

How the photo app decides what is "similar" is a similarity score combining several signals: image hash (visual content), metadata (date, location), file size, dimensions. No single signal is conclusive — two photos with identical pixels but different EXIF dates may be genuinely different versions (edited vs. original); two photos with identical EXIF but different content are probably a multi-shot burst. The app weights the signals, ranks the suggestions, and asks you to confirm.

{{figure:hero}}

Finding Argos DataBlock consolidation candidates is the same shape of problem. The catalog has ~670 DataBlocks. Some pairs are obvious duplicates — "Adjunct Faculty Degree Info" and "FT Faculty Degree Info" at 0.986 similarity: same SQL shape, same tables, same fields, just a different `WHERE pebempl_ecls_code = ...` filter. Some pairs are false positives — two reports that hit the same tables but serve genuinely different business purposes. And most pairs are not similar at all and should be ignored.

The similarity tool at `wiki/src/argos_similarity.py` plays the same role as the photo app's Suggestions panel: scan everything, rank the candidates, surface them for human review, do not auto-merge. The developer reviews the top of the list, picks the obvious duplicates, opens the SQL side by side, and decides which to consolidate using the [[D4_shared_datablocks]] pattern.

## What it really is

The tool scores every pair of DataBlocks on four similarity dimensions, combines them into a weighted score, and outputs a ranked CSV. Each dimension uses **Jaccard similarity**: `|A ∩ B| / |A ∪ B|` — how much of the combined set is shared.

**The four dimensions, in order of weight:**

1. **`sql_jaccard` × 0.40** — Jaccard on the normalized SQL token bag. The SQL is lowercased, comments stripped, string literals collapsed to `''`, and SQL stopwords removed (`SELECT`, `FROM`, `WHERE`, `AND`, `OR`, `JOIN`, `LEFT`, `RIGHT`, `ON`, `GROUP`, `BY`, `ORDER`, `HAVING`, `CASE`, `WHEN`, `THEN`, `ELSE`, `END`, `NVL`, `DECODE`, `SYSDATE`, `TRUNC`…). What remains is the structural skeleton of the query — table aliases, column names, operators, Banner-specific function calls. This is the strongest signal because two DataBlocks with the same query shape almost certainly do the same kind of work.

2. **`table_jaccard` × 0.30** — Jaccard on the set of Banner source tables, extracted from `FROM`/`JOIN` clauses and filtered to the 6–9 character lowercase Banner naming pattern. Two DataBlocks hitting `spriden`, `sgbstdn`, and `stvmajr` with high overlap are pulling from the same source data.

3. **`field_jaccard` × 0.20** — Jaccard on the set of visible output fields the DataBlock declares. Two DataBlocks exposing the same columns are likely serving similar consumer reports.

4. **`param_jaccard` × 0.10** — Jaccard on the set of `:main_*`, `:lcl_*`, `:dbn_*` parameter names extracted from the SQL. Parameters carry the user-input contract — two DataBlocks with the same parameters are likely meant to be consumed by similar reports. Weighted lowest because many DataBlocks share trivial parameter names (`:main_DD_term`, `:main_DD_pidm`) without being genuine duplicates.

**Why weight SQL highest?** SQL token overlap is the most precise signal. Table overlap alone is a weaker signal — hundreds of DataBlocks query `SPRIDEN`; that does not make them consolidation candidates. But two DataBlocks whose SQL token bags overlap 96% share the same join graph, the same filter structure, the same output shape. That is a consolidation candidate.

**Pruning.** The tool skips pairs that share zero source tables — two DataBlocks with no table overlap are not consolidation candidates by any definition, and skipping them cuts compute from ~224,000 pairs to a fraction.

{{figure:scoring_anatomy}}

**The threshold is tunable.** The default 0.50 surfaced 256 pairs in our catalog — manageable for a sprint of review work. Raise to 0.70 to see only high-confidence duplicates (~30 pairs). Lower to 0.30 to see borderline cases worth a glance.

## See it — the diagram

A weighted layer cake: four horizontal bars stacked vertically, each representing one similarity dimension. The widest bar at the top is `sql_jaccard` (40%), rendered in coral to mark it as the strongest signal. Below it: `table_jaccard` (30%), `field_jaccard` (20%), `param_jaccard` (10%). Each bar shows two small overlapping Venn-style sets — the intersection highlighted in coral, the non-overlapping portions in ink. At the bottom, the combined score is a single number: the weighted sum of the four bars above it. The visual says: four signals, one score, SQL shape does most of the work.

## Show me the code

**The tool's actual output — top 5 pairs from a real production run across 670 DataBlocks:**

```text
rank  score  datablock_a                                  datablock_b
   1  1.000  Argos Report Security-HR                     Argos Report Security
   2  1.000  Finance Security Classes with Users          Security Classes with Users
   3  1.000  FY End Salary Increase - Admin and Staff     FY End Salary Increase - FT Faculty
   4  0.991  Finance Security Classes with Users          Student Security Classes with Users
   5  0.991  Security Classes with Users                  Student Security Classes with Users
```

Pairs 2, 4, and 5 form a triangle: `Finance`, `Student`, and base `Security Classes with Users` all sit at near-1.0 similarity. Three DataBlocks, same SQL shape, same tables, same fields — three flavors of the same security-classes report, differentiated by a domain filter. One consolidated DataBlock with a discriminator column (`'FINANCE'`, `'STUDENT'`, `'BASE'`) could replace all three. That is the consolidation opportunity H1's framework exists to evaluate.

**The SQL token bag normalizer — the most novel piece of the tool:**

```python
# wiki/src/argos_similarity.py (excerpt)
def sql_token_bag(sql: str) -> set[str]:
    """Normalize SQL into a bag of tokens for Jaccard on shape."""
    s = html.unescape(sql).lower()
    s = _COMMENT.sub(" ", s)               # strip comments
    s = re.sub(r"'[^']*'", "''", s)         # collapse string literals
    tokens = _TOKEN.findall(s)              # word + number + operator
    stop = {"select", "from", "where", "and", "or", "as", "on",
            "group", "by", "order", "having", "is", "not", "null",
            "join", "left", "right", "inner", "outer", "case",
            "when", "then", "else", "end", "nvl", "decode",
            "sysdate", "trunc"}
    return {t for t in tokens if t not in stop and len(t) > 1}
```

Comments and literals encode values, not structure. SQL stopwords are shared by every query. What remains — column names, table aliases, Banner function calls, comparison operators — is the structural fingerprint. Two DataBlocks with the same fingerprint are doing the same shape of work.

**The run invocation:**

```text
python wiki/src/argos_similarity.py --threshold 0.50 --top 200
# outputs:
#   briefs/argos_similarity_candidates.csv
#   briefs/argos_similarity_summary.md
```

The tool is read-only — it never modifies the source JSON files. It is cheap to re-run after every Argos export.

## Update — v2.3 (the tool grew up)

The v1 architecture above (four weighted Jaccards) is conceptually correct and is still what produces the *score*. But running it against the real catalog surfaced limitations: 256 pairs scored high but only a handful were genuinely consolidatable. The score said "these look similar" without saying "these are *cheap* to merge". A column rename can break a calc field; a filter divergence can mean two queries serve different populations; the same DataBlock can be consumed by twelve Reports or one. None of those costs were in the v1 score.

So v2.0 → v2.3 added **cost signals alongside the similarity score**. The score still answers "do these look alike?". The new signals answer "what would it cost to merge them?". Same input data — different question. Eight additions, briefly:

1. **Transitive clusters** (v2.0) — if A~B and B~C, the tool groups `{A, B, C}` once via union-find instead of three pair rows. Clusters are the real refactor unit.
2. **Containment alongside Jaccard** (v2.0) — `|A∩B| / min(|A|, |B|)` next to Jaccard. Containment ≈ 1.0 means one DataBlock is mostly a subset of the other — the easiest "drop the subset" consolidation, hidden from plain Jaccard.
3. **TF-IDF cosine on SQL tokens** (v2.0) — replaced plain Jaccard. Rare tokens (the ones that actually discriminate near-duplicates) outweigh ubiquitous noise like `spriden_pidm` or `to_char`.
4. **Blast radius** (v2.1) — every DataBlock's `reports` list is loaded. Per pair: `total_consumers` = distinct Argos Reports a merge would touch. A pair affecting 2 Reports is a different conversation than one affecting 40.
5. **Alias contract delta** (v2.1) — Argos late-binds Reports to DataBlocks by column name (groupings, conditional print sections, calc fields, sorts all reference the alias). The script reports `alias_a_only`, `alias_b_only`, `alias_shared` so the cost of a rename is visible up front.
6. **Calc-field reverse-index** (v2.2) — each DataBlock's `calculated_fields[].expression` is parsed, identifier tokens intersected with that block's own columns. The intersection = `frozen_columns`: rename them and a calc field on this DataBlock will break. Per pair: `a_calc_at_risk` / `b_calc_at_risk` — calc dependencies that would be orphaned if that side were dropped.
7. **Clause-split SQL similarity** (v2.3) — the SQL token bag is also split at top-level WHERE / GROUP BY / ORDER BY positions (respecting parenthesis depth so subqueries stay with their enclosing clause). `select_sim` high + `where_sim` low surfaces the "same shape, different population" pattern — consolidation would require pushing filter logic to the Report side.
8. **Consolidation-cost score** (v2.3) — combines blast radius, alias delta, calc orphans, and filter divergence into a single `merge_cost` (float) and `cost_band` (`low` / `medium` / `high`). Per cluster: `avg_pair_cost`, `max_pair_cost`, and a cluster cost band.

For the operational guide — how to run the tool, how to read every column, the recommended workflow (orphans first, then `cost_band = low` clusters, then `cost_band = low` pairs, generally don't touch `high`), the gotchas — see [[H5_running_argos_similarity]].

## Where intuition fails

1. **The list is NOT a merge plan. It is a shortlist for human review.** Two DataBlocks with score 1.000 may still serve genuinely different audiences. "Adjunct Faculty Degree Info" and "FT Faculty Degree Info" produce the same shape of report but go to different department heads; consolidating them affects governance, not just SQL. Always read the actual SQL of every candidate pair before declaring them consolidatable.

2. **False positives are normal and expected.** A DataBlock that hits `SPRIDEN` + `SGBSTDN` + a small lookup may share most of its tokens with another DataBlock that hits the same tables for a different business question. The tool surfaces them anyway — the developer's job is to filter them out.

3. **False negatives are also possible — adjust the threshold.** Two DataBlocks that SHOULD consolidate may score lower than expected because one uses different table aliases (`s` vs. `spr`), different parameter names (`:term_code` vs. `:main_DD_term`), or radically different formatting. If you suspect missing candidates, lower the threshold and scan the borderline.

4. **Re-run after every major Argos export.** The catalog grows organically — every new report is a new chance for duplicates to accumulate. The tool is cheap to re-run; make it part of the quarterly Argos hygiene cycle, not a one-time exercise.

5. **The output is a working document, not a final report.** Treat the CSV as a backlog. Pick the top N each sprint, work through them with the report owners, and re-rank after each consolidation lands. The score distribution will shift as obvious duplicates are removed. [[H3_safe_consolidation_migration]] covers the safe migration path once you have chosen your candidates.

## The one-sentence takeaway

A weighted Jaccard similarity tool (sql_jaccard × 0.40 + table_jaccard × 0.30 + field_jaccard × 0.20 + param_jaccard × 0.10) scans the Argos catalog and ranks DataBlock pairs by architectural similarity. SQL token overlap is the strongest signal — two DataBlocks with the same query shape almost certainly do the same kind of work. The output is a ranked shortlist for human review, NOT an automatic merge plan. Every candidate pair needs eyes on the actual SQL before consolidation work begins. Re-run after every major Argos export to catch newly accumulated duplicates.

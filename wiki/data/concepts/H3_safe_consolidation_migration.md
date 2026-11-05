---
slug: H3_safe_consolidation_migration
track: H
track_name: "DataBlock Architecture & Engineering Decisions"
title: "Safe Consolidation Migration — How to Merge N DataBlocks into One Without Breaking Anyone"
title_es: "Migración segura de consolidación — cómo fusionar N DataBlocks en uno sin romper a nadie"
difficulty: 3
tags: [argos, datablock, consolidation, migration, rollback, parallel-verification, discriminator]
related: [H1_one_to_one_vs_consolidated, H2_finding_consolidation_candidates, D4_shared_datablocks, D2_argos_assembles, H4_when_one_to_one_wins]
hook_en: "The decision to consolidate has been made. The candidates have been identified. Now comes the part where things actually break — rewiring consuming reports to a new DataBlock without the numbers drifting, without a user opening a report to wrong totals, without an emergency rollback nobody has practiced. The safe pattern is not one big swap. It is five sequential phases, every one reversible, and a rule that the old DataBlocks stay alive until the new one has earned every consumer's trust."
hook_es: "La decisión de consolidar está tomada. Los candidatos han sido identificados. Ahora viene la parte donde las cosas realmente se rompen — recablear reportes consumidores a un nuevo DataBlock sin que los números deriven, sin que un usuario abra un reporte con totales incorrectos, sin un rollback de emergencia que nadie ha practicado. El patrón seguro no es un gran intercambio. Son cinco fases secuenciales, cada una reversible, y una regla: los DataBlocks antiguos permanecen vivos hasta que el nuevo se haya ganado la confianza de cada consumidor."
takeaway_en: "Safe DataBlock consolidation follows five sequential phases, each with a rollback path: (1) Inventory every consumer report and its owner. (2) Shadow-build the new consolidated DataBlock alongside the originals — old DataBlocks remain alive and untouched. (3) Parallel-verify every consumer by running old and new output side by side until they match exactly. (4) Gradual cutover — migrate consumers one at a time over weeks, not a batch over a weekend. (5) Deprecate old DataBlocks only after a 1–2 cycle confidence window. The old DataBlocks stay alive through Phase 4 — that is the safety net. Delete nothing until every consumer has proven itself in production."
takeaway_es: "La consolidación segura de DataBlocks sigue cinco fases secuenciales, cada una con ruta de reversión: (1) Inventariar cada reporte consumidor y su dueño. (2) Construir en sombra el nuevo DataBlock consolidado junto a los originales — los DataBlocks antiguos permanecen vivos e intactos. (3) Verificar en paralelo cada consumidor ejecutando la salida antigua y nueva lado a lado hasta que coincidan exactamente. (4) Corte gradual — migrar consumidores uno a la vez durante semanas, no en lote durante un fin de semana. (5) Deprecar DataBlocks antiguos solo después de una ventana de confianza de 1–2 ciclos. Los DataBlocks antiguos permanecen vivos durante la Fase 4 — esa es la red de seguridad. No borres nada hasta que cada consumidor haya demostrado su funcionamiento en producción."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Two apartments side by side in a building cutaway: the old one partially packed with coral-labeled moving boxes, the new one half-furnished with matching boxes already arrived; both lit, both alive; a calendar on the wall between them shows a one-week overlap highlighted in coral."
    scene: >-
      A cutaway view of an apartment building at warm afternoon light, two
      adjacent units visible side by side through their open front doors. LEFT
      unit (the old apartment): partially packed, half-emptied bookshelves, a
      few cardboard moving boxes stacked by the door with coral hand-lettered
      labels ("KITCHEN," "BOOKS"), a lamp still lit, a kettle on the stove.
      RIGHT unit (the new apartment): half-furnished, the same coral-labeled
      boxes already in place against an empty wall, a sofa being arranged, a
      lamp lit. Between the two units, a calendar pinned to the hallway wall
      shows seven days highlighted in coral with the label "overlap week." Both
      apartments have light spilling from their windows — both alive. Deep navy
      hallway shadows, amber lamp light from each unit. No people (just the
      in-progress move). Painterly, mid-move aesthetic. Conveys: both spaces
      functional in parallel; gradual transfer; safety from overlap; nothing
      committed until everything has moved.
  - id: migration_phases
    kind: svg
    beat: "what it really is"
    builder: h3_migration_phases
    caption: "The five-phase migration as a horizontal timeline: Inventory, Shadow Build, Parallel Verification, Gradual Cutover, Deprecation. Each phase shows old (amber) and new (coral) DataBlocks; the cutover phase shows consumer reports migrating one at a time; deprecation shows the old DataBlocks fading from amber to grey."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

The decision to consolidate has been made. The candidates have been identified. Now comes the part where things actually break — rewiring consuming reports to a new DataBlock without the numbers drifting, without a user opening a report to wrong totals, without an emergency rollback nobody has practiced. The safe pattern is not one big swap. It is five sequential phases, every one reversible, and a rule that the old DataBlocks stay alive until the new one has earned every consumer's trust.

## The everyday analogy

A careful renter does not give up the old apartment the day they get the keys to the new one. They lease the new place starting one week before the old lease ends. For seven days, both apartments are alive. The renter moves boxes over in batches — first the books, then the kitchen, then the bedroom — testing as they go. If the new apartment has a problem (the water pressure is bad, the outlets do not work, the lock sticks), they have somewhere to sleep tonight while they sort it out. By day seven, every box has moved, every utility is transferred, the new place is functioning, and the old apartment is empty. Only then do they turn in the keys.

{{figure:hero}}

Consolidating Argos DataBlocks works exactly the same way. The new consolidated DataBlock is built alongside the originals — both alive at the same time. Consuming reports migrate one at a time from old to new, each one verified. The old DataBlocks stay registered, queryable, fully functional, for the entire migration window. Only after every consumer has been switched and verified do the old DataBlocks get archived. If a consumer migration discovers a bug — a column the new DataBlock forgot, a filter that does not compose correctly — the consumer rolls back to the old DataBlock instantly. The old apartment is still leased.

The discipline is the same as moving. Inventory what you have. Build the new place before you commit to leaving the old. Verify each box arrived intact. Move in batches. Decommission only when the move is fully done. No big-bang swaps. No "I will figure it out when I get there." Every step has a rollback path.

## What it really is

Five sequential phases. Each has a clear deliverable and a rollback path. None is optional.

**Phase 1 — Inventory the consumers.** Before building anything new, list every report that consumes each of the DataBlocks being merged. Use the Argos designer's "where is this DataBlock used?" view or the BSS schema search as the source of truth. The deliverable: a spreadsheet with one row per consumer report — which DataBlock it consumes today, which department owns the report, how often it runs. This is the migration's punch list. Rollback: trivial — you have written nothing yet.

**Phase 2 — Shadow-build the new consolidated DataBlock.** Build the new DataBlock alongside the originals using [[D4_shared_datablocks]]'s `UNION ALL` + discriminator pattern. The new DataBlock produces the same columns as the originals (plus the discriminator column) and exposes every filter and parameter the consumers need. Critically, do NOT touch the original DataBlocks. They remain alive, registered, and consumable. Rollback: delete the new DataBlock; nothing else changes.

**Phase 3 — Parallel verification.** For each consumer report, run it twice: once against the old DataBlock, once against the new (with the appropriate discriminator filter). The outputs must be identical — same row count, same column values, same totals. Differences mean the new DataBlock has not faithfully reproduced the old logic; fix the new DataBlock until equivalence holds for every consumer. The deliverable is a verification log: one entry per consumer, reporting "equivalent" or "differs in column X, fix Y." Rollback: trivial; nothing has changed in production.

**Phase 4 — Gradual cutover.** Once every consumer has passed parallel verification, migrate the consumers one at a time. For each: change the consumer's DataBlock reference to the new one, add `WHERE layout = '<discriminator>'`, re-run the report, and confirm it produces the same output it did in Phase 3. Schedule the cutovers over several weeks if the catalog is large; do not batch them in one weekend. Each migrated consumer is its own change with its own rollback. **The old DataBlocks remain alive throughout this phase** — unmigrated consumers continue to use them.

**Phase 5 — Deprecation.** Only after every consumer has been cut over for a confidence window — typically 1–2 monthly cycles — archive the old DataBlocks. Mark them inactive in the Argos catalog; do not delete immediately. Keep the archived DataBlocks queryable for 6–12 months as insurance. After the confidence window AND a sweep of every Argos report for residual references to the old names, the old DataBlocks can finally be deleted. The migration is complete only when the deprecated DataBlocks are gone — and only then.

{{figure:migration_phases}}

## See it — the diagram

A horizontal timeline read left to right. Five phases, each a labeled segment. Phase 1 (Inventory) shows a spreadsheet icon with consumer rows. Phase 2 (Shadow Build) shows two DataBlock icons side by side — an amber one labeled "old (alive)" and a coral one labeled "new (shadow)." Phase 3 (Parallel Verification) shows two output tables side by side with a green checkmark between them. Phase 4 (Gradual Cutover) shows consumer report icons migrating one at a time from the amber column to the coral column, with arrows and timestamps. Phase 5 (Deprecation) shows the amber DataBlock icon fading from amber to grey, then disappearing. Below the timeline, a single rule spans all five phases: "Old DataBlocks stay alive through Phase 4."

## Show me the code

The parallel-verification query — the workhorse of Phase 3. For each consumer report, run old and new output side by side and diff them:

```sql
-- Parallel verification: compare old DataBlock output to new
-- consolidated DataBlock output, row by row. Anything that differs
-- is a migration defect to fix before cutover.

WITH old_output AS (
  -- The SQL from the OLD DataBlock, parameterized for this
  -- consumer's typical filter set.
  SELECT student_id, course_code, credit_hours, fund_code
  FROM   old_datablock_for_consumer_a
  WHERE  term_code = :main_DD_term
),
new_output AS (
  -- The SQL from the NEW consolidated DataBlock, filtered to
  -- this consumer's discriminator slice.
  SELECT student_id, course_code, credit_hours, fund_code
  FROM   new_consolidated_datablock
  WHERE  term_code = :main_DD_term
    AND  layout    = 'CONSUMER_A'
)
SELECT 'in old not new' AS diff_type, student_id, course_code,
       credit_hours, fund_code
FROM   old_output
EXCEPT
SELECT 'in old not new', student_id, course_code,
       credit_hours, fund_code
FROM   new_output

UNION ALL

SELECT 'in new not old', student_id, course_code,
       credit_hours, fund_code
FROM   new_output
EXCEPT
SELECT 'in new not old', student_id, course_code,
       credit_hours, fund_code
FROM   old_output;

-- Empty result set = perfect equivalence = ready to cut over.
-- Any non-empty result = defect; fix the new DataBlock and re-run.
```

The EXCEPT pattern catches both directions: rows the old DataBlock produced that the new one missed, and rows the new one produced that the old one never would. Both are defects. An empty result set is the only acceptable outcome.

**The consumer cutover — before and after in the Argos report's DataBlock SQL:**

```sql
-- BEFORE (consumer report references the OLD dedicated DataBlock):
SELECT student_id, course_code, credit_hours
FROM   old_datablock_for_consumer_a
WHERE  term_code = :main_DD_term;

-- AFTER (consumer report references the NEW consolidated
-- DataBlock, with the discriminator filter):
SELECT student_id, course_code, credit_hours
FROM   new_consolidated_datablock
WHERE  term_code = :main_DD_term
  AND  layout    = 'CONSUMER_A';   -- discriminator filter
```

The consumer's parameters and output columns are unchanged. The user of the consumer report never sees the migration. They open the report on Monday, it produces the same numbers it always did. The only thing that changed is which DataBlock the report queries.

## Where intuition fails

1. **The old DataBlock stays alive during the migration.** The single biggest mistake is deleting the old DataBlock "to clean up" before every consumer has cut over and spent time in production. Without the old DataBlock as a rollback target, the first consumer that breaks has no recovery path. Old DataBlocks are not deprecated until Phase 5; do not touch them earlier.

2. **Parallel verification must cover every consumer, not a sample.** A consumer report that uses a rarely-exercised parameter combination may produce different output under the new DataBlock even if 95% of consumers verify clean. Run Phase 3 for every consumer with every typical parameter set. The verification log is the artifact that makes the migration trustworthy.

3. **The discriminator column must match both directions exactly.** The new DataBlock emits a `layout` column with a literal per branch (`'CONSUMER_A'`, `'CONSUMER_B'`, etc.). The consumer's filter must match that literal exactly — case-sensitive, no leading or trailing spaces. A mismatch produces zero rows silently, which the on-call will not notice until the report is opened. Standardize the discriminator vocabulary up front and document it in a comment in the consolidated DataBlock's SQL.

4. **Gradual cutover over weeks beats batched cutover over a weekend.** A batched cutover means every breakage hits at once; the team is swamped on Monday. A gradual cutover spreads the breakage risk and gives the team time to recover between consumers. The total clock-time is longer, but the per-incident severity is lower — and each incident has a rollback path independent of the others.

5. **Schedule the deprecation phase deliberately, not by forgetfulness.** Phase 5 — the actual deletion of old DataBlocks — needs a calendar reminder, not "we will get to it." If the team forgets, the old DataBlocks accumulate and the catalog stays cluttered with deprecated artifacts. Treat the deletion as a scheduled task with a sign-off, not a cleanup that happens when someone notices. The migration is not complete until the deprecated DataBlocks are gone and the catalog reflects the consolidated state.

## The one-sentence takeaway

Safe DataBlock consolidation follows five sequential phases, each with a rollback path: (1) inventory every consumer report and its owner, (2) shadow-build the new consolidated DataBlock alongside the originals — old DataBlocks remain alive and untouched, (3) parallel-verify every consumer by running old and new output side by side until they match exactly, (4) gradual cutover — migrate consumers one at a time over weeks, not a batch over a weekend, (5) deprecate old DataBlocks only after a 1–2 cycle confidence window. The old DataBlocks stay alive through Phase 4 — that is the safety net. Delete nothing until every consumer has proven itself in production.

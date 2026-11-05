---
slug: D4_shared_datablocks
track: D
track_name: "The craft of Argos"
title: "Shared DataBlocks — One SQL, Many Reports"
title_es: "DataBlocks compartidos — un SQL, muchos reportes"
difficulty: 2
tags: [argos, datablock, union-all, discriminator, shared-sql, financial-aid]
related: [D1_argos_parameters, D2_argos_assembles, D3_seven_patterns]
hook_en: "You have two reports that need the same underlying data — a summary and a detail view, both backed by the same financial aid transactions. You could write two DataBlocks. Two SQL bodies. Two sets of filters. Two copies of business logic that will drift apart the first time someone updates one and forgets the other. Or you could write one DataBlock with a discriminator column and let the consumer reports filter their slices. That is the shared-DataBlock pattern, and it is how two of our financial aid reports work."
hook_es: "Tienes dos reportes que necesitan los mismos datos subyacentes — una vista resumen y una vista detalle, ambas respaldadas por las mismas transacciones de ayuda financiera. Podrías escribir dos DataBlocks. Dos cuerpos SQL. Dos juegos de filtros. Dos copias de lógica de negocio que divergirán la primera vez que alguien actualice una y olvide la otra. O puedes escribir un solo DataBlock con una columna discriminadora y dejar que los reportes consumidores filtren sus porciones. Ese es el patrón de DataBlock compartido, y así funcionan dos de nuestros reportes de ayuda financiera."
takeaway_en: "A shared DataBlock uses UNION ALL plus a discriminator column to serve multiple report layouts from a single SQL body. One join graph, one set of business rules, one place to change when the logic updates. Each consumer report filters by the discriminator to get its slice."
takeaway_es: "Un DataBlock compartido usa UNION ALL más una columna discriminadora para servir múltiples layouts de reporte desde un solo cuerpo SQL. Un solo grafo de joins, un solo juego de reglas de negocio, un solo lugar que cambiar cuando la lógica se actualiza. Cada reporte consumidor filtra por el discriminador para obtener su porción."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A school multipurpose room photographed from four angles in one collage: chapel mode (chairs in rows), lunch mode (cafeteria tables out), gym mode (floor markings visible), theater mode (chairs facing the stage). Same room, four functions."
    scene: >-
      A wide-format collage of one school multipurpose room photographed in
      four configurations, each quadrant showing the same architectural bones
      — the same tall windows, the same beam pattern on the ceiling, the same
      polished wooden floor, the same lighting rig. Top-left quadrant: chapel
      mode with folding chairs in neat rows facing a podium and a small
      cross. Top-right quadrant: lunch mode with long cafeteria tables and
      benches, trays and water pitchers set out. Bottom-left quadrant: gym
      mode with court markings visible on the floor, a basketball hoop folded
      down from the wall. Bottom-right quadrant: theater mode with chairs
      arranged facing a stage, drapes drawn, a spotlight rig visible. A
      single coral schedule card hovers in the center of the collage,
      handwritten in neat lettering: "8 AM Chapel · 11:30 Lunch · 3 PM Gym ·
      7 PM Theater." Soft amber afternoon light through the windows in each
      quadrant. No people in any of the four. Painterly, school-architecture
      aesthetic. Conveys: one physical infrastructure, four functions, one
      schedule that says which function runs when.
  - id: union_anatomy
    kind: svg
    beat: "what it really is"
    builder: d4_union_anatomy
    caption: "The SQL shape: three SELECT branches stacked vertically, each ending in 'AS layout' with a coral-highlighted literal ('SUMMARY', 'DETAIL', 'EXCEPTION'); the three branches joined by UNION ALL; below, three consumer reports each filtering by their layout value."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You have two reports that need the same underlying data — a summary and a detail view, both backed by the same financial aid transactions. You could write two DataBlocks. Two SQL bodies. Two sets of filters. Two copies of business logic that will drift apart the first time someone updates one and forgets the other. Or you could write one DataBlock with a discriminator column and let the consumer reports filter their slices. That is the shared-DataBlock pattern, and it is how two of our financial aid reports work.

## The everyday analogy

Walk into the multipurpose room on a Monday morning at 8 AM and it is set up as a chapel — folding chairs in rows, a podium at the front. By 11:30 the chairs are stacked along the walls and long cafeteria tables roll out from the closet — it is the lunch room for 200 students. At 3 PM the tables are folded away and the floor markings become visible — it is the basketball court for after-school practice. At 7 PM the chairs come back out facing the other direction — it is the theater for the spring play.

Same room. Same dimensions. Same lighting rig. Same HVAC. Four uses, on one shared infrastructure, scheduled by a single calendar that says which configuration runs at which time. The calendar is the discriminator: "It is 8 AM Monday — therefore chapel mode."

{{figure:hero}}

A shared Argos DataBlock works exactly the same way. The underlying SQL is the room. The various report layouts that consume it — the summary view, the detail view, the exception-only view — are the chapel, the lunch room, the basketball court, the theater. The discriminator column is the schedule that says "this row is for the summary layout, this row is for the detail layout, this row is for both." Each report layout filters by the discriminator and renders only its slice. One physical room, many functions, no duplicated furniture.

## What it really is

The shared-DataBlock pattern has one SQL body that `UNION ALL`s multiple `SELECT` statements together, each producing rows in a consistent column shape, with a **discriminator column** that tags each row by its intended layout. The downstream report filters on that discriminator to get its slice.

**Why `UNION ALL`, not `UNION`.** `UNION` removes duplicates and forces a sort — expensive on large datasets. `UNION ALL` simply concatenates the result sets. Since the discriminator column already distinguishes rows, duplicates are intentional and `UNION ALL` is the correct — and faster — choice.

**Column shape must match.** Every branch of the `UNION ALL` must produce the same columns in the same order with compatible types. If one branch is missing a column, use `NULL AS missing_col` to keep the shape. If types differ, cast explicitly — Oracle's implicit conversion will not save you.

**The discriminator column** is a constant per branch — usually a short text code: `'SUMMARY'`, `'DETAIL'`, `'EXCEPTION'`. Each branch hardcodes its label. No data-dependent logic. The consumer report filters by it in its own WHERE clause: `WHERE layout = 'SUMMARY'`.

**One source of truth.** The shared join graph, the shared WHERE filters, the shared business rules all live in the DataBlock SQL. If the underlying filter logic changes — a new fund code, a different effective date — you change ONE DataBlock, and all the consuming reports update. Each downstream layout is a presentation choice over the same dataset.

{{figure:union_anatomy}}

## See it — the diagram

The UNION ALL shape is a stack of SELECT blocks, each ending in the same discriminator column with a different literal value. The blocks are visually identical in structure but differ in aggregation level, included columns, and the constant that goes into `layout`. Below the stack, the consumer reports each connect to exactly one discriminator value — one block per layout. The diagram makes the contract visible: the DataBlock produces tagged rows; the consumers filter by tag. Add a new layout by adding a new branch and a new consumer that filters on the new tag.

## Show me the code

A financial-aid DataBlock that serves a summary view and a detail view from one SQL body:

```sql
-- Shared DataBlock: one SQL feeding multiple FA report layouts.
-- The discriminator column 'layout' tags each row's intended
-- consumer. Downstream reports filter by :main_DD_layout.

-- Branch 1: SUMMARY rows (one per student-term-fund).
SELECT 'SUMMARY'                  AS layout,
       r.rprawrd_pidm             AS pidm,
       r.rprawrd_aidy_code        AS aid_year,
       r.rprawrd_fund_code        AS fund_code,
       SUM(r.rprawrd_offer_amt)   AS amount,
       NULL                       AS award_status,
       NULL                       AS detail_seq
FROM   rprawrd r
WHERE  r.rprawrd_aidy_code = :main_DD_aid_year
GROUP BY r.rprawrd_pidm, r.rprawrd_aidy_code, r.rprawrd_fund_code

UNION ALL

-- Branch 2: DETAIL rows (one per individual award action).
SELECT 'DETAIL'                   AS layout,
       r.rprawrd_pidm             AS pidm,
       r.rprawrd_aidy_code        AS aid_year,
       r.rprawrd_fund_code        AS fund_code,
       r.rprawrd_offer_amt        AS amount,
       r.rprawrd_award_status     AS award_status,
       r.rprawrd_seq_no           AS detail_seq
FROM   rprawrd r
WHERE  r.rprawrd_aidy_code = :main_DD_aid_year;
```

The summary branch aggregates; the detail branch shows individual rows. Both share the same `aid_year` filter, the same table, the same column shape. The `layout` column is the discriminator. Notice `NULL` fillers in the summary branch for columns that only the detail branch populates — that is what keeps the column shape consistent.

The consumer reports filter by it:

```sql
-- Summary report's layout WHERE clause:
WHERE layout = 'SUMMARY'

-- Detail report's layout WHERE clause:
WHERE layout = 'DETAIL'
```

A financial aid family in our own catalog uses exactly this shape — one DataBlock, multiple report consumers.

## Where intuition fails

1. **Column shape mismatch breaks silently in some edge cases.** If branch 1 has 7 columns and branch 2 has 6, Oracle errors at parse time — loud failure, easy fix. But if branch 2 has 7 columns of subtly different types (NUMBER vs VARCHAR2 in the same position), Oracle attempts implicit conversion and may succeed with wrong data. Always declare explicit types via `CAST(... AS NUMBER(12,2))` or `TO_CHAR(...)` to match the branches.

2. **`UNION` instead of `UNION ALL` is silently slow.** `UNION` forces a distinct sort across the entire combined result set, which on multi-million-row data can add minutes. Always use `UNION ALL` for shared DataBlocks — the discriminator column already makes the rows distinct.

3. **The discriminator must be a literal, not a column.** Putting `r.some_column AS layout` produces rows where the layout value depends on data, and the consumer report's filter breaks unpredictably. The discriminator is `'SUMMARY'`, `'DETAIL'`, etc. — a hardcoded string, one per branch.

4. **Each branch is its own query against the source.** A 5-branch shared DataBlock executes 5 SELECTs against the same source table and concatenates. If the source is large, this is 5x the I/O. Add indexes on the shared filter columns, and consider materializing the source into a temp table that all branches read from if the DataBlock is part of a scheduled report chain.

5. **Consumer reports must stay in sync with the DataBlock.** Add a new branch without updating each consumer's filter, and the new rows leak into every report. Remove a branch without updating the corresponding consumer, and that report breaks with empty results. Treat the discriminator vocabulary as a contract — document every consumer and its layout filter in a leading SQL comment.

## The one-sentence takeaway

A shared DataBlock uses `UNION ALL` plus a discriminator column to serve multiple report layouts from a single SQL body. One join graph, one set of business rules, one place to change when the logic updates. Each consumer report filters by the discriminator to get its slice.

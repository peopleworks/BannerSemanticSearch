---
slug: G4_position_dimension
track: G
track_name: "Building a college warehouse"
type: guide
order: 4
title: "Build the Position Dimension — SCD Type 2 and the Discipline of History"
title_es: "Construir la dimensión de posición — SCD Type 2 y la disciplina de la historia"
difficulty: 3
tags: [warehouse, kimball, dim-position, scd-type-2, banner, nbbposn]
related: [G3_date_dimension, G5_position_budget_fact, F4_slowly_changing, A1_pidm, B3_effective_max]
hook_en: "A position's title changes — and your warehouse must remember both versions, so a query about last year reports last year's title, not today's. That is Slowly Changing Dimension Type 2, and getting it right once is the difference between a warehouse you trust and one you have to apologize for."
hook_es: "El título de una posición cambia — y tu warehouse debe recordar ambas versiones, para que una consulta sobre el año pasado reporte el título de entonces, no el de hoy. Eso es Slowly Changing Dimension Type 2, y hacerlo bien una vez es la diferencia entre un warehouse confiable y uno por el que tienes que disculparte."
takeaway_en: "Type 2 is the discipline of remembering — every change becomes a new row, every fact points to the version that was true at its moment."
takeaway_es: "Type 2 es la disciplina de recordar — cada cambio es una fila nueva, cada hecho apunta a la versión que era cierta en su momento."
figures:
  - id: scd_type2
    kind: svg
    beat: "build it"
    builder: g4_scd_type2
    caption: "One position (code 100123) over time — three versions, three surrogate keys, three rows in dim_position. The fact for each month points to whichever version was current that month."
  - id: anatomy
    kind: svg
    beat: "build it"
    builder: g4_position_anatomy
    caption: "One row of dim_position — identity columns, classification attributes, status flags, and the four SCD-Type-2 control columns that make versioning work."
status: drafted
author: "Pedro Hernández"
created: 2026-05-25
---

## Goal

By the end of this step you will have:

- A populated **`dim_position`** table with one row **per version of
  every position** ever active at the college. For ~600 currently-active
  positions plus historical versions, expect ~1,500–2,500 rows total —
  still tiny.
- A working **SCD Type 2** pattern: every change to a position
  (title, classification, grade, status) creates a new row with a new
  surrogate key, and the old row gets retired. The fact table will
  always point to the version that was current at the fact's date.
- A **Windmill flow** with two scripts — one for the initial load
  (run once), one for the incremental load (run on a schedule, daily
  is plenty).
- A working understanding of the **Position ≠ Job ≠ Employee**
  discipline: this dimension stores the *slot*, not the person
  filling it.

The grain of `dim_position` is one row per (position-code, version).
Banner thinks of position 100123 as one entity that changes over time;
the warehouse thinks of it as a stream of versioned snapshots, each
with its own surrogate key.

## Before you start

You should have:

- **Completed [[G3_date_dimension]]** — `dim_date` is loaded and
  reachable from the warehouse target.
- **Read [[F4_slowly_changing]]** if it exists, or the
  Kimball-canonical SCD chapter. Type 2 is the version this dimension
  uses; Type 1 (overwrite) and Type 3 (extra column) come up in the
  Watch-Out section.
- **Familiarity with `NBBPOSN`** — the position master table. Open one
  row in your SQL tool and look at the columns: `nbbposn_posn`,
  `nbbposn_title`, `nbbposn_pcls_code`, `nbbposn_ecls_code`,
  `nbbposn_table`, `nbbposn_grade`, `nbbposn_status`. Unlike most
  Banner master tables (see [[A5_effective_dating]]), `NBBPOSN` keeps
  only today's values, with no effective date. That is exactly why the
  warehouse has to keep the history itself.
- **Confirmation that your warehouse target supports SCD-friendly
  patterns** — specifically, that `effective_end_date` can be `NULL`
  (or a far-future sentinel like `9999-12-31`) without breaking the
  query patterns the analytic layer uses.

You do *not* need `NBRJOBS` (job assignments — that powers
`dim_employee` and the fact's employee_key) or `PWVEMPL` (employee
attributes) for this step. Those come in G5 when the fact is built.

## Build it

A Type 2 dimension has three jobs at once:

1. Record the **current** version of every entity (the row with
   `current_flag = TRUE` is what the live system shows).
2. Preserve every **prior** version, with the dates each was valid,
   so historical facts still resolve to the historical truth.
3. Hand a **stable surrogate key** to every version so the fact table
   can point at the right one without ambiguity.

The shape of the table looks like this. Every column falls into one of
four groups — identity (which position), classification (what it is),
status (what state it's in), and SCD control (when this version is
valid).

{{figure:anatomy}}

```sql
-- dim_position - Type 2 SCD. One row per (position, version).
CREATE TABLE dim_position (
    -- SCD control
    position_key            INTEGER     PRIMARY KEY,    -- surrogate
    effective_start_date    DATE        NOT NULL,       -- this version starts
    effective_end_date      DATE,                       -- NULL = still current
    current_flag            BOOLEAN     NOT NULL,       -- TRUE for one row per code
    -- identity (the natural key + descriptive labels)
    position_code           VARCHAR(8)  NOT NULL,       -- Banner's NBBPOSN_POSN
    position_title          VARCHAR(60) NOT NULL,
    -- classification
    pclass_code             VARCHAR(8),                 -- NBBPOSN_PCLS_CODE
    pclass_desc             VARCHAR(60),
    eclass_code             VARCHAR(4),                 -- employee class (F/P)
    salary_grade            VARCHAR(8),                 -- NBBPOSN_GRADE
    -- status
    position_status         VARCHAR(2)  NOT NULL,       -- NBBPOSN_STATUS, e.g. A, C, I
    is_active               BOOLEAN     NOT NULL,
    -- provenance
    source_updated_at       TIMESTAMP   NOT NULL        -- when ETL last touched
);
CREATE UNIQUE INDEX ux_dim_position_current
    ON dim_position (position_code) WHERE current_flag = TRUE;
```

The partial unique index is the most important line in the file. It
enforces — at the schema level, not by convention — that **exactly one
row per position code has `current_flag = TRUE`**. If your ETL ever
tries to mark two versions current at the same time, the database
refuses the write. That single line catches a class of bugs that
otherwise hides for months.

**Initial load.** Run once, from a snapshot of `NBBPOSN`:

```sql
-- Seed dim_position from current NBBPOSN. Each position gets ONE row
-- with effective_start = its creation date (or a default historical
-- date if creation is unknown), current_flag = TRUE, end = NULL.
INSERT INTO dim_position (
    position_key, effective_start_date, effective_end_date, current_flag,
    position_code, position_title, pclass_code, salary_grade, eclass_code,
    position_status, is_active, source_updated_at)
SELECT  nextval('dim_position_key_seq')          AS position_key,
        COALESCE(nbbposn_activity_date,
                 DATE '2010-01-01')              AS effective_start_date,
        NULL                                     AS effective_end_date,
        TRUE                                     AS current_flag,
        nbbposn_posn                             AS position_code,
        nbbposn_title                            AS position_title,
        nbbposn_pcls_code                        AS pclass_code,
        nbbposn_grade                            AS salary_grade,
        nbbposn_ecls_code                        AS eclass_code,
        nbbposn_status                           AS position_status,
        (nbbposn_status = 'A')                   AS is_active,
        CURRENT_TIMESTAMP                        AS source_updated_at
FROM    banner.nbbposn;
```

**Incremental load.** Run daily. For each position in Banner, compare
the source attributes to the current `dim_position` row. If they
match, do nothing. If they differ, retire the old row and insert a new
one — that is the Type 2 dance:

```sql
-- Find positions whose source row differs from our current version.
-- A change in any of (title, pclass, grade, eclass, status) triggers
-- a new SCD version.
WITH banner_now AS (
    SELECT nbbposn_posn        AS position_code,
           nbbposn_title        AS title,
           nbbposn_pcls_code    AS pclass,
           nbbposn_grade        AS grade,
           nbbposn_ecls_code    AS eclass,
           nbbposn_status       AS status
    FROM   banner.nbbposn),
changed AS (
    SELECT b.*
    FROM   banner_now b
    JOIN   dim_position d
           ON d.position_code = b.position_code
          AND d.current_flag  = TRUE
    WHERE  (d.position_title, d.pclass_code, d.salary_grade,
            d.eclass_code, d.position_status)
        <> (b.title, b.pclass, b.grade, b.eclass, b.status))
-- Step 1: retire the old version.
UPDATE dim_position
SET    current_flag = FALSE,
       effective_end_date = CURRENT_DATE
WHERE  current_flag = TRUE
  AND  position_code IN (SELECT position_code FROM changed);

-- Step 2: insert the new version.
INSERT INTO dim_position (
    position_key, effective_start_date, effective_end_date, current_flag,
    position_code, position_title, pclass_code, salary_grade, eclass_code,
    position_status, is_active, source_updated_at)
SELECT  nextval('dim_position_key_seq'), CURRENT_DATE, NULL, TRUE,
        c.position_code, c.title, c.pclass, c.grade, c.eclass,
        c.status, (c.status = 'A'), CURRENT_TIMESTAMP
FROM    changed c;
```

Wrap both steps in a single Windmill flow with a transaction so the
retire+insert is atomic — see [[A6_results_conveyor]] for the pattern
of passing results between steps and [[B4_retry_failure]] for the
retry posture.

{{figure:scd_type2}}

The figure shows the payoff: position 100123 has three versions over
two years. The August 2024 fact row points to version `position_key =
1042`. The November 2024 fact row points to `position_key = 1187`
because a title change happened in October. The April 2025 fact row
points to `position_key = 1304` because the classification changed
again in March. Each fact tells the historical truth, because each
fact points to the version that was true at *its* date.

## Verify against Banner

Two checks make the dimension trustworthy:

**Row-count parity for current rows.** The set of `dim_position` rows
with `current_flag = TRUE` must match the set of active positions in
`NBBPOSN`. Exactly. No off-by-one:

```sql
-- The count must match - and the codes must match.
WITH dim_current AS (
    SELECT position_code
    FROM   dim_position
    WHERE  current_flag = TRUE),
banner_active AS (
    SELECT nbbposn_posn AS position_code
    FROM   banner.nbbposn)
SELECT 'in dim but not banner' AS issue, position_code
FROM   dim_current
WHERE  position_code NOT IN (SELECT position_code FROM banner_active)
UNION ALL
SELECT 'in banner but not dim', position_code
FROM   banner_active
WHERE  position_code NOT IN (SELECT position_code FROM dim_current);
```

Zero rows or stop. Any row here is a load gap or a deletion the ETL
missed.

**Audit a known historical change.** Pick a position that you know
changed title or classification last year — the Budget Office can name
one. Confirm `dim_position` has multiple rows for that
`position_code`, that exactly one has `current_flag = TRUE`, that the
`effective_end_date` of the prior version equals the next version's
`effective_start_date` (no gaps), and that the most-recent version's
attributes match `NBBPOSN` today. If any of those breaks, the SCD
logic has a bug.

## Watch out

Five traps — at least three of them will bite you the first time:

1. **The "current" flag must be exactly one row per code.** The
   partial unique index in the DDL enforces this, but you can still
   write ETL code that violates it temporarily inside a transaction
   that swaps versions. Always retire the old row *before* inserting
   the new one, in the same transaction. If you reverse the order,
   you get a constraint violation that takes hours to debug.
2. **Vacant positions still get a row.** A position with no `NBRJOBS`
   assignment today is still a position; it has a budget, a title, a
   classification, and an `is_active` status. It belongs in
   `dim_position` like every other position. The "no employee" fact
   is handled by `dim_employee`'s "vacant" sentinel row, not by
   omitting the position.
3. **Late-arriving changes.** Banner occasionally back-dates a
   position attribute change — somebody marks a title effective last
   month, not today. Pure Type 2 does not naturally handle this:
   inserting a new version today loses last month's correct title.
   The pragmatic policy at our college: detect any
   `nbbposn_activity_date < CURRENT_DATE` in the incremental load,
   log a warning, and either (a) accept it as "we learned about the
   change today" or (b) hand-correct prior versions. Most teams pick
   (a) because (b) means re-loading every fact row from that date
   forward.
4. **Position recodes lose the trail.** When Banner reissues a
   `nbbposn_posn` (e.g. "100123" is retired and replaced with
   "100124" for the same actual role), pure Type 2 treats it as two
   unrelated positions. The fact rows split, the historical trail
   breaks. If recodes are common, add a `previous_position_code`
   attribute and a `lineage_id` that survives the recode. Document
   the recode policy with HR before you build the column.
5. **Do not store employee data on `dim_position`.** Tempting — "I
   know who fills this position right now, let me put `current_pidm`
   on the row." Resist. Employee data belongs in `dim_employee`. The
   moment you store the employee on the position dim, you either (a)
   create a Type 2 cascade where every employee-change versions the
   position dim, or (b) silently let the position dim lie about
   history. Both are bad. Position and employee are separate
   dimensions for a reason — keep them separate.

## The one-sentence takeaway

Type 2 is the discipline of remembering — every change becomes a new
row, every fact points to the version that was true at its moment.

---
slug: G8_second_star
track: G
track_name: "Building a college warehouse"
type: guide
order: 8
title: "The Second Star — Admissions as an Accumulating Snapshot"
title_es: "La segunda estrella — Admisiones como snapshot acumulativo"
difficulty: 3
tags: [warehouse, kimball, accumulating-snapshot, admissions, second-star, bus-matrix, conformed-dimensions, saradap]
related: [G5_position_budget_fact, F7_three_fact_types, F8_factless_facts, F4_slowly_changing, G3_date_dimension]
hook_en: "The second star is not 'another star like the first.' If G5 was a periodic snapshot, the second star should teach a DIFFERENT fact pattern — otherwise you have learned half the dimensional vocabulary at twice the cost. For our college, the deliberate second star is Admissions as an **accumulating snapshot** — one row per applicant, multiple date_keys filling in as milestones happen. And the moment you build it, the warehouse's bus matrix appears: `dim_date` is shared across both stars, and the foundation for every star that follows is laid."
hook_es: "La segunda estrella no es 'otra estrella como la primera.' Si G5 fue un snapshot periódico, la segunda debe enseñar un patrón de fact DIFERENTE — si no, has aprendido la mitad del vocabulario dimensional al doble del costo. Para nuestra institución, la segunda estrella deliberada es Admisiones como **snapshot acumulativo** — una fila por aplicante, múltiples date_keys llenándose conforme ocurren los hitos. Y el momento que la construyes, aparece el bus matrix del warehouse: `dim_date` es compartido entre ambas estrellas, y la fundación para cada estrella que sigue queda puesta."
takeaway_en: "The second star earns its right to exist by teaching what the first one could not — a new fact pattern, a conformed dimension, a worked example of the bus matrix. For our college that star is Admissions as an accumulating snapshot, and the moment it ships, the warehouse stops being one star and starts being a constellation."
takeaway_es: "La segunda estrella gana su derecho a existir enseñando lo que la primera no pudo — un nuevo patrón de fact, una dimensión conformada, un ejemplo del bus matrix. Para nuestra institución esa estrella es Admisiones como snapshot acumulativo, y el momento en que se entrega, el warehouse deja de ser una estrella y empieza a ser una constelación."
figures:
  - id: admissions_anatomy
    kind: svg
    beat: "build it"
    builder: g8_admissions_anatomy
    caption: "One row of fct_admissions_pipeline at full detail — the applicant_key, eight milestone date_keys (most NULL at insert), three lag measures, the admissions decision FK. Compare to G5's fct_position_budget anatomy — same star shape, fundamentally different row lifecycle."
  - id: bus_matrix
    kind: svg
    beat: "build it"
    builder: g8_bus_matrix
    caption: "The college warehouse's two-star bus matrix — rows are stars (Position-Budget, Admissions), columns are dimensions. dim_date is conformed across both. dim_position and dim_fund are unique to Position-Budget; dim_applicant and dim_admissions_decision are unique to Admissions. Conformed cells highlighted in coral — they are the seams that future stars will share."
status: drafted
author: "Pedro Hernández"
created: 2026-05-26
---

## Goal

By the end of this step you will have:

- A populated **`fct_admissions_pipeline`** table — an
  accumulating-snapshot fact at the grain of one row per
  prospective applicant per admit term, with date_key FKs to
  `dim_date` for each milestone (inquiry, application
  submitted, interview, decision, accepted, enrolled, plus
  any local milestones the college tracks).
- A **`dim_applicant`** dimension built from `SARADAP` and
  related admissions tables, designed to evolve into
  `dim_student` once the applicant enrolls — see the
  "expanded applicant dimension" pattern in
  [[F4_slowly_changing]].
- The first concrete **bus matrix** at our college: a table
  showing which dimensions are shared (conformed) across
  Position-Budget and Admissions, and which are unique to
  each. **`dim_date` is the conformed seam.** Future stars
  will reuse it without re-building.
- A clear understanding of what an accumulating snapshot is
  good for (short-lived processes with known milestones,
  6-15 of them) — and what it is BAD for (long-running
  processes with open lifecycles like the full degree
  journey).
- A reconciliation pattern (see [[G7_validate]]) adapted to
  the accumulating-snapshot grain: per-pipeline-stage
  counts, agreeing to Banner's Admissions Office reports.

The second star is **deliberately a different fact pattern
than the first**. The catalog already has a periodic-snapshot
worked example (G5); we do not need another one. We need a
worked example of an accumulating snapshot — the second of
Kimball's three fact types ([[F7_three_fact_types]]) — and
Admissions is the higher-ed canonical case (Kimball *The
Data Warehouse Toolkit*, 2nd ed., Ch. 12).

## Before you start

You should have:

- **G1 through G7 complete or in flight.** The first star is
  loaded, reconciled, and producing trustworthy numbers.
  Second-star work is a multiplier on first-star credibility —
  if the first star is not trusted, the second one inherits
  the distrust.
- **Read [[F7_three_fact_types]]**. The vocabulary of
  "transaction / periodic snapshot / accumulating snapshot"
  is the spine of the next paragraphs. If you have not
  internalized which pattern is which, the rest of this
  article will read as accident.
- **Read [[F4_slowly_changing]]**. The "expanded applicant
  dimension" pattern — the same surrogate continuing as the
  applicant becomes a student and (eventually) an alumnus —
  is what makes the Admissions star a foundation for
  multiple future stars, not a dead end.
- **Confirmation from the Admissions Office that the
  milestone data exists at sufficient granularity.** This is
  the single biggest risk. Kimball's textbook example has
  15 milestone date columns. Real-world `SARADAP` may have
  only 4-6 reliably populated (inquiry date, application
  submitted, decision date, enrollment date). If your
  installation only captures "submitted" and "decided," the
  accumulating snapshot collapses to two dates and loses its
  teaching power — and possibly its analytic value. **Profile
  `SARADAP` before committing to this star.** If the
  granularity is poor, switch to a simpler 4-milestone
  version, or substitute a different second-star candidate
  (Registration as factless — see [[F8_factless_facts]] and
  [[G9_registration_factless]]).

You do *not* need `dim_employee` or the HR stack — Admissions
operates on a different person population (applicants, not
employees) and uses a separate Banner module.

## Build it

An accumulating snapshot is structurally different from a
periodic snapshot in three ways:

1. **One row per entity for its entire (short) lifecycle.**
   Position-Budget had one row per (position × fund × month);
   the same position generated 12 rows per year. Admissions
   has ONE row per applicant — period. That row is revisited
   and updated as the applicant moves through milestones.
2. **Multiple date_key FKs per row, most NULL at insert.**
   Position-Budget had one date_key per row (the snapshot
   month). Admissions has 8 (or more): inquiry_date_key,
   application_date_key, interview_date_key,
   decision_date_key, accepted_date_key, enrolled_date_key,
   plus institution-specific ones (campus visit, FAFSA
   received, deposit paid).
3. **The row is UPDATED, not INSERTED.** Position-Budget
   inserts every month and never updates a prior row.
   Admissions inserts ONCE per applicant and updates that
   row repeatedly until the applicant either enrolls or
   formally declines.

These three structural differences cascade into different
DDL, different ETL, different reconciliation patterns.

{{figure:admissions_anatomy}}

### The fact table

The DDL — pared down to the milestones a Banner
installation realistically populates. The exact column set
will need confirmation with the Admissions Office:

```sql
-- fct_admissions_pipeline — accumulating snapshot.
-- One row per (applicant, admit_term). UPDATED, not inserted,
-- as milestones happen.
CREATE TABLE fct_admissions_pipeline (
    -- grain
    applicant_key             INTEGER NOT NULL
                              REFERENCES dim_applicant(applicant_key),
    admit_term_key            INTEGER NOT NULL
                              REFERENCES dim_term(term_key),

    -- milestone date_keys — most NULL at insert,
    -- fill in as the applicant progresses.
    -- Each defaults to dim_date.date_key = -1
    -- (the "Unknown / Not Yet Occurred" sentinel).
    inquiry_date_key          INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),
    application_date_key      INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),
    interview_date_key        INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),
    decision_date_key         INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),
    accepted_date_key         INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),
    enrolled_date_key         INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_date(date_key),

    -- decision dimension (Accept / Reject / Defer / Waitlist)
    admissions_decision_key   INTEGER NOT NULL DEFAULT -1
                              REFERENCES dim_admissions_decision(decision_key),

    -- lag measures — days between key milestones.
    -- Computed each time the row is updated.
    inquiry_to_application_lag    INTEGER,
    application_to_decision_lag   INTEGER,
    decision_to_enrolled_lag      INTEGER,

    -- artifact counts for self-documenting SUMs
    -- (see F8 factless fact pattern)
    application_count          INTEGER NOT NULL DEFAULT 1,
    accepted_count             INTEGER NOT NULL DEFAULT 0,
    enrolled_count             INTEGER NOT NULL DEFAULT 0,

    -- provenance
    source_loaded_at           TIMESTAMP NOT NULL,

    PRIMARY KEY (applicant_key, admit_term_key)
);
```

Notice the **"Unknown / Not Yet Occurred" sentinel** on every
date_key. NULL FKs break the join graph for downstream
reporting. Defaulting to `date_key = -1` (a real row in
`dim_date` labeled "Not Yet Occurred") makes the row safe to
join from day one. As each milestone happens, the load
updates the date_key to the actual occurrence date.

The `*_count` columns are the factless-fact "useful artifact"
from [[F8_factless_facts]] — they make
`SUM(accepted_count)` read as "applicants accepted" without
a comma-counting hack.

### The dimension table

`dim_applicant` is a Type 2 SCD on a subset of applicant
attributes that matter analytically (declared major, intended
program, residency status, high school, recruitment source).
For demographics that change rarely (date of birth, gender as
captured at application, ethnicity) Type 1 is fine — those
are stable identity facts, not slowly-changing attributes.

Crucially: **`dim_applicant` should evolve into `dim_student`
when the applicant enrolls.** The same surrogate key
continues. The applicant who became a student gets additional
attributes filled in (matriculation date, declared major as a
student, academic standing) but the surrogate is unchanged.
This is the "expanded applicant dimension" pattern from
[[F4_slowly_changing]] — the dimension's identity is the
person, not their role.

### The load pattern

Unlike G5 (which UPSERTs rows on every flow run), the
accumulating snapshot has TWO distinct load operations:

1. **Insert** — when a new applicant appears in `SARADAP`
   with an inquiry_date or application_date that has no
   matching `fct_admissions_pipeline` row yet. The insert
   fills in the milestone date_keys that are already
   known (typically inquiry and application_date if both
   exist) and leaves the rest at the `-1` sentinel.

2. **Update** — when an existing applicant's row has a new
   milestone populated in `SARADAP` (a decision was made; an
   acceptance was recorded; the applicant enrolled). The
   update sets the corresponding date_key and recomputes any
   affected lag measures.

A typical ETL implementation runs a single MERGE statement
per load batch:

```sql
MERGE INTO fct_admissions_pipeline tgt
USING staging_admissions_changes src
  ON  tgt.applicant_key  = src.applicant_key
  AND tgt.admit_term_key = src.admit_term_key
WHEN MATCHED THEN UPDATE
  SET tgt.inquiry_date_key     = COALESCE(src.inquiry_date_key,
                                          tgt.inquiry_date_key),
      tgt.application_date_key = COALESCE(src.application_date_key,
                                          tgt.application_date_key),
      tgt.interview_date_key   = COALESCE(src.interview_date_key,
                                          tgt.interview_date_key),
      tgt.decision_date_key    = COALESCE(src.decision_date_key,
                                          tgt.decision_date_key),
      tgt.accepted_date_key    = COALESCE(src.accepted_date_key,
                                          tgt.accepted_date_key),
      tgt.enrolled_date_key    = COALESCE(src.enrolled_date_key,
                                          tgt.enrolled_date_key),
      tgt.admissions_decision_key = COALESCE(src.admissions_decision_key,
                                             tgt.admissions_decision_key),
      tgt.accepted_count       = CASE WHEN src.accepted_date_key > -1
                                      THEN 1 ELSE tgt.accepted_count END,
      tgt.enrolled_count       = CASE WHEN src.enrolled_date_key > -1
                                      THEN 1 ELSE tgt.enrolled_count END,
      tgt.application_to_decision_lag =
          CASE WHEN tgt.application_date_key > -1
                AND src.decision_date_key  > -1
               THEN src.decision_date_key - tgt.application_date_key
               ELSE tgt.application_to_decision_lag END,
      -- ... other lag recomputations
      tgt.source_loaded_at = CURRENT_TIMESTAMP
WHEN NOT MATCHED THEN INSERT (...)
  VALUES (...);
```

The COALESCE pattern is the key idiom for accumulating
snapshots: **never overwrite a populated milestone with a
NULL.** If the source row's `interview_date_key` is NULL but
the target already has a non-sentinel value, the COALESCE
keeps the target's value. This protects against load batches
that pull partial information and would otherwise erase
prior milestones.

### The bus matrix

The moment the second star ships, you have a **bus matrix** —
a table showing which dimensions are conformed across stars
and which are unique to each. For our college with two stars,
the matrix is small but the principle is established:

{{figure:bus_matrix}}

`dim_date` is the conformed dimension. Position-Budget joins
to it via the month-end snapshot date; Admissions joins to it
via every milestone date_key. The same `dim_date.fiscal_year`
attribute, the same `dim_date.academic_term` rollup — both
stars use the same dimension table. A future Registration
star ([[G9_registration_factless]]) joins to it too. A future
Tuition star joins to it. The dimension was built once in
G3 and pays off every subsequent star.

The bus matrix is the warehouse's **growth contract**: every
future star is either reusing an existing dimension (zero
build cost beyond the join) or contributing a new dimension
(future stars can then reuse it). The matrix gets denser as
the warehouse matures. Conformed dimensions are how the
warehouse stops being a set of disconnected reports and
becomes a system that supports cross-domain questions ("are
applicants from high schools with higher SAT scores more
likely to enroll AND stay employed by the institution after
graduation?" — a query that crosses the Admissions star, the
Registration star, and a future Alumni-Employment star, all
joined through conformed dimensions).

### Run the load through Windmill

The Admissions load is its own Windmill flow
(`load_fct_admissions_pipeline`), structurally similar to G6
but with the MERGE-based load step instead of UPSERT. The
schedule is typically weekly or daily during admissions
season (when milestones are firing frequently) and monthly
during off-season.

Reconciliation (per [[G7_validate]]) compares per-stage
counts to Banner's Admissions Office reports:
applications_received_this_term, applications_decided,
applications_accepted, students_enrolled. Each count should
agree between the warehouse and Banner; the Admissions
Office runs these counts already and will notice instantly
if they drift.

## Verify against Banner

Three reconciliation checks, ordered by what is most likely
to catch a defect:

**1. Per-stage applicant counts agree.** For the current
admit term:

```sql
-- Warehouse-side counts per milestone.
SELECT  dt.term_code,
        SUM(application_count) AS total_applications,
        SUM(CASE WHEN accepted_date_key > -1
                 THEN 1 ELSE 0 END) AS total_accepted,
        SUM(enrolled_count) AS total_enrolled
FROM    fct_admissions_pipeline f
JOIN    dim_term dt ON dt.term_key = f.admit_term_key
WHERE   dt.term_code = '202610'
GROUP BY dt.term_code;
```

Compare to the Admissions Office's current-term dashboard.
Numbers should match to the applicant. If they do not,
either the warehouse is missing applicants (extract gap) or
counting applicants the Admissions Office does not count
(stale or test-data rows in `SARADAP`).

**2. The yield rate** (enrolled / accepted) should match
what the Admissions Office reports for this term:

```sql
SELECT  SUM(enrolled_count)::FLOAT /
        NULLIF(SUM(CASE WHEN accepted_date_key > -1
                        THEN 1 ELSE 0 END), 0) AS yield_rate
FROM    fct_admissions_pipeline f
JOIN    dim_term dt ON dt.term_key = f.admit_term_key
WHERE   dt.term_code = '202610';
```

Yield is the Admissions Office's headline number. If the
warehouse disagrees, the Admissions Office will not trust the
warehouse for anything else.

**3. Average application-to-decision lag** should match the
operational service-level the Admissions Office tracks:

```sql
SELECT  AVG(application_to_decision_lag) AS avg_decision_lag_days
FROM    fct_admissions_pipeline f
JOIN    dim_term dt ON dt.term_key = f.admit_term_key
WHERE   dt.term_code = '202610'
  AND   application_to_decision_lag IS NOT NULL;
```

The Admissions Office likely already targets a specific
turnaround (e.g., "decisions within 14 days of complete
application"). The warehouse should report the same number.

## Watch out

Five gotchas specific to accumulating snapshots:

1. **The milestone count depends on what your installation
   actually captures.** Kimball's 15-milestone example is
   aspirational. A real Banner installation may populate
   only 4-8 dates reliably. Audit `SARADAP` BEFORE building
   the DDL — `SELECT column_name, COUNT(*),
   COUNT(date_column) FROM saradap` reveals which dates are
   populated for what fraction of applicants. Build the
   fact for the milestones you actually have; do not
   over-engineer for the ones Kimball lists.

2. **NEVER overwrite a populated milestone with NULL.** The
   COALESCE pattern in the MERGE is load-bearing. A buggy
   load that does `UPDATE ... SET decision_date_key =
   src.decision_date_key` without the COALESCE will erase
   the decision date for any batch where the source row
   happens to be re-extracted before the decision is in.
   The accumulating snapshot's whole value is the history
   of when milestones happened; erasing them is catastrophic
   and silent.

3. **Lag measures must be recomputed on every update.**
   `application_to_decision_lag` depends on both
   `application_date_key` and `decision_date_key`. Set it
   only when both are populated, and recompute it whenever
   either changes. The MERGE in this article handles it for
   the most common case; verify your local load logic does
   too.

4. **The accumulating snapshot is for SHORT-LIVED processes
   only.** Applicant lifecycle (inquiry → enrollment, ~6
   months) fits perfectly. A student's full degree (4-6
   years, dozens of possible milestones) does NOT. For
   long-running processes, model a transaction fact for the
   events (course completions, term registrations) and
   optionally a periodic snapshot (term-end enrollment
   status). See [[F7_three_fact_types]] for the decision
   tree.

5. **The bus matrix is a discipline, not a deliverable.**
   It is easy to build the second star and forget to
   document that `dim_date` is conformed across both. Six
   months later, someone proposes a third star and rebuilds
   their own `dim_date_v2` because the conformation was not
   visible. Maintain a bus-matrix document (a wiki page, a
   spreadsheet, a diagram in this article) that lists every
   star and its dimensions, with conformed dimensions
   explicitly marked. The matrix is the warehouse's
   architecture-of-record.

## The one-sentence takeaway

The second star earns its right to exist by teaching what
the first one could not — a new fact pattern, a conformed
dimension, a worked example of the bus matrix. For our college
that star is Admissions as an accumulating snapshot, and the
moment it ships, the warehouse stops being one star and
starts being a constellation.

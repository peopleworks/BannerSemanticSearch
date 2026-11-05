---
slug: F7_three_fact_types
track: F
track_name: "From Banner to a warehouse"
title: "The Three Fact-Table Patterns — Transaction, Periodic, Accumulating"
title_es: "Los tres patrones de tabla de hechos — transacción, snapshot periódico, snapshot acumulativo"
difficulty: 2
tags: [warehouse, kimball, fact-patterns, transaction, periodic-snapshot, accumulating-snapshot]
related: [F2_facts_dimensions, F3_star_schema, G2_declare_the_grain, G5_position_budget_fact, G8_second_star, F8_factless_facts]
hook_en: "A fact table holds measurements. But not all measurements behave the same way. The first design decision when you model a new star is not which columns to include. It is which of three canonical patterns the fact table follows — and picking wrong means building a star that cannot answer the questions the business needs to ask."
hook_es: "Una tabla de hechos almacena mediciones. Pero no todas las mediciones se comportan igual. La primera decisión de diseño al modelar una nueva estrella no es qué columnas incluir. Es cuál de tres patrones canónicos sigue la tabla de hechos — y elegir mal significa construir una estrella que no puede responder las preguntas que el negocio necesita hacer."
takeaway_en: "Transaction facts record events. Periodic snapshots record state at regular intervals. Accumulating snapshots track an entity through milestones. The pattern IS the grain decision — pick it first."
takeaway_es: "Los hechos de transacción registran eventos. Los snapshots periódicos registran estado a intervalos regulares. Los snapshots acumulativos siguen a una entidad a través de hitos. El patrón ES la decisión del grano — elígelo primero."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A school office desk showing three filing systems side by side: a tall stack of hall-pass slips (transaction), a clipboard of weekly enrollment census forms (periodic snapshot), and a row of manila transcript folders in a wooden rack (accumulating snapshot). Three record systems, three kinds of questions, one office."
    scene: >-
      A 1950s-era school office at golden hour, polished wooden desk with
      three distinct record-keeping systems laid out side by side in warm
      amber late-day light. On the left, a tall stack of carbon-copy
      hall-pass slips, each filled out in pencil with a student name, time,
      and destination — slips are loose, stacked haphazardly, the top one
      slightly askew. In the center, a metal clipboard holding a weekly
      enrollment census form, ruled columns running across the page with
      handwritten counts for each course — "Bio 101: 23," "Calc 201: 18,"
      "CS 100: 41" — dated every Friday in neat ink. On the right, a row of
      manila transcript folders standing upright in a wooden rack, each
      labeled with a student name and showing staggered tab markers for
      "Fall 2022," "Spring 2023," "Fall 2023" — the same folder revisited
      and updated term after term. An inkpot, a fountain pen, and an old
      manual typewriter sit at the desk's far edge. Deep navy shadows pool
      in the office corners, amber sun rakes across the desk surface, a
      single coral tab on one transcript folder catches the light. No people.
      Painterly, mid-century-school aesthetic — feels like a registrar's
      office frozen in time. Conveys: three record systems run in parallel
      in the same office, each optimized for a different kind of question.
  - id: three_patterns
    kind: svg
    beat: "what it really is"
    builder: f7_three_patterns
    caption: "Three fact-table cards side by side: TRANSACTION (one row per event, append-only, never revisited), PERIODIC SNAPSHOT (one row per entity per period, inserted on schedule), ACCUMULATING SNAPSHOT (one row per entity, revisited and updated at each milestone)."
  - id: revisit_pattern
    kind: svg
    beat: "see it — the diagram"
    builder: f7_revisit_pattern
    caption: "The same applicant's row in fct_admissions_pipeline shown over time: most date_keys NULL at insert, filling in one by one as milestones occur. One row, revisited four times across six months."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

A fact table holds measurements. That much you know from [[F2_facts_dimensions]].
But not all measurements behave the same way. A payroll transaction happens once
and is never touched again. A monthly budget snapshot is taken on schedule
whether anything changed or not. An admissions applicant progresses through
milestones — inquiry, interview, decision, enrollment — and the same row is
revisited and updated at each step. These are not three styles of the same
thing. They are three fundamentally different fact-table patterns, each
optimized for a different kind of business process. The first design decision
when you model a new star is not which columns to include. It is which of these
three patterns the fact table follows. Pick wrong, and the star cannot answer
the questions the business hired you to answer.

## The everyday analogy

Walk into a school office and you will see three filing systems running in
parallel, each answering a different kind of question.

**The hall-pass log.** A stack of carbon-copy slips near the attendance desk,
each one filled out the moment a student leaves a classroom: name, time,
destination. A new slip for every event. Nobody goes back and edits old slips.
To ask "how many hall passes were issued this week?" you count the slips. To
ask "who left first period most often this month?" you filter by time and name
and count. Each slip is a row. New slips arrive constantly. Old slips are never
revisited.

**The weekly enrollment census.** Every Friday afternoon the registrar walks
through the schedule and fills out the same form: 23 students in Bio 101, 18 in
Calc 201, 41 in Comp Sci 100. Same courses, same form, every Friday. Most weeks
most numbers do not change — but the snapshot is taken regardless, because the
point is not to record changes. The point is to have a predictable, evenly
spaced series of state records. To ask "what was Calc 201's enrollment in week
7?" you go to the week-7 form. There is exactly one form per week.

**The student transcript folder.** One manila folder per student, started when
they enroll, pulled from the rack and updated every time they finish a course,
declare a major, complete gen-eds, apply to graduate, or receive a degree. The
same folder is revisited and appended to across the student's entire college
career. To ask "where is each currently enrolled student in their degree
journey?" you open each folder and read the latest entries.

{{figure:hero}}

Three kinds of records. Three kinds of questions. Each system is optimized for
what it captures and useless for what the other two do well. The hall-pass log
cannot tell you a student's GPA. The transcript folder cannot tell you how many
hall passes were issued Tuesday. The census clipboard cannot tell you about a
single hall-pass incident. The choice of record IS the choice of question. And
that is the choice you make when you pick a fact-table pattern.

## What it really is

Ralph Kimball identified three canonical fact-table patterns. The single
question that tells them apart: **is the row revisited after insert?**

**Transaction fact — one row per event, never revisited.** The grain is one row
per individual business event. Each row has a `date_key` (when the event
happened), the participating dimension keys, and one or a few measures. Rows
are inserted and never updated. The table grows with every event, potentially
to billions of rows. Perfect for "what happened when and how much" questions.
Banner examples: `PHRHIST` (every payroll line is a row), `TBRACCD` (every AR
charge or payment), `SFRSTCR` (every course registration — though this one is
borderline factless, see [[F8_factless_facts]]). The strength of a transaction
fact is granularity — you can drill to individual events. The weakness is that
"current state" questions require aggregating millions of rows every time.

**Periodic snapshot fact — one row per (entity × time bucket), taken on
schedule.** The grain is one row per entity per regular period — daily, weekly,
monthly, by term. The row is inserted on a calendar schedule, not triggered by
an event. The same entity gets a new row every period whether or not anything
changed. That predictability is the pattern's superpower: as-of queries are a
simple `WHERE date_key = target`, with no aggregation over time. The
Position-Budget star this wiki builds in [[G5_position_budget_fact]] is a
periodic snapshot — one row per (position × fund × month), ~36,000 rows per
year for ~600 positions. Banner examples: a monthly headcount snapshot, a
term-end enrollment census, a fiscal-year-end fund balance. The strength is
predictable size and trivial as-of queries. The weakness is redundancy — most
rows are identical to the previous period's — but the predictability is worth
the storage.

**Accumulating snapshot fact — one row per entity, revisited at milestones.**
The grain is one row per entity across its entire (short) lifecycle. Multiple
`_date_key` columns — most NULL at insert — fill in as the entity progresses
through known milestones. The same row is UPDATED, not a new row inserted. Lag
measures (days from milestone A to milestone B) are natural and easy. Perfect
for processes with a defined start, a defined end, and 3–15 known intermediate
steps. The canonical higher-ed example is admissions tracking: applicant →
inquiry → application submitted → interview → decision → accepted → enrolled,
each milestone filling in a date_key on the same row. Banner source:
`SARADAP` and related admissions tables. The strength is that "where is each
entity in the pipeline?" is a single `SELECT` with no aggregation. The weakness
is that the pattern only works for short, bounded lifecycles — a student's
entire degree (4–6 years, dozens of possible milestones, no single clean end)
does not fit.

{{figure:three_patterns}}

The decision tree is straightforward: does the business process have a defined
end? If no, the fact is a transaction or a periodic snapshot. If yes, and the
process is short with known milestones, it is an accumulating snapshot. If yes
but the process is long and open-ended, it is a transaction fact (events along
the way) optionally paired with a periodic snapshot (state at regular
intervals).

## See it — the diagram

The accumulating snapshot row tells the pattern's story in one sequence.

{{figure:revisit_pattern}}

An applicant row is inserted at inquiry. Six date_key columns are NULL — the
applicant has not yet applied, interviewed, received a decision, been accepted,
or enrolled. Over the next six months, the ETL revisits the same row four
times. At application: `application_date_key` fills in, `inquiry_to_app_lag`
calculates. At interview: `interview_date_key` fills in. At decision:
`decision_date_key` fills in. At enrollment: `enrolled_date_key` fills in,
`enrolled_count` flips from 0 to 1. One row. Six months. Seven milestones. The
row is a living record — the opposite of a transaction fact's immutable event.

## Show me the code

One DDL per pattern, using real Banner-mappable examples.

**Transaction — payroll lines from `PHRHIST`:**

```sql
-- One row per payroll event: append-only, never revisited.
-- Source: PHRHIST. A row is a single earnings line on a paycheck.
CREATE TABLE fct_payroll_transaction (
    payroll_txn_id    BIGINT       PRIMARY KEY,
    employee_key      INTEGER      NOT NULL,
    earnings_code_key INTEGER      NOT NULL,
    date_key          INTEGER      NOT NULL,   -- when paid
    hours             NUMERIC(8,2),
    gross_amount      NUMERIC(12,2)
);
-- "Sum of gross by earnings code for FY2024" = SUM(gross_amount)
-- across millions of rows. Fast for aggregates, slow for "current."
```

**Periodic snapshot — the Position-Budget star, this wiki's through-line:**

```sql
-- One row per (position × fund × month), taken every month-end
-- whether or not the position's budget changed.
CREATE TABLE fct_position_budget (
    position_key   INTEGER NOT NULL,
    fund_key       INTEGER NOT NULL,
    date_key       INTEGER NOT NULL,       -- month-end snapshot date
    budgeted_amt   NUMERIC(12,2),
    actual_amt     NUMERIC(12,2),
    PRIMARY KEY (position_key, fund_key, date_key)
);
-- See [[G2_declare_the_grain]] for the grain decision and
-- [[G5_position_budget_fact]] for the full build.
```

**Accumulating snapshot — admissions pipeline (the G8 target):**

```sql
-- One row per applicant across their whole admissions lifecycle.
-- Date keys are NULL at insert and fill in as milestones occur.
CREATE TABLE fct_admissions_pipeline (
    applicant_key            INTEGER  NOT NULL,
    inquiry_date_key         INTEGER,           -- filled at inquiry
    application_date_key     INTEGER,           -- filled at submit
    interview_date_key       INTEGER,           -- filled when interviewed
    decision_date_key        INTEGER,           -- filled at decision
    accepted_date_key        INTEGER,           -- filled if accepted
    enrolled_date_key        INTEGER,           -- filled if enrolled
    admissions_decision_key  INTEGER,
    inquiry_to_app_lag       INTEGER,           -- days
    app_to_decision_lag      INTEGER,           -- days
    decision_to_enroll_lag   INTEGER,           -- days
    application_count        INTEGER  DEFAULT 1,
    accepted_count           INTEGER  DEFAULT 0,
    enrolled_count           INTEGER  DEFAULT 0,
    PRIMARY KEY (applicant_key)
);
-- One row per applicant, revisited and UPDATED as milestones happen.
-- Source: SARADAP and related Banner admissions tables.
-- See [[G8_second_star]] for the full build.
```

Now ask the same business question — "how many applicants enrolled in Fall
2026?" — answered three ways depending on which pattern stores the data:

```sql
-- Transaction: count enrollment events in the window.
SELECT COUNT(*)
FROM   fct_enrollment_transaction
WHERE  date_key BETWEEN 20260801 AND 20260831;

-- Periodic snapshot: read the as-of value on the snapshot date.
SELECT SUM(enrolled_headcount)
FROM   fct_enrollment_snapshot
WHERE  date_key = 20260831;

-- Accumulating snapshot: count rows whose enrollment milestone
-- fell within the window.
SELECT COUNT(*)
FROM   fct_admissions_pipeline
WHERE  enrolled_date_key BETWEEN 20260801 AND 20260831;
```

Same number, three different SQL shapes, three different underlying patterns.
The business question is the same. The pattern you chose at design time
determines the query you write at run time.

## Where intuition fails

Five lessons that take most people a year of warehouse work to learn:

1. **Mixing two patterns in one table is the cardinal design sin.** If half your
   rows are append-only events and the other half are revisited snapshots, the
   SQL becomes unreadable and the joins produce wrong answers. Two patterns =
   two fact tables. The grain decision in [[G2_declare_the_grain]] forces you
   to pick one; respect it.

2. **Periodic snapshots look wasteful — they are not.** The Position-Budget
   star stores ~600 positions × 12 months × 5 funds = 36,000 rows per year.
   Most of those rows differ from the previous month only in `date_key`. New
   designers instinctively reach for "only insert when something changes" —
   but that breaks the snapshot's entire purpose. As-of queries become
   conditional (`WHERE date_key <= target` with a correlated subquery, exactly
   the Banner pattern from [[B3_effective_max]] that the warehouse exists to
   escape). Trend lines develop gaps when nothing changed for three months.
   Store the snapshot even when it is identical to last month's. The storage
   cost is trivial; the query complexity you avoid is not.

3. **Accumulating snapshots are for short, bounded lifecycles.** Admissions
   (inquiry to enrolled, ~6 months, ~10 milestones) fits perfectly. A student's
   entire degree (4–6 years, dozens of possible milestones, no single clean
   end) does not. For long-running processes, model a transaction fact for the
   events (course completions, term registrations) and optionally a periodic
   snapshot for the regular state checks (term-end enrollment status). Do not
   force an accumulating snapshot onto a process that has no finish line.

4. **Transaction facts cannot answer "current state" cheaply.** Summing
   `PHRHIST` across a fiscal year is correct but scans millions of rows every
   time. The standard warehouse pattern is to derive a periodic snapshot
   (monthly payroll-by-org totals) from the transaction fact for the common
   dashboard queries — and keep the transaction fact for the deep "drill into
   one employee's specific paycheck" investigation. Both patterns coexist as
   sibling fact tables fed from the same source.

5. **NULL date_keys in accumulating snapshots need a sentinel, not a NULL.**
   At insert time, most milestone date_keys are unknown — the applicant has not
   yet interviewed, been decided on, or enrolled. NULL foreign keys break joins
   silently (see [[F2_facts_dimensions]], gotcha #4). The standard pattern:
   `dim_date` has a row with `date_key = -1` (or `19000101`) labeled "Unknown
   / Not Yet Occurred," and every nullable date_key defaults to that sentinel.
   As milestones occur, the ETL updates the date_key to the real value. Every
   join works from day one.

## The one-sentence takeaway

Transaction facts record events. Periodic snapshots record state at regular
intervals. Accumulating snapshots track an entity through milestones. The
pattern IS the grain decision — pick it first.

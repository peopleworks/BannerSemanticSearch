---
slug: F8_factless_facts
track: F
track_name: "From Banner to a warehouse"
title: "Factless Fact Tables — Events and Coverage"
title_es: "Tablas de hechos sin medidas — eventos y cobertura"
difficulty: 2
tags: [warehouse, kimball, factless, coverage, sfrstcr, shrattr, registration, attendance]
related: [F2_facts_dimensions, F3_star_schema, F7_three_fact_types]
hook_en: "Some of the most valuable questions a warehouse can answer have no numbers in them: 'Which students registered for this course?' 'Which classrooms sat empty this term?' 'Which admitted applicants never enrolled?' A fact table with no measures sounds like a contradiction. It is not. It is the cleanest answer to the 'what happened' and 'what did not happen' questions that dollars-and-hours fact tables cannot touch."
hook_es: "Algunas de las preguntas más valiosas que un warehouse puede responder no tienen números: '¿Qué estudiantes se inscribieron en este curso?' '¿Qué salones quedaron vacíos este semestre?' '¿Qué admitidos nunca se matricularon?' Una tabla de hechos sin medidas suena como una contradicción. No lo es. Es la respuesta más limpia a las preguntas de 'qué pasó' y 'qué no pasó' que las tablas de hechos con dólares y horas no pueden tocar."
takeaway_en: "Factless facts capture the collision of dimension keys — what happened, and what was supposed to happen. Add a `count = 1` artifact so your SUM reads like English. Use event tables for what occurred; use coverage tables for what was in scope, whether it occurred or not."
takeaway_es: "Los hechos sin medidas capturan la colisión de llaves dimensionales — lo que pasó, y lo que debía pasar. Agrega un artefacto `count = 1` para que tu SUM se lea como español. Usa tablas de evento para lo que ocurrió; usa tablas de cobertura para lo que estaba en alcance, haya ocurrido o no."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A teacher's desk with two papers side by side: a sparse attendance sheet (only attendees marked with checks) and a full class roster (every student per day, every cell filled: P for present, A for absent). The same data subject, two different record schemes, two different sets of answerable questions."
    scene: >-
      A teacher's wooden desk at golden hour, two pieces of paper laid out
      side by side under warm amber light. On the left, an "Attendance Sheet"
      — the page is mostly blank except for a handful of student names with
      checkmarks beside them for today's date. Most of the rows are empty;
      the page records only what happened. On the right, a "Class Roster" —
      a full printed grid, every enrolled student's name running down the
      leftmost column, the days of the term across the top in narrow ruled
      columns, and every single cell filled in with a small handwritten
      letter: P (present), A (absent), E (excused). One column — Tuesday
      — shows multiple coral-highlighted A's standing out against the
      amber page. A red pencil and a steaming ceramic coffee cup sit at the
      desk's edge. Deep navy classroom shadows recede behind the desk,
      amber late-day sunlight pools across the papers. No people. Painterly,
      school-teacher's-desk aesthetic — feels like the quiet after the last
      bell. Conveys: same subject matter (students across days), two
      different recording philosophies, two different sets of questions each
      can answer. The attendance sheet knows what happened. The roster knows
      what was supposed to happen, and whether it did.
  - id: event_vs_coverage
    kind: svg
    beat: "what it really is"
    builder: f8_event_vs_coverage
    caption: "Side by side: an event-factless table (sparse — only rows where an event occurred) versus a coverage-factless table (dense — one row per scope cell, with a status column naming the outcome: Present / Absent, Utilized / Available)."
  - id: count_artifact
    kind: svg
    beat: "see it — the diagram"
    builder: f8_count_artifact
    caption: "Anatomy of a factless fact row: foreign keys to every dimension involved in the event, plus a single column `registration_count = 1` — the useful artifact that makes `SUM(registration_count)` read as English instead of `COUNT(faculty_key)`."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Some of the most valuable questions a warehouse can answer have no numbers in
them. Which students registered for this course? Which classrooms sat empty
this term? Which admitted applicants never enrolled? A fact table with no
measures — no dollars, no hours, no quantities — sounds like a contradiction.
Every article so far in this track has treated measures as the point of the
fact table. But the collision of dimension keys at a moment in time is
information even when there is nothing to sum. Kimball calls these **factless
fact tables**, and they are the cleanest answer to the "what happened" and
"what did not happen" questions that dollars-and-hours fact tables cannot touch.

## The everyday analogy

Walk into any classroom on the first day of the term and the instructor has two
pieces of paper on the desk. Both are keyed on student identity. Both cover the
same days. But they answer fundamentally different questions — and the
difference between them is the difference between the two flavors of factless
fact table.

**The attendance sheet** is the event log. The instructor only marks students
who showed up. One checkmark per (student × day) when the student walked in the
door. Empty rows mean nothing was recorded — those days are simply absent from
the log. To ask "how many class meetings did Maria attend this month?" the
instructor counts Maria's checkmarks. The attendance sheet is sparse, light,
and only knows what happened.

**The class roster** is the coverage table. Every enrolled student appears in
every cell, every day of the term, with a status letter: P for present, A for
absent, E for excused. Most cells on most days say A — let's be honest about
8 a.m. lectures — but every cell has a value, because every (student × day)
combination is in scope. To ask "who skipped Tuesday's class?" the instructor
scans the Tuesday column for A's. The absentees are explicitly recorded, with a
mark, in the same table as the attendees.

{{figure:hero}}

Now try to answer "who skipped Tuesday?" using only the attendance sheet. You
cannot. The sheet has no record of who was supposed to be there — only who
showed up. You would need a second piece of paper (the roster) to define the
scope, then a `NOT IN` dance to find the students on the roster who are absent
from the sheet. The coverage roster answers the question directly: filter
Tuesday, filter `status = 'A'`, done.

These two pieces of paper are the two flavors of factless fact table:

- **Event factless** (the attendance sheet): a row is the record of an event
  that happened. Sparse. Only events appear. To find non-events, you compare
  against something else.
- **Coverage factless** (the roster): a row is created for every (entity ×
  period) in scope, regardless of whether an event occurred. Dense. Non-events
  are visible because they are explicitly recorded as "absent" / "available" /
  "not utilized."

Both tables store only dimension keys. Neither stores dollars or hours. The
difference is what the row *means*: a record that something occurred, or a
record that something was in scope and here is what happened.

## What it really is

A **factless fact table** is a fact table whose only "facts" are the collision
of dimension keys at a moment in time. The table has no continuously-valued
measures — no amounts, no quantities, no rates. It has foreign keys to every
dimension involved in the event, and optionally a single `*_count` column
always equal to 1. That `count = 1` is what Kimball calls a **useful artifact**
— it adds no information to the row, but it makes the SQL self-documenting:
`SUM(registration_count)` reads as "total registrations" in a way that
`COUNT(faculty_key)` never will.

**Event factless — one row per event that happened.** The grain is the moment
of the event. Only events that occurred generate rows. The classic Kimball
higher-ed example (Chapter 12) is Student Registration Events: one row per
(term, student, course, faculty, declared major) combination. Banner source:
`SFRSTCR`. Another is Student Attendance Events: one row per (student, date,
course, faculty, facility) when the student attended. Source: wherever
your site records attendance, often outside Banner Student (the LMS or an
attendance-tracking module). Event factless tables are naturally sparse — millions of possible
combinations, only a fraction realized.

**Coverage factless — one row per (entity × period) in scope.** Every
combination of dimensions in the scope generates a row, regardless of whether
an event occurred. Includes a **status dimension** that names the outcome:
`dim_utilization_status` with rows Utilized / Available; `dim_attendance_status`
with rows Present / Absent / Excused. The Kimball Chapter 12 example is
Facilities Utilization Coverage: one row per (facility, day-of-week,
hour-block, term), with a utilization status. Banner source: `SSRMEET` plus
room scheduling data. Coverage tables are dense — every cell in the scope
matrix gets a row, and "nothing happened" is a named outcome, not a missing row.

{{figure:event_vs_coverage}}

The "what didn't happen" question is the coverage table's superpower. Which
classrooms sat empty last term? Filter `utilization_status = 'Available'`.
Which admitted students never enrolled? Filter `enrollment_status = 'Declined'`
on the admissions coverage table. Which products on promotion sold nothing?
Filter `promotion_status = 'Unsold'`. Every "didn't happen" is a row with a
status value, not a missing row you have to deduce.

## See it — the diagram

The anatomy of a factless fact row is deceptively simple.

{{figure:count_artifact}}

Five foreign keys and one column that always equals 1. That is the whole row.
The `registration_count = 1` artifact is the only non-key column in the table,
and it exists for one reason: downstream readability. Ten aggregate queries
that say `SUM(registration_count)` are ten moments of instant comprehension for
the next developer. The artifact has no semantic content — every row is `1`,
always — but it buys clarity forever.

## Show me the code

**Event factless — student registrations from `SFRSTCR`:**

```sql
-- One row per (term, student, course, faculty) registration event.
-- The count = 1 artifact makes SUM self-documenting.
CREATE TABLE fct_registration_event (
    term_key           INTEGER NOT NULL,
    student_key        INTEGER NOT NULL,
    course_key         INTEGER NOT NULL,
    faculty_key        INTEGER NOT NULL,
    declared_major_key INTEGER NOT NULL,
    registration_count INTEGER DEFAULT 1 NOT NULL,  -- the artifact
    PRIMARY KEY (term_key, student_key, course_key)
);
-- Source: SFRSTCR. "How many registrations per faculty in Fall 2026?"
SELECT f.faculty_name,
       SUM(r.registration_count) AS total_registrations
FROM   fct_registration_event r
JOIN   dim_faculty f ON f.faculty_key = r.faculty_key
JOIN   dim_term    t ON t.term_key    = r.term_key
WHERE  t.term_code = '202610'
GROUP BY f.faculty_name
ORDER BY total_registrations DESC;
```

**Coverage factless — facility utilization from `SSRMEET` + room scheduling:**

```sql
-- One row per (facility, day, hour-block, term) IN SCOPE.
-- Utilization status names the outcome: Available or Utilized.
CREATE TABLE fct_facility_coverage (
    facility_key            INTEGER NOT NULL,
    term_key                INTEGER NOT NULL,
    day_of_week_key         INTEGER NOT NULL,
    hour_block_key          INTEGER NOT NULL,
    owner_org_key           INTEGER NOT NULL,
    assigned_org_key        INTEGER NOT NULL,
    utilization_status_key  INTEGER NOT NULL,  -- Available / Utilized
    coverage_count          INTEGER DEFAULT 1 NOT NULL,
    PRIMARY KEY (facility_key, term_key, day_of_week_key, hour_block_key)
);
-- "Which classrooms are most underutilized?"
SELECT f.facility_room,
       SUM(CASE WHEN s.status_desc = 'Available'
                THEN c.coverage_count ELSE 0 END) AS idle_blocks,
       SUM(c.coverage_count) AS total_blocks
FROM   fct_facility_coverage c
JOIN   dim_facility           f ON f.facility_key = c.facility_key
JOIN   dim_utilization_status s ON s.status_key   = c.utilization_status_key
WHERE  c.term_key = 202610
GROUP BY f.facility_room
ORDER BY idle_blocks DESC;
```

**The payoff — "what didn't happen" is one filter, not a NOT EXISTS dance:**

```sql
-- Which students were absent on a specific class meeting?
-- The coverage roster makes this a single WHERE clause.
SELECT s.student_name
FROM   fct_attendance_coverage c
JOIN   dim_student       s ON s.student_key = c.student_key
JOIN   dim_date          d ON d.date_key    = c.date_key
JOIN   dim_attend_status a ON a.status_key  = c.attendance_status_key
WHERE  d.full_date       = DATE '2026-09-15'
  AND  c.course_key      = 4287
  AND  a.status_desc     = 'Absent';
```

Compare this to the alternative: a `NOT EXISTS` subquery against the event
table, joined to a scope-defining dimension (which students are even enrolled
in this course?) — three tables, two subqueries, and a developer scratching
their head six months later. The coverage table collapses all of that into one
filter on one status column. That is what the extra rows buy you.

## Where intuition fails

Five lessons that catch teams off guard:

1. **`COUNT(any_key)` works, but use the artifact anyway.** SQL lets you put
   any FK column inside `COUNT()` and get the same row count — they all count
   the rows that pass the filter. But reading `COUNT(faculty_key)` six months
   later, you pause: "why faculty_key specifically? Is there a NULL handling
   subtlety here?" The `registration_count = 1` artifact is one column in the
   schema and a hundred moments of instant comprehension downstream.
   `SUM(registration_count)` cannot be misinterpreted.

2. **Coverage tables can explode in row count — be deliberate about the grain.**
   Facility coverage at (facility × day × hour-block × term) for 200 facilities
   × 90 days × 16 hours × 4 terms = about 1.15 million rows per year. The table is
   dense by design. That is predictable and manageable, but only if the grain
   is the coarsest level that still answers the business question. Hour-block,
   not minute. Day, not timestamp. If the question is "which classrooms sit
   empty on Friday afternoons?", you need hour-blocks. If the question is
   "which buildings are underused?", maybe the grain is (facility × day), and
   the row count drops 16x.

3. **Event-factless + "what didn't happen" = the coverage table you should have
   built.** If you only build the event table and try to answer "who was
   absent?" via `NOT EXISTS`, you first have to define WHO COULD HAVE BEEN
   PRESENT — which students are enrolled, which rooms exist, which products are
   on promotion. That definition IS a coverage query against another table. The
   standard warehouse pattern is to build the event-factless for "what
   happened" questions and a separate coverage-factless for "what was in
   scope." Two tables, each good at its question.

4. **Adding real measures later changes the table's identity — and that's
   fine.** A registration event fact may start factless (just the collision of
   student × course × term) and later acquire real measures: credit hours
   earned, tuition charged, final grade points. The table is no longer
   factless. It has graduated to a regular fact table at the same grain — and
   the `registration_count = 1` artifact stays as a useful inheritance for
   downstream readability. The schema evolves. The grain stays.

5. **The status dimension on coverage tables should be tiny.** `dim_attendance_status`
   has three rows (Present, Absent, Excused). `dim_utilization_status` has two
   (Available, Utilized). Resist the urge to skip the dimension and put status
   as a text column on the fact table — that forces string comparisons in every
   `WHERE` clause and bloats the fact row. Resist also the urge to
   overengineer the dimension with sub-statuses and categories. Two or three
   rows is exactly right. The tiny dimension is a feature, not a shortcut.

## The one-sentence takeaway

Factless facts capture the collision of dimension keys — what happened, and
what was supposed to happen. Add a `count = 1` artifact so your SUM reads like
English. Use event tables for what occurred; use coverage tables for what was
in scope, whether it occurred or not.

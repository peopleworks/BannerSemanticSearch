---
slug: F1_why_a_warehouse
track: F
track_name: "From Banner to a warehouse"
title: "Why a Warehouse? — OLTP, OLAP, and the Cost of Asking Banner the Wrong Question"
title_es: "¿Por qué un warehouse? — OLTP, OLAP y el precio de preguntarle a Banner lo que no debe"
difficulty: 1
tags: [warehouse, oltp, olap, kimball, performance]
related: [F0_what_a_college_reports, F2_facts_dimensions, F3_star_schema, G1_pick_a_process]
hook_en: "Banner registers a student in milliseconds — that is its job. Ask it how enrollment shifted over the last five years, and the same engine will contend for the very rows the registrar is touching right now. One database cannot be optimal for both tasks."
hook_es: "Banner registra un estudiante en milisegundos — ese es su trabajo. Pregúntale cómo cambió la matrícula en los últimos cinco años, y el mismo motor competirá por las filas que el registrador está tocando ahora mismo. Una base de datos no puede ser óptima para ambas tareas."
takeaway_en: "Banner is built to run the college. The warehouse is built to understand it."
takeaway_es: "Banner está construido para operar la universidad. El warehouse está construido para entenderla."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The workshop makes furniture — fast, sharp, one piece at a time. The exhibit floor displays it — still, lit, built for browsing. Same wood, same craft, two different optimizations."
    scene: >-
      A split scene, left and right halves of the same wide room divided by a
      glass wall. On the left, a woodworking workshop in mid-activity: sawdust
      on the floor, tools hanging on pegboards, a half-assembled chair on a
      bench, wood shavings curling from a plane, clamps and chisels within
      arm's reach. Warm task lighting, cluttered but organized. On the right,
      through the glass, a quiet museum exhibit hall: finished furniture pieces
      displayed on low platforms under soft gallery spotlights, each piece with
      a small white wall placard, polished concrete floors, no movement. The
      same wood grain and finish visible in both halves. No people. Painterly,
      warm amber tones on the workshop side bleeding into cooler, quieter
      gallery tones on the right. Conveys: the workshop builds; the exhibit
      displays; each is optimized for its purpose.
  - id: oltp_vs_olap
    kind: svg
    beat: "what it really is"
    builder: f1_oltp_vs_olap
    caption: "OLTP vs OLAP — every design choice that makes Banner fast at transactions makes it slow at analysis, and vice versa."
  - id: load_schedule
    kind: svg
    beat: "see it — the diagram"
    builder: f1_load_schedule
    caption: "The ETL pipeline runs on a schedule — extract from Banner overnight, transform into dimensional form, load into the warehouse. The warehouse is recent, not real-time."
status: written
author: "Pedro Hernández"
created: 2026-05-25
---

## The hook

Banner registers a student in milliseconds — that is its job. It posts grades,
charges fees, drops courses, prints transcripts. Every one of those actions is a
transaction: short, surgical, touching a handful of rows at a time. Ask it a
different kind of question — "how did enrollment shift by program and credit
load over five years?" — and the same engine that serves the front counter will
scan millions of rows, build hash tables in memory, and contend for the very
locks the registrar is waiting on. One database cannot be optimal for both jobs.
A data warehouse is the second database that handles the second job.

## The everyday analogy

A woodworking shop builds furniture. Every tool is sharp, every bench is tight,
every motion is optimized for the next strike — measure, cut, join, finish. The
shop is noisy, sawdust on the floor, clamps within arm's reach. A cabinetmaker
can build a chair in an afternoon because the space is arranged for *making*,
not for *looking*. If you stop the shop to give a tour, the work stops with it.
The saw goes quiet. Nothing gets built while the visitors browse.

Across the hall, behind a glass wall, is the exhibit floor. The same furniture —
same wood, same finish, same craft — sits on low platforms under soft gallery
lights. Each piece has a wall placard: the year, the wood, the maker, the story.
The chairs are arranged so you can compare armrest shapes across decades. Nothing
moves. No one is measuring or cutting. The only questions are "how does this one
compare to that one?"

Both spaces use the same raw material. Both are necessary. But the shop cannot
serve both jobs. You cannot run a table saw in a gallery. You cannot study a
thirty-year retrospective of joint techniques from a workbench cluttered with
clamps and half-finished armrests. Each space is optimized for its purpose — and
the very optimization that makes one fast makes the other impossible.

{{figure:hero}}

Banner is the workshop. Every table is normalized, every index is narrow, every
transaction is designed to finish fast and release its locks. The data warehouse
is the exhibit floor — a separate copy of the same data, reshaped for browsing,
comparison, and the slow, wide questions the workshop was never meant to answer.

## What it really is

OLTP — Online Transaction Processing — is the workshop. It is optimized for
**write efficiency**: many small, concurrent transactions, each touching a
handful of rows. Banner's schema is normalized to third normal form for a reason
— normalization eliminates redundancy, which means an update writes to exactly
one place. Narrow indexes speed up single-row lookups. Row-level locks are held
for milliseconds and released. Every design choice serves the next transaction.

OLAP — Online Analytical Processing — is the exhibit floor. It is optimized for
**read efficiency**: few large queries, each scanning millions of rows, grouping,
aggregating, comparing. An analytic query does not care about updating one row;
it cares about summarizing ten million of them. The optimizations are inverted:
wide covering indexes, pre-computed aggregates, denormalized tables that repeat
data to avoid joins at query time.

{{figure:oltp_vs_olap}}

These two sets of optimizations are not just different — they are *incompatible*
in the same database. The normalization that makes writes fast forces analytic
queries to join eight tables just to count enrollments by term. The row-level
locks that keep transactions crisp become contention points when an analytic
query scans the same table for thirty seconds. And the narrow indexes that serve
single-row lookups are useless for a GROUP BY that spans five academic years.

The warehouse is loaded by an ETL process — extract, transform, load — that runs
on a schedule, typically overnight. It reads from Banner during quiet hours,
reshapes the data into dimensional form (the star schemas that later articles in
this track cover), and writes the result into a separate database. The
warehouse's data is *recent*, not *real-time*. Yesterday's transactions are
there. Today's are not — and that is by design.

## See it — the diagram

The ETL pipeline is the bridge between the two spaces. It is not a live mirror —
it is a scheduled freight train. Every night it extracts the day's changes from
Banner, transforms them into dimensional tables, and loads them into the
warehouse. The next morning, analysts query yesterday's data with zero impact on
the production system.

{{figure:load_schedule}}

This nightly rhythm is the key architectural contract of a warehouse. The
warehouse does not compete with Banner for resources because it never touches
Banner during business hours. The trade — a one-day lag — buys complete
isolation. The front counter never freezes because of a dean's dashboard.

## Show me the code

Here is a real Banner analytic query — enrollment counts by term and program,
across five years. This is the kind of question a dean asks every September:

```sql
-- Enrollment by term + program, last 5 years — against Banner OLTP.
-- Three tables, plus a correlated MAX subquery to land on the right
-- SGBSTDN row per (pidm, term). Holds shared locks on SFRSTCR for the
-- duration of the scan. The MAX subquery is the canonical Banner pain;
-- the B3 article (the effective-MAX subquery) explains why it has to be there.
SELECT t.stvterm_code,
       s.sgbstdn_program_1            AS program,
       COUNT(DISTINCT r.sfrstcr_pidm) AS headcount
FROM   sfrstcr r
JOIN   stvterm t  ON t.stvterm_code = r.sfrstcr_term_code
JOIN   sgbstdn s  ON s.sgbstdn_pidm = r.sfrstcr_pidm
               AND  s.sgbstdn_term_code_eff = (
                       SELECT MAX(s2.sgbstdn_term_code_eff)
                       FROM   sgbstdn s2
                       WHERE  s2.sgbstdn_pidm = r.sfrstcr_pidm
                         AND  s2.sgbstdn_term_code_eff <= r.sfrstcr_term_code)
WHERE  t.stvterm_start_date >= ADD_MONTHS(SYSDATE, -60)
  AND  r.sfrstcr_rsts_code IN ('RE', 'RW')
GROUP BY t.stvterm_code, s.sgbstdn_program_1
ORDER BY t.stvterm_code, s.sgbstdn_program_1;
```

Run it at 10am on a registration day and the front counter feels it. The shared
locks on `sfrstcr` contend with the row-level locks the registration system
needs. The correlated subquery runs once per row of the outer scan — the
optimizer can sometimes flatten it, but on Banner it often does not. The hash
table for the `GROUP BY` sits in memory alongside the transaction buffer cache.
The database can do it — but it cannot do it *and* serve students at the same
speed.

Now the warehouse version:

```sql
-- The same question — against the warehouse.
-- Two joins. No correlated subquery. No date arithmetic. No locks on
-- Banner. Runs in seconds against a read-only copy of yesterday's data.
SELECT d.term_label,
       p.program_name,
       COUNT(DISTINCT f.student_key) AS headcount
FROM   fct_registration f
JOIN   dim_term    d ON d.term_key    = f.term_key
JOIN   dim_program p ON p.program_key = f.program_key
WHERE  d.term_start >= DATE '2021-01-01'
GROUP BY d.term_label, p.program_name
ORDER BY d.term_label, p.program_name;
```

The dimensional names — `dim_term`, `dim_program`, `fct_registration` — tell you
what each table *is* before you read a single column. The query is shorter, the
intent is clearer, and the only database it touches is the one built
specifically for this kind of question.

## Where intuition fails

Three intuitions that steer people wrong about warehouses:

1. **"The warehouse is real-time."** It is not. The warehouse runs on a schedule
   — overnight is typical — so its data is recent, not live. If you need
   up-to-the-second numbers (an open-registration dashboard showing seat counts
   as they fill), you do not need a warehouse. You need a caching layer or a
   read replica. The warehouse answers "how did we do this term." It does not
   answer "what is happening right now."

2. **"We can just point Power BI at Banner."** You can — for ten users. For a
   hundred, you cannot. A single Power BI dashboard can issue a dozen queries on
   refresh. A hundred open dashboards becomes a denial-of-service attack on the
   registrar's office. Worse, Power BI has no idea which tables are safe to scan
   — it will happily run a full table scan on `SFRSTCR` at 10am on the first day
   of registration. The warehouse absorbs that traffic harmlessly because it is a
   separate copy, on a separate server, with no live transactions to block.

3. **"The warehouse replaces Banner."** It does not. The warehouse *reads* from
   Banner. Banner remains the system of record — the single place where data is
   created and updated. The warehouse is a downstream copy, reshaped for a
   different kind of question. You still register students in Banner. You still
   post grades in Banner. The warehouse reads the result and makes it browsable.
   If the warehouse goes down, Banner keeps running. If Banner goes down, the
   warehouse is frozen at last night's state — useful for reports, useless for
   registering the next student.

## The one-sentence takeaway

Banner is built to run the college. The warehouse is built to understand it.

---
slug: A5_effective_dating
track: A
track_name: "What is it, really"
title: "Effective Dating — Why Banner Never Forgets"
title_es: "Effective dating — por qué Banner nunca olvida"
difficulty: 2
tags: [banner, effective-dating, sgbstdn, scbcrse, nbrjobs, history]
related: [A1_pidm, B3_effective_max, E6_effective_date_trap, F4_slowly_changing]
hook_en: "A student changes majors. Banner does not cross out the old one and write the new one on top. It lays a new row on top of the old one and dates it. If your query does not specify which layer you want, Banner hands you all of them — and your report is silently wrong."
hook_es: "Un estudiante cambia de carrera. Banner no tacha la anterior y escribe la nueva encima. Coloca una fila nueva sobre la anterior y le pone fecha. Si tu consulta no especifica qué capa quieres, Banner te entrega todas — y tu reporte está silenciosamente equivocado."
takeaway_en: "Banner versions history by adding new rows with an effective date. The old rows stay. 'Current' is not a column — it is a query you must write."
takeaway_es: "Banner versiona la historia agregando filas nuevas con una fecha efectiva. Las filas anteriores permanecen. 'Actual' no es una columna — es una consulta que debes escribir."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A roadside rock cut at golden hour: stratified layers of sedimentary rock in horizontal bands. One mid-stratum is highlighted in coral — 'as of Fall 2022.' Identity is the cliff; history is the layers; 'current' depends on the date you ask."
    scene: >-
      A roadside rock cut at golden hour, the late-day sun raking across the
      exposed face and throwing each stratum into relief. Horizontal bands of
      sedimentary rock run the full width of the frame — earthy umbers,
      sandstones, ochres, compressed shale — each layer a moment of geological
      time laid down and never dug back out. A single mid-stratum is
      highlighted with a thin coral line, and a small floating label beside it
      reads "as of Fall 2022." The topmost layer is dusty and freshly exposed
      by the road crew; the lower layers are visibly compacted under the
      weight of all the strata above them. The sky is deep navy at the top
      edge, warming toward amber at the horizon. No people. Painterly,
      geological-survey aesthetic — feels like a USGS field notebook plate.
      Conveys: identity is the cliff face; the layers are the history; what
      you call "the surface" depends entirely on the date you point to.
  - id: effective_stack
    kind: svg
    beat: "what it really is"
    builder: a5_effective_stack
    caption: "One student's SGBSTDN stack: three layered rows for three curriculum changes, each with its effective term. The MAX-effective layer on or before the target term is highlighted — that is the row your query must isolate."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

A student changes majors from Biology to Nursing. A course gets re-titled from
"Introduction to Computing" to "Foundations of Digital Literacy." An employee
gets a raise and a new job title. In a normal database, you would `UPDATE` the
row and move on. Banner does not do that. Banner lays a **new row** on top of
the old one, stamps it with the date the change took effect, and leaves the old
row exactly where it was. If your query says `SELECT * FROM sgbstdn WHERE pidm
= 38201` and stops there, Banner hands you every layer — every major that
student ever declared — and your report is silently, arithmetically wrong.
"Current" is not a column in Banner. It is a question you must learn to ask.

## The everyday analogy

Drive past a road cut on a highway and you can see the rock laid down in
layers, oldest at the bottom, newest at the top. Each stratum was deposited at
a specific moment in geological time — a volcanic ash fall, a sea floor
settling, a river flood plain — and once it solidified, nothing dug it back
out. The next event simply laid a new layer on top of the previous one.

{{figure:hero}}

To answer the question "what was the surface of this hillside in 1850?" a
geologist does not look at today's topsoil. They count down to the layer whose
deposition predates 1850 and was not yet covered by anything younger. The most
recent stratum whose date is on or before 1850 — that is the "current as of
1850" surface. The cliff is the identity. The layers are the history. What you
call "the surface" depends entirely on the date you ask.

That is exactly how Banner stores history. A student's curriculum in `SGBSTDN`
is a stack of strata — one row per declared major or program, each with
`SGBSTDN_TERM_CODE_EFF` set to the term the change took effect. Course
catalogs in `SCBCRSE` are strata of course definitions — the same course code
might carry a different title and credit-hour count in 2024 than it did in
2020. Employee jobs in `NBRJOBS` are strata of pay rates, titles, and FTE
status. The pattern is the same across every Banner master table that matters:
identity is stable (see [[A1_pidm]]), description is layered.

The mistake new Banner SQL writers make is treating these tables as if they
were flat current-state snapshots. They run `SELECT * FROM sgbstdn WHERE pidm =
?`, get back every stratum the student ever accumulated, and the report shows
duplicated students, inflated headcounts, and majors the student abandoned
three years ago. Banner did not lie. The query did not ask "current as of
when."

## What it really is

**Effective dating** is Banner's built-in mechanism for versioning descriptive
attributes over time. When a value changes — a major, a title, a salary, an
advisor assignment — Banner does not overwrite the old row. It inserts a new
row with a higher effective-date value and leaves the old row intact.

The effective-date column itself varies by table, and Banner is not consistent
about its name. On the student side, `SGBSTDN` uses `SGBSTDN_TERM_CODE_EFF` —
a six-digit term code like `'202610'` for Fall 2026. On the catalog side,
`SCBCRSE` uses `SCBCRSE_EFF_TERM`. On the HR side, `NBRJOBS` uses
`NBRJOBS_EFFECTIVE_DATE` — an actual `DATE` column. Advisor assignments in
`SGRADVR` use `SGRADVR_TERM_CODE_EFF`. Every table names the column
differently, but the pattern is identical: a row is valid from its effective
date forward, until a newer row with a higher effective date supersedes it.

"Current" is not stored anywhere. There is no `IS_CURRENT = 'Y'` flag on these
tables. You compute "current" at query time by finding the row with the
**maximum effective date** that is less than or equal to your target. For
"right now," your target is today's term or today's date. For a historical
report, your target is the term or date you are reporting on. The query is the
same; only the cutoff value changes.

{{figure:effective_stack}}

A row's effective date is the date the change **took effect** in the real world
— the term the student actually switched majors, the date the raise took
effect. Banner also has `_ACTIVITY_DATE` columns on most tables, which record
when the row was last touched by a form. Those are the audit trail — the date
someone *typed* the change. They are not the effective date. Confusing the two
produces reports where a change entered late appears to have happened on the
entry date instead of the real-world effective date.

This is the source-side analog of the warehouse's Slowly Changing Dimension
Type 2 pattern (see [[F4_slowly_changing]]). Banner *is* SCD Type 2 on its
master tables — it versions by inserting, not by overwriting. The warehouse's
job is to mirror that same layered history in its dimension tables, with
surrogate keys so that fact rows can point to the correct historical version
without a `MAX()` subquery on every join.

## See it — the diagram

The stack diagram shows one student, three curriculum changes, three rows in
`SGBSTDN`. The bottom row — effective term `'202010'` (Fall 2020) — declares
"Biology." The middle row — effective term `'202210'` (Fall 2022) — switches to
"Nursing." The top row — effective term `'202410'` (Fall 2024) — switches again
to "Health Sciences." To ask "what was this student's major in Spring 2023
(term `'202320'`)?" you walk down from the top to the first row whose effective
term is ≤ `'202320'` — the Nursing row. The MAX-effective subquery does exactly
that walk. The diagram makes the walk visible.

## Show me the code

Here is the mistake the article exists to prevent. A student changed majors
three times. This query asks for their curriculum and gets all three layers:

```sql
-- WRONG: returns every historical curriculum row for the student.
-- A student who changed majors 3 times appears 3 times in the result.
SELECT s.sgbstdn_pidm,
       s.sgbstdn_majr_code_1,
       s.sgbstdn_term_code_eff
FROM   sgbstdn s
WHERE  s.sgbstdn_pidm = 38201;
```

Three rows. Three different majors. If this query feeds an enrollment report,
the student is counted three times.

The canonical Banner fix is the **MAX-effective subquery** — find the row whose
effective term is the greatest one on or before your target. For the student's
current curriculum (target = all terms up to today):

```sql
-- RIGHT: the topmost stratum — the student's current curriculum.
-- The B3 article (the effective-MAX subquery) goes deeper on this idiom.
SELECT s.sgbstdn_pidm,
       s.sgbstdn_majr_code_1     AS current_major,
       s.sgbstdn_term_code_eff   AS effective_since
FROM   sgbstdn s
WHERE  s.sgbstdn_pidm = 38201
  AND  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm);
```

One row. The current major only. The subquery finds the highest effective term
for this PIDM, and the outer query filters to that single row.

Now ask a historical question — what was this student's major as of Fall 2022?

```sql
-- The stratum that was on top as of Fall 2022 (term '202210').
-- Same pattern, with a cutoff on the inner MAX.
SELECT s.sgbstdn_majr_code_1 AS major_as_of_fall_2022
FROM   sgbstdn s
WHERE  s.sgbstdn_pidm = 38201
  AND  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm
         AND  s2.sgbstdn_term_code_eff <= '202210');
```

The inner `MAX()` is now bounded — it only considers terms up to and including
Fall 2022. The outer query returns the Nursing row, because Nursing was the
topmost stratum as of that term. Biology is below it; Health Sciences has not
yet been deposited. The pattern is identical for `NBRJOBS`, where the column is
a `DATE` instead of a term code — replace `<= '202210'` with `<= DATE
'2022-09-15'` and the logic is unchanged.

## Where intuition fails

Four traps that catch even experienced SQL writers:

1. **No effective-date filter = duplicates.** The most common Banner SQL bug. A
   student with three curriculum changes appears three times. Headcounts are
   inflated. Totals are multiplied. The Banner Semantic Search SQL Explainer
   flags `SGBSTDN` queries that lack the MAX-effective pattern. The fix is
   always the same: add the correlated `MAX()` subquery on the effective-date
   column.

2. **"Current major" depends on WHEN you mean.** If a report asks "Fall 2022
   enrollment by current major," it needs the major that was current *in Fall
   2022*, not the major that is current today. Joining today's curriculum to a
   historical fact table is silent revisionism — the report looks correct but
   the labels are from the wrong stratum. The `MAX()` subquery needs the same
   cutoff as the report's time window. [[E6_effective_date_trap]] covers this
   gotcha in full, with a worked audit example.

3. **Term codes are strings, but they sort correctly.** Banner term codes use
   the format `'YYYYTT'` where `TT` encodes the term within the year — `10` for
   Fall, `20` for Spring, `30` for Summer at most installations. `MAX()` on a
   string column works because the format is lexicographically ordered: a
   higher year sorts later, and within a year a higher term code sorts later.
   Do not `CAST` to integer — some legacy term formats break on numeric
   conversion, and the string sort has been reliable for decades.

4. **Effective dating versions attributes, not balances.** A student's major in
   `SGBSTDN` is effective-dated. The student's cumulative GPA in `SHRTRCE` is
   not — it is a transactional table where each row is an event (a term's
   grades calculated), not a version of a description. Do not apply the
   MAX-effective pattern to transactional tables expecting "the current
   balance." The patterns are different, and Track E covers the traps of
   treating one like the other.

## The one-sentence takeaway

Banner versions history by adding new rows with an effective date. The old rows
stay. "Current" is not a column — it is a query you must write.

---
slug: E2_spriden_change_ind
track: E
track_name: "Where intuition fails"
title: "SPRIDEN Without CHANGE_IND — The Duplicate-Name Trap"
title_es: "SPRIDEN sin CHANGE_IND — la trampa de nombres duplicados"
difficulty: 1
tags: [banner, spriden, change-ind, entity-ind, duplicates, gotcha]
related: [A1_pidm, B1_join_by_pidm, E1_phantom_inner_join]
hook_en: "You join to SPRIDEN, run the query, and scan the output. The names look right. The row count is wrong. You have just shipped a report with phantom duplicates — and the error is invisible because every column looks correct except the number at the bottom of the page."
hook_es: "Haces JOIN a SPRIDEN, ejecutas la consulta y revisas el resultado. Los nombres se ven bien. El conteo de filas está mal. Acabas de enviar un reporte con duplicados fantasma — y el error es invisible porque cada columna se ve correcta excepto el número al final de la página."
takeaway_en: "Every join to SPRIDEN needs `SPRIDEN_CHANGE_IND IS NULL AND SPRIDEN_ENTITY_IND = 'P'`. Inside the ON clause. Every time. No exceptions."
takeaway_es: "Cada JOIN a SPRIDEN necesita `SPRIDEN_CHANGE_IND IS NULL AND SPRIDEN_ENTITY_IND = 'P'`. Dentro de la cláusula ON. Cada vez. Sin excepciones."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A substitute teacher's attendance sheet showing the same student listed three times — Maria Smith, Maria Cortez, Maria Cortez-Robinson — each with its own checkmark. Three marks, one student, a headcount silently wrong by two."
    scene: >-
      A classroom at morning light, an attendance sheet lying on a wooden
      teacher's desk, viewed from slightly above at an angle. The sheet is a
      ruled form with handwritten student names running down the left column
      and date columns to the right. Three consecutive rows show the same
      student's evolving last name, each in different handwriting as if
      entered at different times: "Maria Smith" (in blue ink, older), "Maria
      Cortez" (in black ink, newer), "Maria Cortez-Robinson" (in black ink,
      newest). Each of the three rows has its own checkmark for today's date
      — three coral pencil marks. A red question mark hovers faintly in the
      margin beside the three names, as if drawn by a confused substitute. A
      clipboard with the official term roster sits to one side, barely in
      frame, showing "Cortez-Robinson, Maria" as a single entry. Deep navy
      shadows in the classroom corners, amber morning light through a tall
      window, coral accents on the duplicate checkmarks. No people. Painterly,
      classroom-desk aesthetic — feels like the quiet pause before the
      substitute realizes the headcount doesn't match. Conveys: three rows on
      the sheet, three checkmarks, but actually one student sitting in one
      desk. The roster had history; the substitute needed the current version.
  - id: change_ind_stack
    kind: svg
    beat: "what it really is"
    builder: e2_change_ind_stack
    caption: "One PIDM, three SPRIDEN rows over time: two historical rows with CHANGE_IND = 'N' (name changes recorded), one current row with CHANGE_IND IS NULL. The filter `WHERE CHANGE_IND IS NULL` selects exactly the top row — the current name."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You join to `SPRIDEN`, run the query, and scan the output. The names look
right. The grades match. The CRNs are correct. But the row count at the bottom
of the page says 258, and you know there are 250 students in this term. You
have just shipped a report with phantom duplicates — and the error is invisible
because every column looks correct except the number at the bottom of the page.
The bug is not in your logic. It is in one missing filter on a column most
Banner SQL writers do not know exists: `SPRIDEN_CHANGE_IND`.

## The everyday analogy

A regular teacher walks into first-period English and reads the class roster:
"Maria Smith." A hand goes up. The teacher marks Maria present and moves on.
There are 30 students; 30 names get called; 30 hands go up. The headcount
works.

Now picture a substitute taking over first period. The substitute has been
handed the roster — but nobody told her that Maria changed her name to Cortez
when she got married last summer, and to Cortez-Robinson last month when the
legal paperwork went through. The substitute's roster is the raw unfiltered
list of every name every student has ever had.

{{figure:hero}}

The substitute reads: "Maria Smith." Maria raises her hand. Checkmark. The
substitute reads the next name: "Maria Cortez." Maria raises her hand again, a
little embarrassed. The substitute, not catching on, marks "Maria Cortez"
present too — a second checkmark, a second participation grade, a second
phantom seat in the room. The substitute reads: "Maria Cortez-Robinson." Maria
raises her hand a third time. Now there are three "Marias" on the attendance
sheet, three participation grades being tracked separately, and the class
headcount says 32 instead of 30.

No name was misspelled. No student lied. The roster simply had three rows for
one person, and nobody filtered to the current row. That is what happens when
you join to `SPRIDEN` without `SPRIDEN_CHANGE_IND IS NULL`. The roster is
`SPRIDEN`. The substitute's missing context is the filter. The phantom Marias
are the duplicate rows in your report. The bug is silent because no error
fires — the count just comes out wrong, and the extra rows look identical to
the real ones except for the name column.

## What it really is

`SPRIDEN` stores one row per name version per entity — not one row per person.
A student who has never changed names has exactly one row. A student who got
married has two rows: the maiden-name row and the married-name row. A student
who married and then divorced and reverted has three. The historical rows are
never deleted — Banner versions names the same way it versions curricula in
`SGBSTDN` (see [[A5_effective_dating]]), by adding a new row on top of the
old one.

The current row — the one that represents the person's name *right now* — is
identified by `SPRIDEN_CHANGE_IND IS NULL`. Every historical row carries a
value in this column instead:

- **`'N'`** — a name change. The person's last name, first name, or middle
  name changed. The prior row was retired and this row was inserted.
- **`'I'`** — an identification change. The person's visible Banner ID
  (`SPRIDEN_ID`) was corrected, re-issued after a merge, or changed during
  a legacy-system conversion.

The column is `VARCHAR(1)`. `IS NULL` is the ONLY correct test for the current
row. `= ''` does not work — Oracle treats empty strings as NULL in
`VARCHAR` columns, and NULL is never equal to anything, not even another NULL.

A second filter is equally load-bearing: `SPRIDEN_ENTITY_IND`. The PIDM number
space is shared across people (`'P'`) and corporations/companies (`'C'`).
Vendor records in `FTVVEND` use `'C'` for businesses that sell to the college.
If your query joins `SPRIDEN` for people without `AND spriden_entity_ind =
'P'`, a corporation named "Acme Office Supplies, Inc." can silently appear in
your student roster because its PIDM happens to be referenced in a join chain.

{{figure:change_ind_stack}}

The fix is two lines added to every `SPRIDEN` reference, every time:
`SPRIDEN_CHANGE_IND IS NULL` and `SPRIDEN_ENTITY_IND = 'P'`. They are not
optional. They are not "add them when the query looks wrong." They are part of
the join contract. Treat them the way you treat the PIDM equality itself —
non-negotiable.

## See it — the diagram

The stack diagram shows one PIDM, three `SPRIDEN` rows, spanning a name-change
timeline. The bottom row is the original name, `CHANGE_IND = 'N'`. The middle
row is the first name change, `CHANGE_IND = 'N'`. The top row is the current
name, `CHANGE_IND IS NULL`. The filter `WHERE spriden_change_ind IS NULL`
selects exactly the top row — one row per PIDM. Without it, all three rows pass
through, and every downstream aggregate multiplies by three.

## Show me the code

**The bug — no filter.** A course roster that silently duplicates anyone who
has ever changed names:

```sql
-- WRONG: missing CHANGE_IND. Every student who has ever changed
-- their name returns multiple times — once per historical version.
SELECT s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name,
       r.sfrstcr_crn
FROM   sfrstcr r
JOIN   spriden s ON s.spriden_pidm = r.sfrstcr_pidm
WHERE  r.sfrstcr_term_code = '202610';
```

If the term has 250 registrations and 8 of those students have changed names in
the past, you get 258+ rows back instead of 250. The headcount in the next
pivot is wrong. The credit-hour totals are inflated. Nothing errors. The bug
ships.

**The fix — two filters inside the ON clause:**

```sql
-- RIGHT: the two SPRIDEN filters belong INSIDE the JOIN clause.
-- They are part of the join contract — every SPRIDEN reference
-- needs both, every time, no exceptions.
SELECT s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name,
       r.sfrstcr_crn
FROM   sfrstcr r
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  r.sfrstcr_term_code = '202610';
```

Same query. Three extra lines inside the `ON` clause. Correct row count. The
Banner Semantic Search SQL Explainer flags the missing `CHANGE_IND` filter as a
warning the moment you paste a `SPRIDEN` query without it. The rule message is
direct: *"SPRIDEN used without CHANGE_IND IS NULL. Without this filter, results
include historical name changes. Add SPRIDEN_CHANGE_IND IS NULL for current
name only."* That rule exists because this bug is universal.

## Where intuition fails

Four gotchas — Track E is compact, the gotcha beat is the whole point:

1. **The duplicates look identical.** The duplicate rows differ only in the
   name columns. The `sfrstcr_crn`, the `sfrstcr_credit_hr`, the term — all
   identical across the three Marias. A reviewer scanning column values sees
   correct data. Only the row count betrays the bug. If nobody checks the
   expected row count against the query output, the inflated numbers go
   straight into the report that goes straight to the VP.

2. **`SPRIDEN_ENTITY_IND` matters the moment a query touches non-people.**
   Most student or employee queries never encounter corporations — but the
   moment a join reaches `FTVVEND` or any table that holds a non-person PIDM,
   the filter `spriden_entity_ind = 'P'` becomes critical. An office-supply
   company does not belong in your student roster, and the only thing keeping
   it out is that one-character filter.

3. **The filter belongs in the `ON` clause, not the `WHERE`.** Putting
   `spriden_change_ind IS NULL` in the outer `WHERE` clause filters correctly
   for an `INNER JOIN` — but if anyone later changes the join to a `LEFT JOIN`,
   the `WHERE` filter silently converts it back to an inner join by rejecting
   the NULL-extended rows. [[E1_phantom_inner_join]] covers that trap in full.
   Filters that belong to the join go inside the `ON`.

4. **`IS NULL`, never `= ''`.** The column is `VARCHAR(1)`. Oracle treats
   empty strings and NULL as identical in `VARCHAR` columns — comparing to
   `''` returns no rows because NULL equals nothing. `IS NULL` is the only
   correct test. Every time.

## The one-sentence takeaway

Every join to SPRIDEN needs `SPRIDEN_CHANGE_IND IS NULL AND SPRIDEN_ENTITY_IND
= 'P'`. Inside the ON clause. Every time. No exceptions.

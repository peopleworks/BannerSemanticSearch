---
slug: E1_phantom_inner_join
track: E
track_name: "Where intuition fails"
title: "The Phantom INNER JOIN — When a WHERE Breaks Your LEFT JOIN"
title_es: "El INNER JOIN fantasma — cuando un WHERE rompe tu LEFT JOIN"
difficulty: 2
tags: [joins, left-join, where-clause, "null", argos, three-valued-logic]
related: [E2_spriden_change_ind, E6_effective_date_trap, D2_argos_assembles, B1_join_by_pidm]
hook_en: "A report told to list every student lists only some — and the LEFT JOIN that was supposed to keep them is spelled out, correct, and innocent."
hook_es: "Un reporte que debía listar a todos los estudiantes lista solo a algunos — y el LEFT JOIN que debía conservarlos está escrito, correcto e inocente."
takeaway_en: "A LEFT JOIN promises to keep the row; a WHERE that filters the right table breaks that promise in silence."
takeaway_es: "Un LEFT JOIN promete conservar la fila; un WHERE que filtra la tabla derecha rompe esa promesa en silencio."
# Figures: 1 raster (the analogy) + 3 svg (the structure). See _README.md.
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The list guarantees entry — but a second checkpoint quietly turns away whoever came alone."
    scene: >-
      A velvet rope and a clipboard guest list in the foreground. A short line
      of simple, minimal geometric figures waits to enter: most stand in pairs
      — a guest with a smaller plus-one figure beside them — but one or two
      stand alone. Deeper inside, behind the rope, a second small checkpoint
      desk, where a figure inspects a tiny badge held up by a plus-one. One
      curved hand-drawn annotation arrow runs from a solo guest toward that
      second checkpoint, ending in a small circled question mark. Conveys: the
      list guarantees entry, but a second checkpoint quietly turns away the
      ones who came alone.
  - id: left_join
    kind: svg
    beat: "what it really is"
    builder: e1_left_join
    caption: "The LEFT JOIN keeps every student; the one with no registration is kept too, padded with NULL."
  - id: three_values
    kind: svg
    beat: "see it — the diagram"
    builder: e1_three_values
    caption: "The WHERE keeps only TRUE rows — and drops UNKNOWN exactly as it drops FALSE."
  - id: argos
    kind: svg
    beat: "where intuition fails"
    builder: e1_argos
    caption: "The query Oracle runs is your DataBlock SQL plus the filters Argos appends to the WHERE."
status: written
author: "Pedro Hernández"
created: 2026-05-21
---

## The hook

A registration report has one job: list **every** student in the program,
with their course status. You run it. It lists *most* of them. The students
missing are exactly the ones who have not registered yet — and the `JOIN` that
was supposed to keep them is a `LEFT JOIN`, spelled out, correct. The bug is
real, the `JOIN` is innocent, and the culprit is hiding one line below.

## The everyday analogy

Picture a private event with a guest list. Being on the list guarantees you
get in — the doorman never turns away a name on the list. That guarantee is
the whole point of the list.

Some guests bring a plus-one. Some come alone.

Now picture a *second* checkpoint, deeper inside the venue. The person there
does not check the guest list at all — they inspect each **plus-one's badge**,
and wave a pair through only if the badge reads "RE".

A guest who came alone has no plus-one, so there is no badge to inspect. The
checker cannot confirm the badge says "RE" — but cannot confirm it does not,
either. It is simply unverifiable. And the rule at that checkpoint is "only
confirmed-RE may pass." So the solo guests — every one of them — are quietly
turned back.

{{figure:hero}}

The host promised the whole list gets in. The second checkpoint, without
anyone noticing, un-invited everyone who arrived alone. That second checkpoint
is a SQL `WHERE` clause — and this article is about how it un-invites your rows.

## What it really is

Start with the promise. A `LEFT JOIN` guarantees that **every row of the left
table appears in the result** — the guest list. If a left row finds a match in
the right table, the right-hand columns fill with that match. If it finds *no*
match, the row still appears; the right-hand columns fill with `NULL`. That
`NULL`-padding is the definition of a `LEFT JOIN`. An `INNER JOIN` would do the
opposite — no match, no row.

In our report the left table is the students; the right table is `SFRSTCR`,
course registration. A student who has not registered simply has no `SFRSTCR`
row. The `LEFT JOIN` keeps that student anyway, with the registration columns
`NULL`. That is *why* the report was written with a `LEFT JOIN` in the first
place — to include the not-yet-registered.

{{figure:left_join}}

So the `LEFT JOIN` is doing its job perfectly. Hold on to one word: `NULL`. The
`LEFT JOIN` does not fail — it produces `NULL`s. What happens to those `NULL`s
one clause later is the whole story.

## See it — the diagram

SQL does not run top to bottom the way you read it. The engine first assembles
the entire `FROM` + `LEFT JOIN` result — and at that instant the promise is
kept: every student is present, the unregistered ones carrying their `NULL`.
**Only then** does the `WHERE` run, walking that finished set row by row.

So what does `WHERE sfrstcr_rsts_code = 'RE'` decide for a row whose
`sfrstcr_rsts_code` is `NULL`? Not `TRUE`, not `FALSE` — SQL has a third answer:
`UNKNOWN`. Any comparison against `NULL` yields `UNKNOWN`. `NULL = 'RE'` is not
false, it is *unknowable*: `NULL` means "unknown value," so "is the unknown
equal to 'RE'?" can only be answered "cannot tell."

And here is the kill. A `WHERE` keeps a row **only when its condition is
`TRUE`**. `FALSE` rows are dropped. `UNKNOWN` rows are dropped *too* — the
`WHERE` does not distinguish "definitely not" from "cannot tell." It cuts both.

{{figure:three_values}}

The `LEFT JOIN` kept the unregistered students by padding them with `NULL`. The
`WHERE`, running afterward over the finished set, evaluated `NULL = 'RE'` →
`UNKNOWN` → and dropped them. That, exactly, is a `LEFT JOIN` silently turned
into an `INNER JOIN` — without anyone ever typing the word `INNER`.

## Show me the code

Here is the report's query, in real Banner objects:

```sql
SELECT s.spriden_id        AS student_id,
       s.spriden_last_name AS last_name,
       r.sfrstcr_crn       AS crn,
       r.sfrstcr_rsts_code AS status
FROM   spriden s
LEFT JOIN sfrstcr r
       ON  r.sfrstcr_pidm = s.spriden_pidm
WHERE  s.spriden_change_ind IS NULL          -- current name rows only
  AND  r.sfrstcr_rsts_code  = 'RE';          -- <-- the trap
```

Read it line by line and nothing looks wrong. But that last line filters
`r.sfrstcr_rsts_code` — a column from `r`, the **right table**. The moment a
right-table column appears in the `WHERE` under an equality, the `LEFT JOIN` is
amputated. (The `spriden_change_ind IS NULL` line is a different, *correct*
filter — it touches the left table; see [[E2_spriden_change_ind]].)

The fix is one line **moved**, not added. Take the right-table condition out of
the `WHERE` and put it in the `ON`:

```sql
FROM   spriden s
LEFT JOIN sfrstcr r
       ON  r.sfrstcr_pidm      = s.spriden_pidm
      AND  r.sfrstcr_rsts_code = 'RE'         -- now part of the match rule
WHERE  s.spriden_change_ind IS NULL;
```

The `ON` runs *during* the join — it is the matching rule. A registration row
counts as a match only if its status is `'RE'`; a student with no `'RE'` row
still survives, `NULL`-padded. Every student is back.

One nuance worth its own sentence: moving the condition to `ON` does not just
"fix" the query — it changes its **meaning**. The `WHERE` version answered
"which students are registered?"; the `ON` version answers "all students, with
their `'RE'` registration if they have one." Neither is wrong — they answer
different questions. The real bug was never the `WHERE`; it was the *mismatch*
between writing `LEFT JOIN` (intent: keep everyone) and then a `WHERE` that
filters the right table. If you genuinely want only the matched rows, write
`INNER JOIN` — so the code says what it means.

## Where intuition fails

Everything above assumed you can see the whole query. In Evisions Argos on
Banner, you often cannot — and that is what makes this bug especially cruel
here.

A DataBlock holds the SQL you wrote. But Argos also lets report designers add
filters and parameters from the interface, and Argos **appends those conditions
to the query's `WHERE` automatically**, behind the scenes — your DataBlock SQL
never changes. The query Oracle actually runs is *your SQL plus whatever Argos
pinned on top*.

{{figure:argos}}

So the trap can be armed by **someone else, somewhere else, long after you
wrote the `JOIN`**. You ship a clean `LEFT JOIN`. Months later a colleague adds
a UI filter on registration status — and Argos quietly appends
`AND sfrstcr_rsts_code = 'RE'` to your `WHERE`. When the report comes back
wrong and you open the DataBlock to debug, you are staring at your original
SQL, which is *correct*. The dangerous line is not even in the file in front of
you. (How Argos assembles the final query is its own article — see
[[D2_argos_assembles]].)

The fingerprint of this bug is easy to spot once you know it: **a `LEFT JOIN`
(or `RIGHT JOIN`) living with a `WHERE` that references a column of the right
table.** When you see that pair in a review, stop and ask one question — was
filtering those rows intentional? If yes, it should be an `INNER JOIN`; write
it explicitly. If no, move the condition to the `ON`. In Argos, remember to
check the appended filters too — not just the DataBlock SQL.

## The one-sentence takeaway

A `LEFT JOIN` promises to keep the row; a `WHERE` that filters the right table
breaks that promise in silence.

---
slug: D1_argos_parameters
track: D
track_name: "The craft of Argos"
title: "Argos Parameters — `:main_`, `:lcl_`, `:dbn_`"
title_es: "Parámetros de Argos — `:main_`, `:lcl_`, `:dbn_`"
difficulty: 1
tags: [argos, parameters, scope, datablock, reports]
related: [A6_argos_xrayed, D2_argos_assembles, D3_seven_patterns]
hook_en: "Every Argos report is a building full of rooms, and every parameter is a microphone. The question is never 'does this parameter exist?' It is always 'can this room hear it?' The three prefixes — `:main_`, `:lcl_`, `:dbn_` — are the three answers to that question."
hook_es: "Cada reporte de Argos es un edificio lleno de salones, y cada parámetro es un micrófono. La pregunta nunca es '¿existe este parámetro?' Siempre es '¿este salón puede oírlo?' Los tres prefijos — `:main_`, `:lcl_`, `:dbn_` — son las tres respuestas a esa pregunta."
takeaway_en: "`:main_` is the school PA — everyone hears it. `:lcl_` is the classroom intercom — only this room hears it. `:dbn_` is the wall phone to a specific room — you name the destination."
takeaway_es: "`:main_` es el altavoz general — todos lo oyen. `:lcl_` es el interfón del salón — solo este salón lo oye. `:dbn_` es el teléfono de pared a un salón específico — nombras el destino."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A 1950s school hallway at golden hour: the round PA loudspeaker high on the wall (main), a classroom intercom panel beside a door (lcl), and a black wall-mounted telephone labeled 'Room 207' between two doorways (dbn). Three sound systems, three scopes, one building."
    scene: >-
      A 1950s-era school hallway at golden hour, polished linoleum floors
      reflecting the amber light from a far window, rows of pale green
      lockers along one wall. Three visible audio fixtures define the depth
      of the hall: (1) a large round PA loudspeaker mounted high near the
      ceiling in the foreground, its grille glowing faintly coral as if
      active — the all-call system that reaches every room; (2) a small
      rectangular classroom intercom panel mounted beside a closed wooden
      door halfway down the hall, glowing amber — the local microphone that
      only the teacher's students hear; (3) a black bakelite wall-mounted
      telephone between two classroom doorways in the distance, receiver on
      its hook, a small handwritten card beneath it reading "Room 207" —
      the point-to-point connection that reaches exactly one named room. Deep
      navy ceiling shadows, amber sunset through the far window, coral accent
      on the PA grille. No people. Painterly, mid-century-school aesthetic —
      feels like a still from a Wes Anderson establishing shot. Conveys: three
      sound systems wired into the same building, each with a different reach.
      The building is the Argos report tree. The microphones are the parameters.
  - id: parameter_scopes
    kind: svg
    beat: "what it really is"
    builder: d1_parameter_scopes
    caption: "The Argos report tree: main DataBlock at the top, child banded subreports below. `:main_` arrows reach everywhere in the tree. `:lcl_` arrows stay within their own block. `:dbn_` arrows jump horizontally to a named sibling DataBlock."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Every Argos report is a building full of rooms, and every parameter is a
microphone. When a report breaks with "parameter not bound," the problem is
rarely that the parameter does not exist — it is that the room you are standing
in cannot hear it. The three prefixes you see in every Argos SQL block —
`:main_`, `:lcl_`, `:dbn_` — are the three answers to the question "can this
room hear this microphone?" Learn the reach of each one, and the parameter
system goes from mysterious to obvious in about ten minutes.

## The everyday analogy

Walk into a 1950s school building. Three sound systems are wired through the
walls, and each one reaches a different audience.

First, the **whole-school PA system**. The loudspeaker grille is mounted high
near the ceiling in every hallway and every classroom. When the principal hits
the all-call button in the morning and says "good morning — today's lunch is
pizza," every room in the building hears it simultaneously. The lunch menu is a
top-level concern. Everyone needs it. Nobody is out of range.

{{figure:hero}}

Second, the **classroom intercom**. Inside each room, the teacher has a small
panel microphone mounted beside the chalkboard. When the teacher says "open
your books to page 47," only the thirty students in that room hear it. The room
next door is still reading page 102 of its own lesson, unaware. The page number
is local — only the lesson happening in this room cares about it.

Third, the **room-to-room wall phone**. Mounted between two doorways in the
hall, a black bakelite telephone with a handwritten label beneath it: "Room
207." A teacher who needs to check on a shared student with Mr. Smith picks up
the receiver, dials the room number, and asks. The call goes to exactly one
named destination — no broadcast, no default. You have to specify which room.

The mapping to Argos is exact:

- **`:main_*`** is the school PA. Defined at the top of the report tree on the
  main DataBlock. Visible everywhere — every subreport, every banded child,
  every nested block in the entire report. The user-facing widgets at the top
  of a report are almost always `:main_*` because the user enters them once and
  expects the whole report to filter by them.

- **`:lcl_*`** is the classroom intercom. Defined on a child or banded
  DataBlock. Visible only within that block. The parent DataBlock cannot hear
  it. The sibling DataBlock next to it cannot hear it. It is the per-iteration
  variable inside a banded subreport — a student PIDM passed down from the
  parent row, a course CRN that changes with each iteration of the band.

- **`:dbn_*`** is the wall phone. A cross-reference to a parameter defined on
  a specific named other DataBlock. You name the destination explicitly —
  `:dbn_fiscal_calendar.year_value` means "look in the DataBlock named
  `fiscal_calendar` and read its `year_value` parameter." Used when two sibling
  DataBlocks need to share a filter value but neither is the parent.

## What it really is

An Argos report is a **tree**. The trunk is the main DataBlock — the top-level
query whose result set defines the report's basic shape. Branches are banded
subreports — child DataBlocks that fire once per row of the parent, producing
detail sections that iterate. Each node in this tree can declare parameters.
The scope rules govern which parameter is visible from which node.

**`:main_*` — top-level, visible everywhere.** Defined on the main DataBlock.
The user-facing filter widgets at the top of the report — a dropdown for term
code, an edit box for minimum salary, a date picker for hire date — are
`:main_*` parameters. Example: `:main_DD_term_code` is a dropdown (`DD`) that
lets the user pick a term. Every DataBlock in the report, at any depth, can
reference it in its SQL `WHERE` clause.

**`:lcl_*` — local to one child DataBlock.** Defined inside a banded subreport.
The main DataBlock cannot reference it — Argos will error with "parameter not
bound." When a banded child iterates over parent rows, `:lcl_*` parameters hold
per-iteration values passed from the parent. Example: `:lcl_StudentPIDM` is the
student PIDM for the current iteration of a per-student detail block. The
parent main query sees many students; the child detail block sees one at a
time, and `:lcl_StudentPIDM` tells it which one.

**`:dbn_*` — cross-reference to a named DataBlock.** Points explicitly to a
parameter on another DataBlock by name. Example: `:dbn_fiscal_calendar.year_value`
reaches into a DataBlock named `fiscal_calendar` and reads its `year_value`
parameter. The DataBlock name must match exactly — it is case-sensitive in
Argos — and the target DataBlock must exist at runtime. Used sparingly, mostly
in complex multi-block dashboards where two siblings share a dimension without
wanting to promote it to `:main_`.

After the scope prefix, Argos developers conventionally add a **two-letter
widget type code**. These are documentation, not enforcement — Argos does not
validate that `:main_DD_*` is actually wired to a dropdown — but the convention
is so universal that reading parameter names without it feels like reading a
sentence without punctuation:

| Code | Widget | What the user sees |
|------|--------|--------------------|
| `EB` | Edit Box | Free text or number entry |
| `DD` | Drop Down | Single-select from a predefined list |
| `DA` | Date | Single calendar date picker |
| `DR` | Date Range | Start-date and end-date pair |
| `CB` | Check Box | Single boolean on/off |
| `MC` | Multi-Checkbox | Multiple values selected from a list |
| `RB` | Radio Button | Single choice from a small set |

So `:main_DD_term_code` reads left to right as: "top-level dropdown for term
code." `:lcl_EB_min_gpa` reads as: "local edit box for minimum GPA." The
convention is a code review aid — a parameter named `:main_DD_*` wired to a
date picker is visually wrong and a reviewer should flag it.

{{figure:parameter_scopes}}

At execution time, Argos substitutes parameter values into the SQL string
before sending it to the database. The substitution handles quoting based on
the parameter's declared type: text parameters get single-quoted, numeric
parameters pass through bare, multi-value parameters expand into
comma-separated lists. The substitution is string-level, not bind-variable
level — Argos splices values into the SQL text.

## See it — the diagram

The scope diagram shows the report tree. The main DataBlock at the top, two
banded child DataBlocks below it, and a named sibling off to the side. Solid
arrows from `:main_*` reach every block in the tree — the PA system. Dashed
arrows from `:lcl_*` stay inside their own block — the classroom intercom. A
dotted arrow from `:dbn_*` jumps horizontally to the named sibling — the wall
phone. Once you have seen the tree, the scope rules are visual, not memorized.

## Show me the code

A typical main DataBlock with a dropdown parameter — the user picks a term, the
report filters to that term:

```sql
-- Main DataBlock SQL. :main_DD_term_code is a Drop Down populated
-- by an Argos-side query against STVTERM. The user picks one value.
SELECT sr.sfrstcr_pidm, sr.sfrstcr_crn, sr.sfrstcr_credit_hr
FROM   sfrstcr sr
WHERE  sr.sfrstcr_term_code = :main_DD_term_code;
```

A banded child DataBlock — runs once per student row from the parent, using
both a `:main_` parameter (the term) and a `:lcl_` parameter (the current
student's PIDM):

```sql
-- Child DataBlock SQL — per-student grade detail. Runs once per
-- parent row, with :lcl_StudentPIDM bound to that row's PIDM.
SELECT g.shrgrde_subj_code, g.shrgrde_crse_numb,
       g.shrgrde_grde_code_final
FROM   shrgrde g
WHERE  g.shrgrde_pidm      = :lcl_StudentPIDM
  AND  g.shrgrde_term_code = :main_DD_term_code;
```

A cross-DataBlock reference — a payroll block reads the fiscal year from a
named sibling instead of redefining it:

```sql
-- This block reads its year filter from the named "fiscal_calendar"
-- DataBlock rather than duplicating the parameter definition.
SELECT SUM(p.phrhist_gross) AS gross_for_year
FROM   phrhist p
WHERE  p.phrhist_year = :dbn_fiscal_calendar.year_value;
```

A multi-checkbox parameter — Argos expands `:main_MC_ecls` into a
comma-separated list of single-quoted values at substitution time:

```sql
-- Multi-checkbox: the user checks ECLS codes; Argos substitutes
-- them as a quoted CSV inside the IN (...) clause.
SELECT pe.pebempl_pidm, pe.pebempl_ecls_code
FROM   pebempl pe
WHERE  pe.pebempl_ecls_code IN (:main_MC_ecls);
```

## Where intuition fails

Five traps that catch new Argos report writers, numbered by frequency:

1. **`:lcl_` is invisible upward.** A child DataBlock can reach up into
   `:main_*` parameters — child hears the PA. But the main DataBlock cannot
   reach down into a child's `:lcl_*` — the principal cannot hear every
   classroom intercom at once. New writers occasionally try to filter the main
   SELECT by a `:lcl_` from a banded subreport. Argos errors with "parameter
   not bound," and the writer assumes they mistyped the parameter name. They
   did not. The scope rule forbids it.

2. **`:dbn_*` breaks silently on rename.** The DataBlock name in a `:dbn_`
   reference must match the target DataBlock's name exactly, case-sensitive.
   Renaming a DataBlock in the Argos designer silently breaks every `:dbn_*`
   reference to it. There is no refactoring support and no warning at design
   time — the error only surfaces at runtime. When you rename a DataBlock, grep
   every SQL block in the report for the old name.

3. **The widget code is a promise your wiring may not keep.** A parameter
   named `:main_DD_term_code` can be wired to an Edit Box. Nothing in Argos
   prevents it. The user sees a text box, types a term code by hand, and
   wonders why they are not getting a dropdown. The widget code is a
   naming convention — treat it as a code review checklist item, not as a
   runtime guarantee.

4. **Type coercion is Oracle's, not Argos's.** A parameter declared as TEXT and
   compared against a numeric column relies on Oracle's implicit conversion —
   usually harmless on Oracle, but if the report ever migrates to PostgreSQL
   (a real possibility as colleges move toward SaaS Banner), the same query
   fails with a type error. Cast explicitly on the parameter side: `WHERE
   salary >= TO_NUMBER(:main_EB_min_salary)`.

5. **Multi-value parameters expand as text, not as bind variables.**
   `:main_MC_ecls` inside `IN (...)` becomes `IN ('E', 'F', 'S')` — a literal
   CSV spliced into the SQL string. This means Argos performs string
   substitution, not bind-variable binding, for multi-value parameters. The
   SQL text changes on every execution. That is fine for Oracle's shared pool
   (Oracle still caches similar statements) but it means multi-value parameters
   generate a different SQL ID for every distinct set of checked values.

## The one-sentence takeaway

`:main_` is the school PA — everyone hears it. `:lcl_` is the classroom
intercom — only this room hears it. `:dbn_` is the wall phone to a specific
room — you name the destination.

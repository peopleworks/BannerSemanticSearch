---
slug: D2_argos_assembles
track: D
track_name: "The craft of Argos"
title: "How Argos Assembles Your Query — Filters on the WHERE"
title_es: "Cómo Argos ensambla tu consulta — los filtros en el WHERE"
difficulty: 2
tags: [argos, parameters, substitution, mail-merge, bind-variables, where-clause]
related: [D1_argos_parameters, D3_seven_patterns, E2_spriden_change_ind, C1_oracle_idioms]
hook_en: "You type `:main_DD_term_code` in your DataBlock SQL, the user picks 'Fall 2026' from a dropdown, and Oracle runs the query. What happens between the click and the execution is not parameter binding — it is string substitution, like a mail merge. The distinction explains every performance surprise, every silent breakage, and every 'it worked yesterday' your Argos users have ever reported."
hook_es: "Escribes `:main_DD_term_code` en tu SQL de DataBlock, el usuario elige 'Fall 2026' de un dropdown, y Oracle ejecuta la consulta. Lo que pasa entre el clic y la ejecución no es parameter binding — es sustitución de strings, como un mail merge. La distinción explica cada sorpresa de rendimiento, cada rotura silenciosa y cada 'ayer funcionaba' que tus usuarios de Argos han reportado."
takeaway_en: "Argos assembles queries by string substitution, not bind variables. Every parameter value is spliced into the SQL text before Oracle sees it. The template is a mail merge. The SQL Oracle receives changes every run. Plan cache, quoting, optional filters, and multi-select handling all follow from this one fact."
takeaway_es: "Argos ensambla consultas por sustitución de strings, no con bind variables. Cada valor de parámetro se empalma en el texto SQL antes de que Oracle lo vea. El template es un mail merge. El SQL que Oracle recibe cambia en cada ejecución. El plan cache, el quoting, los filtros opcionales y el manejo de las listas de selección múltiple derivan de este único hecho."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A Word document open on a desk with mail-merge placeholders visible, beside an open CSV showing recipient data, beside the printed personalized letter — three artifacts of one merge cycle."
    scene: >-
      A 1980s wooden office desk at golden hour with three artifacts laid out
      side by side under warm amber light. On the left, a printed page showing
      a letter template with visible placeholder syntax — "Dear {first_name},
      your balance on {date} is {amount} for account {account_id}" — the
      placeholders rendered in coral monospace type, like merge fields in a
      word processor. In the center, an open spreadsheet on yellowed fan-fold
      paper showing rows of recipient data — columns for first_name, date,
      amount, account_id filled in by hand in blue ink. On the right, the
      finished personalized letter: "Dear Margaret, your balance on March 15
      is $214.50 for account 8472-J" — clean type, no placeholders, the merged
      values visible in the text. A coral pen rests on the spreadsheet, a
      manual typewriter sits at the desk's far edge. Deep navy office shadows
      recede behind the desk, amber lamp light pools across the three
      artifacts. No people. Painterly, office-stationery aesthetic — feels
      like the quiet moment after the merge finishes, before the letters go
      into envelopes. Conveys: the template plus the data equals the final
      document; substitution at print time transforms the abstract into the
      concrete; the merge is visible, not magic.
  - id: substitution
    kind: svg
    beat: "what it really is"
    builder: d2_substitution
    caption: "The assembly cycle: SQL template with `:main_DD_term_code` placeholder plus user-supplied value '202610' equals concrete SQL string sent to Oracle, with the substituted value highlighted in coral."
  - id: where_assembly
    kind: svg
    beat: "see it — the diagram"
    builder: d2_where_assembly
    caption: "Three optional filters in a WHERE clause: term (required, substituted), employee class (multi-column list left on its * row, so its predicate is always true), date range (left empty by user, short-circuited). Each predicate either inlined with quoted values or omitted; the final WHERE shown at the bottom."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You type `:main_DD_term_code` in your DataBlock SQL, the user picks "Fall 2026" from a dropdown, and Oracle runs the query. What happens between the click and the execution is not parameter binding — it is string substitution, like a mail merge. The distinction explains every performance surprise, every silent breakage, and every "it worked yesterday" your Argos users have ever reported.

## The everyday analogy

Open Microsoft Word. Open a template letter with placeholders: `Dear {first_name}, your balance on {date} is {amount} for account {account_id}.` Open a CSV with one row per recipient — the data source. Hit "Merge." Word reads each row of the CSV, finds the placeholders in the template, swaps in the row's values, and produces one personalized letter per row. The merge is **string substitution at print time** — Word does not bind variables; it rewrites the document.

Argos works exactly the same way. The template is the DataBlock's SQL. The placeholders are the variables (`:main_DD_term_code`, `:main_MC_ecls`). The data source is the user — what they typed in the filter widgets at the top of the report. At execution, Argos finds every placeholder in the SQL text, looks up the value the user supplied, and splices that value directly into the SQL string. The resulting concrete SQL is what gets sent to Oracle. Oracle never sees `:main_DD_term_code` — it sees `'202610'` already substituted in.

{{figure:hero}}

The mail-merge model has consequences that ripple through everything:

- **Optional filters need handling.** If a recipient's `{middle_name}` is blank in the CSV, the letter says "Dear John Smith" not "Dear John  Smith" only if the template anticipated the missing field. Argos templates have the same problem — if the user left a filter empty, the template needs an explicit pattern to skip that predicate.
- **Several picks are Argos's job.** A multi-select is written with `=` in the template, and Argos handles the list when it fills in the values. Writing `IN (:multi)` yourself is a habit from other tools.
- **Quoting is the substituter's job.** Word knows to splice text without adding punctuation. Argos knows the parameter's declared type and quotes strings, leaves numbers bare, formats dates. Get the type wrong and the SQL comes out malformed.
- **The SQL Oracle sees changes every run.** Different parameter values produce different SQL text. In a mail merge, every recipient gets a different letter. In Argos, every execution sends a different concrete SQL string.

The mail-merge model is also what makes Argos approachable. The report writer reads the template and can predict exactly what Oracle will receive. The substitution is visible, not magical. The cost is that the report writer has to think about what happens when a placeholder is unfilled — and that is exactly what the "auto-WHERE" patterns in [[D3_seven_patterns]] exist to solve.

## What it really is

At report run time, Argos executes a fixed sequence. Understanding it explains behavior that otherwise looks like bugs.

**Step 1: Read the template.** The DataBlock's SQL is a string with variable names such as `:main_DD_term_code` embedded in it. Argos does not parse the SQL — it scans for parameter references.

**Step 2: Read the widget values.** The user's filter widgets (dropdowns, edit boxes, checkboxes, date pickers) each contain a value: a selected term code, a typed PIDM, three checked employee classes, an empty date range.

**Step 3: Substitute.** For each variable name, Argos looks up the value from the matching widget, formats it according to the parameter's declared type (text → quoted string, number → bare digits, date → per-DBMS format), and splices the formatted value into the SQL text. The original placeholder is gone. The value is now literal text in the SQL string.

**Step 4: Send to Oracle.** The concrete SQL — a plain string with no `:` parameters remaining — is sent to Oracle for parsing, planning, and execution. Oracle has no idea there was ever a template. It sees one static SQL statement.

**Step 5: Return results.** Oracle executes the query and returns rows. Argos formats them into the report layout.

Steps 1–3 are where everything in this article happens. Step 4 is where everything in the gotchas section bites.

### String substitution vs. bind variables

Oracle has a native feature called **bind variables**: a SQL statement uses `:param_name` and the parameter value is sent separately from the SQL text. Oracle compiles the plan once and reuses it across every value of the bind. One plan, many executions, efficient cache usage.

Argos does **not** use this feature for parameter substitution. Argos splices values directly into the SQL text before sending it to Oracle. The `:` syntax visually resembles bind variables, but the mechanism is text-level — find-and-replace, not bind-and-send.

{{figure:substitution}}

### What the substitution engine does per type

Each Argos parameter has a declared type. The substitution respects it:

- **TEXT** — wraps the value in single quotes: `'202610'`. Escapes embedded quotes.
- **NUMBER** — leaves the value bare: `50000`. No quotes.
- **DATE** — formats per the database dialect, typically `TO_DATE('2026-09-15', 'YYYY-MM-DD')` or the dialect's date literal.

A mismatch between the declared type and how the SQL uses the parameter produces malformed SQL or implicit conversion at execution time.

### Several picks

A multi-column list where the user may pick several rows is written with `=` in the template: `pe.pebempl_ecls_code = :main_MC_ecls`. Argos handles the list when it fills in the values. Writing `IN (:main_MC_ecls)` is a habit from other tools; in one production estate, one multi-select in 270 is written that way. What the substitution model still predicts: each distinct combination of picks produces a distinct SQL string, and a distinct entry in Oracle's SQL Plan cache.

### The optional-filter problem

A widget the user can leave empty (a date range with no dates, a dropdown with "All" selected) needs the template to conditionally include or skip the WHERE predicate. The most common naive approach — `WHERE x = :param OR :param IS NULL` — depends on how an empty widget arrives, which is not something to build a report on (gotcha #3). The safe recipes live in [[D3_seven_patterns]].

## See it — the diagram

The WHERE clause is where the substitution hits hardest.

{{figure:where_assembly}}

Three filters, three different behaviors at substitution time. The term-code filter is required — the dropdown always has a selection, the substitute inlines `'202610'`, done. The employee-class filter is a multi-column list left on its `*` (All) row: the substituted predicate is `'*' = '*' OR ...`, always true, so every class comes through. The date-range filter was left empty by the user — the template's short-circuit pattern detects the empty substitution and drops the predicate entirely. The final WHERE that Oracle receives has only two conditions, not three. The report writer never writes an `IF` statement. The template patterns encode the conditional logic in SQL that evaluates at substitution time.

## Show me the code

One complete mail-merge cycle for a real Banner report.

**The DataBlock's SQL template** (what the report writer typed):

```sql
-- DataBlock template: registrations by faculty, optionally filtered
-- by employee class.
SELECT r.sfrstcr_term_code,
       r.sfrstcr_crn,
       r.sfrstcr_pidm,
       pe.pebempl_ecls_code
FROM   sfrstcr r
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN pebempl pe
       ON pe.pebempl_pidm = r.sfrstcr_pidm
WHERE  r.sfrstcr_term_code = :main_DD_term_code
  AND  (:main_MC_ecls = '*'
        OR pe.pebempl_ecls_code = :main_MC_ecls)
```

**The user's input at the filter widgets:**
- `:main_DD_term_code` = `202610` (selected from a dropdown)
- `:main_MC_ecls` = `*` (the multi-column list left on its first row, All)

**The concrete SQL Oracle actually receives** (after Argos splices):

```sql
SELECT r.sfrstcr_term_code,
       r.sfrstcr_crn,
       r.sfrstcr_pidm,
       pe.pebempl_ecls_code
FROM   sfrstcr r
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN pebempl pe
       ON pe.pebempl_pidm = r.sfrstcr_pidm
WHERE  r.sfrstcr_term_code = '202610'
  AND  ('*' = '*'
        OR pe.pebempl_ecls_code = '*')
```

(The first branch is true, so Oracle keeps every employee class. Had the user picked real rows, Argos would handle the list; the template still says `=`.)

Three things to notice in the rendered SQL:

1. The term-code parameter substituted as a quoted string (`'202610'`) because the parameter type is text.
2. The multi-select is written with `=` in the template, and Argos handles the list when the user picks several rows. In one production estate of about 1,150 DataBlocks, 260 of 270 multi-select variables are written `= :var`, and `IN (:var)` appears once.
3. "All" is an explicit choice, not an empty one. The list was left on its `*` row, so the first branch is true and the filter disappears. The `*` row (or an edit box that defaults to `*`) is how this estate makes about 150 filters optional. The other patterns are in [[D3_seven_patterns]].

## Where intuition fails

Five lessons that show up in production Argos reports:

1. **Argos parameters are NOT Oracle bind variables.** Tools that capture "the SQL Argos sent" — Oracle's `V$SQL`, AWR reports, trace files — show the substituted concrete string with literal values, not a parameterized statement. Every distinct combination of parameter values produces a distinct `SQL_ID` in Oracle. The SQL Plan cache fills up faster than with bind-variable code. This is helpful for debugging — every report execution is fully reproducible from the captured SQL — but it is a different beast from typical Java/PL/SQL bind-variable code. The `:` prefix in the template looks like a bind variable. It is not.

2. **String substitution is SQL injection surface if user input reaches it raw.** Argos handles quoting based on declared parameter type, so a TEXT parameter with the value `'; DROP TABLE ...; --` would be quoted as `'''; DROP TABLE ...; --'` and neutralized. But if a parameter is ever spliced into a position where quoting cannot protect it — inside `IN (...)` parentheses, as a column name, into `ORDER BY` — the protection lapses. Treat parameter type declarations as a security boundary.

3. **Make "all" a value the SQL can test.** Testing a list for NULL depends on how the list sends "nothing picked". The common pattern avoids the question: the list carries a `*` row (or the edit box defaults to `*`) and the predicate is `(:v = '*' OR col = :v)`. See [[D3_seven_patterns]].

4. **Type coercion happens at Oracle, not at Argos.** A parameter declared as TEXT and compared to a numeric column (`WHERE salary >= :main_EB_min_salary`) substitutes as `WHERE salary >= '50000'`. Oracle implicitly converts the string to a number — usually correctly, but the conversion can defeat indexes (Oracle may not use a numeric index for a string comparison) and behaves differently on stricter databases. Cast explicitly on the Oracle side: `WHERE salary >= TO_NUMBER(:main_EB_min_salary)`.

5. **A `:name` in a comment: harmless today, cheap to avoid.** An older Argos build was seen listing a name written inside a comment, such as `-- filtered by :term`, as a parameter to fill in. On Argos 6.13 neither Evisions nor we could reproduce it. In one production estate, 13 DataBlocks carry a `:name` that appears only in a comment. Writing variable names in comments without the colon costs nothing and removes the question.

## The one-sentence takeaway

Argos assembles queries by string substitution, not bind variables. Every parameter value is spliced into the SQL text before Oracle sees it. The template is a mail merge. The SQL Oracle receives changes every run. Plan cache, quoting, optional filters, and multi-select handling all follow from this one fact.

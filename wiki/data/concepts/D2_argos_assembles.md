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
takeaway_en: "Argos assembles queries by string substitution, not bind variables. Every parameter value is spliced into the SQL text before Oracle sees it. The template is a mail merge. The SQL Oracle receives changes every run. Plan cache, quoting, optional filters, and multi-value expansion all follow from this one fact."
takeaway_es: "Argos ensambla consultas por sustitución de strings, no con bind variables. Cada valor de parámetro se empalma en el texto SQL antes de que Oracle lo vea. El template es un mail merge. El SQL que Oracle recibe cambia en cada ejecución. El plan cache, el quoting, los filtros opcionales y la expansión multi-valor derivan de este único hecho."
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
    caption: "Three optional filters in a WHERE clause: term (required, substituted), employee class (multi-checkbox, expanded to CSV), date range (left empty by user, short-circuited). Each predicate either inlined with quoted values or omitted; the final WHERE shown at the bottom."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You type `:main_DD_term_code` in your DataBlock SQL, the user picks "Fall 2026" from a dropdown, and Oracle runs the query. What happens between the click and the execution is not parameter binding — it is string substitution, like a mail merge. The distinction explains every performance surprise, every silent breakage, and every "it worked yesterday" your Argos users have ever reported.

## The everyday analogy

Open Microsoft Word. Open a template letter with placeholders: `Dear {first_name}, your balance on {date} is {amount} for account {account_id}.` Open a CSV with one row per recipient — the data source. Hit "Merge." Word reads each row of the CSV, finds the placeholders in the template, swaps in the row's values, and produces one personalized letter per row. The merge is **string substitution at print time** — Word does not bind variables; it rewrites the document.

Argos works exactly the same way. The template is the DataBlock's SQL. The placeholders are the parameters (`:main_DD_term_code`, `:lcl_StudentPIDM`). The data source is the user — what they typed in the filter widgets at the top of the report. At execution, Argos finds every placeholder in the SQL text, looks up the value the user supplied, and splices that value directly into the SQL string. The resulting concrete SQL is what gets sent to Oracle. Oracle never sees `:main_DD_term_code` — it sees `'202610'` already substituted in.

{{figure:hero}}

The mail-merge model has consequences that ripple through everything:

- **Optional filters need handling.** If a recipient's `{middle_name}` is blank in the CSV, the letter says "Dear John Smith" not "Dear John  Smith" only if the template anticipated the missing field. Argos templates have the same problem — if the user left a filter empty, the template needs an explicit pattern to skip that predicate.
- **Multi-value expansion happens at substitution time.** A checkbox group sending three values expands into a literal comma-separated list inside the SQL — `IN ('F', 'P', 'S')`, not `IN (:multi)`.
- **Quoting is the substituter's job.** Word knows to splice text without adding punctuation. Argos knows the parameter's declared type and quotes strings, leaves numbers bare, formats dates. Get the type wrong and the SQL comes out malformed.
- **The SQL Oracle sees changes every run.** Different parameter values produce different SQL text. In a mail merge, every recipient gets a different letter. In Argos, every execution sends a different concrete SQL string.

The mail-merge model is also what makes Argos approachable. The report writer reads the template and can predict exactly what Oracle will receive. The substitution is visible, not magical. The cost is that the report writer has to think about what happens when a placeholder is unfilled — and that is exactly what the "auto-WHERE" patterns in [[D3_seven_patterns]] exist to solve.

## What it really is

At report run time, Argos executes a fixed sequence. Understanding it explains behavior that otherwise looks like bugs.

**Step 1: Read the template.** The DataBlock's SQL is a string with `:scope_ParamName` tokens embedded in it. Argos does not parse the SQL — it scans for parameter references.

**Step 2: Read the widget values.** The user's filter widgets (dropdowns, edit boxes, checkboxes, date pickers) each contain a value: a selected term code, a typed PIDM, three checked employee classes, an empty date range.

**Step 3: Substitute.** For each `:scope_ParamName` token, Argos looks up the value from the matching widget, formats it according to the parameter's declared type (text → quoted string, number → bare digits, date → per-DBMS format), and splices the formatted value into the SQL text. The original placeholder is gone. The value is now literal text in the SQL string.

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

### Multi-value expansion

Checkbox groups (`MC`) and multi-select lists expand into literal comma-separated value lists at substitution time. `:main_MC_ecls` with three selected values becomes `'F', 'P', 'S'` in the SQL string. The parentheses around `IN (...)` belong to the template — they are not added by the substitution. Each distinct combination of checked values produces a distinct SQL string — and a distinct entry in Oracle's SQL Plan cache.

### The optional-filter problem

A widget the user can leave empty (a date range with no dates, a dropdown with "All" selected) needs the template to conditionally include or skip the WHERE predicate. The most common naive approach — `WHERE x = :param OR :param IS NULL` — works for single-value parameters but fails catastrophically for multi-value ones (gotcha #3). The safe recipes live in [[D3_seven_patterns]].

## See it — the diagram

The WHERE clause is where the substitution hits hardest.

{{figure:where_assembly}}

Three filters, three different behaviors at substitution time. The term-code filter is required — the dropdown always has a selection, the substitute inlines `'202610'`, done. The employee-class filter is a multi-checkbox — the two checked values expand into a literal CSV inside the `IN (...)`. The date-range filter was left empty by the user — the template's short-circuit pattern detects the empty substitution and drops the predicate entirely. The final WHERE that Oracle receives has only two conditions, not three. The report writer never writes an `IF` statement. The template patterns encode the conditional logic in SQL that evaluates at substitution time.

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
  AND  (pe.pebempl_ecls_code IN (:main_MC_ecls)
        OR :main_MC_ecls IS NULL);
```

**The user's input at the filter widgets:**
- `:main_DD_term_code` = `202610` (selected from a dropdown)
- `:main_MC_ecls` = `F`, `P` (two boxes checked from the Multi-Checkbox)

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
  AND  (pe.pebempl_ecls_code IN ('F', 'P')
        OR ('F', 'P') IS NULL);
```

Three things to notice in the rendered SQL:

1. The term-code parameter substituted as a quoted string (`'202610'`) because the parameter type is text.
2. The multi-checkbox expanded into a literal CSV inside the `IN (...)` — the parentheses are in the template, the values are spliced.
3. The "optional filter" tail `OR :main_MC_ecls IS NULL` did **not** short-circuit correctly — `('F', 'P') IS NULL` is always false because a parenthesized value list is never NULL. This is a real failure mode of the naive pattern. When the user checks no boxes, the substitution produces `IN ()` — which is a syntax error in Oracle. The safe alternatives are in [[D3_seven_patterns]].

## Where intuition fails

Five lessons that show up in production Argos reports:

1. **Argos parameters are NOT Oracle bind variables.** Tools that capture "the SQL Argos sent" — Oracle's `V$SQL`, AWR reports, trace files — show the substituted concrete string with literal values, not a parameterized statement. Every distinct combination of parameter values produces a distinct `SQL_ID` in Oracle. The SQL Plan cache fills up faster than with bind-variable code. This is helpful for debugging — every report execution is fully reproducible from the captured SQL — but it is a different beast from typical Java/PL/SQL bind-variable code. The `:` prefix in the template looks like a bind variable. It is not.

2. **String substitution is SQL injection surface if user input reaches it raw.** Argos handles quoting based on declared parameter type, so a TEXT parameter with the value `'; DROP TABLE ...; --` would be quoted as `'''; DROP TABLE ...; --'` and neutralized. But if a parameter is ever spliced into a position where quoting cannot protect it — inside `IN (...)` parentheses, as a column name, into `ORDER BY` — the protection lapses. Treat parameter type declarations as a security boundary.

3. **The naive optional-filter pattern fails for multi-value parameters.** `WHERE x IN (:multi) OR :multi IS NULL` works for single-value widgets because `'A' IS NULL` evaluates correctly. For multi-value widgets the substituted `('A', 'B') IS NULL` is always FALSE — the OR branch never short-circuits, and an empty multi-value selection producing `IN ()` causes a parsing error. Use `WHERE x IN (:multi)` plus a separate template conditional that drops the entire predicate when the selection is empty. See [[D3_seven_patterns]] for the safe recipe.

4. **Type coercion happens at Oracle, not at Argos.** A parameter declared as TEXT and compared to a numeric column (`WHERE salary >= :main_EB_min_salary`) substitutes as `WHERE salary >= '50000'`. Oracle implicitly converts the string to a number — usually correctly, but the conversion can defeat indexes (Oracle may not use a numeric index for a string comparison) and behaves differently on stricter databases. Declare the parameter as NUMBER, or cast explicitly on the Oracle side: `WHERE salary >= TO_NUMBER(:main_EB_min_salary)`.

5. **A renamed DataBlock breaks `:dbn_*` references silently.** The `:dbn_named_block.param_name` cross-reference from [[D1_argos_parameters]] is resolved at substitution time by name lookup. Renaming a DataBlock in the Argos designer does **not** update the references that point at it. The error surfaces at runtime as "DataBlock not found" or a blank substitution that produces malformed SQL — no compile-time warning, no designer validation. Grep every DataBlock's SQL for the old name before committing a rename.

## The one-sentence takeaway

Argos assembles queries by string substitution, not bind variables. Every parameter value is spliced into the SQL text before Oracle sees it. The template is a mail merge. The SQL Oracle receives changes every run. Plan cache, quoting, optional filters, and multi-value expansion all follow from this one fact.

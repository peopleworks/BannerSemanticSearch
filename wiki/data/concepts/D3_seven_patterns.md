---
slug: D3_seven_patterns
track: D
track_name: "The craft of Argos"
title: "Seven Patterns Every Argos Report Needs"
title_es: "Siete patrones que todo reporte de Argos necesita"
difficulty: 2
tags: [argos, parameters, where-clause, patterns, recipes, optional-filters, multi-value]
related: [D1_argos_parameters, D2_argos_assembles, E2_spriden_change_ind]
hook_en: "You have written the same WHERE clause a hundred times. Required filter, optional filter, multi-select list, date range, partial-text search, toggle, cascading dropdown. You debug the NULL edge case and the empty-selection syntax error from scratch every time. You don't need to. There are exactly seven patterns. Learn them once, copy them forever."
hook_es: "Has escrito el mismo WHERE cien veces. Filtro obligatorio, filtro opcional, lista de selección múltiple, rango de fechas, búsqueda parcial, toggle, dropdown en cascada. Depuras el caso NULL y el error de sintaxis por selección vacía desde cero cada vez. No necesitas hacerlo. Hay exactamente siete patrones. Apréndelos una vez, cópialos para siempre."
takeaway_en: "Seven canonical WHERE-clause patterns cover every Argos report you will ever write: required, optional, multi-value, date range, LIKE search, toggle, and cascading. Each has a safe form that handles the empty-selection edge case correctly. Copy the recipe. Ship the report. Move on."
takeaway_es: "Siete patrones canónicos de WHERE cubren cada reporte Argos que escribirás: obligatorio, opcional, multi-valor, rango de fechas, búsqueda LIKE, toggle y cascada. Cada uno tiene una forma segura que maneja correctamente el caso de selección vacía. Copia la receta. Entrega el reporte. Avanza."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A chef's stained recipe binder open on a wooden prep table, tabs visible for stocks, sauces, braises, sautés; one tab pulled forward labeled 'Argos WHERE patterns — 7 base recipes' in the same hand-lettered style."
    scene: >-
      A wooden kitchen prep table at warm early-morning light, a heavy
      three-ring binder open in the center, pages slightly stained and curled
      from years of use. Visible tabs running down the right edge labeled in
      coral hand-lettering: "Stocks," "Sauces," "Braises," "Sautés," "Sears,"
      "Roasts," "Soups." One tab is pulled forward and labeled differently in
      the same hand: "Argos WHERE patterns — 7 base recipes." The open page
      shows a single recipe card — a pattern name at the top, the SQL in
      clean monospace below it, a one-line note in the margin. A small chef's
      knife rests beside the binder, a copper saucepan and a bowl of shallots
      in the soft-focus background. Deep navy kitchen shadows recede behind
      the table, amber morning sun rakes across the binder pages, catching the
      coral tab labels. No people. Painterly, professional-kitchen aesthetic
      — feels like the quiet hour before the first prep cook arrives. Conveys:
      the recipes are stable; the chef does not reinvent the base patterns
      every service; the Argos writer's binder is the same idea — seven base
      patterns, infinite variations, no reinvention.
  - id: pattern_card
    kind: svg
    beat: "see it — the diagram"
    builder: d3_pattern_card
    caption: "A single recipe card from the binder: pattern name at top ('OPTIONAL MULTI-VALUE'), the safe SQL form in the middle, a one-line 'when to use' header, and a small amber warning at the bottom flagging the naive wrong form."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You have written the same WHERE clause a hundred times. Required filter, optional filter, multi-select list, date range, partial-text search, toggle, cascading dropdown. You debug the NULL edge case and the empty-selection syntax error from scratch every time. You don't need to. There are exactly seven patterns. Learn them once, copy them forever.

## The everyday analogy

A chef who has been running a kitchen for thirty years does not invent every recipe from scratch every Monday morning. In the back room there is a recipe binder — stained, tabbed, well-worn — containing about a hundred recipes organized into seven or eight base categories: stocks, sauces, braises, sautés, sears, roasts, soups. Every dish on every episode of every season is some variation on one of those base patterns. The chef knows the base recipe by heart, knows where to add salt, knows what to swap for what — but they did not reinvent "how to brown an onion" this morning. They opened the binder.

The Argos report writer is the same. The number of fundamentally different ways a parameter can appear in a WHERE clause is small — about seven. A required filter. An optional single-value filter. An optional multi-value checkbox filter. A date range. A partial-text search. A toggle. A cascading parent-child dependency. Every Argos report you will ever write uses one or more of these seven patterns. The variations are in what you filter on — a term code, an employee class, a student name, a fund. The recipes are stable.

{{figure:hero}}

Like recipes, each pattern has a **canonical safe form** and several wrong forms that look right but break in production. The wrong forms typically fail when the user leaves the filter empty (the cooking equivalent of "what if the diner skips the appetizer?"). The canonical form anticipates the empty case and produces clean SQL either way. The wrong form for a multi-value filter — `WHERE x IN (:multi) OR :multi IS NULL` — looks like the optional single-value recipe with `IN` swapped for `=`. It is not. The substituted `('A', 'B') IS NULL` is always FALSE, and the empty case `IN ()` is a syntax error. The pattern matters. The recipe matters.

By the end of this article you should have all seven recipes in your hands. Print this page. Tape it next to your monitor. When the next report needs a filter, pick the matching recipe and copy it in. That is what professional Argos report writing looks like.

## What it really is

The seven patterns all share one principle: **the template must handle the empty case before substitution produces malformed SQL.** Understanding [[D2_argos_assembles]] is prerequisite — these patterns are written for string substitution, not bind variables. The `:` tokens are replaced with literal values before Oracle sees the query. Every pattern below is engineered so that when the user leaves a widget empty, the resulting SQL is still syntactically valid and semantically correct.

The seven base patterns, in catalog order:

1. **REQUIRED single-value** — the user must pick something. No empty-case handling needed; the widget validation enforces it.
2. **OPTIONAL single value** — the user may pick "all". The common way is a `*`: the list carries a `*` row or the edit box defaults to `*`, and the predicate is `(:v = '*' OR col = :v)`.
3. **OPTIONAL multi-select** — the same `*` row on a multi-column list, compared with `=`. Argos handles several picks.
4. **DATE RANGE** — two dates and a `BETWEEN`. Sentinel dates (`1900-01-01` / `9999-12-31`) bound an end the user may leave blank.
5. **PARTIAL-TEXT SEARCH** — `LIKE '%' || :param || '%'`. Naturally tolerant of empty input because `'%%'` matches everything.
6. **TOGGLE** — a check box that widens or narrows the result, compared with its checked value (`'1'` or `'Y'`).
7. **CASCADING lists** — a second list whose query uses the first list's variable.

The counts in this article come from one production estate of about 1,150 DataBlocks.

You do not need all seven in every report. Most reports use two or three. But every report you will ever write fits into this catalog.

## See it — the diagram

The recipe card is the unit of reuse.

{{figure:pattern_card}}

Each pattern gets one card. Pattern name across the top. A one-line "when to use this" header — the decision rule that tells you this is your pattern. The safe SQL form in the center, copy-paste ready. And at the bottom, in amber, the naive wrong form — the version that looks right and breaks when the user leaves the filter empty. The card is designed to be printed. Tape each one to your monitor as you need it. The binder has all seven; your current report needs two.

## Show me the code

**Pattern 1 — REQUIRED single-value.** User must pick; no empty case.

```sql
-- Pattern 1: REQUIRED single-value. The widget has no "All" option;
-- form validation prevents execution with an empty selection.
WHERE r.sfrstcr_term_code = :main_DD_term_code
```

Simplest possible filter. No sentinel. No NULL handling. The dropdown forces a choice.

---

**Pattern 2 — OPTIONAL single value.** A `*` stands for "all".

```sql
-- Pattern 2: OPTIONAL single value. The drop-down's first row is * (All).
-- When the user leaves it there, the first branch is true for every row.
WHERE (:main_DD_ecls = '*' OR pe.pebempl_ecls_code = :main_DD_ecls)
```

The most common optional filter in the estate: about 85 predicates on single values, in either order. When the control is an edit box the user may leave blank, wrap it: `(NVL(:main_EB_id, '*') = '*' OR s.spriden_id = :main_EB_id)` (19 uses). A bonus of the `*` form: rows where the column is NULL still come through when the user picks "all".

Naive wrong form: `WHERE pe.pebempl_ecls_code = NVL(:main_DD_ecls, pe.pebempl_ecls_code)`. When the column itself is NULL, NULL equals nothing, and the filter silently drops those rows.

---

**Pattern 3 — OPTIONAL multi-select.** The same `*` row, on a multi-column list, compared with `=`.

```sql
-- Pattern 3: OPTIONAL multi-select. The list's query returns a * row first.
-- Several picks are fine: the template says =, and Argos handles the list.
WHERE (:main_MC_ecls = '*' OR pe.pebempl_ecls_code = :main_MC_ecls)
```

Write `=`, not `IN`. Of 270 multi-select variables in the estate, 260 are compared with `=` and one with `IN (...)`. The list gets its `*` row from its own query, for example `SELECT '*' AS code, 'All' AS description FROM dual UNION ALL SELECT ...`.

Naive wrong form: `IN (:main_MC_ecls) OR :main_MC_ecls IS NULL`. It fights how Argos handles a multi-select, and whether a list with no picks arrives as NULL is not something to build a report on.

---

**Pattern 4 — DATE RANGE.** Sentinel dates bound the open ends. Both sides optional.

```sql
-- Pattern 4: DATE RANGE. Each side independently optional. The
-- sentinel dates are far enough outside real data to be safe.
WHERE st.stvterm_start_date BETWEEN
        NVL(:main_DT_from, DATE '1900-01-01')
    AND NVL(:main_DT_to,   DATE '9999-12-31')
```

In the estate, `BETWEEN` with two variables appears 239 times: 83 with date pickers (`DT`) and 156 with plain edit boxes (`EB`). An edit box holds text, so convert it explicitly with `TO_DATE` and the format the form asks for.

Naive wrong form: constructing the BETWEEN with concatenated SQL strings or leaving one side NULL (BETWEEN with a NULL operand returns zero rows, not all rows). The sentinels guarantee the range is always bounded.

---

**Pattern 5 — PARTIAL-TEXT SEARCH.** Wildcards in the template; empty input naturally matches everything.

```sql
-- Pattern 5: PARTIAL-TEXT search. UPPER on both sides for case-
-- insensitive matching. Empty input produces '%%' which matches all rows.
WHERE UPPER(s.spriden_last_name) LIKE '%' || UPPER(:main_EB_lastname) || '%'
```

No special-case handling needed. `'%%'` is a valid LIKE pattern that matches every non-NULL string. For large tables, pair this with a required filter (term, year) so the LIKE scans a constrained set.

---

**Pattern 6 — TOGGLE.** A check box that widens the result.

```sql
-- Pattern 6: TOGGLE. Check box "Include terminated employees".
-- Compare it with its own checked value; NVL covers a box with no off value.
WHERE (NVL(:main_CB_include_term, '0') = '1'
    OR pe.pebempl_empl_status <> 'T')
```

Check boxes in the estate are compared with `'1'` (100 times), `1` (60), `'Y'` (17) and `'N'` (9). Look at the box's checked value before you write the test: a box that sends `'Y'` never equals `'1'`, and the filter silently stays on.

Naive wrong form: assuming every box sends `'Y'`/`'N'`, or comparing a box whose off value is not declared without `NVL`.

---

**Pattern 7 — CASCADING parent-child.** The child's options query references the parent parameter.

```sql
-- Pattern 7: CASCADING lists. The CRN drop-down's own query, stored on the
-- control (not in the DataBlock SQL), is filtered by the term drop-down.
SELECT ssbsect_crn AS code,
       ssbsect_crn || ' - ' || ssbsect_subj_code
       || ' ' || ssbsect_crse_numb AS description
FROM   ssbsect
WHERE  ssbsect_term_code = :main_DD_term_code
ORDER BY ssbsect_subj_code, ssbsect_crse_numb
```

```sql
-- The DataBlock SQL then uses both picks.
SELECT *
FROM   sfrstcr
WHERE  sfrstcr_term_code = :main_DD_term_code
  AND  sfrstcr_crn       = :main_DD_crn
```

In the estate, 550 list controls are filled by a query, and 59 of those queries use another variable: that is the cascade.

Naive wrong form: hardcoding the child's options list without filtering by the parent. The dropdown shows every CRN from every term — thousands of rows — and the user picks a CRN that doesn't belong to the selected term. The report returns zero rows and nobody knows why. The parent filter on the child's options query prevents the mismatch.

## Where intuition fails

Five lessons that catch report writers using these patterns:

1. **Write `=` for a multi-select, and make "all" a `*`.** `IN (:var)` and `OR :var IS NULL` look natural and are what other SQL dialects teach. The estate does it the other way, 260 to 1: `=` against the list, and a `*` row for "all" (Patterns 2 and 3).

2. **NVL sentinels must outlast real data.** Pattern 4 uses `DATE '1900-01-01'` and `DATE '9999-12-31'` as sentinels. If your real data contains those dates — legacy imports sometimes use `1900-01-01` as a "missing date" marker — the sentinel collides with real rows. Pick sentinels outside any plausible real range and document the choice in the DataBlock description.

3. **LIKE with a leading wildcard cannot use an index.** Pattern 5's `LIKE '%...%'` forces a full table scan — Oracle cannot seek into an index when the pattern starts with `%`. For small tables like `SPRIDEN` this is fine. For large tables like `PHRHIST` or `GURFEED`, constrain the query with a required filter (term, year range, status) before the LIKE so the scan lands on a manageable subset.

4. **The `*` has to exist.** Patterns 2 and 3 only work if the list returns a `*` row or the edit box defaults to `*`. In the estate, 45 lists carry the row and 48 edit boxes default to `*`. Add it as the first row of the list (`SELECT '*' AS code, 'All' AS description FROM dual UNION ALL ...`) and make it the default.

5. **Test the cascade, both ways.** Pattern 7 relies on the second list re-running its query when the first one changes. If it does not refresh, the user picks from a stale list and the report silently returns no rows. Change the first list twice and check that the second list updates both times.

## The one-sentence takeaway

Seven WHERE-clause patterns cover almost every Argos report: required, optional single value, optional multi-select, date range, LIKE search, toggle, and cascading lists. Write them the way the estate does: a `*` for "all", `=` for a multi-select, and the check box's own checked value. Copy the recipe. Ship the report. Move on.

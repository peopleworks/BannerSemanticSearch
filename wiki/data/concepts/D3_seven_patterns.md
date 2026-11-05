---
slug: D3_seven_patterns
track: D
track_name: "The craft of Argos"
title: "Seven Patterns Every Argos Report Needs"
title_es: "Siete patrones que todo reporte de Argos necesita"
difficulty: 2
tags: [argos, parameters, where-clause, patterns, recipes, optional-filters, multi-value]
related: [D1_argos_parameters, D2_argos_assembles, E2_spriden_change_ind]
hook_en: "You have written the same WHERE clause a hundred times. Required filter, optional filter, multi-checkbox, date range, partial-text search, toggle, cascading dropdown. You debug the NULL edge case and the empty-selection syntax error from scratch every time. You don't need to. There are exactly seven patterns. Learn them once, copy them forever."
hook_es: "Has escrito el mismo WHERE cien veces. Filtro obligatorio, filtro opcional, multi-checkbox, rango de fechas, búsqueda parcial, toggle, dropdown en cascada. Depuras el caso NULL y el error de sintaxis por selección vacía desde cero cada vez. No necesitas hacerlo. Hay exactamente siete patrones. Apréndelos una vez, cópialos para siempre."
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

You have written the same WHERE clause a hundred times. Required filter, optional filter, multi-checkbox, date range, partial-text search, toggle, cascading dropdown. You debug the NULL edge case and the empty-selection syntax error from scratch every time. You don't need to. There are exactly seven patterns. Learn them once, copy them forever.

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
2. **OPTIONAL single-value** — the user may leave it empty. The `NVL(:param, column)` trick makes the predicate a no-op when empty.
3. **OPTIONAL multi-value** (checkbox group) — zero or more checked. Needs a conditional block to omit the predicate entirely when zero; `IN ()` is a syntax error.
4. **DATE RANGE** — start + end, typically both optional. Sentinel dates (`1900-01-01` / `9999-12-31`) bound the open ends.
5. **PARTIAL-TEXT SEARCH** — `LIKE '%' || :param || '%'`. Naturally tolerant of empty input because `'%%'` matches everything.
6. **TOGGLE filter** — a radio or dropdown that switches between categories (Active/Inactive/All). Uses explicit OR branches with a sentinel value.
7. **CASCADING parent-child** — a child dropdown whose options depend on the parent's selection. The child's options query references the parent parameter.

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

**Pattern 2 — OPTIONAL single-value.** The `NVL` trick makes the predicate a no-op when empty.

```sql
-- Pattern 2: OPTIONAL single-value. When the user picks nothing,
-- NVL returns the column's own value and the equality is always true.
WHERE NVL(pe.pebempl_ecls_code, 'X') = NVL(:main_DD_ecls, NVL(pe.pebempl_ecls_code, 'X'))
```

Naive wrong form: `WHERE pe.pebempl_ecls_code = NVL(:main_DD_ecls, pe.pebempl_ecls_code)`. This can fail when the column itself is NULL — NULL equals nothing, and the filter silently drops NULL rows instead of keeping them. The double-NVL form above handles NULLs on both sides.

---

**Pattern 3 — OPTIONAL multi-value (multi-checkbox).** Use a conditional block to omit the predicate when zero boxes are checked.

```sql
-- Pattern 3: OPTIONAL multi-value. The conditional omits the entire
-- predicate when the user checks no boxes. Without this, IN () is a
-- syntax error and the naive OR :param IS NULL never fires for multi-value.
{{!IF :main_MC_ecls != ''}}
  AND pe.pebempl_ecls_code IN (:main_MC_ecls)
{{!ENDIF}}
```

Naive wrong form: `WHERE pe.pebempl_ecls_code IN (:main_MC_ecls) OR :main_MC_ecls IS NULL`. The substituted `('F', 'P') IS NULL` is always FALSE, and `IN ()` with zero values is a syntax error. The conditional block is the only safe form for multi-value.

---

**Pattern 4 — DATE RANGE.** Sentinel dates bound the open ends. Both sides optional.

```sql
-- Pattern 4: DATE RANGE. Each side independently optional. The
-- sentinel dates are far enough outside real data to be safe.
WHERE st.stvterm_start_date BETWEEN
        NVL(:main_DA_from, DATE '1900-01-01')
    AND NVL(:main_DA_to,   DATE '9999-12-31')
```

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

**Pattern 6 — TOGGLE filter.** Explicit OR branches with a sentinel "ALL" value.

```sql
-- Pattern 6: TOGGLE filter. A radio button or dropdown with options
-- "All", "Active", "Inactive". The 'ALL' sentinel is the no-op.
WHERE (:main_RB_active = 'ALL'
    OR (:main_RB_active = 'ACTIVE'   AND pe.pebempl_empl_status = 'A')
    OR (:main_RB_active = 'INACTIVE' AND pe.pebempl_empl_status = 'T'))
```

Naive wrong form: using a CASE expression or dynamic SQL to swap the predicate. The explicit OR branches are readable, predictable, and survive substitution without surprises. Add a new status by adding an OR branch — the pattern extends cleanly.

---

**Pattern 7 — CASCADING parent-child.** The child's options query references the parent parameter.

```sql
-- Pattern 7: CASCADING dropdowns. The child dropdown's options query
-- (defined in the Argos designer) is filtered by the parent's selection.

-- Child DataBlock options query (in Argos designer, not in report SQL):
SELECT ssbsect_crn || ' - ' || ssbsect_subj_code
       || ' ' || ssbsect_crse_numb AS label,
       ssbsect_crn                  AS value
FROM   ssbsect
WHERE  ssbsect_term_code = :main_DD_term_code   -- parent's selection
ORDER BY ssbsect_subj_code, ssbsect_crse_numb;

-- Child DataBlock's main SQL uses the child's selected value:
SELECT *
FROM   sfrstcr
WHERE  sfrstcr_term_code = :main_DD_term_code
  AND  sfrstcr_crn       = :main_DD_crn;         -- child's selection
```

Naive wrong form: hardcoding the child's options list without filtering by the parent. The dropdown shows every CRN from every term — thousands of rows — and the user picks a CRN that doesn't belong to the selected term. The report returns zero rows and nobody knows why. The parent filter on the child's options query prevents the mismatch.

## Where intuition fails

Five lessons that catch report writers using these patterns:

1. **Don't `OR :param IS NULL` for multi-value.** The naive "make-it-optional" recipe is `WHERE x = :p OR :p IS NULL`. For single-value parameters this works. For multi-value, the substituted `('A', 'B') IS NULL` is always FALSE — the OR branch never fires. The predicate becomes mandatory when you intended optional. Use Pattern 3 (the conditional block) instead.

2. **NVL sentinels must outlast real data.** Pattern 4 uses `DATE '1900-01-01'` and `DATE '9999-12-31'` as sentinels. If your real data contains those dates — legacy imports sometimes use `1900-01-01` as a "missing date" marker — the sentinel collides with real rows. Pick sentinels outside any plausible real range and document the choice in the DataBlock description.

3. **LIKE with a leading wildcard cannot use an index.** Pattern 5's `LIKE '%...%'` forces a full table scan — Oracle cannot seek into an index when the pattern starts with `%`. For small tables like `SPRIDEN` this is fine. For large tables like `PHRHIST` or `GURFEED`, constrain the query with a required filter (term, year range, status) before the LIKE so the scan lands on a manageable subset.

4. **Toggle filters need the "ALL" option in the widget.** Pattern 6 depends on the radio or dropdown including a literal `'ALL'` option. If the widget's options query doesn't return it, the pattern cannot no-op. Add `'ALL'` as the first row in the widget's static list or options query, and make it the default selection.

5. **Cascading dropdowns share one page refresh.** Pattern 7 relies on the child DataBlock re-running its options query when the parent changes. In some Argos versions this refresh is automatic; in others you must configure it in the designer (a "cascading parameter" checkbox or dependency setting). If the child's options don't refresh, the user picks from a stale list and the report silently returns no rows. Test by changing the parent dropdown twice and verifying the child's list updates both times.

## The one-sentence takeaway

Seven canonical WHERE-clause patterns cover every Argos report you will ever write: required, optional single-value, optional multi-value, date range, LIKE search, toggle, and cascading. Each has a safe form that handles the empty-selection edge case correctly. Copy the recipe. Ship the report. Move on.

---
slug: F3_star_schema
track: F
track_name: "From Banner to a warehouse"
title: "The Star Schema — One Fact, Many Dimensions, and the Grain"
title_es: "El esquema en estrella — un hecho, muchas dimensiones y el grano"
difficulty: 2
tags: [warehouse, kimball, star-schema, grain, surrogate-keys]
related: [F1_why_a_warehouse, F2_facts_dimensions, F4_slowly_changing, G2_declare_the_grain, G5_position_budget_fact]
hook_en: "A star schema is not a diagramming convention. It is a mechanical guarantee: every dimension is exactly one JOIN away from the fact. No exceptions, no shortcuts, no climbing branches."
hook_es: "Un esquema en estrella no es una convención de diagrama. Es una garantía mecánica: cada dimensión está exactamente a un JOIN de distancia del hecho. Sin excepciones, sin atajos, sin trepar ramas."
takeaway_en: "The grain is a one-sentence contract. The star is the shape that enforces it."
takeaway_es: "El grano es un contrato de una frase. La estrella es la forma que lo hace cumplir."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The hub is the fact — the dense center that holds everything. The spokes are the dimensions — one straight hop from hub to rim. The wheel turns because every point on the rim is one spoke away from the center."
    scene: >-
      A single bicycle wheel viewed from an angle, suspended against a dark
      workshop wall. The hub at the center is polished metal, dense and solid,
      catching the light — etched onto its face in small precise lettering:
      "fct_position_budget". From the hub, five taut spokes radiate outward,
      each one a clean straight line with no bends or joints. Each spoke is a
      different color — coral, deep navy, muted grey, warm amber, pale cream —
      and where each spoke meets the rim, a small label tag hangs from it:
      "dim_position", "dim_employee", "dim_organization", "dim_fund",
      "dim_date". The rim is dark, solid, continuous. The wheel is sharp, in
      focus, lit from one side — the warm light of a single bare bulb in a
      workshop. No people. No motion blur — the wheel is still, studied. The
      composition conveys: one hub, five spokes, every rim point exactly one
      spoke-length from the center. Conveys: the star schema is a wheel; the
      fact is the hub; every dimension is one clean spoke away.
  - id: star_shape
    kind: svg
    beat: "what it really is"
    builder: f3_star_shape
    caption: "The star schema — five dimension tables on spokes around one central fact. Every analytic query walks from the hub through exactly one spoke; no multi-hop joins."
  - id: grain
    kind: svg
    beat: "see it — the diagram"
    builder: f3_grain
    caption: "One row of fct_position_budget, dissected — five foreign keys give the context, two measures give the value. The grain: one (position, fund, month) snapshot."
status: written
author: "Pedro Hernández"
created: 2026-05-25
---

## The hook

A star schema is not a diagramming convention. It is not the shape you draw
because it looks tidy on a whiteboard. It is a mechanical guarantee: every
dimension is exactly one JOIN away from the fact. No exceptions, no shortcuts,
no climbing branches. When an analyst writes `SELECT ... FROM fact JOIN dim ON
...`, the query planner does exactly one seek into exactly one dimension index
per join. That one-hop guarantee is the reason warehouse queries are fast. It
is also the reason the grain matters so much — because the grain decides which
joins are even possible.

## The everyday analogy

A bicycle wheel. The hub at the center is the dense thing that holds everything
together — every spoke terminates there, every force passes through it. Spin
the wheel and every point on the rim stays exactly one spoke-length from the
center. That is a star schema: one fact table at the hub, dimension tables
arrayed around the rim, and a single foreign-key column connecting each
dimension directly to the fact.

When a cyclist rides over rough pavement, the hub absorbs forces from every
direction at once and distributes them evenly to the rim through the spokes.
The wheel works because no spoke ever passes through another spoke. Every spoke
is a direct, unbroken line from hub to rim.

{{figure:hero}}

When you query a star schema — "total budgeted dollars by organization for
fiscal 2024" — you walk exactly two spokes: one from the fact to
`dim_organization`, one from the fact to `dim_date`. You never walk
`dim_organization` → `dim_parent_org` → `dim_region` in a chain, because that
would be a second spoke attached to the end of the first one. That is a
**snowflake** schema, and Kimball's advice is blunt: avoid it unless the
dimension is both enormous and volatile. A star works because every dimension
is flat — one table, one spoke, one hop.

## What it really is

A star schema has exactly two kinds of tables:

**The fact table** at the center. Every column is either a foreign key to a
dimension or a numeric measure. No descriptive text, no flags that say "this
row is a correction," no `varchar(200)` notes from the source system. Keys and
measures. That is the discipline. The fact table's primary key is usually a
subset of its foreign keys — for `fct_position_budget`, the combination
`(position_key, fund_key, date_key)` uniquely identifies every row.

**The dimension tables** on the spokes. Each dimension has a surrogate primary
key — an integer `_key` column generated during ETL, not copied from Banner.
The natural key from the source system (`spriden_id`, `nbbposn_posn`,
`stvterm_code`) lives in the dimension as an attribute, but the surrogate key
is what the fact references. The reason: natural keys change. A position might
be re-coded; a fund number might be retired and reissued. The surrogate key
stays stable — the fact row's `position_key = 1042` keeps meaning "the
position that was Director of IT during January 2024," even after the position
code changes. And when a dimension attribute changes and you need to track the
history, you create a new surrogate key for the new version — that is
`[[F4_slowly_changing]]`, the next article.

**The grain** is the one-sentence contract that governs the fact table. It was
declared in `[[G2_declare_the_grain]]`: one row of `fct_position_budget` means
exactly one position, in one fund, during one month. Every column you add to
the fact must be consistent with that grain. If you want to add a measure that
is per-employee-per-pay-period, it belongs in a different fact table — a
different star. See `[[G8_second_star]]` for that discussion.

{{figure:star_shape}}

Every analytic query against this schema has the same shape: start at the hub,
walk one spoke to filter a dimension, walk another spoke to group by another
dimension, aggregate the measures. The query planner knows this shape and
optimizes for it — dimension seeks are index lookups on tiny tables; the bulk
of the work is a sequential scan of the fact.

## See it — the diagram

Here is one row of `fct_position_budget`, pulled apart:

{{figure:grain}}

Position 100123, held by employee 47281, reporting into INFO_OPS, paid from
fund 11-A, snapshot for August 2025, budgeted and actually costing $8,420. The
five foreign keys on the left are the dimensional context — the who, what,
where, and when. The two numeric columns on the right are the measures — the
how much. Every row in a star-schema fact table dissects the same way: context
columns and measure columns, nothing else.

## Show me the code

Here is the Position-Budget star as DDL — the dimension that carries the
calendar, and the fact that carries the snapshot:

```sql
-- One dimension: the calendar. Surrogate key, natural date,
-- plus every analytic attribute the campus needs.
CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,   -- surrogate: 20250801
    full_date       DATE NOT NULL,         -- natural: 2025-08-01
    fiscal_year     INTEGER NOT NULL,      -- 2025
    fiscal_quarter  VARCHAR(6) NOT NULL,   -- 'FY25Q1'
    academic_term   VARCHAR(20),           -- 'Fall 2025'
    calendar_month  VARCHAR(10) NOT NULL,  -- 'August'
    is_holiday      BOOLEAN DEFAULT FALSE
);

-- The fact: five foreign keys, two measures, one composite PK.
-- Every FK references exactly one dimension row.
CREATE TABLE fct_position_budget (
    position_key   INTEGER NOT NULL REFERENCES dim_position(position_key),
    employee_key   INTEGER NOT NULL REFERENCES dim_employee(employee_key),
    org_key        INTEGER NOT NULL REFERENCES dim_organization(org_key),
    fund_key       INTEGER NOT NULL REFERENCES dim_fund(fund_key),
    date_key       INTEGER NOT NULL REFERENCES dim_date(date_key),
    budgeted_amt   NUMERIC(12,2) NOT NULL,
    actual_amt     NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (position_key, fund_key, date_key)
);
```

The `REFERENCES` constraints are not decorative — they guarantee that no fact
row points to a missing dimension row. The ETL must load dimensions before
facts, and the foreign keys enforce that order at the schema level.

A query against this star — total budgeted dollars by organization for fiscal
2024, the same question F2 asked:

```sql
-- Walk two spokes: dim_organization for the GROUP BY,
-- dim_date for the WHERE filter. Two joins, one SUM.
SELECT o.org_name,
       SUM(f.budgeted_amt) AS total_budgeted
FROM   fct_position_budget f
JOIN   dim_organization o ON o.org_key = f.org_key
JOIN   dim_date        d ON d.date_key = f.date_key
WHERE  d.fiscal_year = 2024
GROUP BY o.org_name
ORDER BY total_budgeted DESC;
```

Compare the join count here — two — to the Banner query in
`[[F1_why_a_warehouse]]`. Three tables, a correlated `MAX()` subquery, and
shared locks on live transaction rows. The star query has two joins, both
against tiny dimension tables indexed on their primary keys. The only table
that gets scanned is the fact — and the fact is columnar-friendly, read-only,
and never touched by a live transaction.

## Where intuition fails

Four lessons the star teaches — usually the hard way:

1. **"Bigger fact = better star."** No. A larger fact table is slower to load,
   slower to scan, and harder to back up. The smallest fact that answers the
   question is the best fact. If your fact has columns that are only populated
   for 10% of rows, those columns belong in a separate fact table. The star's
   strength is its density — every column in every row matters.

2. **"Snowflake everywhere — dimensions should be normalized too."** A
   snowflake schema chains dimensions together: `dim_organization` has a
   `parent_org_key` that points to another row in `dim_organization`, or worse,
   a separate `dim_org_hierarchy` bridge table. Kimball's rule: flatten.
   Dimensions are small — a few hundred to a few thousand rows. The storage
   saved by normalizing them is measured in kilobytes. The query complexity
   added by snowflaking is measured in confused analysts and missed deadlines.
   Snowflake only when a dimension is both huge (millions of rows) and
   volatile — and in higher ed, that almost never happens.

3. **"Two facts, one star — I'll just UNION them."** Two facts with different
   grains belong in two different fact tables. A position-month-budget fact and
   an employee-pay-period-payroll fact live at different grains — their rows
   represent different events. Joining them at query time is fine (that is what
   conformed dimensions are for — see `[[G8_second_star]]`). Shoehorning both
   into one table produces rows that mean neither.

4. **"Dimensions in the WHERE, measures in the SELECT."** This is the terse
   heuristic that tells you whether your fact-dimension split is correct. You
   should filter on dimension attributes (`WHERE d.fiscal_year = 2024`), not
   on measure values (`WHERE budgeted_amt > 10000` — that is a different kind
   of question, valid but secondary). You should aggregate measures (`SUM`,
   `COUNT`, `AVG`), not dimension keys (`SUM(position_key)` is nonsense). If
   you find yourself filtering on a measure regularly, the measure probably
   needs a companion dimension. If you find yourself summing a key, something
   is structurally wrong.

## The one-sentence takeaway

The grain is a one-sentence contract. The star is the shape that enforces it.

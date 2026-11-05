---
slug: F2_facts_dimensions
track: F
track_name: "From Banner to a warehouse"
title: "Facts, Dimensions, Measures — The Multidimensional View"
title_es: "Hechos, dimensiones, medidas — la vista multidimensional"
difficulty: 1
tags: [warehouse, kimball, facts, dimensions, measures, grain]
related: [F1_why_a_warehouse, F3_star_schema, F4_slowly_changing, G2_declare_the_grain]
hook_en: "Every report you have ever written follows the same hidden grammar: a number, sliced by context. You have been thinking in facts and dimensions your whole career. You just never called them that."
hook_es: "Cada reporte que has escrito sigue la misma gramática oculta: un número, rebanado por contexto. Has estado pensando en hechos y dimensiones toda tu carrera. Solo que nunca los llamaste así."
takeaway_en: "A fact is what you measure. A dimension is what you measure it by."
takeaway_es: "Un hecho es lo que mides. Una dimensión es por lo que lo mides."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The photograph is the fact — the light that fell on the sensor. The EXIF tags around it are the dimensions — the when, where, how, and by whom."
    scene: >-
      A single large photograph floating in a dark, soft-lit void — a warm
      architectural interior shot of a library reading room, wooden tables,
      morning light through tall windows. Radiating outward from the photo's
      edges are thin luminous threads connecting to small floating labels, like
      museum wall tags but suspended in space: "2024-03-17 09:42" (when),
      "Main campus, Room 214" (where), "Nikon D850, 35mm f/1.8" (camera),
      "ISO 400, 1/125s" (settings). The labels glow faintly in pale coral.
      The photo itself is the fact — the thing captured. The tags are the
      dimensions — the context that makes the fact findable, comparable,
      sliceable. No people. Painterly, atmospheric, museum-meets-darkroom
      palette — deep navy background, warm amber light on the photo, coral
      accents on the metadata threads. Conveys: the photo is the measurement;
      the EXIF is the dimensional context.
  - id: fact_dim
    kind: svg
    beat: "what it really is"
    builder: f2_fact_dim
    caption: "One fact row at the center — budgeted and actual dollars for a position in a given month. Every column that is not a measure is a foreign key to a dimension."
  - id: slice_dice
    kind: svg
    beat: "see it — the diagram"
    builder: f2_slice_dice
    caption: "Slice and dice — the same facts, rearranged along three different dimensions. You do not create new facts; you pivot the ones you have."
status: written
author: "Pedro Hernández"
created: 2026-05-25
---

## The hook

Every report you have ever written follows the same hidden grammar: a number,
sliced by context. Headcount by department. Revenue by fund by fiscal year.
GPA by program by term. You have been thinking in facts and dimensions your
whole career — you just never called them that. The dimensional model does not
invent a new way of asking questions. It names the pattern you already use, so
the database can be shaped to match it.

## The everyday analogy

Take a photograph. Press the shutter, and the camera records a single
irreducible moment: light fell on the sensor at this instant, at this exposure,
and here is what it captured. That photograph is a **fact** — a measurement
taken at a point in time, under specific conditions, never to be repeated in
exactly the same way.

The camera also writes a block of EXIF metadata into the file. The date and
time the shutter fired. The GPS coordinates of where you stood. The camera
body, the lens, the focal length, the aperture, the ISO. You did not ask for
this metadata — the camera writes it automatically, and it stays glued to the
image forever.

{{figure:hero}}

Now ask a question about your photo library: "Show me every photo I took with
the old Nikon during the summer of 2019." You just sliced your collection along
two dimensions — camera and date — and the answer is the subset of facts that
match. Ask "how many photos did I take in Italy last year?" and you sliced
along location and year, then aggregated — COUNT, SUM, the simplest measures.
You did not create new photographs. You rearranged the ones you have along the
axes that matter for this question.

That is dimensional modeling. The photograph is the **fact** — the row of
measurement. The EXIF tags are the **dimensions** — the context columns. The
number of photographs is the **measure**. The question answers itself by
filtering dimensions and aggregating facts. Every analytic question you will
ever ask a warehouse fits this shape.

## What it really is

A **fact** is a row in a fact table — a granular measurement captured at a
specific moment in a specific context. In Banner terms: one position's budget
snapshot for one month from one fund (the Position-Budget fact), one
employee's payroll deduction for one pay period (the Payroll fact), one
student's tuition charge for one term (the Student Finance fact). Facts are
mostly numeric and mostly additive — you can sum budgeted dollars across
organizations, months, and funds and the total is meaningful.

A **dimension** is a descriptive table that provides the context for facts —
the who, what, when, where, and why. Each dimension has a primary key (the
`_key` column) and a set of attributes. `dim_organization` has `org_name`,
`org_code`, `org_level`, `parent_org`. `dim_date` has `full_date`,
`fiscal_year`, `fiscal_quarter`, `academic_term`, `is_holiday`. Dimensions are
wide and relatively short — a few hundred rows for date, a few thousand for
organization. Facts are narrow and very long — millions of rows over time.

A **measure** is the value you aggregate: `SUM(budgeted_amt)`,
`AVG(actual_amt)`, `COUNT(DISTINCT position_key)`. Most measures are fully
additive across all dimensions (dollars, hours, units). Some are
**semi-additive**: headcount cannot be summed across dates because the same
person appears in every month — you sum it across departments but take the
last value across time. Averages are **non-additive**: you cannot average
averages. An average is really a ratio of two additive measures, and the
warehouse stores the numerator and denominator separately so you can recompute
the ratio at any level of aggregation.

{{figure:fact_dim}}

The fact row at the center of the diagram carries two kinds of columns: the
foreign keys that point to dimensions (the context) and the numeric measures
(the thing being measured). Every column in a fact table is either a dimension
key or a measure. There is nothing else. That is the discipline.

## See it — the diagram

Once your data is organized into facts and dimensions, every analytic question
becomes a single operation: pick a measure, choose the dimensions to slice by,
apply filters on those dimensions, and aggregate.

{{figure:slice_dice}}

You do not write a new query for each question. You pivot the same facts along
different axes. "Budget by org" is the same fact table as "budget by fund by
month" — the only difference is which dimension keys appear in the `GROUP BY`.
The facts stay fixed. The dimensions rotate around them.

## Show me the code

Here is the Position-Budget fact — the first star of Track G, and the example
that will carry through every article in this track. A row means: position
10042, held by employee 38201, in the Academic Affairs org, against fund 11001,
during January 2024, budgeted at $58,400 and actually costing $61,200.

```sql
-- One row = one position, one month, one fund.
-- Every column is either a dimension key or a measure.
CREATE TABLE fct_position_budget (
    position_key   INTEGER NOT NULL,  -- FK to dim_position
    employee_key   INTEGER NOT NULL,  -- FK to dim_employee
    org_key        INTEGER NOT NULL,  -- FK to dim_organization
    fund_key       INTEGER NOT NULL,  -- FK to dim_fund
    date_key       INTEGER NOT NULL,  -- FK to dim_date
    budgeted_amt   NUMERIC(12,2),     -- measure: additive
    actual_amt     NUMERIC(12,2)      -- measure: additive
);
```

Ask it a question — total budgeted dollars by organization for fiscal 2024:

```sql
-- Slice the Position-Budget fact by organization and fiscal year.
-- Two joins, a WHERE, a GROUP BY, and a SUM. That is the whole pattern.
SELECT o.org_name,
       SUM(f.budgeted_amt) AS total_budgeted
FROM   fct_position_budget f
JOIN   dim_organization o ON o.org_key = f.org_key
JOIN   dim_date        d ON d.date_key = f.date_key
WHERE  d.fiscal_year = 2024
GROUP BY o.org_name
ORDER BY total_budgeted DESC;
```

Compare this to the Banner query in [[F1_why_a_warehouse]] — three tables, a
correlated `MAX()` subquery, `ADD_MONTHS(SYSDATE, -60)`, and shared locks on
live transaction tables. The warehouse version has two joins, no subquery, a
literal date filter, and zero impact on Banner. The dimensional names tell you
the shape of the answer before the query runs.

## Where intuition fails

Four lessons that take most people a year of warehouse work to learn:

1. **The grain is what you join on, not what you SELECT.** Two facts with
   different grains cannot be joined naively. A fact at the position-month grain
   and a fact at the employee-pay-period grain live in different fact tables
   because their rows represent different events. Joining them produces a row
   that means neither. When two facts have different grains, you query them
   separately and combine the results in the reporting layer — not in the SQL.

2. **An average is a ratio, not a measure.** Never store an average in a fact
   table. Store the numerator and denominator as separate measures — `SUM(hours)
   / COUNT(employees)` works at any level of aggregation, but `AVG(stored_avg)`
   is mathematically wrong the moment you group by anything. The warehouse rule:
   additive measures only. Ratios are computed at query time.

3. **"Headcount = 1" is a real measure.** To count anything in a warehouse, you
   add a column that is literally the integer `1` — one per fact row. `SELECT
   SUM(headcount) FROM fct_position_budget WHERE ...` gives you a distinct
   count of position-month rows matching the filter. It is the simplest measure
   in the entire dimensional toolkit, and the one beginners overlook because it
   feels too trivial to write down.

4. **NULL foreign keys do not belong in a fact table.** Every dimension key in
   a fact row must point to exactly one row in the dimension. If the source
   system allows a NULL — a position with no assigned employee, a charge with
   no fund — the dimension table needs a dedicated "Unknown" row (usually with
   key = -1 or 0) and the fact row points there. NULL keys break joins silently;
   an "Unknown" row makes the absence visible. See [[F3_star_schema]] for how
   the star shape enforces this at the schema level.

## The one-sentence takeaway

A fact is what you measure. A dimension is what you measure it by.

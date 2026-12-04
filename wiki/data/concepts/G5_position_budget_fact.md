---
slug: G5_position_budget_fact
track: G
track_name: "Building a college warehouse"
type: guide
order: 5
title: "Build the Position-Budget Fact — The Center of the First Star"
title_es: "Construir el hecho Position-Budget — el centro de la primera estrella"
difficulty: 3
tags: [warehouse, kimball, fact-table, position-budget, periodic-snapshot, nbbposn, nbrptot, nbrplbd, upsert]
related: [G2_declare_the_grain, G3_date_dimension, G4_position_dimension, F4_slowly_changing, F5_etl_from_banner, F7_three_fact_types, B3_effective_max]
hook_en: "Everything in the warehouse exists to support one thing: a fact table you can query without thinking about Banner. This is the step that builds it. After this, an analyst can answer 'budgeted vs actual by department by month' with three joins and no MAX subquery — a five-second query against a star that did not exist yesterday."
hook_es: "Todo en el warehouse existe para sostener una sola cosa: una tabla de hechos que puedes consultar sin pensar en Banner. Este es el paso que la construye. Después de esto, un analista puede responder 'presupuesto vs gasto real por departamento por mes' con tres joins y sin subquery MAX — una consulta de cinco segundos contra una estrella que ayer no existía."
takeaway_en: "The fact table is one DDL, one extract, one transform, one UPSERT, one watermark — wrapped in a transaction and fired by a Windmill schedule. The discipline is in the grain, the surrogate-key lookups, and the reconciliation against Banner."
takeaway_es: "La tabla de hechos es un DDL, una extracción, una transformación, un UPSERT y un watermark — envueltos en una transacción y disparados por un schedule de Windmill. La disciplina está en el grano, los lookups de surrogate keys y la reconciliación contra Banner."
figures:
  - id: fact_anatomy
    kind: svg
    beat: "build it"
    builder: g5_fact_anatomy
    caption: "One row of fct_position_budget at full detail — five foreign keys to the conformed dimensions, two additive measures, the composite primary key that enforces the grain. Every column has a job; nothing extra is allowed in."
  - id: load_flow
    kind: svg
    beat: "build it"
    builder: g5_load_flow
    caption: "The monthly load — extract NBRPTOT × NBRPLBD changes since the watermark, resolve surrogate keys against the dim tables, UPSERT into the fact keyed on (position_key, fund_key, date_key), advance the watermark on success."
status: drafted
author: "Pedro Hernández"
created: 2026-05-26
---

## Goal

By the end of this step you will have:

- A populated **`fct_position_budget`** table with one row per
  (position × fund × month), spanning the warehouse's effective
  history. For our college's ~600 active positions across ~5 funds
  per position over 12 months per fiscal year, expect roughly
  **36,000 new rows per year** — small for a fact table, large
  enough to make trend analysis meaningful.
- The **periodic snapshot pattern** working end-to-end (see
  [[F7_three_fact_types]] for where this pattern fits in the
  taxonomy). Every month, the same set of positions gets a fresh
  set of fact rows regardless of whether the budget changed —
  predictability is the point.
- A **Windmill flow** that runs monthly, extracts changes from
  Banner, resolves surrogate keys, upserts the fact, and advances
  the watermark. Idempotent: rerunning the flow does not duplicate
  data.
- A **reconciliation query** that ties the warehouse's totals back
  to the Banner-side Position Control reports the Budget Office is
  already running. The two must agree to the dollar.

The grain of `fct_position_budget` is one row per (position-code,
fund-code, snapshot-month). The grain was declared in
[[G2_declare_the_grain]] and nothing in this step changes it.

## Before you start

You should have:

- **[[G3_date_dimension]] complete.** `dim_date` is loaded, the
  fiscal-year hierarchy is populated, and each month-end has a
  `date_key` you can look up by `(year, month, day = month_end)`.
- **[[G4_position_dimension]] complete.** `dim_position` is loaded
  with SCD Type 2 discipline. Every active position has a current
  row (`current_flag = TRUE`), and the surrogate `position_key` is
  stable across the position's version history.
- **`dim_organization`, `dim_fund`, and `dim_employee` loaded** —
  the three other conformed dimensions this fact joins to.
  `dim_organization` from `FTVORGN`, `dim_fund` from `GOVSDAV`,
  `dim_employee` from `NBRJOBS` + `PWVEMPL` (the latter is the
  Banner view that materializes employee attributes from PEBEMPL +
  SPRIDEN). For each, an "Unknown" sentinel row with `_key = -1`
  exists, ready to absorb NULL source FKs.
- **Familiarity with `NBRPTOT` and `NBRPLBD`.** `NBRPTOT` holds each
  position's budget for a fiscal year: one row per position and year
  (in one production estate, 14,881 of 14,882 position-years have a
  single row; the open year is status `A`, closed years `C`).
  `NBRPLBD` splits that budget across funding lines (FOAPAL) for the
  same fiscal year, with a percent and an amount per line. Neither is
  effective-dated: a fiscal year is a set of rows, and a mid-year
  change updates them in place. `NBBFISC` gives each fiscal year's
  begin and end dates. The amount per line per month is derived:
  `nbrplbd_budget / 12`. Verify the formula with your Budget Office
  before shipping the load.
- **An ETL watermark row** for `NBRPLBD`, `NBRPTOT` and `NBBPOSN` in
  the `etl_watermark` table (see [[F5_etl_from_banner]] for the
  watermark pattern). On day one all three can be a far-past sentinel
  like `'1900-01-01'`.

You do *not* need `PHRHIST` (payroll transaction history — that
feeds a separate transaction fact in a later star), `TBRACCD`
(student AR — a different domain), or actual GL ledger postings
(those are a different periodic snapshot). The Position-Budget
fact is BUDGET data and what the position SHOULD have cost, not
what the payroll actually paid.

## Build it

A periodic snapshot fact has three jobs at once:

1. Record the **budgeted** dollars per position per fund per month.
2. Record the **actual** dollars per position per fund per month
   (encumbrances or paid, depending on the snapshot date).
3. Carry foreign keys to the conformed dimensions so analysts can
   slice by department, employee, fund, time, and position
   attributes without ever touching Banner.

The shape of the table is deliberately tiny. Every column has a job;
nothing extra is allowed.

{{figure:fact_anatomy}}

```sql
-- fct_position_budget — periodic snapshot, monthly grain.
-- One row per (position, fund, month). Every column is either an
-- FK to a conformed dimension or an additive measure.
CREATE TABLE fct_position_budget (
    -- composite primary key enforces the grain at the DB level
    position_key   INTEGER  NOT NULL REFERENCES dim_position    (position_key),
    fund_key       INTEGER  NOT NULL REFERENCES dim_fund        (fund_key),
    date_key       INTEGER  NOT NULL REFERENCES dim_date        (date_key),
    -- non-grain conformed FKs (informational, not part of grain)
    employee_key   INTEGER  NOT NULL REFERENCES dim_employee    (employee_key),
    org_key        INTEGER  NOT NULL REFERENCES dim_organization(org_key),
    -- additive measures
    budgeted_amt   NUMERIC(12,2)    NOT NULL DEFAULT 0,
    actual_amt     NUMERIC(12,2)    NOT NULL DEFAULT 0,
    -- provenance
    source_loaded_at TIMESTAMP      NOT NULL,
    PRIMARY KEY (position_key, fund_key, date_key)
);
CREATE INDEX ix_fct_pb_date  ON fct_position_budget (date_key);
CREATE INDEX ix_fct_pb_org   ON fct_position_budget (org_key, date_key);
CREATE INDEX ix_fct_pb_emp   ON fct_position_budget (employee_key, date_key);
```

The composite primary key `(position_key, fund_key, date_key)` is
the most important line in the file. It enforces the grain at the
database level — the database itself refuses to accept two rows for
the same position-fund-month combination. If the ETL ever tries to
insert a duplicate, the constraint fires and the transaction rolls
back. That single line catches a class of bugs the load logic
otherwise hides.

`employee_key` and `org_key` are FKs but NOT in the primary key —
they are *informational* dimensions, derived from the position at
snapshot time. The same position-fund-month is one fact row even
if the assigned employee changed mid-month. The position's current
employee is captured as a snapshot attribute, not as part of the
grain. If a position changed hands during the month, the fact row
holds whichever employee was current at the snapshot date — the
SCD Type 2 row of `dim_employee` resolves correctly because we
look it up using the snapshot date.

**Extract.** The source is `NBRPTOT` × `NBRPLBD`, plus `NBBPOSN` for
the position's attributes. `NBBPOSN` is the
position master (already feeding `dim_position` per
[[G4_position_dimension]]); `NBRPTOT` is the position's
budget for the fiscal year, and `NBRPLBD` splits it into funding lines
for that same year. The extract
pulls only rows changed since the last successful load:

```sql
-- Extract: the funding lines of the fiscal year that contains the
-- snapshot date, for positions whose budget, split or attributes changed.
SELECT  pld.nbrplbd_posn         AS position_code,
        pld.nbrplbd_fisc_code    AS fiscal_year,
        pld.nbrplbd_fund_code    AS fund_code,
        pld.nbrplbd_orgn_code    AS org_code,
        pld.nbrplbd_acct_code    AS account_code,
        pld.nbrplbd_percent      AS distribution_percent,
        pld.nbrplbd_budget       AS line_budget,
        tot.nbrptot_budget       AS annual_budget,
        tot.nbrptot_status       AS budget_status,
        -- position attributes for the dimension lookup
        pos.nbbposn_table        AS salary_table,
        pos.nbbposn_grade        AS salary_grade,
        pos.nbbposn_step         AS salary_step,
        pos.nbbposn_ecls_code    AS eclass_code
FROM    nbrplbd  pld
JOIN    nbbfisc  fy
        ON  fy.nbbfisc_code = pld.nbrplbd_fisc_code
        AND :snapshot_date BETWEEN fy.nbbfisc_begin_date AND fy.nbbfisc_end_date
JOIN    nbrptot  tot
        ON  tot.nbrptot_posn      = pld.nbrplbd_posn
        AND tot.nbrptot_fisc_code = pld.nbrplbd_fisc_code
JOIN    nbbposn  pos
        ON  pos.nbbposn_posn = pld.nbrplbd_posn
WHERE   pld.nbrplbd_change_ind IS NULL
  AND  (pld.nbrplbd_activity_date > :watermark_nbrplbd
     OR tot.nbrptot_activity_date > :watermark_nbrptot
     OR pos.nbbposn_activity_date > :watermark_nbbposn)
ORDER BY pld.nbrplbd_posn, pld.nbrplbd_fund_code
```

Notice the `OR` in the WHERE: a change to the split, to the budget,
or to the position itself triggers a re-snapshot of the affected
position. Three watermarks advance independently. `change_ind IS NULL`
keeps the current lines (in one production estate, 184 lines carry
`'D'`; check what your site uses it for).

**Transform.** For each extracted row, resolve the surrogate keys
and compute the monthly amount. The position-key lookup uses the
SCD Type 2 row that was current at the snapshot date — exactly the
join from [[G4_position_dimension]]'s "Verify against Banner"
section, but anchored to the snapshot date rather than today:

```sql
-- Transform: for each (position, fund, month) combination,
-- resolve the surrogate keys against the dim tables AS OF the
-- snapshot date, and compute the monthly amount.
WITH snapshot_rows AS (
    SELECT  e.position_code,
            e.fund_code,
            e.org_code,
            -- per-line monthly budget = the line's annual budget ÷ 12
            ROUND(e.line_budget / 12.0, 2)
              AS budgeted_amt,
            :snapshot_date AS snapshot_date
    FROM    extract_staging e
)
SELECT  dp.position_key,
        df.fund_key,
        dd.date_key,
        de.employee_key,
        do_.org_key,
        s.budgeted_amt,
        -- actual is loaded from a separate query against the
        -- actuals snapshot table - placeholder here.
        0.00 AS actual_amt,
        CURRENT_TIMESTAMP AS source_loaded_at
FROM    snapshot_rows s
JOIN    dim_position    dp ON dp.position_code = s.position_code
                          AND dp.effective_start_date <= s.snapshot_date
                          AND (dp.effective_end_date >= s.snapshot_date
                               OR dp.effective_end_date IS NULL)
JOIN    dim_fund        df ON df.fund_code     = s.fund_code
JOIN    dim_organization do_ ON do_.org_code   = s.org_code
JOIN    dim_date        dd ON dd.full_date     = s.snapshot_date
LEFT JOIN dim_employee  de ON de.position_code = s.position_code
                          AND de.effective_start_date <= s.snapshot_date
                          AND (de.effective_end_date >= s.snapshot_date
                               OR de.effective_end_date IS NULL);
```

The `LEFT JOIN` to `dim_employee` is deliberate — a vacant position
has no employee, and we want the fact row anyway (with
`employee_key = -1`, the "Unknown" sentinel). A `COALESCE(de.employee_key,
-1)` in the SELECT handles it.

**Load.** The fact is loaded with an UPSERT, keyed on the composite
grain. Rerunning the load for the same month is a no-op or an
in-place update — never a duplicate:

```sql
-- Load: UPSERT into fct_position_budget.
-- Idempotent by design — running twice = running once.
INSERT INTO fct_position_budget (
    position_key, fund_key, date_key,
    employee_key, org_key,
    budgeted_amt, actual_amt, source_loaded_at)
SELECT  position_key, fund_key, date_key,
        COALESCE(employee_key, -1), org_key,
        budgeted_amt, actual_amt, source_loaded_at
FROM    transform_staging
ON CONFLICT (position_key, fund_key, date_key) DO UPDATE
SET     employee_key     = EXCLUDED.employee_key,
        org_key          = EXCLUDED.org_key,
        budgeted_amt     = EXCLUDED.budgeted_amt,
        actual_amt       = EXCLUDED.actual_amt,
        source_loaded_at = EXCLUDED.source_loaded_at;
```

**Advance the watermark** (only after the transaction commits):

```sql
UPDATE etl_watermark
SET    last_loaded_at = :max_activity_date_in_batch
WHERE  source_table IN ('NBRPLBD', 'NBRPTOT', 'NBBPOSN');
```

**Wrap it in a Windmill flow.** The full sequence — extract,
transform, load, watermark — runs as four steps in a single
Windmill flow, scheduled monthly (typically the 2nd or 3rd of each
month, after Banner's month-end close is complete). See
[[F5_etl_from_banner]] for the schedule pattern and
[[G6_etl_with_windmill]] for the actual Windmill flow definition.

{{figure:load_flow}}

The monthly flow takes minutes — the row counts are small and the
warehouse is on dedicated hardware. The bigger time investment is
the initial load (one-time backfill of historical months from
Banner snapshots), which can take an hour for a few years of
history.

## Verify against Banner

Two reconciliation queries make the fact trustworthy. Both should
return zero rows or stop and investigate.

**Total budgeted dollars per fiscal year must match Banner.** The
Banner-side report — typically a Position Control summary from the
Budget Office — has a total budgeted-dollars number per fiscal
year. Your warehouse query against `fct_position_budget` summing
`budgeted_amt` for the same fiscal year must produce the same
number. To the dollar:

```sql
-- Total budgeted dollars per fiscal year.
SELECT  d.fiscal_year,
        SUM(f.budgeted_amt) AS warehouse_budgeted_total
FROM    fct_position_budget f
JOIN    dim_date d ON d.date_key = f.date_key
WHERE   d.fiscal_year IN (2024, 2025, 2026)
GROUP BY d.fiscal_year
ORDER BY d.fiscal_year;
```

Compare to the Banner Finance Office's fiscal-year budget summary.
If the numbers differ by more than rounding, the load has a bug —
usually a mis-mapped fund code, a percent calculation error, or a
position that was active in Banner but missed by the extract's
WHERE clause.

**Per-org totals for the most recent closed month.** A finer-grain
check catches the same bugs at a smaller blast radius:

```sql
-- Budgeted by org for the most recent fully-loaded month.
SELECT  o.org_name,
        SUM(f.budgeted_amt) AS budgeted_this_month,
        COUNT(DISTINCT f.position_key) AS positions_in_org
FROM    fct_position_budget f
JOIN    dim_date            d ON d.date_key = f.date_key
JOIN    dim_organization    o ON o.org_key  = f.org_key
WHERE   d.year_month = (SELECT MAX(d2.year_month)
                        FROM   dim_date d2
                        JOIN   fct_position_budget f2
                               ON f2.date_key = d2.date_key)
GROUP BY o.org_name
ORDER BY budgeted_this_month DESC;
```

This list — top departments by budgeted dollars for last month —
should be instantly recognizable to anyone in the Budget Office.
Show it to them. If a department is missing or a number looks
wildly off, you have a load gap, a dim_organization mapping
mistake, or a position whose org code changed without the SCD
catching it. Fix before declaring the star "open for queries."

## Watch out

Five traps that catch teams loading their first fact:

1. **The grain is the primary key. Defend it.** If your load is
   producing rows that violate `PRIMARY KEY (position_key,
   fund_key, date_key)`, the database tells you immediately. Do
   NOT add a surrogate `fct_id` PK that masks duplicates; let the
   composite key fail loudly. The constraint violation IS the
   feature — it catches every grain bug at load time instead of
   in a confused VP's email three months later.

2. **The split is per fiscal year, and it is updated in place.**
   `NBRPLBD` and `NBRPTOT` have no effective date to anchor on: a
   reorganization mid-year that re-allocates a position's funding
   overwrites that year's lines. The periodic snapshot is what keeps
   the history: January's rows hold the split as it was when January
   was loaded. Never reload past months from today's Banner unless
   you mean to restate them, and say so when you do.

3. **Percent × salary ÷ 12 has rounding error — anchor the
   reconciliation.** Each monthly row rounds the cents. Summing
   12 monthly rows for a position-fund may not exactly equal the
   annual-budget × percent ÷ 100. The discrepancy is small (under
   $1 per position per year) but real. If your Budget Office
   expects to-the-cent agreement against an annual figure, store
   the annual amount as a separate measure or have the monthly
   load round-trip against the annual to absorb the cents.

4. **Vacant positions DO appear in the fact.** A position with no
   assigned employee still has a budget allocation. The fact row
   carries `employee_key = -1` (the "Unknown / Vacant" sentinel
   in `dim_employee`). Filtering vacant positions out of analytic
   queries is a reporting choice; the fact stores the truth. New
   teams sometimes drop vacant positions during the load —
   "there's no employee, the row is meaningless" — which silently
   under-states budgeted totals by every vacancy. Wrong. Vacancies
   are budget.

5. **Do not add `credit_hours`, `gpa`, or any cross-grain measure.**
   The temptation will arise: "while we're loading this fact, let
   me also add the position's headcount, the FTE, the credit hours
   the employee teaches." Stop. Those measures live at different
   grains (employee-term for credit hours, position-month for FTE
   if you want it, etc.). Cross-grain measures in one fact table
   produce silent multiplication when joined. If a measure is at a
   different grain than (position × fund × month), it belongs in
   its own fact table — see [[G8_second_star]] for the second
   star and [[F7_three_fact_types]] for the pattern.

## The one-sentence takeaway

The fact table is one DDL, one extract, one transform, one UPSERT,
one watermark — wrapped in a transaction and fired by a Windmill
schedule. The discipline is in the grain, the surrogate-key
lookups, and the reconciliation against Banner.

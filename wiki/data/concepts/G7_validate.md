---
slug: G7_validate
track: G
track_name: "Building a college warehouse"
type: guide
order: 7
title: "Validate Against Banner — Agree to the Cent or Stop"
title_es: "Validar contra Banner — cuadrar al centavo o parar"
difficulty: 2
tags: [warehouse, reconciliation, validation, banner, audit, position-budget]
related: [G5_position_budget_fact, G6_etl_with_windmill, F0_what_a_college_reports, G8_second_star]
hook_en: "The warehouse is loaded. The flow runs every month. The dashboards render. None of it matters if the numbers do not match Banner. The first time a CFO sees a difference between the warehouse's number and the Banner Position Control report, the warehouse loses — every time, every institution, no exceptions. Reconciliation is the discipline that prevents that conversation from happening."
hook_es: "El warehouse está cargado. El flujo corre cada mes. Los dashboards se renderean. Nada de eso importa si los números no coinciden con Banner. La primera vez que un CFO ve una diferencia entre el número del warehouse y el reporte de Position Control de Banner, el warehouse pierde — siempre, en cualquier institución, sin excepciones. La reconciliación es la disciplina que evita que esa conversación ocurra."
takeaway_en: "Reconcile every load against Banner's source-of-truth report. Run the reconciliation automatically alongside the load, surface mismatches before users see them, and fix or document every discrepancy on the day it appears. The warehouse's credibility is built one reconciled load at a time."
takeaway_es: "Reconcilia cada carga contra el reporte oficial de Banner. Corre la reconciliación automáticamente junto con la carga, muestra los mismatches antes de que los vean los usuarios, y arregla o documenta cada discrepancia el día que aparece. La credibilidad del warehouse se construye una carga reconciliada a la vez."
figures:
  - id: reconciliation_cycle
    kind: svg
    beat: "build it"
    builder: g7_reconciliation_cycle
    caption: "The monthly reconciliation cycle — Banner's Position Control report and the warehouse's `fct_position_budget` aggregate run side by side; their totals are compared at three grains (fiscal-year, per-org, per-fund); the result is a green (agree) or red (variance > threshold) signal that fires automatically before the dashboards refresh."
  - id: discrepancy_diagnosis
    kind: svg
    beat: "watch out"
    builder: g7_discrepancy_diagnosis
    caption: "Decision tree for diagnosing a reconciliation failure — start at the symptom (total off by N), follow the branches (rounding? missing org? late-arriving change? load gap?) to the likely cause and the next query to run."
status: drafted
author: "Pedro Hernández"
created: 2026-05-26
---

## Goal

By the end of this step you will have:

- A **reconciliation query** that totals
  `fct_position_budget` at three grains (fiscal year, per-org,
  per-fund) and compares each to the Banner-side Position
  Control summary the Budget Office already produces.
- A **reconciliation report** — built as a Windmill flow step
  that runs immediately after the G6 load — that produces a
  pass/fail signal per grain.
- A **threshold policy** that distinguishes acceptable rounding
  drift (sub-dollar) from real load failures (dollars or
  more), with documented action paths for each.
- A **dashboard or notification** that surfaces the
  reconciliation status to the Budget Office BEFORE they
  notice on their own. The warehouse should be the first to
  raise its hand when its numbers do not match Banner —
  never the second.
- The discipline of **fix-or-document every discrepancy on the
  day it appears**. Unresolved drift compounds. A 5-cent
  drift in January becomes a 30-dollar drift by July if
  nobody traces it.

The reconciliation is not a "verification we do once at
launch." It is a permanent feature of the load. Every monthly
run produces a reconciliation result. Every result is
inspected. Most are green. The red ones are events.

## Before you start

You should have:

- **[[G5_position_budget_fact]] complete** —
  `fct_position_budget` is populated end-to-end, all conformed
  dimensions are loaded, the load runs cleanly in manual
  mode.
- **[[G6_etl_with_windmill]] complete** — the monthly flow
  fires on schedule, completes, and advances watermarks. The
  reconciliation step you build here will become step 7 of
  that flow.
- **Access to the Banner-side reference report** — the Budget
  Office runs a Position Control budget summary monthly,
  typically the `NHRDIST` or `NBPBUDR` Argos report family.
  Get a copy of the report's output for the most recent
  closed month, and get the SQL that produces it from the
  Argos DataBlock. You will reconcile against THAT SQL's
  output, not against a screenshot.
- **An agreed-upon threshold** with the Budget Office for
  what counts as "agree." Strict reading: zero variance. Real
  world: sub-dollar rounding drift is normal and acceptable;
  dollars-or-more is investigated. Get the number in writing
  before you start.

You do *not* need [[G8_second_star]] (next step) or any of
G9/G10 — reconciliation is per-star and lives with G5/G6.
Each future star gets its own G7-shaped reconciliation against
its own Banner source-of-truth report.

## Build it

A reconciliation is three queries run as one. The first
asks Banner. The second asks the warehouse. The third
compares them and emits a verdict.

### Query 1 — the Banner-side reference

Lift the SQL from the Budget Office's existing Position
Control report. For our college, this typically looks like:

```sql
-- Banner reference: total budgeted dollars per fiscal year,
-- aggregated from the same source tables fct_position_budget
-- reads from. Run via the read-only Banner connection.
SELECT  pld.nbrplbd_fund_code     AS fund_code,
        ftvfyr_fyear              AS fiscal_year,
        SUM(pos.nbbposn_budget *
            pld.nbrplbd_percent / 100.0)  AS banner_annual_budget
FROM    nbrplbd pld
JOIN    nbbposn pos
        ON pos.nbbposn_posn = pld.nbrplbd_posn
JOIN    ftvfyr
        ON ftvfyr.ftvfyr_fyear = :fiscal_year
WHERE   pld.nbrplbd_effective_date <= ftvfyr.ftvfyr_end_date
  AND   pld.nbrplbd_effective_date >= ftvfyr.ftvfyr_start_date
  AND   pos.nbbposn_status = 'A'
GROUP BY pld.nbrplbd_fund_code, ftvfyr_fyear;
```

This query is **owned by Banner**, not by the warehouse. If
the Budget Office's report changes (a new fund excluded, a
status filter added), this query changes to match. The
reconciliation must use the SAME filters and aggregations
the Banner report uses, or you are comparing two
legitimately different numbers and calling it a discrepancy.

### Query 2 — the warehouse-side aggregate

The warehouse equivalent — same fiscal year, same grouping,
summed from `fct_position_budget`:

```sql
-- Warehouse aggregate: same shape as the Banner reference,
-- summed from the fact table for the same fiscal year.
-- Run via the warehouse PostgreSQL connection.
SELECT  df.fund_code,
        dd.fiscal_year,
        SUM(f.budgeted_amt * 12)  AS warehouse_annual_budget
FROM    fct_position_budget f
JOIN    dim_fund df ON df.fund_key = f.fund_key
JOIN    dim_date dd ON dd.date_key = f.date_key
WHERE   dd.fiscal_year = :fiscal_year
GROUP BY df.fund_code, dd.fiscal_year;
```

The `× 12` is the conversion from the warehouse's
monthly-snapshot grain to the annual figure the Banner report
shows. If the Banner reference shows monthly amounts, drop
the `× 12`. Make sure both queries produce numbers at the
SAME granularity before comparing.

### Query 3 — the comparison

Join the two result sets on the matching keys and compute
the variance per row:

```sql
-- Comparison: per (fund, fiscal_year), Banner vs warehouse,
-- with absolute and percentage variance.
WITH banner AS (
    -- result of Query 1
), warehouse AS (
    -- result of Query 2
)
SELECT  COALESCE(b.fund_code, w.fund_code)  AS fund_code,
        COALESCE(b.fiscal_year, w.fiscal_year) AS fiscal_year,
        b.banner_annual_budget,
        w.warehouse_annual_budget,
        (w.warehouse_annual_budget -
         b.banner_annual_budget)            AS variance_amt,
        CASE WHEN b.banner_annual_budget = 0 THEN NULL
             ELSE (w.warehouse_annual_budget -
                   b.banner_annual_budget) /
                  b.banner_annual_budget * 100
        END                                  AS variance_pct
FROM    banner b
FULL OUTER JOIN warehouse w
        ON  w.fund_code   = b.fund_code
        AND w.fiscal_year = b.fiscal_year
ORDER BY ABS(COALESCE(variance_amt, 999999999)) DESC;
```

The `FULL OUTER JOIN` is deliberate. Rows that appear in
ONLY Banner (warehouse missing the fund) or ONLY warehouse
(warehouse holding a fund Banner does not) sort to the top
of the result — those are bigger problems than rounding
drift. The `ORDER BY ABS(variance_amt) DESC` puts the
biggest discrepancies first.

{{figure:reconciliation_cycle}}

### Run the comparison as part of the flow

Add the comparison as step 7 of the Windmill flow built in
G6 — right after the watermark advance, right before the
completion notification. The step:

1. Runs Query 1 against Banner via the
   `banner_oracle_readonly` resource.
2. Runs Query 2 against the warehouse.
3. Runs Query 3 to compare and produces a result set.
4. Checks each row's `variance_amt` against the agreed
   threshold (e.g., `ABS(variance_amt) >= 1.00`).
5. If any row exceeds threshold, marks the flow as
   reconciliation-failed and fires the on-failure handler
   from G6.
6. Either way, writes the reconciliation result to a
   `reconciliation_history` table so the Budget Office (and
   you) can see the trend.

The completion notification (step 8) reports the
reconciliation status alongside the rows-loaded count: "Load
completed: 3,142 rows loaded, reconciliation: ✅ all funds
within $0.50 of Banner."

### The threshold policy

Strict reading: warehouse and Banner must agree to the cent.
Reality: monthly rounding (per-position-per-fund: `annual ×
percent / 100 / 12`, rounded to cents) accumulates harmlessly
across a year. A 600-position × 5-fund warehouse will drift
~$0.50-$2.00 per fund per year from the Banner annual
calculation, depending on how funds split.

Agree with the Budget Office on tiered thresholds:

- **`< $1.00` per fund per year**: green. Logged but no
  alert. Acceptable rounding drift.
- **`$1.00 – $50.00` per fund per year**: yellow. Notify but
  do not block the load. The discrepancy MAY be rounding
  amplification or MAY be a small load gap. Investigate
  during the next business day.
- **`>= $50.00` per fund per year, OR any missing/extra fund**:
  red. Block the dashboards from refreshing until resolved.
  Page the on-call. This is a load defect or a Banner
  reference change, not drift.

The numbers above are illustrative. Set them based on what
the Budget Office considers material at your institution's
budget scale.

## Verify against Banner

This step IS the verification. The way to verify the
reconciliation itself works is to **deliberately introduce a
discrepancy and confirm the reconciliation catches it.**

Run these three tests before declaring G7 complete:

**Test 1 — fabricate a missing fund.** Delete one fund's rows
from `fct_position_budget` temporarily (in a test environment):

```sql
DELETE FROM fct_position_budget
WHERE fund_key = (SELECT fund_key FROM dim_fund
                  WHERE fund_code = '12001');
```

Re-run the reconciliation. The result set should show a row
with `warehouse_annual_budget = NULL` and a large negative
`variance_amt` for fund `'12001'`. If the reconciliation
silently passes, your comparison logic is wrong — fix it
before restoring the rows.

**Test 2 — fabricate a rounding shift.** Adjust one fund's
amounts by exactly $5.00:

```sql
UPDATE fct_position_budget
SET    budgeted_amt = budgeted_amt + 5.00
WHERE  fund_key = (SELECT fund_key FROM dim_fund
                   WHERE fund_code = '12002')
AND    date_key = (SELECT MAX(date_key) FROM dim_date
                   WHERE fiscal_year = 2026);
```

Re-run the reconciliation. The fund should appear with
`variance_amt ≈ +60.00` (`+$5/month × 12`, depending on grain).
This tests the threshold logic — the discrepancy should land
in the yellow or red tier per your policy.

**Test 3 — fabricate a Banner change.** Have someone in the
Budget Office add a $1.00 adjustment to one fund in Banner
in a test environment. Run the next monthly load + the
reconciliation. The discrepancy should appear and the
on-failure handler should fire.

After all three pass, restore the fabricated changes,
re-run the load, and confirm reconciliation goes green.

## Watch out

Five gotchas that distinguish a reconciliation that protects
the warehouse from one that creates noise:

1. **The Banner-side query must match what the BO actually
   uses.** New writers sometimes write a "clean" Banner
   reference query that uses the right tables but with
   different filters than the Budget Office's actual report.
   The reconciliation then fails forever because the
   warehouse is compared against a query nobody recognizes.
   Always use the Budget Office's exact SQL. If they revise
   the report, you revise the reconciliation in lock-step.

2. **Reconciliation runs ALONGSIDE the load, not after.** A
   common rookie pattern: load runs at 02:00, reconciliation
   is a Monday-morning manual check. By Monday, users have
   already opened the dashboards. If the load was wrong, the
   wrong numbers are already in slide decks. Reconciliation
   must be a flow step that runs before the dashboards
   refresh — see [[G6_etl_with_windmill]] for the flow
   integration.

3. **Sub-dollar drift is normal — set a threshold, don't
   chase zero.** A 5-cent variance per fund per year is the
   sum of legitimate per-month rounding decisions. Chasing
   it to zero requires the warehouse to NOT round per
   monthly row, which then makes monthly slicing incorrect.
   Pick a threshold, document why, and ignore drift below
   it. The Budget Office will respect a well-defined
   threshold; they will lose patience with weekly
   "reconciled to the cent" theater.

4. **A missing OR extra fund is always red, even at $0
   variance.** A fund that exists in Banner but not in the
   warehouse means the load skipped it. A fund that exists
   in the warehouse but not in Banner means a fund was
   deactivated and the warehouse did not catch the change.
   Both are structural failures, not amount drift. The
   reconciliation must check fund-set membership separately
   from amount variance.

5. **The reconciliation can hide the bug it should find if
   you reconcile against ANOTHER warehouse query.** Some
   teams build a "second warehouse query" as the reference
   and compare two warehouse queries. This catches arithmetic
   bugs in your own code but NEVER catches "the warehouse
   disagrees with Banner" — because the reference is from
   the same data the warehouse loaded. Always reconcile
   against the SOURCE (Banner), not against another
   warehouse derivation.

## The one-sentence takeaway

Reconcile every load against Banner's source-of-truth report.
Run the reconciliation automatically alongside the load,
surface mismatches before users see them, and fix or document
every discrepancy on the day it appears. The warehouse's
credibility is built one reconciled load at a time.

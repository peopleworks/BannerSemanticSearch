---
slug: G3_date_dimension
track: G
track_name: "Building a college warehouse"
type: guide
order: 3
title: "Build the Date Dimension — One Row Per Day, Three Calendars in One Table"
title_es: "Construir la dimensión de fecha — una fila por día, tres calendarios en una tabla"
difficulty: 2
tags: [warehouse, kimball, dim-date, calendar, fiscal-year, academic-term]
related: [G2_declare_the_grain, G4_position_dimension, F3_star_schema, F4_slowly_changing]
hook_en: "Every star in your warehouse will join to this one dimension. Build it once, get the three calendars right, and never touch it again — except to add holidays."
hook_es: "Cada estrella de tu warehouse se unirá a esta dimensión. Constrúyela una vez, acierta los tres calendarios, y no la vuelvas a tocar — excepto para agregar feriados."
takeaway_en: "Build the date dimension once, get it right, and every star afterward points to it without effort."
takeaway_es: "Construye la dimensión de fecha una vez, hazlo bien, y cada estrella después apunta a ella sin esfuerzo."
figures:
  - id: anatomy
    kind: svg
    beat: "build it"
    builder: g3_date_anatomy
    caption: "One row of dim_date — the calendar, academic, and fiscal attribute groups all live side by side in the same row."
  - id: calendars
    kind: svg
    beat: "build it"
    builder: g3_calendar_overlay
    caption: "Three calendars overlaid on the same year. A single date belongs to all three contexts — the dimension stores all three on one row."
status: drafted
author: "Pedro Hernández"
created: 2026-05-25
---

## Goal

By the end of this step you will have:

- A populated **`dim_date`** table with **daily grain**, covering 10
  years of history and 5 years forward — roughly 5,500 rows. Tiny by
  warehouse standards.
- A **surrogate key** in the canonical Kimball form: an integer
  formatted `YYYYMMDD` (e.g. `20250815`). It sorts naturally, joins
  fast, and is readable by humans when you debug — three properties at
  once.
- **Calendar, academic, and fiscal attributes** on every row, so any
  star joining `dim_date` can slice by calendar month, by academic
  term, or by fiscal quarter without computing anything at query time.
- A **Windmill flow** that regenerates the table from scratch on a
  schedule (annually is enough), so the future-date rows always stay
  ahead of the system clock.

The first star ([[G2_declare_the_grain]]) is monthly. For that grain,
every fact row's `date_key` points to the **first-of-month** date
(`20250801`, `20250901`, …). The daily grain in `dim_date` is built
once and reused: monthly facts use first-of-month, pay-period facts
use period-end dates, daily facts use every date. One dimension serves
all of them.

## Before you start

You should have:

- **Completed [[G2_declare_the_grain]]** — you know that
  `fct_position_budget` is at `(position, fund, month)` grain, and that
  monthly fact rows will use first-of-month dates as their `date_key`.
- **The college's academic calendar in hand.** You need term start and
  end dates for the past 10 years and forward 2–5 years. The
  registrar's office maintains it; `STVTERM` already has the codes.
- **The fiscal-year start date confirmed with Finance.** Most public
  colleges run on a **July 1 – June 30** fiscal
  year, but confirm before encoding. Encode it wrong now and every
  finance query is off-by-one for years.
- **A Windmill PostgreSQL resource** pointing at the warehouse target.
  See [[A3_resources_plugs]] in wiki #1 for how to wire that up.

You do not need any source data from Banner for this dimension. The
date dimension is *generated*, not extracted. That makes it the easiest
dimension to build and the natural place to start the warehouse load
pipeline.

## Build it

Three design decisions, then the build.

**Decision 1 — the grain.** Daily. Even though the first fact at
our college will be monthly, building `dim_date` at monthly grain would
force you to rebuild it the day someone wants a daily fact. Kimball's
guidance: pick the finest grain you will ever need; coarser facts join
to the same dim by pointing at the appropriate row (first-of-month,
period-end, end-of-quarter). Cost is trivial — 5,500 rows for 15 years
is a rounding error.

**Decision 2 — the surrogate key.** An integer in `YYYYMMDD` form.
`20250815` for August 15, 2025. Three properties matter:
1. **Sorts chronologically as an integer.** No `ORDER BY date_key` gotchas.
2. **Joins on a 4-byte integer**, not a 10-byte string or an 8-byte date.
3. **Readable by humans** when you `SELECT date_key FROM fct_…` — you
   instantly know what date it represents without a join.

Resist the temptation to use a plain `DATE` type as the key. It works,
but you lose the human-readable debugging property. Resist also the
temptation to use a sequential integer (1, 2, 3, …) — you gain nothing
and you lose all three properties above.

**Decision 3 — the attributes.** The dimension is *wide* on purpose.
Three attribute groups live side by side on every row:

- **Calendar:** `full_date`, `day_of_week`, `day_name`, `day_of_month`,
  `day_of_year`, `week_of_year`, `month_number`, `month_name`,
  `calendar_quarter`, `calendar_year`, `is_weekend`.
- **Academic:** `term_code` (matches `STVTERM`), `term_name`, `term_type`
  (`FALL`/`SPRING`/`SUMMER`), `is_in_term`, `is_registration_open`,
  `weeks_into_term`.
- **Fiscal:** `fiscal_year` (the FY this date falls in — for July 1
  start, July 2025 is FY2026), `fiscal_quarter` (1–4),
  `fiscal_period_number` (1–12, where period 1 is July),
  `fiscal_period_name`, `is_fiscal_year_end`.

Plus a small handful of derived flags: `is_holiday` (campus closed),
`is_business_day`, `is_first_of_month`, `is_last_of_month`. These let
finance queries filter cleanly without recomputing.

{{figure:anatomy}}

The dimension is roughly **35 columns wide**. That sounds wide for a
table of 5,500 rows; it is exactly right for a dimension. Width on
dimensions is cheap and read-friendly; width on facts is expensive
and slow. The discipline of "fat dimensions, thin facts" is what makes
the star fast.

{{figure:calendars}}

The three calendars all live in one row. Any analytic question
phrased as "show me X for fall semester" or "show me X for fiscal Q2"
becomes a single attribute filter on `dim_date` — no math, no JOINs to
other tables, no risk of off-by-one between modules.

**Build the table.** The CREATE TABLE for the dimension:

```sql
-- dim_date - one row per calendar day, with three calendars in one row.
-- Loaded once by generation, refreshed annually to extend the future range.
CREATE TABLE dim_date (
    date_key              INTEGER     PRIMARY KEY,   -- YYYYMMDD
    full_date             DATE        NOT NULL,
    day_of_week           INTEGER     NOT NULL,      -- 1=Sun .. 7=Sat
    day_name              VARCHAR(10) NOT NULL,
    day_of_month          INTEGER     NOT NULL,
    month_number          INTEGER     NOT NULL,
    month_name            VARCHAR(10) NOT NULL,
    calendar_quarter      INTEGER     NOT NULL,
    calendar_year         INTEGER     NOT NULL,
    is_weekend            BOOLEAN     NOT NULL,
    -- academic
    term_code             VARCHAR(10),               -- nullable: gaps between terms
    term_name             VARCHAR(40),
    term_type             VARCHAR(10),               -- FALL/SPRING/SUMMER
    is_in_term            BOOLEAN     NOT NULL,
    is_registration_open  BOOLEAN     NOT NULL,
    -- fiscal (July 1 - June 30)
    fiscal_year           INTEGER     NOT NULL,
    fiscal_quarter        INTEGER     NOT NULL,
    fiscal_period_number  INTEGER     NOT NULL,      -- 1=Jul .. 12=Jun
    is_fiscal_year_end    BOOLEAN     NOT NULL,
    -- flags
    is_holiday            BOOLEAN     NOT NULL DEFAULT FALSE,
    is_business_day       BOOLEAN     NOT NULL,
    is_first_of_month     BOOLEAN     NOT NULL,
    is_last_of_month      BOOLEAN     NOT NULL
);
```

**Generate the rows.** A recursive CTE handles the calendar arithmetic
in one pass; the fiscal-year and term mappings are applied in a single
UPDATE afterward (or computed inline). The whole thing is ~80 lines of
SQL — short enough to live inside a Windmill script:

```sql
-- One-shot population: 10 years past + 5 future, all calendars in one go.
INSERT INTO dim_date (date_key, full_date, day_of_week, day_name,
                      day_of_month, month_number, month_name,
                      calendar_quarter, calendar_year, is_weekend,
                      fiscal_year, fiscal_quarter, fiscal_period_number,
                      is_fiscal_year_end, is_business_day,
                      is_first_of_month, is_last_of_month,
                      is_in_term, is_registration_open)
WITH RECURSIVE d AS (
    SELECT DATE '2015-07-01' AS dt
    UNION ALL
    SELECT dt + INTERVAL '1 day' FROM d
    WHERE  dt < DATE '2030-12-31'
)
SELECT  TO_CHAR(dt, 'YYYYMMDD')::INTEGER                  AS date_key,
        dt                                                AS full_date,
        EXTRACT(DOW FROM dt) + 1                          AS day_of_week,
        TO_CHAR(dt, 'Day')                                AS day_name,
        EXTRACT(DAY FROM dt)::INTEGER                     AS day_of_month,
        EXTRACT(MONTH FROM dt)::INTEGER                   AS month_number,
        TO_CHAR(dt, 'Month')                              AS month_name,
        EXTRACT(QUARTER FROM dt)::INTEGER                 AS calendar_quarter,
        EXTRACT(YEAR FROM dt)::INTEGER                    AS calendar_year,
        EXTRACT(DOW FROM dt) IN (0, 6)                    AS is_weekend,
        -- fiscal year starts July 1: July 2025 belongs to FY2026
        CASE WHEN EXTRACT(MONTH FROM dt) >= 7
             THEN EXTRACT(YEAR FROM dt) + 1
             ELSE EXTRACT(YEAR FROM dt) END::INTEGER      AS fiscal_year,
        -- fiscal quarter: Jul-Sep=1, Oct-Dec=2, Jan-Mar=3, Apr-Jun=4
        ((EXTRACT(MONTH FROM dt)::INTEGER + 5) % 12) / 3 + 1 AS fiscal_quarter,
        -- fiscal period: Jul=1 .. Jun=12
        ((EXTRACT(MONTH FROM dt)::INTEGER + 5) % 12) + 1     AS fiscal_period_number,
        (EXTRACT(MONTH FROM dt) = 6 AND EXTRACT(DAY FROM dt) = 30)
                                                          AS is_fiscal_year_end,
        EXTRACT(DOW FROM dt) NOT IN (0, 6)                AS is_business_day,
        EXTRACT(DAY FROM dt) = 1                          AS is_first_of_month,
        dt = (date_trunc('month', dt) + INTERVAL '1 month - 1 day')::DATE
                                                          AS is_last_of_month,
        FALSE                                             AS is_in_term,
        FALSE                                             AS is_registration_open
FROM    d;
```

The `is_in_term`, `is_registration_open`, and `term_code` columns are
left at default values; a second UPDATE pass joins `STVTERM` and the
registrar's term-window table to fill them. Holidays come from a small
seed table (`dim_date_holidays`) maintained by hand — usually
20–25 dates per year.

Wrap both passes in a Windmill flow with a single resource binding for
the warehouse PostgreSQL connection. Schedule it once a year, every
June, to extend the future range another year. See
[[C5_crontab_to_schedules]] in wiki #1 for the scheduling pattern.

## Verify against Banner

Two checks make the dimension trustworthy.

**Cross-check the academic attributes against `STVTERM`.** Pick three
real terms — last fall, current spring, next fall — and confirm:

```sql
-- Every date inside a term should have term_code = STVTERM's code
-- and is_in_term = TRUE.
SELECT  d.date_key, d.full_date, d.term_code, d.is_in_term,
        t.stvterm_code, t.stvterm_start_date, t.stvterm_end_date
FROM    dim_date d
JOIN    stvterm  t ON t.stvterm_code = d.term_code
WHERE   d.full_date BETWEEN t.stvterm_start_date
                        AND t.stvterm_end_date
  AND   (d.term_code <> t.stvterm_code OR d.is_in_term = FALSE)
LIMIT 10;
```

The query should return **zero rows**. Any hit is a gap between
`dim_date` and `STVTERM` — fix the seed before continuing.

**Cross-check fiscal year boundaries against a known FY-aware Argos
report.** Pick a payroll or budget report that prints fiscal-year
totals (most NBR_* and FOR_* reports do). Sum the same dollars from
`dim_date.fiscal_year = 2024` and confirm the totals match the Argos
output. They should agree to the cent. If they do not, either the FY
start date is wrong, or the Argos report has its own FY logic that
disagrees — find out which.

## Watch out

Five traps:

1. **The "today" trap.** Never reference `CURRENT_DATE` in `dim_date`
   itself. The dimension is built once and reused; if it contains a
   "today" flag, the flag is wrong every day after it is generated.
   Computing "is this row in the past?" is a query-time job, not a
   dimension-build job.
2. **Time zones.** `dim_date` is a *naive* date dimension — calendar
   dates only, no times, no timezone. If a future star needs
   timestamp-grain data (an event log), build a separate `dim_time`
   for the hour-of-day attributes. Mixing them here turns the
   dimension into a million-row monster for no analytic gain.
3. **The fiscal-year off-by-one.** July 2025 belongs to fiscal year
   2026, not 2025. Every college finance person
   knows this; every developer new to the college gets it wrong the
   first time. Encode it once, name the column `fiscal_year` clearly,
   and add a row-level test: `MIN(full_date)` for FY2026 should be
   `2025-07-01`, not `2026-01-01`. The wrong answer is silent; the
   right answer takes ten seconds to verify and saves a year of
   wrong reports.
4. **Holiday list maintenance.** The campus holiday list changes every
   year (new closures, calendar shifts). Add a calendar reminder for
   June to refresh `dim_date_holidays` for the next FY. A stale
   holiday flag makes `is_business_day` lie quietly for years.
5. **Monthly-fact date_key convention drift.** Every monthly fact in
   the warehouse uses **first-of-month** as its `date_key`. Document
   this once, in this article and in every fact-table comment.
   Inconsistency (some facts using end-of-month, some using first)
   breaks every cross-fact comparison.

## The one-sentence takeaway

Build the date dimension once, get it right, and every star afterward
points to it without effort.

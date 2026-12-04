---
slug: G2_declare_the_grain
track: G
track_name: "Building a college warehouse"
type: guide
order: 2
title: "Declare the Grain — One Row Equals One What?"
title_es: "Declarar el grano — una fila equivale a un qué"
difficulty: 2
tags: [warehouse, kimball, grain, position-budget, fact-table]
related: [G1_pick_a_process, G3_date_dimension, F2_facts_dimensions, F3_star_schema, B3_effective_max]
hook_en: "The grain is the single most consequential sentence you will write about your warehouse. Get it right and every dimension follows; get it wrong and every report lies in subtle ways for years."
hook_es: "El grano es la frase más consecuente que escribirás sobre tu warehouse. Si lo aciertas, cada dimensión cae sola; si lo erras, cada reporte mentirá de formas sutiles por años."
takeaway_en: "Declare the grain in one sentence — and let every dimension and measure follow from it."
takeaway_es: "Declara el grano en una frase — y deja que cada dimensión y cada medida se desprendan de ella."
figures:
  - id: candidates
    kind: svg
    beat: "build it"
    builder: g2_grain_candidates
    caption: "Five candidate grains for the Position-Budget fact, scored on row count and what each can answer."
  - id: dissected
    kind: svg
    beat: "build it"
    builder: g2_grain_dissected
    caption: "One row of fct_position_budget — its three grain keys, its two measures, and the dimensions that hang off it."
status: drafted
author: "Pedro Hernández"
created: 2026-05-25
---

## Goal

By the end of this step you will have:

- A **grain sentence** — one line that says what a single row of
  `fct_position_budget` represents. It will be specific enough that
  anyone who reads it can answer "could there be two rows for the
  same X?" without ambiguity.
- An **in-scope / out-of-scope list** — which Banner facts the grain
  can answer, and which it cannot.
- A **back-of-envelope row count** — so you know up front whether the
  fact is going to be 10 thousand rows or 10 million. (For
  our college's Position-Budget at the recommended grain: it is a small
  table by warehouse standards.)

You will not have written CREATE TABLE DDL. You will not have picked
surrogate-key types. You will have *declared the grain*, and that
sentence will be the contract every subsequent step is held to.

For our college, the grain this guide arrives at is:

> *One row in `fct_position_budget` = one (position, fund, month)
> combination.*

## Before you start

You should have:

- **Completed [[G1_pick_a_process]]** with sign-off — the process is
  Position-Budget, the audience is the Budget Office + CFO + deans,
  and the replace-list of Argos reports is documented.
- **Spent 30 minutes with a real `NBBPOSN` row open** in your SQL tool
  of choice. Pull a position by `posn_code` and look at its budget
  amount, its organization code, and how it's funded (which means
  joining to `GOVSDAV` and the FOAPAL machinery). Get a feel for the
  shape of the data before you try to model it.
- **A clear mental model of Position vs Job vs Employee.** Banner
  distinguishes them precisely: a `NBBPOSN` row is a *slot* ("Director
  of IT, position 100123"), a `NBRJOBS` row is a *job assignment* (a
  person assigned to that slot from a date), and `PWVEMPL` is the
  *person* who fills it. Confusing these three is the most common
  trip-up on this path — see [[A1_pidm]] and (when written)
  `A_position_job_employee` for the explicit walkthrough.

You do not need to know the warehouse DDL syntax yet. You do not need
to have picked an ETL tool. Those are downstream of the grain.

## Build it

Kimball's "Four-Step Dimensional Design Process" (chapter 2 of
*The Data Warehouse Toolkit*) is unambiguous about the order:

1. Pick the business process. *(done in G1.)*
2. **Declare the grain.** *(this step.)*
3. Identify the dimensions. *(G3 and G4.)*
4. Identify the facts. *(G5.)*

Steps 3 and 4 are *consequences* of step 2. Pick a different grain and
you get different dimensions and different facts — and the same
analytic question gets a different answer, or no answer at all. The
grain is the contract. Pick it carefully; pick it once.

For Position-Budget at our college, there are five obvious candidate
grains. Walk them in order from coarsest to finest:

{{figure:candidates}}

- **`position × month`** — one row per active position per month.
  Simple. Cannot answer "this position is 60% State, 40% Federal" —
  the fund split is invisible. Reject.
- **`position × fund × month`** — one row per active position per
  fund per month. Exposes the split. Monthly cadence matches the
  recurring budget question. Row count is tiny. *Recommended.*
- **`position × pay-period × fund`** — every 26 pay periods per year,
  per fund. Finer than monthly, matches payroll cadence. Useful, but
  the audience (Budget Office, CFO) thinks in months, not pay periods.
  Save for a second fact later if needed.
- **`position × day × fund`** — daily snapshot. 30× the row count of
  monthly. Cannot point at a single business question that needs daily
  resolution. Reject.
- **`position × employee × fund × month`** — adds the assigned
  employee to the grain. Doubles or triples the row count (turnover,
  splits) and creates ambiguity for *vacant* positions (no employee at
  all, but the position still has a budget). The employee belongs as a
  slowly-changing *attribute* of the position-month row, not as part
  of the grain. Reject — but pull employee in as a dimension reference
  in G4.

The winner is `position × fund × month`. The grain sentence:

> *One row in `fct_position_budget` = one combination of one position,
> one funding source (FOAPAL fund), and one month. The row carries the
> budgeted amount and the actual amount for that combination, plus
> dimension keys for the position, the fund, the month, the position's
> current employee (or "vacant"), and the position's current
> organization.*

That sentence is the contract. Print it out, put it on the wall, and
hold every subsequent decision to it.

{{figure:dissected}}

Row count, back of the envelope: our college has on the order of 600
active positions; the average position is split across roughly 1.4
funds; the warehouse will hold 60 months of history at launch. That is
`600 × 1.4 × 60 ≈ 50,000 rows`. A *very* small fact by warehouse
standards — which is good, because every analytic query will fly.

**What the grain CAN answer**, day one:
- Total budgeted dollars by organization, by fund, by month — any
  rollup along those three dimensions.
- Budget vs actual variance for any (position, fund, month) cut.
- Trend lines: organization X's payroll budget, last 24 months.
- "Who fills this position?" — via the employee dimension reference.

**What the grain CANNOT answer**, by design:
- Daily cash-flow questions (need pay-period grain, second fact).
- Per-deduction or per-earnings breakdowns (need a payroll-detail
  fact, future star).
- Course-section enrollment by funded position (cross-domain — a
  conformed-dimension question for [[G8_second_star]]).

The "cannot" list is just as important as the "can". Anything on it is
not a failure of this star — it is the boundary you agreed to. Future
stars cover what this one deliberately leaves out.

## Verify against Banner

The grain is verified two ways: numerically and sociologically. Both
matter.

**Numerically — does the data split the way you said it does?**
Pick three real positions across different funding patterns (one
single-fund, one 60/40 split, one with three or more funds). For each,
pull the FOAPAL detail straight from Banner:

```sql
-- Funding split for a single position in the current fiscal year,
-- straight from Banner. NBRPLBD keeps one set of lines per position per
-- fiscal year (no effective date); NBBFISC says which year today is in.
SELECT  l.nbrplbd_posn       AS position,
        l.nbrplbd_fisc_code  AS fiscal_year,
        l.nbrplbd_coas_code  AS chart,
        l.nbrplbd_fund_code  AS fund,
        l.nbrplbd_orgn_code  AS orgn,
        l.nbrplbd_acct_code  AS acct,
        l.nbrplbd_percent    AS pct,
        l.nbrplbd_budget     AS budgeted_amt
FROM    nbrplbd l
JOIN    nbbfisc f
        ON  f.nbbfisc_code = l.nbrplbd_fisc_code
        AND TRUNC(SYSDATE) BETWEEN f.nbbfisc_begin_date AND f.nbbfisc_end_date
WHERE   l.nbrplbd_posn = '100123'           -- your test position
  AND   l.nbrplbd_change_ind IS NULL
ORDER BY l.nbrplbd_fund_code
```

If position `100123` has three funding lines today, the warehouse will
have three rows for `(100123, this-month)` — one per fund. The sum of
`budgeted_amt` across those rows must equal the position's total
budget for the year, `NBRPTOT_BUDGET`, and the percents must add up to
100. (In one production estate, 669 of 674 positions add up to exactly
100 in the current year; look at the other five before you load.) If it does not, the grain is wrong, or the source is being
read wrong, or both. Stop and re-derive before continuing to G3.

**Sociologically — does the grain match how the audience thinks?**
Take the grain sentence to the Budget Office. Ask: *"When you say 'how
much is this position costing us,' is it one number, or is it a
breakdown by fund? When you say 'this month,' is that calendar month
or fiscal month?"* Their answers will either confirm the grain or send
you back to step 2. Better to find out now than after G5 ships.

## Watch out

Four traps:

1. **Grain creep.** "Let's just add employee to the grain — it's
   useful." That instinct is what produces facts that are 5× too big
   and ambiguous for vacant positions. The grain stays at
   `(position, fund, month)`; employee is a dimension *attribute* on
   the row (the current employee as of that month), not a grain
   component. The single best discipline for keeping the fact lean:
   if a candidate column varies *within* the declared grain, it
   belongs in a dimension; if it does not vary, it can be either.
2. **Fund explosion.** A few positions can be split across many
   small funds (grant-funded positions are the usual case). At one row per fund per month, those
   positions produce a fan-out you should size for. Pull a count of
   distinct funds per position from `NBRPLBD` before locking the
   grain; if there is a long tail, decide explicitly whether to keep
   all funds or to roll the tail into "Other" at ETL time. Decide
   *once*, document the decision, and stick to it.
3. **Position is not Job is not Employee.** Easy to confuse. The grain
   is on POSITION (the slot), not job (the assignment) and not
   employee (the person). A position with no current job — a vacant
   position — still gets a row, with the employee dimension reference
   set to the "vacant" sentinel. A position turned over mid-month
   produces *one* row for the month, with the *latest* employee in the
   employee dimension reference. Resist the urge to model the
   turnover; that goes in a future job-history fact.
4. **The month boundary.** A position that starts mid-month or ends
   mid-month gets one row for that month. Do not pro-rate. The budget
   question is "what was budgeted for this position-fund during month
   X?" — a single number. If the audience ever asks for daily
   pro-rated cost, you will know the second star you need to build.

## The one-sentence takeaway

Declare the grain in one sentence — and let every dimension and
measure follow from it.

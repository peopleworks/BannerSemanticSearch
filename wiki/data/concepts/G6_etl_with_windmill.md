---
slug: G6_etl_with_windmill
track: G
track_name: "Building a college warehouse"
type: guide
order: 6
title: "The ETL Flow — Wiring the Load into Windmill"
title_es: "El flujo ETL — cableando la carga en Windmill"
difficulty: 3
tags: [warehouse, etl, windmill, flow, schedule, watermark, retry, position-budget]
related: [G5_position_budget_fact, F5_etl_from_banner, F4_slowly_changing, G7_validate]
hook_en: "The fact table is built. The load query works. Now the harder question: how does it RUN every month, unattended, recoverable, monitored — at 02:00 while you are asleep? Windmill is the stage manager. The flow is the cue sheet. This step turns the load you wrote in G5 into a piece of infrastructure that just works."
hook_es: "La tabla de hechos está construida. La consulta de carga funciona. Ahora la pregunta más difícil: ¿cómo CORRE cada mes, desatendida, recuperable, monitoreada — a las 02:00 mientras duermes? Windmill es el director de escena. El flujo es la lista de cues. Este paso convierte la carga que escribiste en G5 en una pieza de infraestructura que simplemente funciona."
takeaway_en: "A Windmill flow is the choreography around your load SQL — the schedule that fires it, the secrets that connect it to Banner, the retries that recover it, and the watermarks that make it idempotent. Get the flow right once and the warehouse runs unattended for months."
takeaway_es: "Un flujo de Windmill es la coreografía alrededor de tu SQL de carga — el horario que lo dispara, los secrets que lo conectan a Banner, los retries que lo recuperan y los watermarks que lo hacen idempotente. Hazlo bien una vez y el warehouse corre desatendido por meses."
figures:
  - id: flow_anatomy
    kind: svg
    beat: "build it"
    builder: g6_flow_anatomy
    caption: "The six-step Position-Budget load flow as Windmill sees it — read watermarks, extract from Banner, transform with surrogate-key lookups, UPSERT into the fact, advance the watermark, notify on completion. Each step is its own Windmill script; the flow connects them."
  - id: full_flow
    kind: svg
    beat: "build it"
    builder: g6_full_flow
    caption: "The complete Position-Budget Windmill flow at full detail — six script steps with typed data flowing between them, the Banner Oracle and warehouse PostgreSQL resources bound, the retry/failure handler decoration, and the monthly schedule firing the whole orchestration at 02:00 on day 2 of each month. The YAML below is what this picture renders as."
  - id: schedule_pattern
    kind: svg
    beat: "verify against banner"
    builder: g6_schedule_pattern
    caption: "A year of monthly runs as the Windmill scheduler sees them — twelve scheduled fires, two retries after transient failures, one manual run for a backfill. The watermark advances only on successful completion."
status: drafted
author: "Pedro Hernández"
created: 2026-05-26
---

## Goal

By the end of this step you will have:

- A working **Windmill flow** named `load_fct_position_budget`
  that runs the G5 load end-to-end: read watermarks → extract
  from Banner → transform → UPSERT into the fact → advance
  watermarks → notify.
- A **monthly schedule** firing the flow on the 2nd of each
  month at 02:00 (after Banner's month-end close window).
- **Secrets** holding the Banner read-only credentials and the
  warehouse connection, separated from the flow code.
- A **retry policy** that handles transient Banner-session
  exhaustion automatically, plus an **on-failure handler** that
  pages on-call when retries exhaust.
- The ability to **trigger the flow manually** for backfills or
  emergency reloads, without changing the scheduled run.

The flow does not invent any new SQL — every query was already
written in [[G5_position_budget_fact]]. G6 wires it into the
infrastructure that runs it on schedule, recovers from failure,
and tells you when it finishes.

## Before you start

You should have:

- **[[G5_position_budget_fact]] complete** — the
  `fct_position_budget` table exists, the extract/transform/load
  SQL is tested in a manual run, and the `etl_watermark` table
  has rows for `NBBPOSN` and `NBRPLBD`.
- **Conceptual familiarity with ETL pipelines** — see
  [[F5_etl_from_banner]] for the extract/transform/load model
  and the watermark pattern.
- **A Windmill workspace** with admin access — you will need to
  create resources (database connections), variables/secrets
  (credentials), scripts, and a flow. If you have never touched
  Windmill, work through the *WindmillExplainer* wiki's
  introductory tracks first; this article assumes you know what
  a script and a flow are.
- **The Banner database account** with read-only permissions on
  `NBBPOSN`, `NBRPLBD`, `NBRBJOB`, `PWVEMPL`, `FTVORGN`,
  `GOVSDAV`, and the SPRIDEN/SGBSTDN ecosystem (per
  [[A4_schemas]] grants). The account should NOT have write
  privileges on Banner.
- **The warehouse database account** with write permissions on
  `fct_position_budget`, the `dim_*` tables, and
  `etl_watermark`.
- **A monitoring channel** — Slack webhook, email distribution,
  or PagerDuty integration — for the on-failure handler.

You do *not* need [[G7_validate]] complete yet (it is the next
step). You do not need any of G8/G9/G10 — those are future stars
and will get their own flows.

## Build it

A Windmill **flow** is a sequence of script steps connected by
data dependencies — the output of step N becomes input to step
N+1. Behind the flow sits a **schedule** that fires it on a
cron expression, **resources** that supply database
connections, and **secrets** that hold the credentials neither
the flow code nor the schedule should ever see.

The choreography analogy is exact. A stage manager running a
theatrical production has a cue sheet — an ordered list of
events: "Cue 1: house lights down. Cue 2: stage lights up on
position 4. Cue 3: actor enters from stage left. Cue 4:
spotlight follows actor to center." Each cue is a discrete
action, called in order, by the same stage manager, every
performance. When a cue fails — a sound effect doesn't fire, a
prop isn't where it should be — the stage manager has a backup
plan: skip the cue, recover, signal the next cue. The audience
sees a polished show; the stage manager sees the cue sheet.

The Windmill flow is the cue sheet. The scripts are the cues.
The audience is the analyst opening Power BI Monday morning
expecting fresh numbers. The stage manager is Windmill,
invisible, calling the cues at 02:00 every first weekday of
the month while everyone else is asleep.

{{figure:flow_anatomy}}

### Step 1 — Set up the resources

Before the flow can run, Windmill needs to know how to connect
to Banner and to the warehouse. Both connections are
**resources** — Windmill's typed wrappers around credentials
and connection strings.

Create two database resources:

- `banner_oracle_readonly` — Oracle connection to the Banner
  production database, account scoped to read-only on the
  source tables. The password lives in a Windmill **secret**,
  not in the resource definition; the resource references the
  secret by name.
- `warehouse_postgres_writer` — PostgreSQL (or your warehouse
  database) connection with write privileges on `dim_*`,
  `fct_*`, and `etl_watermark`. Same secret pattern.

The secrets/variables distinction matters — see the
*WindmillExplainer* wiki's article on variables vs secrets.
Anything you would not write on a sticky note (passwords, API
keys, database URLs containing credentials) goes in a secret.
Anything you would (schedule cron expressions, database
hostnames without credentials, slack channel names) goes in a
variable. Get this wrong and either you leak secrets to logs
or you cannot rotate credentials without re-deploying code.

### Step 2 — Write the script steps

Each of the six load steps from [[G5_position_budget_fact]]
becomes its own Windmill script. Scripts are small, single-
purpose, individually testable. The discipline: each script
takes typed inputs and returns typed outputs. The flow wires
the outputs of one script to the inputs of the next.

The six scripts:

1. **`read_watermarks`** — input: nothing. Output: the
   current watermark timestamps for `NBBPOSN` and `NBRPLBD`,
   plus the snapshot date for this run (computed from
   today's date — the month-end of the prior month).
2. **`extract_from_banner`** — input: the two watermarks
   and the snapshot date from step 1. Output: a staging
   table populated with the changed rows from
   `NBBPOSN × NBRPLBD`.
3. **`transform_resolve_keys`** — input: the staging table
   reference. Output: a second staging table with surrogate
   keys resolved against `dim_position`, `dim_fund`,
   `dim_date`, `dim_employee`, `dim_organization`.
4. **`load_fact`** — input: the transformed staging table.
   Output: row count loaded into `fct_position_budget`.
5. **`advance_watermarks`** — input: the maximum
   `activity_date` from the extracted batch (passed down
   from step 2). Output: the new watermark values written
   to `etl_watermark`.
6. **`notify_completion`** — input: the row count from
   step 4, the new watermark values from step 5. Output:
   nothing (sends a Slack message and returns).

Each script is small — typically 20-60 lines. The full SQL for
steps 2, 3, and 4 lives in [[G5_position_budget_fact]]; the
script just wraps the SQL in the Windmill script signature.

For example, the `load_fact` script (Python or PL/SQL —
Windmill supports both):

```python
# load_fact — wraps the UPSERT from G5 in a Windmill script.
# Returns the count of rows loaded for downstream steps and
# for the completion notification.
import psycopg2

def main(transform_staging_table: str,
         warehouse_pg: dict) -> dict:
    conn = psycopg2.connect(**warehouse_pg)
    with conn, conn.cursor() as cur:
        cur.execute(f"""
            INSERT INTO fct_position_budget (
                position_key, fund_key, date_key,
                employee_key, org_key,
                budgeted_amt, actual_amt, source_loaded_at)
            SELECT position_key, fund_key, date_key,
                   COALESCE(employee_key, -1), org_key,
                   budgeted_amt, actual_amt, source_loaded_at
            FROM   {transform_staging_table}
            ON CONFLICT (position_key, fund_key, date_key)
              DO UPDATE
              SET employee_key = EXCLUDED.employee_key,
                  org_key      = EXCLUDED.org_key,
                  budgeted_amt = EXCLUDED.budgeted_amt,
                  actual_amt   = EXCLUDED.actual_amt,
                  source_loaded_at = EXCLUDED.source_loaded_at;
        """)
        rows_loaded = cur.rowcount
    conn.close()
    return {"rows_loaded": rows_loaded}
```

The script does ONE thing — execute the UPSERT — and reports
the row count. It does not own the schedule, the retry policy,
the credentials, or the dependencies on other steps. Those
live in the flow definition and the resource configuration.

Here are the other five scripts in the same shape — each tight,
each typed, each focused on a single responsibility.

**`read_watermarks`** — opens the flow, reads the watermark
state and computes the snapshot date for this run:

```python
# read_watermarks - the flow's first step. No inputs (the schedule
# fires it), produces the values every downstream step needs.
import psycopg2
from datetime import date
from calendar import monthrange

def main(warehouse_pg: dict) -> dict:
    # snapshot date = last day of the PRIOR month
    today = date.today()
    y, m = (today.year, today.month - 1) if today.month > 1 \
           else (today.year - 1, 12)
    snapshot_date = date(y, m, monthrange(y, m)[1])

    conn = psycopg2.connect(**warehouse_pg)
    with conn, conn.cursor() as cur:
        cur.execute("""
            SELECT source_table, last_loaded_at
            FROM   etl_watermark
            WHERE  source_table IN ('NBBPOSN', 'NBRPLBD')
        """)
        wm = {row[0]: row[1].isoformat() for row in cur.fetchall()}
    conn.close()

    return {
        "snapshot_date":       snapshot_date.isoformat(),
        "watermark_nbbposn":   wm.get('NBBPOSN', '1900-01-01'),
        "watermark_nbrplbd":   wm.get('NBRPLBD', '1900-01-01'),
    }
```

**`extract_from_banner`** — reads Banner with the watermarks,
writes a staging table the next step will transform:

```python
# extract_from_banner - read-only against Banner, writes to staging.
# Returns the staging table name + the max activity_date seen
# (needed for advancing the watermark in step 5).
import cx_Oracle, psycopg2

def main(watermark_nbbposn: str, watermark_nbrplbd: str,
         snapshot_date: str,
         banner_oracle: dict, warehouse_pg: dict) -> dict:
    staging = f"staging_pb_extract_{snapshot_date.replace('-', '')}"

    bcon = cx_Oracle.connect(**banner_oracle)
    pcon = psycopg2.connect(**warehouse_pg)
    max_activity = None
    with bcon.cursor() as bcur, pcon, pcon.cursor() as pcur:
        pcur.execute(f"DROP TABLE IF EXISTS {staging}; "
                     f"CREATE TABLE {staging} (LIKE staging_pb_template "
                     f"INCLUDING ALL);")
        bcur.execute("""
            SELECT pld.nbrplbd_posn, pld.nbrplbd_fisc_code,
                   pld.nbrplbd_fund_code, pld.nbrplbd_orgn_code,
                   pld.nbrplbd_percent,
                   GREATEST(pld.nbrplbd_activity_date,
                            tot.nbrptot_activity_date),
                   pld.nbrplbd_budget, tot.nbrptot_status
            FROM   nbrplbd pld
            JOIN   nbbfisc fy  ON fy.nbbfisc_code = pld.nbrplbd_fisc_code
                              AND TO_DATE(:snap, 'YYYY-MM-DD')
                                  BETWEEN fy.nbbfisc_begin_date
                                      AND fy.nbbfisc_end_date
            JOIN   nbrptot tot ON tot.nbrptot_posn      = pld.nbrplbd_posn
                              AND tot.nbrptot_fisc_code = pld.nbrplbd_fisc_code
            JOIN   nbbposn pos ON pos.nbbposn_posn = pld.nbrplbd_posn
            WHERE  pld.nbrplbd_change_ind IS NULL
              AND (pld.nbrplbd_activity_date > TO_DATE(:wm1, 'YYYY-MM-DD')
               OR  tot.nbrptot_activity_date > TO_DATE(:wm1, 'YYYY-MM-DD')  -- NBRPTOT shares the NBRPLBD watermark
               OR  pos.nbbposn_activity_date > TO_DATE(:wm2, 'YYYY-MM-DD'))
        """, snap=snapshot_date, wm1=watermark_nbrplbd, wm2=watermark_nbbposn)
        for row in bcur:
            pcur.execute(f"INSERT INTO {staging} VALUES (%s, ...)", row)
            if max_activity is None or row[5] > max_activity:
                max_activity = row[5]
    bcon.close(); pcon.close()

    return {
        "staging_table":  staging,
        "max_activity":   max_activity.isoformat() if max_activity else None,
        "snapshot_date":  snapshot_date,
    }
```

**`transform_resolve_keys`** — looks up surrogate keys against
each conformed dimension, writes a second staging table ready
for the load:

```python
# transform_resolve_keys - SCD-aware lookups, produces fact-shaped staging.
import psycopg2

def main(staging_table: str, snapshot_date: str,
         warehouse_pg: dict) -> dict:
    transformed = f"{staging_table}_transformed"
    conn = psycopg2.connect(**warehouse_pg)
    with conn, conn.cursor() as cur:
        cur.execute(f"""
            DROP TABLE IF EXISTS {transformed};
            CREATE TABLE {transformed} AS
            SELECT  dp.position_key, df.fund_key, dd.date_key,
                    COALESCE(de.employee_key, -1)   AS employee_key,
                    do_.org_key,
                    ROUND(s.nbrplbd_budget / 12.0, 2) AS budgeted_amt,
                    0.00                              AS actual_amt,
                    CURRENT_TIMESTAMP                 AS source_loaded_at
            FROM    {staging_table} s
            JOIN    dim_position    dp ON dp.position_code = s.nbrplbd_posn
                                       AND dp.effective_start_date <= %s
                                       AND (dp.effective_end_date >= %s
                                            OR dp.effective_end_date IS NULL)
            JOIN    dim_fund        df ON df.fund_code = s.nbrplbd_fund_code
            JOIN    dim_organization do_ ON do_.org_code = s.nbrplbd_orgn_code
            JOIN    dim_date        dd ON dd.full_date = %s
            LEFT JOIN dim_employee  de ON de.position_code = s.nbrplbd_posn
                                       AND de.effective_start_date <= %s
                                       AND (de.effective_end_date >= %s
                                            OR de.effective_end_date IS NULL);
        """, (snapshot_date,) * 5)
    conn.close()
    return {"transformed_table": transformed}
```

**`advance_watermarks`** — only runs after `load_fact` commits;
moves the watermark forward so the next run picks up where this
one left off:

```python
# advance_watermarks - the last fact-side step. Pure UPDATE.
import psycopg2

def main(max_activity: str, warehouse_pg: dict) -> dict:
    if max_activity is None:
        return {"advanced": False, "reason": "no rows in batch"}
    conn = psycopg2.connect(**warehouse_pg)
    with conn, conn.cursor() as cur:
        cur.execute("""
            UPDATE etl_watermark
            SET    last_loaded_at = GREATEST(last_loaded_at, %s::timestamp)
            WHERE  source_table IN ('NBBPOSN', 'NBRPLBD')
        """, (max_activity,))
    conn.close()
    return {"advanced": True, "new_watermark": max_activity}
```

**`notify_completion`** — parallel to the watermark step, posts
a status to Slack so the team sees the result without polling:

```python
# notify_completion - the operator-facing summary. Idempotent by
# including the flow run ID in the message to enable dedupe.
import requests, os

def main(rows_loaded: int, new_watermark: str,
         flow_run_id: str, slack_webhook: str) -> dict:
    text = (f":bar_chart: *Position-Budget load complete*\n"
            f"> {rows_loaded:,} rows upserted\n"
            f"> watermark advanced to `{new_watermark}`\n"
            f"> run: `{flow_run_id}`")
    r = requests.post(slack_webhook, json={"text": text}, timeout=10)
    return {"notified": r.ok, "status": r.status_code}
```

Six scripts total. Each is tight, typed, individually testable
in the Windmill UI's "Run preview" pane. The flow YAML in the
next step wires them together.

### Step 3 — The complete OpenFlow YAML

Windmill flows can be defined visually (drag and drop in the
designer) AND exported as OpenFlow YAML — a portable, version-
controllable representation. The YAML for the full
Position-Budget load looks like this:

{{figure:full_flow}}

```yaml
# flows/load_fct_position_budget.flow.yaml
summary: Load fct_position_budget (monthly periodic snapshot)
description: |
  Monthly load of the Position-Budget warehouse fact from
  Banner NBBPOSN x NBRPLBD. Idempotent (UPSERT); recoverable
  (watermark advances only on commit).
schedule:
  cron: "0 2 2 * *"           # 02:00 on the 2nd of each month
  timezone: America/New_York   # your campus time zone
  catch_up: false
value:
  modules:
    - id: a
      summary: Read watermarks
      value:
        type: rawscript
        language: python3
        input_transforms:
          warehouse_pg:
            type: javascript
            expr: "resource('f/banner_dw/warehouse_postgres_writer')"
        content_path: f/banner_dw/read_watermarks.py

    - id: b
      summary: Extract from Banner
      value:
        type: rawscript
        language: python3
        input_transforms:
          watermark_nbbposn:
            type: javascript
            expr: results.a.watermark_nbbposn
          watermark_nbrplbd:
            type: javascript
            expr: results.a.watermark_nbrplbd
          snapshot_date:
            type: javascript
            expr: results.a.snapshot_date
          banner_oracle:
            type: javascript
            expr: "resource('f/banner_dw/banner_oracle_readonly')"
          warehouse_pg:
            type: javascript
            expr: "resource('f/banner_dw/warehouse_postgres_writer')"
        content_path: f/banner_dw/extract_from_banner.py
      retry:
        constant:
          attempts: 3
          seconds: 60

    - id: c
      summary: Transform - resolve surrogate keys
      value:
        type: rawscript
        language: python3
        input_transforms:
          staging_table:
            type: javascript
            expr: results.b.staging_table
          snapshot_date:
            type: javascript
            expr: results.b.snapshot_date
          warehouse_pg:
            type: javascript
            expr: "resource('f/banner_dw/warehouse_postgres_writer')"
        content_path: f/banner_dw/transform_resolve_keys.py

    - id: d
      summary: Load fact (UPSERT)
      value:
        type: rawscript
        language: python3
        input_transforms:
          transform_staging_table:
            type: javascript
            expr: results.c.transformed_table
          warehouse_pg:
            type: javascript
            expr: "resource('f/banner_dw/warehouse_postgres_writer')"
        content_path: f/banner_dw/load_fact.py

    - id: parallel_e_f
      summary: Watermark advance and notification (parallel)
      value:
        type: branchall
        parallel: true
        branches:
          - summary: Advance watermarks
            modules:
              - id: e
                value:
                  type: rawscript
                  language: python3
                  input_transforms:
                    max_activity:
                      type: javascript
                      expr: results.b.max_activity
                    warehouse_pg:
                      type: javascript
                      expr: "resource('f/banner_dw/warehouse_postgres_writer')"
                  content_path: f/banner_dw/advance_watermarks.py
          - summary: Notify completion
            modules:
              - id: f
                value:
                  type: rawscript
                  language: python3
                  input_transforms:
                    rows_loaded:
                      type: javascript
                      expr: results.d.rows_loaded
                    new_watermark:
                      type: javascript
                      expr: results.b.max_activity
                    flow_run_id:
                      type: javascript
                      expr: flow_input.iam.flow_id
                    slack_webhook:
                      type: javascript
                      expr: "variable('f/banner_dw/slack_etl_alerts')"
                  content_path: f/banner_dw/notify_completion.py

  failure_module:
    summary: On-failure handler
    value:
      type: rawscript
      language: python3
      input_transforms:
        flow_run_id:
          type: javascript
          expr: flow_input.iam.flow_id
        failed_module:
          type: javascript
          expr: flow_input.iam.previous_id
        slack_webhook:
          type: javascript
          expr: "variable('f/banner_dw/slack_oncall_pager')"
      content_path: f/banner_dw/notify_failure.py
```

Six modules (`a` through `f`), wired sequentially with one
parallel branch at the end, a retry policy on the
Banner-extract step (the most failure-prone), and a
`failure_module` that pages on-call if the flow exhausts its
retries. The YAML is version-controlled alongside the script
files — every change to the flow is a commit, reviewable like
any other code.

### Step 4 — Wire the scripts into a flow visually

The flow is the ordered composition. In Windmill's flow
designer, drag the six scripts onto the canvas and connect
their outputs to the next step's inputs. The shape:

```
read_watermarks
    ↓ (passes watermarks + snapshot_date)
extract_from_banner
    ↓ (passes staging_table_name)
transform_resolve_keys
    ↓ (passes transformed_staging_name)
load_fact
    ↓ (passes rows_loaded)
advance_watermarks      [parallel branch]
    ↓ (passes new_watermarks)         ↓
                       notify_completion
```

Step 5 and step 6 can run in parallel after step 4, since
they have no dependency on each other — the watermark
advance and the notification are independent. Windmill's
flow designer makes parallel branches explicit (see the
*WindmillExplainer* wiki's *Parallel Steps* article).

The **flow itself** wraps every step in a single database
transaction by enabling the flow's transactional setting — if
ANY step fails, the entire flow rolls back, the warehouse is
unchanged, the watermark does not advance, and the next run
will reprocess the same window.

### Step 5 — Set the schedule

Create a Windmill **schedule** that fires
`load_fct_position_budget` on the 2nd of every month at 02:00:

```
0 2 2 * *
```

Cron format: minute=0, hour=2, day=2, month=any, day-of-week=any.
2 AM on the 2nd of each month gives Banner's month-end close
process a full day to settle before the warehouse pulls.

The schedule should also have:

- **Time zone** explicitly set to your campus zone, e.g. `America/New_York` (or your
  warehouse's TZ) — see [[F5_etl_from_banner]] gotcha #5 on
  why time-zone clarity matters.
- **Catch-up disabled** — if the Windmill instance was down
  on the 2nd, do NOT auto-fire on the 3rd. A skipped monthly
  load is a thing the on-call should know about and trigger
  manually, not something the scheduler should silently
  recover from.

### Step 6 — Configure retries and the failure handler

Transient failures are normal at 02:00 — Banner session pool
exhaustion, network blips, a temporary lock on a source row.
Configure the flow's retry policy:

- **Retry up to 3 times**, with exponential backoff (1 min,
  5 min, 15 min). Most transient issues resolve within an
  hour; persistent ones need a human.
- **On final failure**, fire the on-failure handler — a
  separate Windmill script that posts to Slack and pages the
  on-call. The handler should include the flow run ID, the
  failed step name, and the last successful watermark so the
  on-call has the context to triage.

See the *WindmillExplainer* wiki's *Retry & Failure* article
for the deeper recipes — the article explains why exponential
backoff beats fixed-interval, and when to use circuit
breakers instead.

### Step 7 — Test, then enable

Before flipping the schedule on:

1. **Run the flow manually** from the Windmill UI. Confirm
   each step's output matches expectations.
2. **Force a retry** by killing a Banner connection mid-load.
   The retry policy should kick in; the flow should recover
   and complete.
3. **Force a failure** by revoking the warehouse write grant
   temporarily. The on-failure handler should fire; the
   Slack message should arrive; the watermark should NOT
   advance.
4. **Restore the grant**, manually fire the flow again. The
   load should succeed and the watermark should advance.

Only after all four manual tests pass should you enable the
monthly schedule. The first scheduled run is then a non-event
— you have already proven the flow handles success, retry,
and failure cleanly.

## Verify against Banner

A successful flow run produces three observable signals.
Check all three after the first scheduled fire.

**1. The fact table grew by the expected row count.** For a
typical month with ~600 active positions × ~5 funds = ~3,000
new rows (plus any rows updated from prior months):

```sql
-- Rows added or updated by the most recent flow run.
SELECT COUNT(*)
FROM   fct_position_budget
WHERE  source_loaded_at >= CURRENT_TIMESTAMP - INTERVAL '1 day';
```

**2. The watermark advanced exactly to the batch's max activity
date.** If the watermark did not move, the run silently failed
to commit, OR the on-failure handler ran but the developer
missed the alert:

```sql
SELECT source_table, last_loaded_at
FROM   etl_watermark
WHERE  source_table IN ('NBBPOSN', 'NBRPLBD');
```

**3. The completion notification arrived on the monitoring
channel.** No notification = the notification step failed,
which is itself a problem (the team is now flying blind on
load status). Investigate immediately.

{{figure:schedule_pattern}}

Track the run history over the first three months. Successful
runs produce: completion notification → watermark advance →
fact table grew. Failed runs produce: on-failure handler fires
→ Slack alert → watermark unchanged → next scheduled run picks
up the same window. The pattern is observable from the
warehouse side without ever opening the Windmill UI.

## Watch out

Five gotchas that show up in production Windmill loads:

1. **Credentials in code, not in scripts.** A common rookie
   error: hard-coding a database password into the script for
   "quick testing." The password gets committed to Windmill's
   git mirror, gets indexed by every code-search tool, and
   becomes a credential rotation emergency three months later
   when somebody notices. Use Windmill secrets from day one.
   The *WindmillExplainer* wiki's *Variables vs Secrets*
   article is mandatory reading before any production flow.

2. **The schedule's time zone vs the database's time zone.**
   `0 2 * * *` is "2 AM in the Windmill instance's local time
   zone" by default. If Windmill runs in UTC and the
   warehouse runs in `America/New_York`, "2 AM" fires 4-5 hours
   off from what the operator expected — sometimes during
   Banner's business-day load window, defeating the
   off-hours intent. Pin the schedule's TZ explicitly.

3. **Retries without idempotency are dangerous.** The flow's
   load step uses UPSERT (see [[G5_position_budget_fact]]),
   which is idempotent. The watermark advance is also
   idempotent (writing the same value twice is a no-op). But
   the notification step is NOT idempotent — running it three
   times sends three Slack messages, and the on-call gets
   spammed. Either make the notification idempotent (dedupe by
   flow run ID) or place it OUTSIDE the retry boundary.

4. **The "catch-up on missed runs" setting is a footgun.**
   Many schedulers offer a "catch up missed runs" option —
   if the scheduler was down for three days, fire the missed
   runs in sequence. For a monthly load, this means firing
   three loads back-to-back when the system comes back up.
   The first two will operate on overlapping windows and
   either fail (if non-idempotent) or do redundant work (if
   idempotent). Disable catch-up. Let the on-call decide
   whether to manually fire missed runs.

5. **The on-failure handler must itself never fail.** If the
   Slack webhook is down when the load fails, the handler
   errors and the operator gets NO signal at all — silent
   failure on top of silent failure. The handler should have
   a fallback (email if Slack fails; log to a known table if
   email fails) and should be tested separately from the
   main flow. A failing failure handler is the worst possible
   state for an on-call rotation.

## The one-sentence takeaway

A Windmill flow is the choreography around your load SQL — the
schedule that fires it, the secrets that connect it to Banner,
the retries that recover it, and the watermarks that make it
idempotent. Get the flow right once and the warehouse runs
unattended for months.

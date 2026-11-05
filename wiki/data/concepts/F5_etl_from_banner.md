---
slug: F5_etl_from_banner
track: F
track_name: "From Banner to a warehouse"
title: "ETL from Banner — Moving Data on a Schedule, with Windmill"
title_es: "ETL desde Banner — moviendo datos en horario, con Windmill"
difficulty: 2
tags: [warehouse, etl, windmill, schedule, idempotency, watermarks]
related: [F1_why_a_warehouse, F4_slowly_changing, G4_position_dimension, G6_etl_with_windmill]
hook_en: "A warehouse that is not fed fresh data every night is not a warehouse. It is a museum. The difference between the two is a scheduled, repeatable, monitored ETL pipeline — and that pipeline is the only part of the system Banner users ever actually feel."
hook_es: "Un warehouse que no recibe datos frescos cada noche no es un warehouse. Es un museo. La diferencia entre ambos es un pipeline ETL programado, repetible y monitoreado — y ese pipeline es la única parte del sistema que los usuarios de Banner realmente sienten."
takeaway_en: "ETL is the freight train that moves data from Banner to the warehouse every night. The schedule is the contract. The watermark is the odometer. Idempotency is the undo button."
takeaway_es: "ETL es el tren de carga que mueve datos desde Banner al warehouse cada noche. El horario es el contrato. El watermark es el odómetro. La idempotencia es el botón de deshacer."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A freight train at a small industrial station at 02:00, loading cargo under amber sodium lamps for the warehouse terminal. The schedule noticeboard is visible on the platform. Scheduled, repeatable, industrial-scale data movement."
    scene: >-
      A long freight train sits at a small, quiet industrial station deep in
      the night, lit by pools of amber sodium lamps on the platform. Cargo
      cars are being loaded from a modest brick warehouse with "BANNER" in
      faded letters above the loading dock. The sky is deep navy, nearly
      black. A schedule noticeboard hangs on the platform — "DEPARTURES: 02:00
      NIGHTLY" in bold lettering, with a checkmark beside last night's run.
      Coral signal lights glow faintly along the track. The scene is shot
      from track level looking down the length of the train — the perspective
      draws your eye toward the vanishing point where the rails converge. No
      people. The mood is quiet, purposeful, industrial — a 02:00 freight yard
      that runs the same route every night while the world sleeps. Conveys:
      this is infrastructure, not magic. Data moves on rails, on a schedule.
  - id: pipeline
    kind: svg
    beat: "what it really is"
    builder: f5_etl_pipeline
    caption: "The ETL pipeline in three stages: Extract from Banner with a watermark, Transform in staging (resolve surrogate keys, handle SCD Type 2), Load to warehouse with an UPSERT. On success, the watermark advances; on failure, it does not."
  - id: schedule
    kind: svg
    beat: "see it — the diagram"
    builder: f5_schedule
    caption: "A seven-day timeline of nightly runs. Six successes, one failure and retry. The watermark only advances on success — the failed night's window is reprocessed by the retry, and zero rows are lost."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

A warehouse that is not fed fresh data every night is not a warehouse. It is a
museum — the exhibits are accurate, frozen in time, and increasingly irrelevant
with each passing day. The difference between the two is a scheduled,
repeatable, monitored ETL pipeline, and that pipeline is the only part of the
system Banner users ever actually feel. When the budget report runs Monday
morning and the numbers look stale, nobody opens `dim_position` to check the
SCD logic. They ask: did the load run last night? ETL is the part of the
warehouse that touches production Banner, the part that can fail silently, and
the part that, when it works, nobody notices. That invisibility is the highest
compliment an ETL can receive.

## The everyday analogy

Every night at 02:00, a freight train departs its home terminal on a fixed
route. Its schedule is published and immutable — the railroad does not decide
each evening whether to run; it always runs. The train stops at a series of
Banner stations: `NBBPOSN`, `NBRPLBD`, `SPRIDEN`, `FTVORGN`, `GOVSDAV`. At
each station it loads the cargo that has accumulated since its last visit —
new positions created, titles changed, budget lines frozen, employees hired.
It does not load the whole station. It loads only what is new.

{{figure:hero}}

At each station the train consults a small logbook bolted to the platform:
the **watermark** — a timestamp recording when the train last stopped here
successfully. "Last pickup from `NBBPOSN`: 2024-09-14 02:00," the logbook
says. The train only loads rows with an `activity_date` later than that
timestamp. When the loading is complete and verified, the conductor updates
the logbook with the new watermark and the train moves to the next station.

Between the stations and the warehouse terminal sits a **staging yard** — a
set of holding tracks where the cargo is inspected, reformatted into
warehouse-shape, and only released to the terminal once every car is clean. If
a single car fails inspection — a row with a fund code that does not exist, a
position that references a deleted org — the whole consist holds at staging.
The train retries the load (the **retry policy**) and either recovers
automatically or pages the conductor (the **monitoring**).

The train is **idempotent**: if last night's run failed halfway through and
the dispatcher orders a rerun, the warehouse already knows which cargo it
received. Running the same load twice does not duplicate the shipment — the
warehouse terminal checks for duplicates and replaces or skips them. Running
three times is the same as running once correctly. Without idempotency, every
retry is a cleanup emergency and every operator is afraid of the "run" button.

The pieces map cleanly: the freight train is the ETL flow, a **Windmill**
script. The schedule is the crontab expression that fires the flow. The
stations are the source Banner tables. The cargo is the rows being moved —
facts and dimension changes. The staging yard is the staging schema where
transforms run before the warehouse is touched. The watermark is the
`etl_watermark` table — one row per source, recording where the last
successful load stopped. The conductor is the on-call alert.

## What it really is

ETL is three operations chained together and wrapped in a schedule:

**Extract.** A read-only `SELECT` against Banner's Oracle database. The query
is parameterized by a watermark — the highest `activity_date` or audit column
value seen in the last successful run. Banner tables carry `_activity_date`
columns (`NBBPOSN_ACTIVITY_DATE`, `SPRIDEN_ACTIVITY_DATE`) that Banner's own
forms update whenever a row changes; these are the natural anchor points for
the extract watermark. The extract never writes to Banner. Banner does not
know it is being read.

**Transform.** The raw Banner rows are reshaped into dimensional form inside
the staging schema. For each source row, the transform resolves surrogate keys
— it looks up the existing `dim_position` to find the `position_key` for the
current version, or if the attributes changed, executes the SCD Type 2
retire-and-insert pattern from [[F4_slowly_changing]]. NULL foreign keys in
the source are mapped to the dimension's sentinel "Unknown" row (key = -1).
The transform is pure SQL, run inside the warehouse — no external tools, no
file transfers, no Python required.

**Load.** The transformed rows are inserted into the fact table or upserted
into dimensions. For facts, the load uses an UPSERT (`INSERT ... ON CONFLICT`)
keyed on the composite natural grain — `(position_key, fund_key, date_key)`
for Position-Budget. For dimensions, Type 2 changes create new rows; Type 1
corrections update in place. The entire load for a batch runs inside a single
database transaction. If any row fails, the transaction rolls back and the
warehouse is unchanged.

{{figure:pipeline}}

**Schedule.** The whole pipeline fires on a crontab. Most ETL runs nightly
between 02:00 and 04:00 — Banner's quietest window, and early enough that the
warehouse is ready when the first Argos report fires at 06:30. Some loads run
more often: during open enrollment, registration fact loads might fire every
hour. The schedule lives in Windmill, not in Banner — Banner has no awareness
that it is being extracted. Windmill also holds the Banner connection
credentials, stored as secrets (see the *Variables vs Secrets* article in the
WindmillExplainer wiki for the pattern), so no password appears in the ETL
code.

**Watermark.** After a successful load, one row in `etl_watermark` is updated:

```sql
UPDATE etl_watermark
SET    last_loaded_at = :max_activity_date_in_batch
WHERE  source_table = 'NBBPOSN';
```

If the load fails — the transaction does not commit, the watermark does not
advance, and the next run reprocesses the same window. No data is lost. The
watermark is the ETL's memory.

**Idempotency.** The UPSERT pattern on facts, combined with the transaction
wrapper, guarantees that running the same load twice produces the same
warehouse state. A retry is safe. An emergency re-run is safe. The operator
does not need to manually delete rows before retrying. The ETL earns its own
trust.

## See it — the diagram

A week of nightly runs tells the whole story in one picture.

{{figure:schedule}}

Monday through Thursday, the train runs at 02:00, extracts new rows from each
station, transforms them in staging, loads them into the warehouse, advances
the watermark, and completes. Friday night the `GOVSDAV` extract fails — the
Banner session pool was exhausted — and the transaction rolls back. The
watermark does not advance. Saturday night's run picks up Friday's unprocessed
window plus Saturday's new rows, processes them together, and succeeds. Zero
rows are lost, zero rows are duplicated. The operator was paged Friday night
but the retry resolved itself. The warehouse opened Monday morning complete.

## Show me the code

Here is the Position-Budget ETL — the same through-line as F2, F3, and F4. A
row means one position, one fund, one month of budget and actual dollars.

**Step 1 — Extract from Banner.** Pull `NBBPOSN` rows changed since the
watermark. Banner's `NBBPOSN_ACTIVITY_DATE` is the anchor:

```sql
-- Extract: pull position changes since last successful run.
SELECT nbbposn_posn, nbbposn_title, nbbposn_pcls_code,
       nbbposn_status, nbbposn_activity_date
FROM   banner.nbbposn
WHERE  nbbposn_activity_date > :watermark_position
ORDER BY nbbposn_activity_date;
```

**Step 2 — Transform.** For each extracted row, resolve the surrogate
`position_key`. If the title, status, or class code changed from the current
`dim_position` version, execute the Type 2 retire-and-insert from
[[F4_slowly_changing]]. If nothing changed, reuse the existing key. This is
the step that makes the warehouse query simple.

**Step 3 — Load the fact with an UPSERT.** The natural grain is
`(position_key, fund_key, date_key)`. An UPSERT guarantees that reprocessing
the same window does not duplicate rows:

```sql
-- Load: UPSERT into the fact — idempotent by design.
INSERT INTO fct_position_budget (position_key, fund_key, date_key,
                                  budgeted_amt, actual_amt)
VALUES (:pk, :fk, :dk, :budget, :actual)
ON CONFLICT (position_key, fund_key, date_key) DO UPDATE
SET budgeted_amt = EXCLUDED.budgeted_amt,
    actual_amt   = EXCLUDED.actual_amt;
```

**Step 4 — Advance the watermark.** Only runs if the transaction commits:

```sql
UPDATE etl_watermark
SET    last_loaded_at = :max_activity_date_in_batch
WHERE  source_table = 'NBBPOSN';
```

Four SQL statements, wrapped in a transaction, fired by a Windmill schedule at
02:00. That is the whole ETL. The complexity is not in the code — it is in the
discipline: idempotent load, transactional boundary, watermark guard, retry
policy. Get those four right and the pipeline runs unattended for months.

## Where intuition fails

Five gotchas that separate ETL you trust from ETL you babysit:

1. **Banner's `activity_date` is not a wall clock.** Banner application code
   sets `_ACTIVITY_DATE` to `SYSDATE` in most cases, but batch corrections,
   back-dated entries, and HR late filings can set it to any date — including
   dates weeks in the past. If your extract uses `activity_date > watermark`
   and the watermark has already advanced past that back-dated value, the row
   is silently dropped. Mitigate by combining `activity_date` with a separate
   `_audit_timestamp` if available, or by widening the extract window to
   include a safety margin on every run.

2. **Schema drift breaks the extract.** An Ellucian patch adds a column to
   `NBBPOSN`, or renames one, and your `SELECT *` extract breaks because the
   downstream transform references a column that no longer exists — or worse,
   silently shifts ordinal positions. Always enumerate every column in the
   extract `SELECT`. Never use `SELECT *` against a source you do not control.
   Treat the Banner schema as a contract that changes on Ellucian's schedule.

3. **The initial load is a separate operation.** On day one there is no
   watermark, so the "incremental" extracts everything — potentially millions
   of rows, hours of runtime, and Banner session contention during business
   hours. Do the initial load as a separate, one-time Windmill flow, scheduled
   for a weekend window, with a full-table extract. Enable the incremental
   watermark flow only after the initial load confirms clean.

4. **Retries without idempotency double the data.** A Windmill flow configured
   to retry on failure (see the *Retry & Failure* article in the
   WindmillExplainer wiki) will blindly re-execute the load. If the load is a plain `INSERT` with no conflict detection, every
   retry inserts another copy of the batch. Either make every load an UPSERT
   or wrap the batch in a transaction with a pre-check that deletes the
   window's rows before reinserting. The operator should be able to press
   "retry" without fear.

5. **Time zones corrupt watermarks.** Banner's Oracle instance runs in
   the campus time zone (for example `America/New_York`). Your warehouse PostgreSQL may run in UTC. If the ETL
   watermark stores `last_loaded_at` in one time zone and the extract `WHERE`
   compares it against `activity_date` in another, the one-hour offset between
   them silently drops or duplicates exactly one hour of data per run. Pin
   every timestamp in the ETL layer — watermarks, extract comparisons,
   fact `date_key` conversions — to UTC. Convert at the edge.

## The one-sentence takeaway

ETL is the freight train that moves data from Banner to the warehouse every
night. The schedule is the contract. The watermark is the odometer.
Idempotency is the undo button. Get those three right, and the pipeline runs
unattended for months.

---
slug: F4_slowly_changing
track: F
track_name: "From Banner to a warehouse"
title: "Slowly Changing Dimensions — Keeping History When Attributes Change"
title_es: "Dimensiones lentamente cambiantes — preservar la historia cuando los atributos cambian"
difficulty: 2
tags: [warehouse, kimball, scd, scd-type-2, surrogate-keys, history]
related: [F2_facts_dimensions, F3_star_schema, G4_position_dimension, A5_effective_dating, B3_effective_max]
hook_en: "A dimension says what something *is*. But things change. If you overwrite the old value, you rewrite history. If you keep every version, you need a way to tell them apart. The three choices are the difference between a warehouse you trust and one you quietly stop using."
hook_es: "Una dimensión dice lo que algo *es*. Pero las cosas cambian. Si sobreescribes el valor anterior, reescribes la historia. Si guardas cada versión, necesitas una forma de distinguirlas. Las tres opciones son la diferencia entre un warehouse en el que confías y uno que dejas de usar en silencio."
takeaway_en: "Type 1 overwrites the past. Type 2 versions it. Type 3 keeps one ghost of it. Pick consciously, because the choice is permanent."
takeaway_es: "Tipo 1 sobreescribe el pasado. Tipo 2 lo versiona. Tipo 3 conserva un fantasma. Elige con conciencia, porque la decisión es permanente."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A county recorder's title-chain book: the same parcel, three dated deeds stacked chronologically. Only the top deed is active; the older two bear a SUPERSEDED stamp. Identity is stable; ownership is versioned."
    scene: >-
      A heavy leather-bound recorder's book lies open on a dark wooden desk
      under warm amber lamplight, its pages slightly yellowed at the edges.
      Three deeds for the same parcel are laid out in chronological order from
      bottom to top, each with a visible effective date handwritten in dark
      ink. The top deed — "2024-09-01, Director of Digital Transformation" —
      glows with a faint coral highlight, unstamped, current. The two deeds
      below it — "2019-03-15, Director of Information Technology" and
      "2012-06-01, Manager of IT Operations" — each bear a diagonal
      "SUPERSEDED" stamp in faded red ink across the text. Thin ribbon
      bookmarks in deep navy thread through the pages. The parcel number is
      the same on all three: "PARCEL 100123." The scene is shot from above at
      a slight angle, painterly, archival — courthouse-meets-library palette,
      deep navy background dissolving into shadow, amber light pooling on the
      open page, coral accents on the current deed. No people. The visual
      message: the identity endures, the description changes, and every change
      is recorded so you can walk the chain backward.
  - id: three_types
    kind: svg
    beat: "what it really is"
    builder: f4_three_types
    caption: "The same source change — position 100123 gets a new title — handled three different ways. Type 1 overwrites and destroys history. Type 2 adds a row and preserves it. Type 3 adds a column and remembers only the last change."
  - id: versioned_row
    kind: svg
    beat: "see it — the diagram"
    builder: f4_versioned_row
    caption: "One position over time as three rows in dim_position. Each fact row points to the version that was current on its date_key. The surrogate position_key is the load-bearing piece: without it, a fact cannot tell September's row from August's."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

A dimension says what something *is*. Position 100123 is titled "Director of
Information Technology," sits in the Academic Affairs org, and reports to the
VP of Academic Affairs. But things change. HR re-titles the position. The
university reorganizes and the position now reports to the Provost. If you
overwrite the old values, you rewrite history — and last year's budget report
now shows an org chart that did not exist last year. If you keep every version,
you need a way to tell them apart when a fact row joins to the dimension. The
three choices — overwrite, version, or annotate — are the difference between a
warehouse you trust and one you quietly stop using.

## The everyday analogy

A house has one stable identity: a parcel number, a street address, a legal
description. But ownership of that house changes. When it sells, the county
recorder does not erase the prior owner's name from the records. The recorder
adds a new deed — dated, signed, witnessed — to the chain. The old deed stays
in the book. A title attorney researching the property walks the chain
backwards: who owns it today, who owned it before that, who owned it before
that, all the way to the original land grant.

{{figure:hero}}

That backwards-walkable chain is exactly **SCD Type 2**. The parcel number is
the natural key (`position_code`). Each deed is a version — one row in
`dim_position`. Each deed has a date it took effect (`effective_start_date`)
and a date the next deed superseded it (`effective_end_date`). Exactly one deed
is current (`current_flag = TRUE`). To answer "who owned this house in 1997?"
a title attorney finds the deed whose effective range covers 1997. To answer
"what was position 100123's title in August 2024?" a warehouse query finds the
`dim_position` row whose effective range covers August 2024. The operation is
identical.

The analogy has two other branches, and they map to the other two SCD types:

**SCD Type 1 = forge the deed.** Cross out the prior owner's name and write the
new one on top. One document instead of two — cheaper to file, faster to read.
But the history is gone. The prior owner's name is illegible under the
scribble. Type 1 is appropriate for *corrections* (the clerk typed "Smyth"
instead of "Smith" — fix the spelling error, nobody needs the typo preserved)
but catastrophic for *changes* (the property actually sold — that needs a new
deed). Confusing a correction with a change is the most common Type-1 mistake,
and it is irreversible.

**SCD Type 3 = add a "previous owner" line to the current deed.** The deed
reads: "Currently owned by Smith; previously owned by Jones." You can answer
"who owned it before Smith?" but you cannot answer "who owned it before Jones?"
Only the last transition is preserved. Type 3 is rare in practice — useful when
exactly one prior value matters (a department that was renamed once in a
reorganization, a fund code that changed in a one-time merger) and a full chain
of versions would be overkill.

## What it really is

A **slowly changing dimension** is a dimension table where descriptive
attributes — title, category, status, parent org — can change over time, and
the warehouse must decide how to record each change. The three choices come
from Ralph Kimball and are numbered by the order he wrote them down, not by any
hierarchy of quality:

**Type 1 — Overwrite.** The dimension row is updated in place. `UPDATE
dim_position SET position_title = 'Director of Digital Transformation' WHERE
position_code = '100123'`. One row, one key, the new value. Every fact row that
points to that position — past, present, future — now sees the new title.
History is lost. Use Type 1 only for attributes that nobody reports on: typo
fixes, internal codes, a misspelled name. Never for anything that appears in a
report whose historical version might ever be re-run.

**Type 2 — Add a new row.** The old row is retired (`effective_end_date` set,
`current_flag` set to FALSE). A new row is inserted with a new surrogate
`position_key`, the new attribute values, a new `effective_start_date`, and
`current_flag = TRUE`. Facts from before the change still carry the old
surrogate key and report the old title. Facts from after the change carry the
new surrogate key and report the new title. Type 2 is the default for any
attribute where history matters — and at a college, history almost always
matters: fiscal-year reporting, multi-year cohort analysis, audit trails,
accreditation evidence.

**Type 3 — Add a column.** The dimension row stays one row. Extra columns
(`previous_title`, `previous_org`) hold the immediately prior value. An UPDATE
sets `previous_title = current_title` and then `current_title = new_value`.
Only one step back is preserved. Type 3 is a niche tool, but when the business
only ever asks "what did this used to be?" and never "what was it three changes
ago?", it avoids the row multiplication of Type 2.

{{figure:three_types}}

The **surrogate key** is the piece that makes Type 2 possible. Without a
surrogate, the natural key (`position_code = '100123'`) is identical across all
versions of the position, and a fact row has no way to specify *which* version
it belongs to. The surrogate `position_key` is a pure warehouse-generated
integer — `1001` for the 2012 version, `1042` for the 2019 version, `1087` for
the 2024 version — and it is what the fact table stores. The natural key stays
on the dimension for lookups from the source system. The surrogate key is the
join column. See [[F3_star_schema]] for why surrogate keys are a star-schema
requirement, not a style preference.

## See it — the diagram

One position, three titles over twelve years, three rows in the dimension. The
facts do not multiply — each fact row stores the surrogate key that was current
when that fact was recorded, and the join resolves to exactly one version.

{{figure:versioned_row}}

A fact row for August 2024 carries `position_key = 1042` and joins to "Director
of Information Technology." A fact row for October 2024 carries `position_key =
1087` and joins to "Director of Digital Transformation." The query does not
need a `BETWEEN` on dates or a `MAX()` subquery — the surrogate key encodes the
"as-of" relationship directly. This is the payoff for the extra rows: joins
stay simple, history stays intact, and the SQL that Banner users already know
works unchanged.

## Show me the code

Position `100123` is titled "Director of Information Technology" through August
2024. In September, HR changes the title to "Director of Digital
Transformation." Here is what each SCD type does to the dimension.

**Type 1 — one UPDATE, history destroyed:**

```sql
UPDATE dim_position
SET    position_title = 'Director of Digital Transformation'
WHERE  position_code = '100123';
```

One row. One key. Every fact — January through December — now reports the new
title. The August budget report, re-run in October, silently changes its label.

**Type 2 — retire, then insert, history preserved:**

```sql
-- Step 1: retire the current version.
UPDATE dim_position
SET    current_flag = FALSE,
       effective_end_date = DATE '2024-08-31'
WHERE  position_code = '100123' AND current_flag = TRUE;

-- Step 2: insert the new version with a fresh surrogate key.
INSERT INTO dim_position (position_key, position_code, position_title,
                          effective_start_date, effective_end_date,
                          current_flag)
VALUES (nextval('dim_position_key_seq'), '100123',
        'Director of Digital Transformation',
        DATE '2024-09-01', NULL, TRUE);
```

Two rows now. Two different surrogate keys. Facts before September point to the
old key; facts from September onward point to the new key. Re-run the August
report in October, and the title still says "Director of Information
Technology." The history is locked.

**Type 3 — one UPDATE with a previous_title column:**

```sql
UPDATE dim_position
SET    previous_title = position_title,
       position_title = 'Director of Digital Transformation'
WHERE  position_code = '100123';
```

One row. The old title survives in `previous_title`. The title before that — if
there was one — is gone.

The proof that Type 2 was worth it is the join. When every fact row carries the
surrogate key that was current at its `date_key`, the dimension resolves the
correct historical title with a plain equi-join:

```sql
-- Budgeted dollars by position title — as the title was AT THE TIME.
SELECT p.position_title,
       SUM(f.budgeted_amt) AS total_budgeted
FROM   fct_position_budget f
JOIN   dim_position p ON p.position_key = f.position_key
WHERE  f.date_key BETWEEN 20240101 AND 20241231
GROUP BY p.position_title;
```

No `BETWEEN` on effective dates in the join. No correlated subquery. No
window function to find the "max effective date before the fact date." The
surrogate key does that work at ETL time — once, correctly — and every query
afterward is a simple join. Compare this to the Banner pattern in
[[B3_effective_max]], where every query must compute the "current as of"
version at read time. The warehouse shifts that cost from query time to load
time, where it belongs.

## Where intuition fails

Five lessons that cost most teams at least one painful rebuild:

1. **Pick the type per-column, not per-table.** A single dimension mixes all
   three types. `position_title` gets Type 2 because fiscal-year reports depend
   on it. `position_code` gets Type 1 because correcting a Banner data-entry
   typo should not create a new surrogate key. `previous_reports_to` might get
   Type 3 if leadership only ever asks "who did this position report to before
   the reorg?" and a full chain is wasted complexity. Most teams pick Type 2 as
   the default and downgrade individual columns when there is a specific,
   documented reason.

2. **Type 1 on reported attributes is silent revisionism.** If you overwrite an
   org name and someone re-runs last year's accreditation report, the numbers
   stay the same but the labels change — and nobody can tell. The report looks
   correct. It is not correct. Type 1 + historical reports = a warehouse that
   lies about the past, and the lies are invisible because the old values are
   gone. Reserve Type 1 for attributes that nobody ever filters or groups by:
   internal codes, typo corrections, comment fields.

3. **Late-arriving source changes break naive Type 2.** HR marks a title change
   "effective September 1" but does not enter it into Banner until September 12.
   A naive ETL that reads `effective_start_date` from the source would insert
   the new Type 2 row with `effective_start_date = 2024-09-01`, but the old row
   was still flagged current (`effective_end_date IS NULL`, `current_flag =
   TRUE`) — and now two versions overlap on September 1–11. The partial unique
   index on `current_flag` (see [[G4_position_dimension]]) refuses the write,
   which is the *good* failure mode. The pragmatic fix is to detect
   `nbbposn_activity_date < CURRENT_DATE`, log it, and either back-date the old
   row's `effective_end_date` or accept "we learned about the change today" as
   the policy. See G4's watch-out section for what our college actually does.

4. **Type 2 inflates the dimension, not the facts.** A position with five title
   changes across ten years contributes five rows to `dim_position` — not 5x
   the fact rows. The fact table stores the surrogate key that was current at
   the time; it does not store all versions. Beginners see the row count grow
   in `dim_position` and panic, reaching for Type 1 to "keep things small."
   This instinct is wrong. A dimension with a few thousand entity rows handles
   decades of SCD versions trivially. A fact table with 10 million rows stays
   at 10 million rows regardless of how many dimension versions exist.

5. **Reusing a natural key for a different entity corrupts the chain.** If
   Banner recycles `NBBPOSN_POSN = '100123'` for a brand-new, unrelated
   position after the original is abolished, Type 2 will append the new entity
   to the same chain — and now position 100123 appears to have transformed from
   an IT Director into a Biology Lab Coordinator. The title chain makes no
   sense, and every historical report that joins to `dim_position` silently
   mixes two different positions. Catch this with HR before you build the
   dimension: agree on a recoding policy so natural keys are never reused for
   unrelated entities. Banner's own `NBBPOSN` table is not guaranteed to do
   this for you — the policy is organizational, not technical.

## The one-sentence takeaway

Type 1 overwrites the past. Type 2 versions it. Type 3 keeps one ghost of it.
Pick consciously, because the choice is permanent.

---
slug: I3_guids_vs_pidm
track: I
track_name: "Beyond direct SQL — Ethos & the integration layer"
title: "GUIDs vs PIDM — the impedance Banner SQL writers feel first"
title_es: "GUIDs vs PIDM — la impedancia que el escritor de SQL Banner siente primero"
difficulty: 2
tags: [ethos, guid, pidm, gorguid, eedm, integration]
related: [I1_what_is_ethos, I2_eedm_rest_mechanics, A1_pidm, E2_spriden_change_ind]
hook_en: "When an Ethos response lands on your desk, you can't join it on PIDM. You need GORGUID first."
hook_es: "Cuando llega una respuesta de Ethos a tu escritorio, no puedes hacer JOIN por PIDM. Necesitas primero GORGUID."
takeaway_en: "PIDM is your internal extension; the GUID is your E.164 number — both identify the same person, and `GORGUID` is the lookup table that pairs them."
takeaway_es: "PIDM es tu extensión interna; el GUID es tu número E.164 — ambos identifican a la misma persona, y `GORGUID` es la tabla que los empareja."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Two ways to call Maria — by her four-digit office extension (fast, local), or by her full international phone number (slow, universal). Both are valid; a lookup table at the switchboard pairs them."
    scene: >-
      A painterly cutaway view of an old hotel switchboard at golden hour. On
      the left wall, a wooden board with 200 four-digit room extensions arranged
      in a grid (representing PIDMs — short, local, organized). On the right
      wall, a giant ledger book open to a page showing long international phone
      numbers (representing GUIDs — long, global, formal). Between them, a
      switchboard operator at a console with copper plugs and patch cords,
      mid-action connecting a long international number to a short extension.
      The two systems coexist; neither replaces the other. House style: warm
      coral and amber lamplight, cream pages on the ledger, ink-dark wood, no
      faces visible, no readable text in image.
  - id: guid_anatomy
    kind: svg
    beat: "what it really is"
    builder: i3_guid_anatomy
    caption: "A GUID is 36 chars: 32 hex digits in 8-4-4-4-12 groups, RFC 4122. Banner stores it on the entity's own table, a shadow table, or — most commonly — in `GORGUID`."
  - id: gorguid_columns
    kind: svg
    beat: "what it really is"
    builder: i3_gorguid_columns
    caption: "`GORGUID` is the catch-all. Three columns do the work: `GORGUID_LDM_NAME` (which resource type), `GORGUID_DOMAIN_KEY` (the Banner business key for that row), and `GORGUID_GUID` (the 36-char ID)."
  - id: join_pattern
    kind: svg
    beat: "show me the code"
    builder: i3_join_pattern
    caption: "Going from a GUID in an Ethos payload to a Banner row: filter `GORGUID` by `LDM_NAME = 'persons'`, look up the `DOMAIN_KEY`, then join to `SPRIDEN` on `PIDM`."
status: written
author: "Pedro Hernández"
created: 2026-06-03
---

## The hook

You run a SQL query and get back PIDMs. You receive an Ethos JSON payload and
get back GUIDs. They both identify the same people, but you cannot join the
two without an intermediate lookup. That intermediate lookup is `GORGUID` —
and most Banner SQL writers don't realize it's there until the first Ethos
integration breaks because they tried to join on the wrong column.

This article is that lookup, explained.

## The everyday analogy

Phone numbers and office extensions.

Inside an office, everyone has a four-digit extension. Dialing 1234 from any
phone in the building rings Maria's desk. It's short, fast, universal within
the company, and it depends entirely on you being inside the building. The
extension *is* Maria, as far as the in-house phone system is concerned. The
PBX has no opinion about who Maria is outside the company.

Outside the office, that same extension is meaningless. To reach Maria from
anywhere in the world, you need her full E.164 phone number: +1-202-555-0143.
That's a global identifier; any phone system on earth knows what to do with
it. The international number doesn't depend on you being inside the building,
but dialing it from inside the building is slower (it has to go out and come
back in).

Both numbers identify Maria. Neither replaces the other. The company maintains
a lookup table at the switchboard that pairs Maria's extension (1234) to her
E.164 number (+1-202-555-0143). When the switchboard receives an incoming
external call, it consults the table: "+1-202-555-0143 belongs to extension
1234; ring that desk."

That lookup table, in Banner, is `GORGUID`. Maria's extension is her PIDM.
Maria's E.164 number is her GUID.

{{figure:hero}}

## What it really is

**PIDM** (Person Identification Master) — a 32-bit integer Banner assigns to
every person — student, employee, vendor, contact. It is the primary key on
`SPRIDEN`, the universal join key across hundreds of person-related tables,
and the foundational concept the [[A1_pidm]] article exists to teach. It is
*local to your Banner instance*. PIDM 50321 in your Banner is a completely
different person from PIDM 50321 at a peer institution.

**GUID** (Globally Unique IDentifier) — a 36-character string conforming to
RFC 4122, formatted like `c2a8e5f3-9d7e-4b18-a4c2-7e1f8b3c9d12`. Ethos uses
GUIDs as the canonical cross-system identifier for every resource it exposes —
not just people, but courses, sections, terms, financial-aid awards, jobs,
academic-credentials, even validation codes. Generated either centrally or
per-instance and intended to be globally unique by mathematical construction.
The same person has different GUIDs across institutions, but each institution's
GUID for that person never changes once issued.

**GORGUID** — the Banner table that pairs an entity's Banner business key to
its Ethos GUID. It lives in the `GENERAL` schema. Its description in the
Banner catalog: *"GlobalUniqueIdentifier: Stores the global unique identifier
for an object across all domains."*

GORGUID's working columns:

| Column | Meaning |
|---|---|
| `GORGUID_GUID` | The 36-char GUID itself. |
| `GORGUID_LDM_NAME` | The EEDM/LDM resource name (`persons`, `students`, `sections`, `courses`, etc.) — disambiguates which kind of thing this GUID identifies. |
| `GORGUID_DOMAIN_KEY` | The Banner business key for the row this GUID points at (for `persons` rows, this maps to PIDM). |
| `GORGUID_DOMAIN_SURROGATE_ID` | The Hibernate surrogate identifier for the underlying object — used by Ethos-aware Banner code internally. |
| `GORGUID_VPDI_CODE`, `GORGUID_DOMAIN_VPDI_CODE` | Multi-entity processing (MEP) codes — only relevant if your Banner runs MEP. |
| `GORGUID_VERSION`, `GORGUID_DATA_ORIGIN`, `GORGUID_USER_ID`, `GORGUID_ACTIVITY_DATE`, `GORGUID_SURROGATE_ID` | Bookkeeping — Hibernate version, source system, who/when, internal id. |

GUIDs in Banner physically live in three places, depending on the entity and
the version of Banner:

1. **A column on the entity's own table** — e.g., a `_GUID` column added
   directly to certain Ethos-aware tables.
2. **A shadow table dedicated to that entity** — a `_GUID` companion table
   beside the entity's main table.
3. **`GORGUID`** — the catch-all GUID lookup, where most resource types end up.

When Ethos Integration was added to Banner, Ellucian had to backfill GUIDs for
billions of existing rows. The "GUID Generation" process is a Banner-side job
that populates these tables. New rows get GUIDs at insert time, typically via
database triggers or Hibernate callbacks in Banner's middle tier.

{{figure:guid_anatomy}}

{{figure:gorguid_columns}}

## See it — the diagram

The two diagrams together carry the model. GUID anatomy shows the 36-char
shape and where it lives. The `GORGUID` columns diagram shows that three
columns do all the work: `LDM_NAME` (what kind of thing), `DOMAIN_KEY` (which
specific row), and `GUID` (its global identifier). Everything else is
bookkeeping.

## Show me the code

The minimal join: you have a GUID from an Ethos payload, you want the Banner
row.

```sql
-- Given an Ethos persons GUID, find the Banner PIDM and current name.
-- GORGUID lives in the GENERAL schema.
SELECT g.gorguid_domain_key AS pidm,
       s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name
FROM   general.gorguid g
JOIN   saturn.spriden  s
       ON s.spriden_pidm = TO_NUMBER(g.gorguid_domain_key)
      AND s.spriden_change_ind IS NULL
WHERE  g.gorguid_guid     = 'c2a8e5f3-9d7e-4b18-a4c2-7e1f8b3c9d12'
  AND  g.gorguid_ldm_name = 'persons';
```

Notes on this query:

- `GORGUID_DOMAIN_KEY` is the Banner business key for the row the GUID points
  at. For `LDM_NAME = 'persons'`, the business key is the PIDM. Stored as a
  string in Banner's metadata, so `TO_NUMBER()` brings it back to the integer
  shape `SPRIDEN.SPRIDEN_PIDM` expects.
- The `SPRIDEN_CHANGE_IND IS NULL` filter is the standard "current name only"
  pattern — without it, this query returns *every* historical row for that
  PIDM. See [[E2_spriden_change_ind]].
- `GORGUID_LDM_NAME = 'persons'` is required. The same `GORGUID` table stores
  GUIDs for many resource types; without the filter you can collide on
  `DOMAIN_KEY` between a PIDM (an integer) and an entirely unrelated business
  key from a different domain.

The reverse direction — given a Banner PIDM, find the persons GUID:

```sql
SELECT gorguid_guid
FROM   general.gorguid
WHERE  gorguid_domain_key = TO_CHAR(50321)
  AND  gorguid_ldm_name   = 'persons';
```

For non-person resources, the join pattern is the same shape, but the right
side and the meaning of `DOMAIN_KEY` change. For `LDM_NAME = 'sections'`,
`DOMAIN_KEY` will hold a section identifier (typically a row id) and the join
is to `SSBSECT` (or to `SSBSECT_SURROGATE_ID` if your Banner exposes that).
For `LDM_NAME = 'courses'`, the join is to `SCBCRSE`. The article's repo of
canonical joins ([[B1_join_by_pidm]] and friends) covers each entity's join
pattern.

{{figure:join_pattern}}

## Where intuition fails

**1. PIDMs are person-only; GUIDs are universal.** PIDM exists on
`SPRIDEN`-related tables and means "a person." GUIDs exist on every
Ethos-exposed resource: courses, sections, terms, awards, jobs, even
validation codes. You will not look up a course by PIDM — the PIDM column
won't be there. You will look up a course by its `GORGUID` row with
`LDM_NAME = 'courses'`.

**2. `GORGUID` has no `_PIDM` column.** A long-time Banner SQL writer will
reach for `gorguid_pidm` by instinct. There is no such column. The link to
people is via `GORGUID_DOMAIN_KEY` (filtered by `LDM_NAME = 'persons'`). This
is the single most common false start for a Banner team's first Ethos
integration.

**3. `GORGUID_DOMAIN_KEY` is a string, not a number.** For persons it stores
the PIDM in `VARCHAR` form. Join with `TO_NUMBER()` or compare with
`TO_CHAR()`. If you let the implicit conversion happen and your environment's
NLS settings are weird, you get full table scans.

**4. GUIDs are immutable per institution, but cross-institution they collide
on the same person.** If a student transfers from a community college to a state university, their
college GUID and university GUID for the same human are different strings. There
is no central registry. Cross-institution identity matching is a separate
unsolved problem — PESC EdExchange, IPEDS, and state student-record systems
each use their own federation, not Ethos GUIDs.

**5. The GUID Generation job has gaps.** When Banner was retrofit with Ethos,
the backfill missed corner cases — manually loaded rows, certain test/dev
environments, certain historical tables. If a query returns NULL for
`GORGUID_GUID` on a row that should have one, suspect missed backfill.
Ellucian publishes patches that regenerate GUIDs for specific tables; the
fix is data, not code.

**6. GUIDs leak through to the API and are not secrets.** A GUID in an Ethos
payload is intended to be passed back to Ethos in subsequent calls. It is not
personally identifying on its own (you can't reverse it to a name without the
lookup), but treat it as a long-lived identifier — don't expect it to rotate.

## The one-sentence takeaway

PIDM is your internal extension; the GUID is your E.164 number — both
identify the same person, and `GORGUID` is the lookup table that pairs them.

---
slug: I5_transcript_import_pattern
track: I
track_name: "Beyond direct SQL — Ethos & the integration layer"
title: "Transcript import end-to-end — customs at the EEDM port"
title_es: "Importación de transcript end-to-end — aduana en el puerto EEDM"
difficulty: 3
tags: [ethos, transcript, transfer-credit, hedm, integration, shrtrit, shrtrce]
related: [I1_what_is_ethos, I2_eedm_rest_mechanics, I3_guids_vs_pidm, I4_when_ethos_when_sql]
hook_en: "An incoming transcript is cargo at customs. Every course needs a tariff classification — check the schedule first, file a new one if needed, then issue the import permit. Ethos exposes both desks."
hook_es: "Un transcript entrante es carga en aduana. Cada curso necesita una clasificación arancelaria — revisa el catálogo primero, registra una nueva si falta, luego emite el permiso de importación. Ethos expone ambos mostradores."
takeaway_en: "Transcript import is a `/qapi/`-check-then-`/api/`-write loop — query existing equivalencies, register what's missing, write the credit, repeat per course."
takeaway_es: "La importación de transcript es un ciclo de chequeo `/qapi/` y escritura `/api/` — consulta equivalencias existentes, registra las que faltan, escribe el crédito, repite por cada curso."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Two desks at the customs office. On the left, the query desk — does this article exist in our tariff schedule? On the right, the registration desk — file a new classification if it doesn't. The same intake form, two purposes."
    scene: >-
      A painterly interior of a 19th-century customs office at warm
      afternoon light. Two wooden desks stand side by side in a long room
      with tall windows. The left desk has a ledger book open, with copper
      indexing tabs visible — labeled at the side, suggesting reference
      lookup. The right desk has a stack of fresh blank classification
      forms beside an inkwell — suggesting registration. Between the desks,
      a single intake counter where parcels of cargo wait, each tagged
      with a paper label. The scene reads left-to-right as a workflow:
      arrive at intake, query left, register right. House style: warm
      coral and amber light through the windows, ink-dark wood, cream
      paper, no faces visible, no readable text in image.
  - id: import_workflow
    kind: svg
    beat: "what it really is"
    builder: i5_import_workflow
    caption: "The check-then-write loop. `/qapi/` endpoints query existing articulation; `/api/transfer-*-maintenance` endpoints register what's missing. The loop ends when every course on the transcript has a Banner-side equivalency on record."
  - id: endpoint_map
    kind: svg
    beat: "show me the code"
    builder: i5_endpoint_map
    caption: "The endpoint families in one place. GET endpoints for lookups, `/qapi/` for evaluation queries, `/api/transfer-*-maintenance` for the writes that populate SHRTRIT, SHRTRCR, and SHRTRCE."
status: written
author: "Pedro Hernández"
created: 2026-06-03
---

## The hook

This is the article that pays off the rest of Track I. Everything else has
been mechanics — what Ethos is, how the boarding pass works, how a GUID
maps back to PIDM, when to use REST instead of SQL. This article walks one
concrete, common workload — moving transcript data from an external source
into Banner's transfer-credit tables — end to end, by the actual
endpoints, against the actual Banner targets. The shape of *this*
integration is the shape of most Ethos integrations: a check loop, a write
loop, and a careful set of paperwork in between.

## The everyday analogy

A customs office has two desks side by side.

At the **query desk** sits a ledger, indexed by article number. Cargo
arrives at intake with a label — *"40 wool blankets, country of origin
X."* The customs clerk walks to the query desk and looks up that article
number against the tariff schedule. If a classification already exists,
the clerk applies the existing tariff and moves on. The query desk is
read-only; nothing is written.

At the **registration desk** sits a stack of blank classification forms.
If the article isn't in the schedule, the clerk fills out a new
classification form — assigning a code, a duty rate, a description —
files it in the schedule, and now any future shipment of the same article
can be processed at the query desk. The registration desk is where new
paperwork enters the system.

An incoming transcript is exactly that workflow. *"Maria from Northwestern
took CHEM 101"* — the clerk asks: do we have an equivalency on file for
Northwestern's CHEM 101? If yes, apply it. If no, file a new equivalency.
Then issue the import permit — record the credit on Maria's transcript at
your institution. Ethos exposes both desks: `/qapi/` for the query desk,
`/api/transfer-*-maintenance` for the registration desk, and a small set
of supporting endpoints for the intake paperwork.

{{figure:hero}}

## What it really is

Three endpoint families, mapped to three jobs.

**1. Intake — GET endpoints for the supporting lookups.** Before you can
process a transcript, you need the surrounding context: term codes, level
codes, the source institution's record, attendance period. These are
read-only GETs.

- `GET /api/term-codes` — your institution's term catalog
- `GET /api/level-codes` — undergraduate, graduate, etc.
- `GET /api/transfer-institution-number` — does the source institution
  exist in your Banner? (writes to SHRTRIT when created)
- `GET /api/transfer-attendance-period` — when did the student attend
  the source institution?
- `GET /api/source-background-institution-codes` — Banner's catalog of
  external institutions

**2. Query — `/qapi/` endpoints for evaluation.** For each course on the
transcript, ask Banner: "do we already have an articulation rule for
this source course?"

- `POST /qapi/transfer-course-articulation` — given a source institution
  + source course, return the Banner equivalent if one exists
- `POST /qapi/transfer-course-detail-maintenance` — check whether a
  specific external course detail row already exists
- `POST /qapi/transfer-equivalent-course-maintenance` — check whether a
  specific internal equivalency row already exists

The `q` in `qapi` stands for query. These are Banner business-process
proxies — they don't fit a canonical HEDM resource shape because Banner's
articulation logic is Banner-specific. They are POSTs because the inputs
are too rich to fit in query strings, but their effect is read-only.

**3. Registration — `/api/transfer-*-maintenance` endpoints for the
writes.** Where the query desk returns nothing, you register new
paperwork. These are the writes that populate SHRTRIT, SHRTRCR, and
SHRTRCE.

- `POST /api/transfer-maintenance` — register a new transfer institution
  + attendance period (writes to SHRTRIT)
- `POST /api/transfer-course-detail-maintenance` — register the source
  course detail (writes to SHRTRCR)
- `POST /api/transfer-equivalent-course-maintenance` — register the
  Banner equivalency rule (writes to SHRTRCE)

A pattern worth noticing: the `/qapi/` and `/api/transfer-*-maintenance`
endpoints come in matched pairs. The `/qapi/` member is the read; the
`/api/` member is the write. Same payload shape, opposite intent. This
makes the check-then-write loop natural to code.

**What is NOT in this workflow.** The canonical HEDM resource
`/api/academic-credentials` (and the cousin `/api/student-academic-credentials`)
does *not* appear in any public transfer-integration documentation.
Practitioner references — ProcessMaker, Coursedog, Ad Astra — uniformly
use the `/qapi/` + `/api/transfer-*-maintenance` family above. If you
search the developer portal for "transcript" expecting one big canonical
endpoint, you won't find it; the work is split across the Banner-proxy
family because the work itself is Banner-specific.

{{figure:import_workflow}}

## See it — the diagram

The workflow diagram is the picture to hold in your head. Top swim-lane:
the external source (another SIS, a transfer evaluation tool, an admit
upload). Middle swim-lane: Ethos, with two columns — `/qapi/` queries on
the left, `/api/transfer-*-maintenance` writes on the right. Bottom
swim-lane: Banner-side tables — SHRTRIT, SHRTRCR, SHRTRCE — populating
in order. The control flow is a loop: for each course on the transcript,
left column first (does it exist?), then right column if not (file it),
then bottom (it lands in SHRTRCE). Repeat until the transcript is done.

## Show me the code

The smallest believable sequence, sanitized. Setup is from
[[I2_eedm_rest_mechanics]] — `TOKEN` is a current JWT, `ACCEPT` is the
version-pinned media type.

```bash
# Convenience headers ----------------------------------------------------
AUTH="Authorization: Bearer ${TOKEN}"
ACCEPT="Accept: application/vnd.hedtech.integration.v6+json"
CT="Content-Type: application/vnd.hedtech.integration.v6+json"
BASE="https://integrate.elluciancloud.com"

# Step 1 — Ensure the source institution exists --------------------------
# GET: look up by name or FICE / IPEDS code
SRC_INST=$(curl -s "${BASE}/api/transfer-institution-number?criteria=NORTHERN_STATE_U" \
  -H "${AUTH}" -H "${ACCEPT}")

# If empty, POST /api/transfer-maintenance to create the SHRTRIT row.
# (Body shape depends on Banner version; see Customer Center for fields.)

# Step 2 — Per course on the incoming transcript -------------------------
# 2a. QUERY the existing articulation
QRESP=$(curl -s -X POST "${BASE}/qapi/transfer-course-articulation" \
  -H "${AUTH}" -H "${ACCEPT}" -H "${CT}" \
  -d '{ "sourceInstitution": "NORTHERN_STATE_U",
        "sourceCourseNumber": "CHEM 101",
        "level": "UG" }')

if [[ -z "${QRESP}" ]]; then
  # 2b. No existing articulation — REGISTER the source course detail
  curl -s -X POST "${BASE}/api/transfer-course-detail-maintenance" \
    -H "${AUTH}" -H "${ACCEPT}" -H "${CT}" \
    -d '{ "sourceInstitution": "NORTHERN_STATE_U",
          "courseNumber":      "CHEM 101",
          "title":             "Introduction to Chemistry",
          "credits":           4.0,
          "level":             "UG" }'
  # 2c. REGISTER the equivalency rule (the Banner course it maps to)
  curl -s -X POST "${BASE}/api/transfer-equivalent-course-maintenance" \
    -H "${AUTH}" -H "${ACCEPT}" -H "${CT}" \
    -d '{ "sourceInstitution":   "NORTHERN_STATE_U",
          "sourceCourseNumber":  "CHEM 101",
          "equivalentSubject":   "CHEM",
          "equivalentNumber":    "1000",
          "creditsAwarded":      4.0 }'
fi

# Step 3 — Refresh the JWT every ~4 minutes inside the loop, OR let the
# SDK handle it. Without a refresh harness, a 200-course transcript will
# 401 partway through.
```

A few production-grade notes from this sequence:

- The `if [[ -z ... ]]` test is illustrative — real code parses the JSON
  payload for the equivalency record's presence. ProcessMaker's
  reference implementation uses a richer evaluation than empty-body.
- The `level` field disambiguates undergraduate vs graduate equivalencies
  — the same course number can articulate differently at different
  levels.
- The Banner-side tables to read back after the writes are `SHRTRIT`
  (the institution), `SHRTRCR` (the source course detail), `SHRTRCE`
  (the equivalent course posted to the student). The articulation rules
  themselves live in `SHBTATC`. A SQL sanity check against your test
  environment is a strong habit before you trust the writes in prod:
  ```sql
  SELECT i.shrtrit_sbgi_code,
         c.shrtrcr_trans_course_name,
         c.shrtrcr_trans_course_numbers,
         e.shrtrce_subj_code,
         e.shrtrce_crse_numb,
         e.shrtrce_grde_code
  FROM   saturn.shrtrit i
  JOIN   saturn.shrtrcr c
         ON  c.shrtrcr_pidm        = i.shrtrit_pidm
         AND c.shrtrcr_trit_seq_no = i.shrtrit_seq_no
  JOIN   saturn.shrtrce e
         ON  e.shrtrce_pidm        = c.shrtrcr_pidm
         AND e.shrtrce_trit_seq_no = c.shrtrcr_trit_seq_no
         AND e.shrtrce_tram_seq_no = c.shrtrcr_tram_seq_no
         AND e.shrtrce_trcr_seq_no = c.shrtrcr_seq_no
  WHERE  i.shrtrit_pidm = :pidm;
  ```
- A 200-course transcript with no existing articulations is 200 `/qapi/`
  queries + 400 `/api/` writes = 600 round trips. At 10-50 rows/second
  practical Ethos throughput (see [[I4_when_ethos_when_sql]]),
  that's 12 seconds to 60 seconds per transcript. Tolerable for
  per-student processing; expensive in bulk.

{{figure:endpoint_map}}

## Where intuition fails

**1. The `/qapi/` and `/api/` names are easy to swap and waste paperwork.**
`/qapi/transfer-course-detail-maintenance` is read-only; `/api/transfer-course-detail-maintenance`
is the write. Same words, opposite intent. Wrap them in helpers
(`queryArticulation()` and `registerArticulation()`) early so the call
site can't get it wrong.

**2. `/api/academic-credentials` is not the transcript endpoint.** It
sounds like it should be. It is not. Public practitioner docs uniformly
use the `/qapi/` and `/api/transfer-*-maintenance` family. If a vendor
proposes a `/api/academic-credentials`-based design for transcript
import, ask them to point to a public reference — none exists as of
mid-2026.

**3. There is no bulk endpoint.** Every course is a separate round trip.
A 15,000-row transcript batch is 15,000 query calls plus the writes for
the ones that don't already exist. Plan throughput accordingly; the
[[I4_when_ethos_when_sql]] decision frame applies in full.

**4. Course articulation is judgment, not data.** "Northern State U's
CHEM 101 = our CHEM 1000" is a registrar's decision, not a programmatic
lookup. Production integrations queue unknown articulations for human
review rather than blindly registering equivalencies. Full automation
is risky and politically expensive when a faculty committee discovers
your tool has been registering equivalencies without their sign-off.

**5. JWT refresh inside the loop is mandatory for long transcripts.**
The ~5-minute JWT TTL means a multi-hundred-course transcript or a batch
of dozens of students will 401 partway through unless your code re-calls
`/auth`. Most SDKs handle this automatically; raw HTTP does not.

**6. Ellucian Transfer (GA H1 2026, SaaS-native) is the strategic
replacement for hand-rolled integrations.** It exists *because*
hand-rolled `/qapi/` + `/api/transfer-*-maintenance` integrations are
hard, slow, and politically charged. If your transcript volume is high
and your institution is moving toward SaaS, the product question to ask
in 2026-2027 isn't "how do I optimize this integration?" — it's
"should we be hand-rolling this at all?" Ellucian Transfer is the bet
on the second answer.

## The one-sentence takeaway

Transcript import is a `/qapi/`-check-then-`/api/`-write loop — query
existing equivalencies, register what's missing, write the credit,
repeat per course.

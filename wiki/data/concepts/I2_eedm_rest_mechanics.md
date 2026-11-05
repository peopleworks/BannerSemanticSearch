---
slug: I2_eedm_rest_mechanics
track: I
track_name: "Beyond direct SQL — Ethos & the integration layer"
title: "EEDM REST mechanics — passport, boarding pass, version-pinned gate"
title_es: "Mecánica de EEDM REST — pasaporte, boarding pass, puerta versionada"
difficulty: 2
tags: [ethos, eedm, rest, oauth, jwt, hedm, integration]
related: [I1_what_is_ethos, I3_guids_vs_pidm, I4_when_ethos_when_sql]
hook_en: "Your passport never goes through the gate. You exchange it once at security for a boarding pass that expires in five minutes — and re-exchange whenever it does."
hook_es: "Tu pasaporte nunca pasa por la puerta. Lo cambias una vez en seguridad por un boarding pass que expira en cinco minutos — y lo vuelves a cambiar cada vez que vence."
takeaway_en: "Ethos REST is a two-step boarding-pass dance — long-lived API key for a ~5-minute JWT, called against kebab-plural `/api/` endpoints with a media-type header that pins the version per call."
takeaway_es: "Ethos REST es un baile de boarding pass de dos pasos — API key de larga vida por un JWT de ~5 minutos, llamado contra endpoints kebab-plural `/api/` con un header media-type que fija la versión por cada llamada."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Passports don't go through the gate. You trade yours once at the security counter for a boarding pass — short-lived, single-use, expires fast. Welcome to Ethos auth."
    scene: >-
      A painterly cutaway of a small-airport security checkpoint at warm
      golden hour. On the left, a marble passport-control counter where a
      single passport sits open, leather-bound. A copper plate rests on it.
      On the right, a clean metal turnstile labeled by destination signs.
      Between them, on a strip of warm light, a fresh paper boarding pass
      flutters mid-air toward the turnstile, mid-handoff. The boarding pass
      is large, blank, and warm cream — not a real document, just a token in
      motion. House style: coral and amber lighting, ink-dark structure, no
      faces visible, no readable text in image.
  - id: auth_flow
    kind: svg
    beat: "what it really is"
    builder: i2_auth_flow
    caption: "Two-step bearer. Long-lived API key buys a short-lived JWT at `/auth`; the JWT signs every subsequent `/api/` call until it expires in ~5 minutes."
  - id: endpoint_shape
    kind: svg
    beat: "what it really is"
    builder: i2_endpoint_shape
    caption: "Endpoints are kebab-plural under `/api/`. Version is negotiated per call via the `Accept` media type — `v12` for persons, `v16.1` for sections, no global Ethos version switch."
status: written
author: "Pedro Hernández"
created: 2026-06-03
---

## The hook

REST mechanics for Ethos are not RFC 6749 OAuth, are not RESTful in the
strict Roy-Fielding sense, and are not what you'll guess from reading a
generic OpenAPI tutorial. They are a small, specific, opinionated set of
rules that you must learn once and follow exactly. This article is that set
of rules — auth, version, endpoint shape, pagination — at the level of
detail your first integration needs.

## The everyday analogy

You travel internationally with a passport. You don't walk it up to the
gate; you exchange it once at the security counter for a boarding pass.
The boarding pass is short-lived, single-flight, and expires fast — when
the gate closes, it's worthless. Whenever you fly again, you go back to
the counter and trade your passport for another boarding pass.

Ethos works the same way. Your **API key** is the passport — long-lived,
issued once by Ellucian Customer Center (or the Ethos Integration portal),
kept secret. The **JWT access token** is the boarding pass — short-lived
(~5 minutes), used for one stretch of API calls, then thrown away. The
**`/auth` endpoint** is the counter — present your passport, get a
boarding pass.

The boarding pass also tells the gate which terminal to send you to. Ethos
encodes the same idea in the **`Accept` header**: each `/api/` call
declares which *version* of the resource it wants — `v12` for persons,
`v16.1` for sections — and Ethos serves the matching payload shape.

{{figure:hero}}

## What it really is

Four mechanical facts. Internalize them and the rest of Track I makes
sense.

**1. The two-step bearer flow.** You POST your API key as a Bearer header
to `https://integrate.elluciancloud.com/auth`. Ethos returns a JWT in the
response body. You then call any `/api/` endpoint with the JWT as the
Bearer header. The JWT expires in ~5 minutes; an expired JWT yields HTTP
401, and you re-call `/auth` to get a fresh one. This is *not* RFC 6749
client-credentials grant — it is an Ellucian-specific simplified
exchange. The same pattern across all official SDKs (Java, C#, Postman)
and every third-party connector (Tray, COZYROC, Argos REST, ProcessMaker).

**2. Version negotiation via media type.** Each resource is independently
versioned. You pin the version *per call* through the `Accept` and
`Content-Type` headers, formatted as
`application/vnd.hedtech.integration.v{N}+json`. Examples in production:
`persons` at `v12`, `sections` at `v16.1.0`, `courses` at `v16`,
`academic-credentials` at `v6`. There is no "Ethos v12" — there are
per-resource versions, and breaking changes bump the major. Ellucian's
release notes track each resource version independently.

**3. The endpoint shape — kebab-plural under `/api/`.** Canonical EEDM
resources live under `integrate.elluciancloud.com/api/<resource>` where
`<resource>` is kebab-case, always plural. Examples from Ellucian's own
Postman collection: `/api/persons`, `/api/courses`, `/api/sections`,
`/api/academic-levels`, `/api/institution-jobs`, `/api/email-types`,
`/api/student-types`, `/api/academic-credentials`. Banner-specific
proxies — operations that don't map cleanly to a canonical HEDM resource
because they reflect Banner's own business processes — live under
`/qapi/` instead: `/qapi/transfer-course-articulation`,
`/qapi/transfer-course-detail-maintenance`. See [[I5_transcript_import_pattern]]
for when you reach into the `/qapi/` family.

**4. Pagination + the page-size discovery header.** All list reads
paginate via query parameters: `?offset=0&limit=100`. The maximum page
size is *not* universal — it depends on the resource and the Banner
configuration. Don't hardcode it; Ethos returns the max in a response
header, and the official SDKs expose helpers like
`GetEthosApiMaxPageSizeAsync` (C#) or `getPageSize` (Java) to read it.
There is **no bulk endpoint** for any resource — every POST writes a
single resource. Bulk imports are loops over single POSTs, not array
posts.

{{figure:auth_flow}}

{{figure:endpoint_shape}}

## See it — the diagram

The two diagrams carry the model. The auth-flow diagram shows the
boarding-pass dance: passport (API key) at the left, security counter
(`/auth`) in the middle issuing the boarding pass (JWT), and the
turnstiles (`/api/*` calls) on the right. The endpoint-shape diagram
shows how a single REST call is assembled: kebab-plural path,
version-pinned `Accept` header, JWT bearer auth, and pagination query
params.

## Show me the code

The minimal end-to-end against a sandbox. Two `curl` calls.

```bash
# Step 1 — Trade the API key for a JWT at the auth endpoint.
# The API key is long-lived; the JWT in the response is short-lived
# (~5 min). The body is the raw JWT — no JSON envelope.
TOKEN=$(curl -s -X POST https://integrate.elluciancloud.com/auth \
  -H "Authorization: Bearer ${ETHOS_API_KEY}")

# Step 2 — Call a canonical EEDM resource. The Accept header pins the
# resource version. The Authorization header carries the JWT bearer.
# Page through results with offset + limit.
curl -s "https://integrate.elluciancloud.com/api/persons?offset=0&limit=100" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Accept: application/vnd.hedtech.integration.v12+json"
```

A POST that writes a single resource (e.g., create an email-address record
for a person):

```bash
curl -s -X POST https://integrate.elluciancloud.com/api/email-addresses \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Accept:       application/vnd.hedtech.integration.v6+json" \
  -H "Content-Type: application/vnd.hedtech.integration.v6+json" \
  -d '{ "address":"maria@example.edu",
        "person":  { "id":"c2a8e5f3-9d7e-4b18-a4c2-7e1f8b3c9d12" },
        "type":    { "emailType":"personal" } }'
```

A few production-grade observations from these two snippets:

- The same media type goes in `Accept` AND `Content-Type` on a write. The
  body shape Ethos expects is the shape Ethos returns.
- The person you're writing to is referenced by GUID, not PIDM. See
  [[I3_guids_vs_pidm]] for why and how to look up the GUID from Banner SQL.
- Production code wraps step 1 in a refresh harness — most SDKs cache the
  JWT and only re-call `/auth` on 401. Argos REST DataBlocks against Ethos
  need this harness in the DataBlock's pre-process script; otherwise you
  re-auth on every cell render and grind to a halt.

## Where intuition fails

**1. The JWT expires in ~5 minutes — every long-running job needs a
refresh.** A SQL background job runs as long as it needs to; an Ethos
loop dies after ~5 minutes unless you re-call `/auth`. Plan for it. The
SDKs handle it; raw HTTP code doesn't unless you write it.

**2. Version is per resource, not per Ethos.** You cannot say "we're on
Ethos v12." You can say "we call `persons` at v12 and `sections` at
v16.1." When Ellucian publishes a breaking change to one resource, the
others stay where they are. Pin every call.

**3. Endpoint names are kebab-plural, not snake-singular.** SQL habits
break here. The resource is `/api/persons`, not `/api/PERSON` or
`/api/person`. The resource is `/api/academic-credentials`, not
`/api/SPRACAD` or `/api/academicCredentials`. There is no aliasing — the
literal kebab-plural is the only path that works.

**4. There is no bulk endpoint. None.** No `POST /api/persons` accepting
an array, no equivalent of SQL\*Loader, no batch import API. A 15,000-row
transcript import is 15,000 separate POSTs. Public sources put practical
Ethos throughput at the order of tens of rows per second — two to three
orders of magnitude slower than SQL\*Loader. See [[I4_when_ethos_when_sql]]
for the decision frame this implies.

**5. Don't hardcode the page-size limit.** It varies. Read it from the
Ethos response header (or use an SDK helper). Hardcoding `limit=200`
because it worked on your test box is the easy way to spend an afternoon
debugging a production 400 after Ellucian tightens the default.

**6. The API key is a *secret* — but it's not the bearer token.** The API
key only authenticates the `/auth` call. The JWT it returns is the bearer
for everything else. Never paste the API key into a generic HTTP client
as the bearer for `/api/persons` — you'll get 401 and waste an hour
wondering why. Some third-party connectors (Argos REST, COZYROC, Tray)
auto-handle the exchange; some require you to wire it.

## The one-sentence takeaway

Ethos REST is a two-step boarding-pass dance — long-lived API key for a
~5-minute JWT, called against kebab-plural `/api/` endpoints with a
media-type header that pins the version per call.

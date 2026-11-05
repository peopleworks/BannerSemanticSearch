---
slug: I4_when_ethos_when_sql
track: I
track_name: "Beyond direct SQL — Ethos & the integration layer"
title: "When Ethos, when SQL — the decision frame for the next 3-5 years"
title_es: "Cuándo Ethos, cuándo SQL — el frame de decisión para los próximos 3-5 años"
difficulty: 2
tags: [ethos, sql, argos, decision, banner-saas, integration-strategy]
related: [I1_what_is_ethos, I2_eedm_rest_mechanics, I5_transcript_import_pattern]
hook_en: "Direct SQL is your private courier — fast, knows your roads, never crosses borders. Ethos is international cargo — slow, paperwork-heavy, but reaches anywhere. In Banner SaaS the back door has no key, so you ship by cargo."
hook_es: "El SQL directo es tu mensajero privado — rápido, conoce tus calles, nunca cruza fronteras. Ethos es carga internacional — lento, con papeleo, pero llega a cualquier parte. En Banner SaaS no hay llave para la puerta de atrás, así que se manda por carga."
takeaway_en: "Pick by the workload, not by the tech: direct SQL/Argos for work that stays inside your building, Ethos for work that has to leave it — and remember that in Banner SaaS the building has no back door."
takeaway_es: "Escoge por el trabajo, no por la tecnología: SQL/Argos directo para lo que se queda dentro del edificio, Ethos para lo que tiene que salir — y recuerda que en Banner SaaS el edificio no tiene puerta trasera."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A messenger on a bicycle vs a container ship at dock. The bicycle is fast for the next street; the ship is slow but it can sail anywhere. Same cargo, different roads."
    scene: >-
      A painterly split-scene at golden hour. Left half: a city alleyway in
      warm afternoon light with a cargo bicycle parked beside a stack of
      neatly tied parcels, ready for a same-day local route. Right half: a
      working seaport at the same hour with a single tall container ship at
      a long pier, stacked containers being loaded by crane in a steady,
      slow rhythm. A narrow vertical rule of warm light divides the two
      halves but does not separate them — the same parcels appear on both
      sides, suggesting the choice is about the trip, not the cargo. House
      style: warm coral and amber tones, ink-dark structure, cream sky,
      no faces visible, no readable text in image.
  - id: decision_matrix
    kind: svg
    beat: "what it really is"
    builder: i4_decision_matrix
    caption: "Six common workloads, three decision factors. The column you land in is your tool — but the SaaS row collapses the decision: there's no private courier."
  - id: workload_examples
    kind: svg
    beat: "show me the code"
    builder: i4_workload_examples
    caption: "The same task done two ways. The differences are not stylistic — they are throughput, surface area, and who can run them."
status: written
author: "Pedro Hernández"
created: 2026-06-03
---

## The hook

There is no universal answer. There is a frame. This article gives you the
frame — three factors that decide, six worked examples that show the
factors in motion, and an honest reading of where Ellucian's trajectory is
pushing this decision over the next 3-5 years.

## The everyday analogy

A city has two ways to move parcels around.

A **messenger on a cargo bicycle** is fast, direct, knows every alley.
She knows which streets flood when it rains and which courtyard the
back entrance opens onto. She'll deliver across town in twenty minutes
flat. But she only knows *this* city; she can't cross the river to the
next country, she only carries what she can physically pedal, and only
people who know her phone number can hire her. Direct SQL against Banner
is the cargo bicycle — fast, knows the schema by heart, but only valid
inside your Banner instance and only available to people with database
access.

A **container ship** is slow. Cargo has to be loaded into standardized
boxes, manifests have to be stamped, customs has to be cleared, the ship
sails on a schedule, the unloading at the other end takes its own day.
But the ship can reach any port that has a dock, the boxes follow an
international standard so any forklift in the world can move them, and
anyone with a shipping account can book passage. Ethos is the container
ship — paperwork-heavy, throughput-limited, but interoperable and open
to anyone with credentials.

The choice between the two is almost never about which is "better." It is
about whether your parcel stays in the city.

{{figure:hero}}

## What it really is

Three factors decide, in this order.

**1. Where does the workload start and end?** If both endpoints are
inside your Banner instance — a security audit, an analytical report
joining ten tables, a one-off data clean-up — direct SQL wins on every
axis: speed, depth, latency, no token churn, no rate limits, the full
6,900-table surface. If one endpoint is *outside* Banner — a CRM that
needs nightly student records, a transcript evaluation tool, a Slate
admissions integration, a Workday payroll feed — Ethos's value is the
exact opposite of SQL's: a standardized interface that any well-behaved
foreign system can plug into without learning your schema, without your
DBA's permission, without anyone reverse-engineering `SPRIDEN`.

**2. What is your Banner deployment?** If you're on-prem (self-managed
Oracle, your own servers), both tools are available to you and factor 1
decides. If you're on **Banner SaaS**, direct database access does not
exist — this is not future deprecation, it is the present reality. The
SaaS platform exposes data through Ellucian-managed channels: Ethos
Integration, Ethos Subscription, and Ellucian Data Connect. The decision
collapses: Ethos for everything, with whatever workarounds Ellucian's
managed channels provide for analytical needs.

**3. What is Ellucian's trajectory telling you?** This is the
*planning-horizon* question. Ellucian has not published a formal sunset
for the on-prem Banner core, and there are no public signs one is
imminent. But every adjacent signal is unambiguous. *Banner 8 Self-Service
reached EOL January 1, 2026. The Classic CRM Interface reached EOL Winter
2025/2026. Luminis/Portal/Mobile reached EOL June 2024. The 2025 Ellucian
Live conference rebranded Banner-plus-Colleague SaaS as "Ellucian
Student" — one unified SKU. Ellucian Transfer, a new product, GA's in
H1 2026 built natively on the SaaS platform. Tambellini Group estimates
the SaaS platform's full maturity is roughly two years away.* On-prem
Banner is not going away tomorrow. But every new Ellucian product is
SaaS-native, and the practitioner consensus — repeated by Strata, by
ABCloudz, by Tambellini, by every Ellucian partner publishing in public —
is that a shop planning over a 3-5 year horizon should treat Ethos
adoption as strategically necessary, not optional.

{{figure:decision_matrix}}

## See it — the diagram

The decision matrix lays out six common workloads — security audit, ad-hoc
analytical report, transcript import, CRM sync, real-time event
subscription, transfer-credit articulation — against the three factors.
Read it column by column to find the recommended tool. Read it row by row
to see how the same workload changes recommendation when Banner moves from
on-prem to SaaS. The "what direction is Ellucian going" factor is the
quiet asterisk: even for on-prem shops, the row converges toward Ethos
the longer your planning horizon.

## Show me the code

The same task, two ways. The differences are concrete, not theoretical.

**Task A — "Find all students who registered for fall and have a
financial-aid award."** A workload that stays inside Banner.

```sql
-- Direct SQL, Banner-native. ~80ms on a populated test environment.
SELECT DISTINCT s.spriden_id, s.spriden_last_name, s.spriden_first_name
FROM   saturn.sfrstcr  r
JOIN   saturn.spriden  s ON s.spriden_pidm = r.sfrstcr_pidm
                       AND s.spriden_change_ind IS NULL
JOIN   faismgr.rprawrd a ON a.rprawrd_pidm = r.sfrstcr_pidm
                       AND a.rprawrd_aidy_code = '2526'
WHERE  r.sfrstcr_term_code = '202610'
  AND  r.sfrstcr_rsts_code IN ('RE','RW');
```

The Ethos equivalent is not one call. It is: list `/api/section-registrations`
filtered by term, list `/api/financial-aid-awards` filtered by aid year,
intersect by person GUID on the client side, then read `/api/persons` for
each surviving GUID to get names. **Three round trips per page**, ~10-50
rows per second based on public practitioner estimates — minutes for a
small cohort, hours for a large one. The Ethos version exists, but for
this workload it is the wrong tool.

**Task B — "Push every new student registration into Salesforce within
five minutes of it happening in Banner."** A workload whose other endpoint
is outside Banner.

```text
# Ethos Subscription (the canonical pattern for this).
# 1. Subscribe an Ethos Integration "application" to
#    section-registrations change notifications via Ethos Integration UI.
# 2. Salesforce receives a webhook on every change, with the GUID of the
#    new section-registration.
# 3. Salesforce calls /api/section-registrations/{guid} for full payload
#    (and /api/persons/{guid} for the student name) when it needs detail.
```

The SQL equivalent is *also* not one call. It is: write a Banner-side
polling job that selects new rows from `SFRSTCR`, push them out via your
own ETL framework (Windmill, Informatica, AWS Glue, whatever), maintain
the integration on your side, get paged when it breaks. Doable on-prem,
and many shops do it. **In Banner SaaS this option does not exist** —
there is no Banner-side polling job because there is no Banner side you
can reach. Ethos Subscription is not just better for this workload; it
is the only option.

{{figure:workload_examples}}

## Where intuition fails

**1. Ethos throughput is two-to-three orders of magnitude slower than
direct SQL.** Public sources put practical Ethos write throughput at
roughly tens of rows per second — versus thousands of rows per second
for SQL\*Loader or PL/SQL bulk inserts. For analytical or bulk workloads,
this is not a stylistic difference. A 15,000-row transcript import takes
seconds via SQL\*Loader and 5-25 minutes via Ethos. There is **no bulk
endpoint**; every row is a separate POST. Bulk in Ethos means a loop.

**2. Ethos does not expose every Banner field.** EEDM is a curated subset
of Banner's surface. Public practitioner sources are unanimous: "limited
but growing." If your workload depends on a Banner column that EEDM
doesn't model, your choices are (a) use Ethos Extend to add a custom
resource (Ellucian-blessed but adds maintenance), (b) wait for Ellucian
to model it (timeline unknown), or (c) fall back to direct SQL — which
only works if you're not on SaaS.

**3. "We have Argos" is not an Ethos exemption.** Argos can call Ethos
REST endpoints — Evisions documents the connector — but only if you wire
up the boarding-pass refresh (see [[I2_eedm_rest_mechanics]]). And many
Argos reports do things — multi-table audits, security joins,
report-writer-style aggregations — that EEDM doesn't model at all. If
your Argos report depends on direct SQL, calling it via Argos doesn't
make it Ethos-compatible.

**4. The decision is not about your *current* deployment — it's about
your *next* one.** If you're on-prem and planning to stay on-prem 3-5
years, factor 1 still decides individual workloads. If you might move
to SaaS in that horizon, every new integration you build on direct SQL
is a future migration cost. Start new integrations on Ethos where Ethos
fits; reserve direct SQL for workloads that genuinely can't.

**5. Ellucian Data Connect blurs the boundary.** Data Connect is
Ellucian's newer SaaS-oriented integration product, framed for low-code
APIs and serverless integration pipelines, with both bulk-load and
change-data-capture pipelines. Its exact relationship to Ethos
Integration is not fully clear from public documentation — some material
treats it as a successor, some as a complement for SaaS deployments. For
the decision frame, treat Data Connect as "the same direction as Ethos,
not the same product" — it does not change the SQL-vs-Ethos analysis,
but it is the channel many new SaaS workloads will actually move
through.

**6. There is no published Ethos rate limit — and that is itself a
constraint.** Ellucian's API reference for rate limits lives behind
authentication. No public number for requests-per-minute, concurrent
connections, or payload size has been found by Claude, Codex, or
DeepSeek in their independent passes. Production integrations build in
conservative back-off and never assume headroom. The 5-minute JWT TTL
is the one hard public number.

## The one-sentence takeaway

Pick by the workload, not by the tech: direct SQL/Argos for work that
stays inside your building, Ethos for work that has to leave it — and
remember that in Banner SaaS the building has no back door.

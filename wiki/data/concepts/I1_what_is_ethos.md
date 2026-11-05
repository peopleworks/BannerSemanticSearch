---
slug: I1_what_is_ethos
track: I
track_name: "Beyond direct SQL — Ethos & the integration layer"
title: "What Ethos actually is — one stack, three products, one spec, two brand names"
title_es: "Qué es Ethos realmente — un stack, tres productos, una spec, dos nombres de marca"
difficulty: 1
tags: [ethos, integration, eedm, hedm, ellucian-platform]
related: [I2_eedm_rest_mechanics, I3_guids_vs_pidm, I4_when_ethos_when_sql]
hook_en: "Ellucian renamed Ethos to 'Ellucian Platform' in 2026 — but the airport still lands the same planes through the same gates."
hook_es: "Ellucian renombró Ethos a 'Ellucian Platform' en 2026 — pero el aeropuerto sigue aterrizando los mismos aviones por las mismas puertas."
takeaway_en: "Ethos is a stack of three products (Integration, Identity, Data) plus one spec (EEDM) — the marketing name on the front door changed in 2026, the technical surface beneath it did not."
takeaway_es: "Ethos es un stack de tres productos (Integration, Identity, Data) más una spec (EEDM) — el nombre de marketing en la puerta cambió en 2026, la superficie técnica no."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Banner is the country. Ethos is the international airport at its edge — built so foreign trucks can deliver standardized cargo without learning the country's internal road grid."
    scene: >-
      A painterly aerial view at golden hour of an international airport at the
      edge of a walled city. The walled city represents an old, dense, organized
      institution with its own internal road grid. The airport sits just outside
      the city wall, modern and orderly, with a single highway connecting them.
      Cargo planes are landing at the airport from many directions, each painted
      a different flag (representing external systems). A bridge runs from the
      airport to a single gate in the city wall — that's the only point of
      entry, but every plane uses the same gate via the same standardized
      procedure. House style: warm coral and amber light, cream sky, ink-dark
      silhouettes, no faces visible, no readable text in image.
  - id: product_taxonomy
    kind: svg
    beat: "what it really is"
    builder: i1_product_taxonomy
    caption: "Three products sit on one spec, on top of Banner. EEDM is the cargo-container standard; the three products are the terminal, customs, and dashboard."
  - id: rebrand_evolution
    kind: svg
    beat: "show me the code"
    builder: i1_rebrand_evolution
    caption: "Pre-2026 the front door said 'Ellucian Ethos' with three products. As of 2026 it says 'Ellucian Platform' with four pillars. The developer portal, SDKs, and APIs underneath still say Ethos."
status: written
author: "Pedro Hernández"
created: 2026-06-03
---

## The hook

If you Google "Ellucian Ethos" today, the page that loads is titled "Ellucian
Platform." You haven't been redirected to a different product — Ellucian
renamed Ethos this year without changing what it actually does. Underneath the
new sign, the airport still lands the same planes through the same gates with
the same customs procedures. This article is the map of that airport, for
someone who has spent a career inside Banner and never been outside.

## The everyday analogy

Think of Banner as a country. It has its own internal road system, its own ID
numbering (`PIDM`), and its own language (Oracle SQL with 7-letter table names
and a security model built around `GURACLS` and `GOBEACC`). For decades, the
only way in or out was a private loading dock — you brought your own truck, you
knew the internal codes, you drove out with whatever you came for.

Then Ellucian built an **international airport** at the edge of the country.
The airport has:

- **Customs and immigration desks** — who is allowed in or out, and as whom.
- **A cargo terminal** — what shape can move through, in what container format,
  with what schedule.
- **A dashboard on the wall** — analytics on today's traffic.

The airport doesn't replace the country's roads. The roads still work; you can
still drive your own truck through the private loading dock if you're inside
the city. But foreign trucks can now arrive at the airport with standardized
containers, hand a passport to immigration, and have their cargo delivered to
a Banner street address. They never need to learn the country's internal
language or numbering.

In 2026, the airport's sign changed from "Ethos International" to "Ellucian
Platform Airport." The runways, the gates, the customs procedures, the cargo
specs — none of it changed. The sign on the front of the terminal is just
newer.

{{figure:hero}}

## What it really is

The airport in the analogy is a stack of three products plus one specification
beneath them.

**Ethos Integration** is the cargo terminal — the integration platform-as-a-
service where data physically moves in and out of Banner. It is hosted at
`integrate.elluciancloud.com` (US, with regional `.ca`, `.ie`, `.com.au`
variants). It exposes REST endpoints under `/api/` (canonical resources) and
`/qapi/` (Banner-specific proxies). Reads AND writes — Ethos pushes data into
Banner as well as pulling it out.

**Ethos Identity** is customs and immigration — the federation broker that
handles authentication, single sign-on, and protocol translation. It is built
on a curated subset of WSO2 Identity Server and bridges CAS, SAML, WS-Trust/
WS-Federation, and OpenID Connect. It is *not* a from-scratch OAuth
authorization server; it is the translator that lets a SAML-only campus and an
OIDC-only app talk to each other.

**Ethos Data** is the dashboard on the wall — Ellucian's analytics warehouse
offering on a managed data lake. Separate licensed product, separate
conversation. We won't go deep on it here; it isn't what most integration
discussions are about.

**EEDM** (Ellucian Ethos Data Model, formerly HEDM — Higher Education Data
Model) is the shape of the standardized cargo container. **EEDM is not a
product.** It is a *specification* — a set of JSON schemas plus rules that
define how Banner data is exposed via REST. Every Ethos Integration endpoint
speaks EEDM. You can buy Ethos Integration; you can't buy EEDM.

{{figure:product_taxonomy}}

## See it — the diagram

The taxonomy diagram is the cleanest way to hold the stack in your head: Banner
at the bottom (the country), EEDM as the middle layer (the cargo container
spec — the data contract), and the three products on top (Integration is the
terminal, Identity is customs, Data is the dashboard). The arrows between
Integration and Banner are bidirectional — Ethos reads from and writes to
Banner — but every byte that crosses that arrow is shaped by the EEDM spec.

## Show me the code

There is no code for a taxonomy article. What there is, is the rebrand
evidence — what changed in 2026 and what did not:

```text
Before 2026 — searching "Ellucian Ethos" landed at:
  ellucian.com/solutions/ellucian-ethos
    → titled "Ellucian Ethos Platform"
    → three products: Ethos Integration, Ethos Identity, Ethos Data
    → underlying data spec: HEDM (Higher Education Data Model)
    → /ethos-connected-partners was a live page

After the 2026 rebrand — the same URL serves:
  ellucian.com/solutions/ellucian-ethos
    → titled "Ellucian Platform"
    → four pillars: Central Workspace · Reporting & Analytics ·
                    Business Process Automation · Low-Code Integrations
    → no mention of "Ethos" or "HEDM" on the marketing page
    → /ethos-connected-partners now returns HTTP 404
    → the legacy Ethos Platform solution-sheet PDF also returns 404

But underneath — unchanged:
  developer.ellucian.com           → still "Ethos Integration", "EEDM"
  github.com/ellucianEthos         → active org, Postman + Bruno SDK repos
  github.com/ellucian-developer    → active, Integration SDK in Java + C#
  training.ellucian.com            → "Introduction to Ellucian Ethos Platform"
                                     and "Describing GUIDs for Banner Ethos
                                     Data Model" courses still listed
  Third-party docs (Coursedog,     → all say "EEDM (formerly HEDM)"
   Ad Astra, Tray, ProcessMaker)
  Banner-side proxy endpoints      → still /qapi/transfer-course-articulation,
                                     /api/persons, /api/courses, …
  Auth flow                        → still POST API key to
                                     integrate.elluciancloud.com/auth → JWT
  Media type                       → still application/
                                     vnd.hedtech.integration.v{N}+json
```

The technical surface is unchanged. The marketing wrapper is "Ellucian
Platform" with four pillars. When you talk to a vendor sales rep, use the new
brand. When you read SDKs or call APIs, use the old technical names.

{{figure:rebrand_evolution}}

## Where intuition fails

**1. "Ethos" sounds like a single product. It isn't.** It is a stack of three
distinct licensed products (Integration, Identity, Data) that customers buy
separately, plus one specification beneath them. A college might license Ethos
Integration but not Ethos Identity (because they already have Shibboleth or
Okta), or vice versa.

And in 2026 Ellucian also markets **Ellucian Data Connect** as a SaaS-oriented
integration product with low-code APIs and serverless pipelines. Its exact
relationship to Ethos Integration is not fully clear from public documentation
— some references treat it as a successor or complement for SaaS deployments,
others as an evolution of Ethos Integration. When in doubt, call it "Ellucian
Data Connect" by name rather than collapse it into "Ethos." See
[[I4_when_ethos_when_sql]] for how this affects the SQL-vs-Ethos decision
frame.

**2. EEDM is not Ethos.** EEDM is the data model specification; Ethos
Integration is the platform that *serves* that model. Conceptually you could
implement an EEDM endpoint in your own infrastructure if you wanted to — though
almost no one does, because Ethos Integration already does it for Banner and
Colleague.

**3. The 2026 rebrand confuses everyone.** If you say "we use Ethos" in 2026,
a vendor sales rep may correct you with "Ellucian Platform." If you say "we use
the Ellucian Platform," a developer may ask "you mean Ethos Integration?" Both
are correct. Use the new brand with executives, the old technical names with
developers and integrators.

**4. "Ellucian Platform" has four pillars; "Ethos" had three products. The
numbers do not reconcile cleanly.** The new pillars (Central Workspace,
Reporting & Analytics, Business Process Automation, Low-Code Integrations) are
higher-level marketing categories. The old products map *roughly*: Integration
→ Low-Code Integrations + Business Process Automation; Identity → folded into
the platform plumbing; Data → Reporting & Analytics. But "Central Workspace"
(an evolution of Ellucian Experience as a portal) is a new pillar that wasn't
in the old Ethos triad.

**5. HEDM is not retired — it is renamed.** Some old presentations and docs
still say "HEDM." Every new doc says "EEDM (formerly HEDM)." The model itself
versioned in major bumps (v6, v8, v12, v16+) and continues to version forward
per resource — they did not start over at v1 when the spec was renamed.

## The one-sentence takeaway

Ethos is a stack of three products (Integration, Identity, Data) plus one spec
(EEDM) — the marketing name on the front door changed in 2026, the technical
surface beneath it did not.

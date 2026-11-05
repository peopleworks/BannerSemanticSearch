---
slug: H1_one_to_one_vs_consolidated
track: H
track_name: "DataBlock Architecture & Engineering Decisions"
title: "One DataBlock Per Report, or One for Many? The Decision Framework"
title_es: "¿Un DataBlock por reporte, o uno para muchos? El marco de decisión"
difficulty: 2
tags: [argos, datablock, architecture, decision-framework, consolidation, optimization, governance]
related: [D4_shared_datablocks, D1_argos_parameters, D2_argos_assembles, H2_finding_consolidation_candidates, H3_safe_consolidation_migration, H4_when_one_to_one_wins]
hook_en: "An Argos shop with 500 reports and 500 DataBlocks has a maintenance problem. An Argos shop with 500 reports and 80 DataBlocks has a complexity problem. Neither answer is wrong. But the choice between them — one DataBlock per report, or one DataBlock serving many — is the most consequential architectural decision a Banner reporting team makes after choosing Argos itself. Here is the framework for making it deliberately."
hook_es: "Un taller de Argos con 500 reportes y 500 DataBlocks tiene un problema de mantenimiento. Un taller de Argos con 500 reportes y 80 DataBlocks tiene un problema de complejidad. Ninguna respuesta es incorrecta. Pero la elección entre ellas — un DataBlock por reporte, o un DataBlock sirviendo a muchos — es la decisión arquitectónica más consecuente que toma un equipo de reportes Banner después de elegir Argos mismo. Aquí está el marco para tomarla deliberadamente."
takeaway_en: "The 1:1 pattern (one DataBlock per report) optimizes for isolation — each report can be tuned, debugged, and changed independently, at the cost of catalog size and definition drift across similar reports. The consolidated pattern (one DataBlock for many reports, via D4_shared_datablocks' UNION ALL + discriminator) optimizes for consistency — one source of truth, one place to change, at the cost of per-DataBlock complexity and wider blast radius. The right choice depends on five criteria: change frequency, report similarity, performance sensitivity, team maturity, and governance capacity. Neither pattern is universally correct. Both require governance discipline — it just looks different in each."
takeaway_es: "El patrón 1:1 (un DataBlock por reporte) optimiza para aislamiento — cada reporte puede ser afinado, depurado y cambiado independientemente, a costa del tamaño del catálogo y la deriva de definiciones entre reportes similares. El patrón consolidado (un DataBlock para muchos reportes, vía UNION ALL + discriminador de D4_shared_datablocks) optimiza para consistencia — una sola fuente de verdad, un solo lugar que cambiar, a costa de complejidad por DataBlock y radio de explosión más amplio. La elección correcta depende de cinco criterios: frecuencia de cambio, similitud entre reportes, sensibilidad de rendimiento, madurez del equipo y capacidad de gobernanza. Ningún patrón es universalmente correcto. Ambos requieren disciplina de gobernanza — simplemente se ve diferente en cada uno."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A chef's knife drawer with six specialized blades laid out on the left; a backpacker's Leatherman multitool unfolded on the right; both photographed on the same wooden surface to emphasize the trade between optimization-per-task and consolidation."
    scene: >-
      A wooden countertop at warm afternoon light, split into two halves by a
      thin coral line down the center. LEFT HALF: an open knife drawer with six
      specialized blades laid out in neat parallel — a chef's knife, a paring
      knife, a bread knife, a boning knife, a cleaver, a Santoku — each with
      its own sheath, each polished, each labeled. A small handwritten card
      below reads "six tools, six purposes" in coral pencil. RIGHT HALF: a
      single open Leatherman multitool with its tools fanned out (pliers,
      knife, scissors, screwdrivers, file). A backpacker's daypack visible at
      the edge. A small handwritten card below reads "one tool, many purposes"
      in the same coral pencil. The lighting is identical on both sides;
      neither is favored. Deep navy edges, amber overhead light. No people.
      Painterly, kitchen-and-camping aesthetic. Conveys: two valid strategies;
      the choice depends on context, not virtue.
  - id: decision_matrix
    kind: svg
    beat: "what it really is"
    builder: h1_decision_matrix
    caption: "A 2×N decision matrix: rows = decision criteria (change frequency, report similarity, performance sensitivity, team maturity, governance capacity), columns = 1:1 favored / Consolidated favored; cells contain the condition that tips the criterion toward that pattern."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

An Argos shop with 500 reports and 500 DataBlocks has a maintenance problem. An Argos shop with 500 reports and 80 DataBlocks has a complexity problem. Neither answer is wrong. But the choice between them — one DataBlock per report, or one DataBlock serving many — is the most consequential architectural decision a Banner reporting team makes after choosing Argos itself. Here is the framework for making it deliberately.

## The everyday analogy

Open a professional chef's knife drawer and you find a collection of specialized blades. A 10-inch chef's knife for general chopping. A paring knife for small precise work. A bread knife with serrated edge for crusty loaves. A boning knife for breaking down chicken. A cleaver for joints. A Santoku for vegetables. Six knives in the drawer, six dedicated purposes, each one optimized for its single task. Each blade is sharpened on a different schedule, replaced individually when worn, ground at the angle its specific use demands. The drawer is busy. The maintenance is per-tool.

Open a backpacker's bag and you find one Leatherman multitool. Pliers, knife, screwdriver heads, can opener, file, scissors — all folded into one compact frame. The multitool weighs less than the equivalent collection of single-purpose tools. It is one item to maintain, one item to pack, one item to lose. Each function is slightly less optimal than its dedicated counterpart — the multitool's scissors are clumsier than dedicated kitchen shears; the knife blade is shorter than a chef's knife — but every function is there, in one place, ready.

{{figure:hero}}

Neither pattern is correct everywhere. The professional chef needs the specialized drawer because the workflow demands optimal performance per cut, and the kitchen has the space and the maintenance discipline. The backpacker needs the multitool because weight matters, space is constrained, and no single function is performed often enough to justify the optimal version.

Argos DataBlocks face the same choice. The **1:1 pattern** is the specialized-knife drawer — each report gets a DataBlock cut to its purpose; each DataBlock can be optimized, indexed, and tuned in isolation; the cost is the size of the drawer and the per-knife maintenance. The **consolidated pattern** is the multitool — one DataBlock serves many reports via `UNION ALL` and a discriminator (see [[D4_shared_datablocks]]); each individual report may run slightly slower than its dedicated equivalent, but the catalog has one tenth the items to maintain. Both patterns work. The criteria for choosing between them are the analytical equivalent of "is this a professional kitchen or a backpack?"

## What it really is

Two architectural patterns, two sets of tradeoffs. Neither is the "right" answer in the abstract.

**The 1:1 pattern.** One Argos DataBlock per business report. The DataBlock's SQL targets the report's exact columns, filters, and parameters. The contract is narrow: this DataBlock serves this report and nothing else.

Strengths:
- **Optimization in isolation.** A specific report can be tuned — new index, query rewrite, parameter restructure — without affecting any other report's behavior.
- **Diagnostic clarity.** A failing report points to one DataBlock. The blast radius of any defect is one report.
- **Cognitive load per DataBlock is low.** The SQL is focused, the parameter set is narrow, the column contract is fixed.
- **Migration history.** When an institution converted from Crystal Reports to Argos, 1:1 was the rational bridge — fastest migration path, no re-architecture during the conversion.

Costs:
- **Maintenance multiplies with reports.** A change to a shared filter (e.g., a new status code that should be excluded) requires editing every DataBlock that has that filter.
- **Definition drift.** Two reports that should compute the same number — "active student count" — may drift apart over time as developers edit them independently.
- **Catalog grows linearly with reports.** A campus with 500 reports has 500 DataBlocks to enumerate, govern, and audit.

**The consolidated pattern.** One Argos DataBlock holds a SQL body that serves multiple reports. Implemented via [[D4_shared_datablocks]]'s `UNION ALL` + discriminator approach — each branch of the `UNION` tags its rows with a constant; each consumer report filters by that tag. Alternatively, a column-superset SQL where each report hides the columns it does not need.

Strengths:
- **One source of truth.** Business logic — joins, filter conventions, status-code policy — lives in one place. A change propagates to every consuming report automatically.
- **Catalog scales sublinearly with reports.** A campus with 500 reports might have 80 DataBlocks. Each DataBlock serves many reports.
- **Cross-report consistency.** Reports that share a DataBlock cannot drift apart in definition because they consume the same SQL.

Costs:
- **Per-DataBlock complexity grows.** The SQL must accommodate every consumer's needs — every column any consumer might want, every filter combination, every sort order.
- **Optimization is harder.** Tuning the SQL for one report's pattern may regress another report's performance. Indexing decisions become trade-offs across reports.
- **Blast radius is wider.** A DataBlock defect affects every consuming report, not just one. Testing has to cover every consumer.

**The decision criteria.** Five factors tip the balance:

1. **Change frequency.** If the business logic in the SQL changes often, consolidation reduces the change-propagation burden. If the SQL is stable, 1:1's isolation penalty matters less.
2. **Report similarity.** Reports that share 80%+ of their SQL are good consolidation candidates. Reports that share only the table names are not.
3. **Performance sensitivity.** Reports where every second matters — executive dashboards, real-time queries — favor 1:1 for per-instance optimization. Reports run monthly in batch favor consolidation.
4. **Team maturity.** Consolidated DataBlocks need discipline: every consumer must be inventoried; every change tested across consumers. Less mature teams are safer with 1:1.
5. **Governance capacity.** A catalog of 500 DataBlocks needs more governance machinery than a catalog of 80. Match the approach to your team's actual capacity.

{{figure:decision_matrix}}

## See it — the diagram

A decision matrix: five rows, one per criterion. The left column describes the condition that favors 1:1 — "SQL changes rarely," "reports share under 60% of SQL," "response time under 5 seconds required," "team of one or two generalists," "governance tooling is manual." The right column describes the condition that favors consolidation — "SQL changes monthly," "reports share over 80% of SQL," "batch report, overnight window," "team with dedicated Argos specialist," "governance tooling is automated." The middle is the gradient. No row says "always pick X." Each row says "if your situation looks like this column, lean that way."

## Show me the code

The same business question modeled both ways. Two reports: "Active Students by Major" and "Active Students by College." Same underlying tables, same join logic, one different filter dimension each.

**1:1 pattern — two DataBlocks for two reports:**

```sql
-- DataBlock A — "Active Students by Major" report
SELECT s.spriden_id, s.spriden_last_name,
       g.sgbstdn_majr_code_1 AS major
FROM   sgbstdn g
JOIN   spriden s
       ON  s.spriden_pidm        = g.sgbstdn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  g.sgbstdn_stst_code = 'AS'
  AND  g.sgbstdn_term_code_eff = (SELECT MAX(g2.sgbstdn_term_code_eff)
                                  FROM   sgbstdn g2
                                  WHERE  g2.sgbstdn_pidm = g.sgbstdn_pidm)
  AND  g.sgbstdn_majr_code_1 = :main_DD_major;
```

```sql
-- DataBlock B — "Active Students by College" report
-- Nearly identical SQL; one WHERE predicate differs.
SELECT s.spriden_id, s.spriden_last_name,
       g.sgbstdn_coll_code_1 AS college
FROM   sgbstdn g
JOIN   spriden s
       ON  s.spriden_pidm        = g.sgbstdn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  g.sgbstdn_stst_code = 'AS'
  AND  g.sgbstdn_term_code_eff = (SELECT MAX(g2.sgbstdn_term_code_eff)
                                  FROM   sgbstdn g2
                                  WHERE  g2.sgbstdn_pidm = g.sgbstdn_pidm)
  AND  g.sgbstdn_coll_code_1 = :main_DD_college;
```

Two DataBlocks, two parameter sets, two column contracts. A change to the active-student logic — say, adding `g.sgbstdn_levl_code = 'UG'` — requires editing both.

**Consolidated pattern — one DataBlock serving both reports:**

```sql
-- One DataBlock exposes both filter dimensions. Each consumer
-- report sets the parameter it needs and leaves the other NULL.
SELECT s.spriden_id, s.spriden_last_name,
       g.sgbstdn_majr_code_1  AS major,
       g.sgbstdn_coll_code_1  AS college
FROM   sgbstdn g
JOIN   spriden s
       ON  s.spriden_pidm        = g.sgbstdn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  g.sgbstdn_stst_code = 'AS'
  AND  g.sgbstdn_term_code_eff = (SELECT MAX(g2.sgbstdn_term_code_eff)
                                  FROM   sgbstdn g2
                                  WHERE  g2.sgbstdn_pidm = g.sgbstdn_pidm)
  AND  (:main_DD_major   IS NULL OR g.sgbstdn_majr_code_1  = :main_DD_major)
  AND  (:main_DD_college IS NULL OR g.sgbstdn_coll_code_1  = :main_DD_college);
```

One DataBlock, more columns, more optional parameters, more complex WHERE predicates. A change to the active-student logic edits one place and propagates to both reports. The cost: the SQL is harder to read and harder to tune than either of the originals. That is the tradeoff.

## Where intuition fails

These gotchas apply to both patterns. Neither side escapes them.

1. **Drift happens to both — just differently.** 1:1 lets reports drift apart in definition: two reports that should compute "headcount" the same way slowly diverge as developers edit each in isolation. Consolidation lets reports drift apart in consumption: a column that one report needs gets added to the shared DataBlock, and over time the DataBlock accumulates columns no consumer still uses. Both patterns need governance discipline; the governance just looks different.

2. **Optimization is asymmetric, not easier.** 1:1 lets each report be optimized independently — but the optimization expertise is required per DataBlock, and similar reports may each need the same tuning applied separately. Consolidation lets one optimization improve many reports — but a tuning that helps Report A may regress Report B. Neither pattern is "easier to optimize" in the abstract.

3. **Testing burden differs in shape, not total size.** 1:1's testing is per-report — smaller scope per test, more tests total. Consolidation's testing is cross-consumer — fewer tests per change, but each test must verify every consumer. Total testing effort across the catalog is comparable. The difference is pain distribution, not volume.

4. **Migration is not free in either direction.** Splitting a consolidated DataBlock back into 1:1 means duplicating SQL into N copies and re-syncing the divergences that accumulated. Consolidating N DataBlocks into one means reconciling N different views of the same business logic into a single SQL body. Either direction is project work, not a refactor. [[H3_safe_consolidation_migration]] covers the safe path.

5. **The "right answer" depends on report cardinality and change frequency — and both change over time.** A campus with 50 reports that rarely change finds 1:1 fully manageable. A campus with 500 reports changing weekly finds consolidation essential. The transition between these regimes is not a clean threshold; it is a gradient. The remaining Track H articles — [[H2_finding_consolidation_candidates]] and [[H4_when_one_to_one_wins]] — propose ways to measure where on that gradient your campus sits.

## The one-sentence takeaway

The 1:1 pattern optimizes for isolation — each report can be tuned, debugged, and changed independently, at the cost of catalog size and definition drift across similar reports. The consolidated pattern (via [[D4_shared_datablocks]]'s `UNION ALL` + discriminator) optimizes for consistency — one source of truth, one place to change, at the cost of per-DataBlock complexity and wider blast radius. The right choice depends on five criteria: change frequency, report similarity, performance sensitivity, team maturity, and governance capacity. Neither pattern is universally correct. Both require governance discipline — it just looks different in each.

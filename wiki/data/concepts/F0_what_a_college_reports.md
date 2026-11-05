---
slug: F0_what_a_college_reports
track: F
track_name: "From Banner to a warehouse"
title: "What One College Actually Reports Today — and Where the Warehouse Should Land First"
title_es: "Lo que una institución reporta hoy — y dónde debe aterrizar primero el warehouse"
difficulty: 1
tags: [argos, evidence, warehouse-strategy, prioritization]
related: [F1_why_a_warehouse, G1_first_star, A6_argos_xrayed]
hook_en: "Before you draw your first star, look at what the campus already prints every week. The Argos folder will tell you which warehouse to build first — and the answer is not the one you expected."
hook_es: "Antes de dibujar tu primera estrella, mira lo que el campus ya imprime cada semana. La carpeta de Argos te dice qué warehouse construir primero — y la respuesta no es la que esperabas."
takeaway_en: "Before you build a dimension, count the reports it would replace."
takeaway_es: "Antes de construir una dimensión, cuenta cuántos reportes reemplazaría."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The cookbook lists every dish the kitchen *could* serve; the ticket spike says which ones the kitchen *actually* serves."
    scene: >-
      A wooden ticket spike on a diner's pass-through counter, stuffed with
      carbon-copy order chits stacked in a thick wedge. Most chits are
      stamped in pale coral with simple labels HR/PAYROLL. A smaller cluster
      is stamped POSITIONS. One or two solo chits at the bottom say
      STUDENTS. On a shelf behind, in soft focus, a leather-bound cookbook
      titled "BANNER REFERENCE" lies closed, a thin layer of dust on its
      cover. Warm tungsten light. Minimal, painterly, no people. Conveys:
      the cookbook (Banner schema) lists what is possible; the ticket spike
      (Argos) says what is actually ordered.
  - id: top_tables
    kind: svg
    beat: "see it — the diagram"
    builder: f0_top_tables
    caption: "The Banner objects our college actually queries today — ranked by how many Argos reports touch them."
  - id: domains
    kind: svg
    beat: "what it really is"
    builder: f0_domains
    caption: "Five functional domains, none dominant. The warehouse's first star will leave at least two thirds of the catalog still running against Banner."
status: written
author: "Pedro Hernández"
created: 2026-05-24
---

## The hook

Every data-warehouse playbook in the Kimball canon starts the same way: *pick
the most important business process*. Universities almost always answer
"course registration." It is the textbook example, the photogenic star, the
first chapter of every higher-ed BI deck.

That answer is wrong for our college. We have evidence — not opinion, not
folklore. The Argos folder on the production server is a ledger of what the
campus *actually* prints. We parsed it. The numbers tell a different story.

## The everyday analogy

A restaurant kitchen has two reference texts. One is the cookbook on the
shelf: every dish the kitchen *could* serve. The other is the wooden ticket
spike at the pass: every dish the kitchen *did* serve, last night and the
night before, going back years. The cookbook is bigger, prettier, and
mostly aspirational. The spike is dog-eared, stained, and exactly accurate.

When you remodel the kitchen, you do not start from the cookbook. You start
from the spike. The spike tells you which prep station gets a refrigerator
and which gets a cutting board, because the spike tells you what the cooks
*actually do* between four and ten every evening.

{{figure:hero}}

Banner is the cookbook. Every table that *could* be queried is in there,
documented, joined, indexed. Argos is the spike. Every report the campus
*does* run lives in `.argosexport` bundles, with its SQL, its parameters,
and a record of who runs it. If you build the warehouse from the cookbook,
you will end up with a beautiful kitchen that does not match the orders.

## What it really is

The sibling project [argos_tool](#) parses every `.argosexport` bundle
exported from our college's production Argos server. For each DataBlock — the
unit of an Argos report — it pulls the SQL, the matched Banner objects, and
the report variants that share it. The output is one JSON per DataBlock at
`argos_tool/ArgosDoc/ai_data/`.

The script `src/argos_ingest.py` in this wiki rolls those JSONs into one
catalog: `data/argos_catalog.json`. Three numbers come out of it:

- **670 DataBlocks** — the discrete reports the school currently maintains.
- **272 unique Banner objects** referenced across all of them.
- **5 functional domains** — HR/Payroll, Position & Budget, Student
  Records, Finance/GL, and Person/Other — that bucket each report by its
  dominant table prefix.

The domain breakdown is the first headline:

{{figure:domains}}

The chart does *not* show one dominant slice. HR/Payroll is the largest
named domain at roughly a fifth of the catalog, with Student Records and
Finance/GL right behind it. Position & Budget — the part of the school
that decides who gets paid out of which fund — is the smallest *named*
slice. The largest slice of all, "Person / Other," is the catalog's most
honest admission: many reports are dominated by `SPRIDEN`, `SPBPERS`, and
the validation-code tables (`STV*`, `GTV*`) that sit underneath every
business process. There is no single warehouse you can build that
"replaces Argos" — the load is spread.

## See it — the diagram

The same evidence, table by table:

{{figure:top_tables}}

`spriden` leads the catalog at 203 reports — about one in every three
DataBlocks. That is the universal-identity table; every Argos report that
names a person reaches through it. `pwvempl` (employee view) is second at
111. `sfrstcr` (course registration) is third at 74 — quietly confirming
that the registrar's office *does* run real Argos reports, against the
folklore that says SSB and the Banner forms handle all of it. The next
three are `ftvorgn` (organization), `pebempl` (employee detail), and
`nbbposn` (position master).

Read this list as a punch list for the warehouse, then notice what it
tells you about *strategy*: the top six tables span four different
functional domains. No single first star covers half of them. Whichever
star ships first will leave the majority of the catalog still running
against Banner.

## Show me the code

The catalog is one command:

```text
python src/argos_ingest.py
```

It reads `../../argos_tool/ArgosDoc/ai_data/*.json` and writes
`data/argos_catalog.json`. The figures on this page read that catalog at
build time, so re-running `src/figures.py` after the next Argos export
refreshes both the bar chart and the domain breakdown without touching the
text. The numbers above will move with the production export — they are a
snapshot, not a constant.

The rollup carries three sections worth knowing:

```text
report_count        - 670
unique_table_count  - 272
table_frequency[]   - every Banner object, with the list of report names that
                      touch it. This is the lookup the warehouse priority list
                      is built from.
domain_summary[]    - {Person/Other: 286, HR/Payroll: 146, Student: 124,
                      Finance/GL: 70, Position & Budget: 44}
                      a quick way to count what each new dimension or fact
                      would replace.
```

## Where intuition fails

Three things in the catalog will surprise the warehouse builder.

1. **There is no dominant first star by raw frequency.** The five named
   domains divide the catalog into reasonably comparable slices. Whichever
   star ships first will leave at least two thirds of Argos still running
   against Banner. "Pick the busiest area" gives no clear winner here, so
   the first-star decision has to be made on other criteria — see
   [[G1_pick_a_process]] for what those criteria are and why
   Position & Budget wins them at our college.

2. **`SPRIDEN` is everywhere.** It appears in roughly one of every three
   reports. The corollary: any warehouse worth building has a strong
   Person/Identity dimension on day one. Skip that, and the first star
   feels disconnected from everything around it. [[A1_pidm]] is the
   article that explains why `SPRIDEN`'s key — the integer PIDM — is the
   universal join column behind every person in Banner.

3. **The registrar runs more Argos than folklore claims.** `SFRSTCR`
   (course registration) sits at #3 in the catalog with 74 reports. The
   conventional wisdom — "the registrar uses SSB; only HR has heavy
   Argos use" — comes from a smaller HR-only export we worked with
   earlier. The production directory tells a more even story. That
   matters for sequencing: the second and third stars in Track G should
   probably cover registration well before the catalog runs out of pain.

4. **The Argos catalog is one BI consumer, not the only one.** It counts
   what runs in Argos. It cannot count what runs in **Power BI**,
   **Tableau**, or Excel Power Query workbooks — and our college already
   uses all three. The institution's **strategic plan**
   anchors data-informed decision-making, and a national
   student-success initiative drove a data workshop in
   which faculty learned to read Power BI dashboards disaggregated by
   race, gender, and age during annual program review. The warehouse
   must feed Power BI semantic models AND Argos DataBlocks — both
   consumers, both first-class. The 670-DataBlock catalog tells you
   what to build for; the cultural layer it cannot see tells you how
   the output will be consumed. See [[F6_semantic_layer]] for how the
   two consumers share one set of definitions.

The catalog is a *priority signal*, not an instruction. It tells you what
the campus prints. The strategy of which fact to model first is its own
decision, and the next article picks it up.

## The one-sentence takeaway

Before you build a dimension, count the reports it would replace.

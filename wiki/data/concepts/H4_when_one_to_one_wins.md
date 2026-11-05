---
slug: H4_when_one_to_one_wins
track: H
track_name: "DataBlock architecture & engineering decisions"
title: "When 1:1 Wins — The Case for One DataBlock Per Report"
title_es: "Cuándo gana el 1:1 — el caso por un DataBlock por reporte"
difficulty: 2
tags: [argos, datablock, architecture, opinion, one-to-one, optimization, blast-radius]
related: [H1_one_to_one_vs_consolidated, H2_finding_consolidation_candidates, H3_safe_consolidation_migration, D4_shared_datablocks]
hook_en: "H1 framed the debate neutrally. H2 surfaced the consolidation candidates. H3 wrote the careful migration recipe. This article steps back from the neutrality and makes the contrarian case: in most Argos catalogs, **one DataBlock per report is the right default**. Not because consolidation is wrong — it is sometimes right — but because the costs of consolidation are systematically underestimated, and the benefits of 1:1 are systematically undersold. Here is the defense."
hook_es: "H1 enmarcó el debate neutralmente. H2 surfaceó los candidatos a consolidación. H3 escribió la receta de migración cuidadosa. Este artículo se aleja de la neutralidad y hace el caso contrarian: en la mayoría de catálogos Argos, **un DataBlock por reporte es el default correcto**. No porque consolidar esté mal — a veces es correcto — sino porque los costos de consolidar se subestiman sistemáticamente, y los beneficios del 1:1 se infraestiman. Esta es la defensa."
takeaway_en: "Keep 1:1 as the default; consolidate by exception, not by impulse. The catalog growing linearly with reports is not the problem people think it is. The problem people don't anticipate is the complexity that grows nonlinearly when one DataBlock has to serve every possible report."
takeaway_es: "Mantén 1:1 como default; consolida por excepción, no por impulso. El catálogo creciendo linealmente con los reportes no es el problema que la gente cree. El problema que la gente no anticipa es la complejidad que crece de forma no lineal cuando un DataBlock tiene que servir a cada reporte posible."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A surgeon's instrument tray laid out before an operation — twenty-seven specialized instruments arranged in neat rows, each one purpose-built, each one sharpened and maintained individually. No multitool in sight. The argument is older than software: precision work demands specialized tools."
    scene: >-
      A stainless-steel surgical instrument tray photographed from directly
      above on a clean operating-room table, lit by clinical white-amber
      light. Three rows of approximately nine instruments each are laid
      out in precise parallel: scalpels of three sizes, hemostats of four
      sizes, forceps of two shapes, retractors, scissors, needle holders,
      probes, suction tips. Each instrument rests in its labeled slot in
      the tray's contoured liner. The instruments are polished to a soft
      reflective shine. A coral surgical drape borders the tray on one
      side; a single sterile glove rests on the corner of the table next
      to the tray. No people, no patient — just the array of tools at the
      moment before the operation begins. Deep navy shadows behind the
      tray, amber operating-light warmth above. Painterly, surgical-
      photography aesthetic — feels like a still life of preparation.
      Conveys: each instrument has one specific purpose; the array
      accepts the redundancy in exchange for precision; no surgeon would
      substitute a multitool for any of them.
  - id: specialization_diagram
    kind: svg
    beat: "what it really is"
    builder: h4_specialization_diagram
    caption: "Left: five 1:1 DataBlocks, each small and focused, each optimization-tunable independently, each defect contained to one report. Right: one consolidated DataBlock with five branches via UNION ALL + discriminator — visually smaller (fewer files) but combinatorially more complex (every change must consider every consumer)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Track H opened with H1's neutral framing of the debate, H2's tooling
to identify candidates, and H3's careful migration recipe. The honest
thing to do — and the thing this wiki should do, since reasonable
engineers disagree about this — is now to make the contrarian case
explicitly. In most Argos catalogs, **one DataBlock per report is
the right default**. Not always. Not because consolidation is wrong
— it has real benefits, named fairly in H1. But because the costs
of consolidation are systematically underestimated, the benefits of
1:1 are systematically undersold, and the engineering community
tends to confuse "fewer files" with "less complexity." This article
is the case for keeping the default where it is, and consolidating
by exception rather than by impulse.

## The everyday analogy

Walk into a hospital operating room before a major procedure and
look at the surgical instrument tray. Twenty-seven instruments are
laid out in precise parallel rows. Three sizes of scalpel. Four
sizes of hemostat. Two shapes of forceps. Retractors. Suture
holders. Probes. Each one rests in its labeled slot in the tray's
contoured liner.

{{figure:hero}}

No surgeon, in any operating room in the world, opens that tray and
asks "could we reduce this to one multitool?" The question is
absurd. The redundancy in the tray is not waste; it is the
infrastructure that lets the surgeon do precision work without
breaking concentration. A 9mm hemostat and a 7mm hemostat are
*different tools* even though they both clamp. The surgeon picks
the right one in less than a second because the right one is
already on the tray, sharpened, ready, identifiable by shape.

Consolidating the tray would save shelf space and reduce the count
of items to sterilize. It would also kill the patient.

The argument is older than software. **Specialized tools beat
multitools whenever the work is precision work and the stakes are
real.** Argos reports against Banner are precision work. The
stakes — a CFO seeing wrong numbers, a federal report submitted
with a calculation error, a board paper that quotes a stale
figure — are real. The instinct to consolidate the catalog "for
maintainability" is the surgical equivalent of pitching the tray
in favor of a Leatherman. It looks like a cleanup. It is an
ablation.

This does not mean every surgical instrument is irreplaceable.
Some instruments on the tray are genuinely redundant and were
added by convention rather than necessity. But the right
discipline is to **examine each instrument individually** and
remove the ones that have not been picked up in five years — not
to dump the whole tray.

## What it really is

The case for 1:1 rests on six engineering observations, each one
familiar to anyone who has maintained both kinds of code:

**Optimization in isolation is a real advantage, not a theoretical
one.** A 1:1 DataBlock can be tuned for its specific query
pattern: a new index on the exact columns it filters by, a hint
that forces Oracle's optimizer toward the right plan, a query
rewrite that exploits the specific shape of its data. Every
optimization is contained. Consolidated DataBlocks force every
optimization to be a trade-off — an index that helps Consumer A
may hurt Consumer B, a hint that fixes one report's slowness may
introduce regression elsewhere. The tuning surface for a
consolidated DataBlock is the union of all its consumers'
performance constraints, and that union is rarely simultaneously
satisfiable.

**Blast radius matters more than catalog size.** A bug in a 1:1
DataBlock affects one report. A bug in a consolidated DataBlock
affects every consumer. The blast radius scales with how shared
the artifact is. Small artifacts produce small incidents; large
artifacts produce large ones. Pick which kind of incident you
want to debug at 11 PM the night before a board meeting.

**Cognitive load per DataBlock is the load that actually matters.**
Reading code is a much more frequent activity than writing it.
A focused DataBlock — one job, one parameter set, one column
contract — is read in two minutes and understood. A consolidated
DataBlock that serves five reports must be understood as five
SQL statements coexisting; the conditional branches, the
discriminator filters, the column-presence-checks all add up.
Complexity is not linear with feature count. It compounds.

**Change management for consolidated DataBlocks is expensive in
time the team often does not account for.** Every change to a
consolidated DataBlock requires re-testing every consumer. Every
test requires the consumer's report owner to verify the output
match. If a consolidated DataBlock has eight consumers, every
proposed change becomes an eight-stakeholder coordination
exercise. The team that promised "fewer DataBlocks means easier
maintenance" is now scheduling weekly meetings to push through
edits that would have been a one-hour change in the 1:1 world.

**Catalog navigability is not the constraint people imagine.** A
catalog of 500 DataBlocks is searchable by tooling — the BSS
schema search, the Argos designer's naming conventions, the
similarity analysis from [[H2_finding_consolidation_candidates]].
A catalog of 80 DataBlocks where each one has seven conditional
branches is harder to navigate cognitively, because the
navigation happens INSIDE each DataBlock instead of between
them. Reducing the number of files makes the catalog smaller; it
does not always make the system simpler.

**Argos's feature gaps push computation INTO the DataBlock, and
that computation does not consolidate cleanly.** This is the
argument from experience that anyone who has migrated reports
from Crystal Reports to Argos knows in their bones. Crystal has
**Distinct Count** as a native aggregation; Argos does not.
Crystal has rich percentage-of-group calculations across
multi-level groupings; Argos's crosstab support is much thinner.
When a Crystal report needs `DistinctCount({Student.PIDM})`
inside a crosstab, the conversion to Argos has only one workable
answer: **compute the distinct count in the DataBlock SQL
itself**, deliver it as a column the crosstab can SUM-as-if-it-
were-already-distinct. The same is true for percentage-of-group
calculations that span two or three group levels — Crystal's
`PercentageOfSum` is missing in Argos, so the percentage gets
computed in the SQL with `SUM() OVER (PARTITION BY ...)` window
functions tuned to the specific report's grouping. These
workarounds are clean when the DataBlock serves ONE report's
specific grouping. They become combinatorial when the same
DataBlock has to pre-compute every distinct count and every
percentage that every consumer might ever need. The 1:1 pattern
lets you build the SQL for the crosstab you have. The
consolidated pattern forces you to build for every crosstab you
might ever build — a SQL surface that grows nonlinearly with
each new consumer.

{{figure:specialization_diagram}}

The argument is not that consolidation has no benefits — it does,
real ones, named fairly in H1. The argument is that **the default
should be 1:1, with consolidation reserved for the cases where the
benefits are demonstrable and the consumers can be coordinated
without combinatorial cost.** The H2 similarity tool surfaces
candidates worth examining. The H3 migration recipe handles the
cases where consolidation is the right call. But the bias of this
article is that most candidates surfaced by H2, on close
inspection, should NOT be consolidated — and that the
"underrated" pattern in modern Argos shops is staying with what
already works.

## See it — the diagram

The diagram makes the same case visually that the analogy makes
narratively.

On the left: five 1:1 DataBlocks. Each is small, focused, owned
by one department, optimized for its specific query pattern. The
five together produce more files than the consolidated
alternative. They also produce a system where a change to Report
A is a change to Report A — not a change with five-way blast
radius.

On the right: one consolidated DataBlock with five branches.
Visually smaller in the catalog. But every parameter slot has to
serve five different consumers; every column has to be present
even when only one report uses it; every WHERE predicate has to
compose with every other; every change is a five-stakeholder
coordination exercise. The "fewer files" win is real. The
"simpler system" win is illusory.

## Show me the code

Here is one of the cases the H2 similarity tool surfaced — "FY
End Salary Increase Comparison - Admin and Staff" and "FY End
Salary Increase Comparison - FT Faculty" — that look like obvious
consolidation candidates at 1.000 score. The 1:1 versions:

```sql
-- DataBlock A — FY End Salary Increase, Admin and Staff
SELECT s.spriden_id, s.spriden_last_name,
       j.nbrjobs_salary, j.nbrjobs_eclass_code
FROM   nbrjobs j
JOIN   spriden s ON s.spriden_pidm = j.nbrjobs_pidm
                 AND s.spriden_change_ind IS NULL
                 AND s.spriden_entity_ind = 'P'
WHERE  j.nbrjobs_eclass_code IN ('AD', 'ST')
  AND  j.nbrjobs_effective_date = (SELECT MAX(...) ... );

-- DataBlock B — FY End Salary Increase, FT Faculty
SELECT s.spriden_id, s.spriden_last_name,
       j.nbrjobs_salary, j.nbrjobs_eclass_code
FROM   nbrjobs j
JOIN   spriden s ON s.spriden_pidm = j.nbrjobs_pidm
                 AND s.spriden_change_ind IS NULL
                 AND s.spriden_entity_ind = 'P'
WHERE  j.nbrjobs_eclass_code IN ('FF')
  AND  j.nbrjobs_effective_date = (SELECT MAX(...) ... );
```

Two DataBlocks. One-line filter difference. The consolidated
alternative collapses them with a discriminator parameter:

```sql
-- Consolidated alternative — one DataBlock, two consumers
SELECT s.spriden_id, s.spriden_last_name,
       j.nbrjobs_salary, j.nbrjobs_eclass_code,
       :main_DD_audience AS audience
FROM   nbrjobs j
JOIN   spriden s ON s.spriden_pidm = j.nbrjobs_pidm
                 AND s.spriden_change_ind IS NULL
                 AND s.spriden_entity_ind = 'P'
WHERE  ( (:main_DD_audience = 'AdminStaff'
            AND j.nbrjobs_eclass_code IN ('AD', 'ST'))
      OR (:main_DD_audience = 'FTFaculty'
            AND j.nbrjobs_eclass_code IN ('FF')) )
  AND  j.nbrjobs_effective_date = (SELECT MAX(...) ... );
```

The consolidated version saves one DataBlock. The cost: the WHERE
clause now branches on an audience parameter. The cost gets worse
when a third audience appears ("Part-time faculty"), then a
fourth ("Department chairs only"), then a fifth ("Faculty above
a salary threshold"). The 1:1 alternative remains five small
DataBlocks; the consolidated alternative becomes a `CASE`-
ridden monster.

The two-DataBlock case at 1.000 similarity looks like an obvious
consolidation candidate. On closer inspection, it is two reports
with two different audiences (HR for Admin/Staff, the Provost
for Faculty) and two different governance owners. Consolidating
them creates a coordination problem (any change to the
consolidated DataBlock requires both HR and Provost sign-off)
that did not exist before. The "obvious" consolidation is
exactly the case where 1:1 wins.

**The Argos-feature-gap case in code.** Consider an enrollment
crosstab — `Distinct Students` by `College` (rows) by `Term`
(columns). In Crystal this is a one-line formula:
`DistinctCount({SFRSTCR.PIDM})` placed in the crosstab cell.
Argos has no equivalent. The only way to deliver the number is
to pre-compute it in the DataBlock SQL with a column the
crosstab can SUM:

```sql
-- 1:1 DataBlock for this specific crosstab.
-- The DISTINCT count is pre-computed via ROW_NUMBER + grouping;
-- the crosstab SUMs the resulting flag.
SELECT  c.college_code,
        t.term_code,
        CASE WHEN ROW_NUMBER() OVER (
                 PARTITION BY r.sfrstcr_pidm,
                              c.college_code,
                              t.term_code
                 ORDER BY r.sfrstcr_pidm
             ) = 1 THEN 1 ELSE 0
        END AS distinct_student_flag
FROM    sfrstcr r
JOIN    sgbstdn s ON ...        -- college lookup (effective dated)
JOIN    stvterm t ON ...
JOIN    stvcoll c ON ...;
-- Crosstab in Argos: SUM(distinct_student_flag) by college x term
-- gives the distinct student count for each cell.
```

The SQL is tight because it pre-computes the distinct-count
flag for EXACTLY the (college × term) partition the crosstab
needs. Add a second consumer that wants the same numbers by
(major × term), and the consolidated DataBlock now has to emit
TWO flag columns with TWO different `PARTITION BY` clauses.
Add a third by (advisor × term), and it is three. Add a fourth
that wants percentages-of-college-total, and the SQL now needs
`SUM() OVER (PARTITION BY college_code) AS college_total` plus
the division. By the fifth consumer the DataBlock has eight
window functions, six `PARTITION BY` variants, and an audit
trail that nobody reads. The 1:1 alternative is five
DataBlocks, each with ONE clean window function tuned to its
crosstab. The 1:1 version is bigger in file count and smaller
in cognitive load — exactly the trade the consolidated pattern
misjudges in its favor.

The same dynamic applies to percentage-of-group calculations
across multi-level groupings. Crystal computes them in the
report layout; Argos computes them in the DataBlock SQL. The
SQL for "percentage of college-total within term" needs one
specific `SUM() OVER` shape. The SQL for "percentage of
term-total within college" needs a different one. Consolidating
multiple percentage reports into one DataBlock means carrying
every possible `SUM() OVER` variant in the column set — clean
per consumer becomes muddled in the union.

## Where intuition fails

Five common pro-consolidation arguments, and the honest response
to each:

1. **"Drift between similar reports is a real risk."** Yes, it
   is. Two reports computing "headcount" differently is a
   governance failure waiting to happen. But the right fix is
   not consolidating the DataBlocks — it is establishing a
   shared SQL view (`v_active_employee_count`) that BOTH 1:1
   DataBlocks reference. The view encapsulates the definition;
   the DataBlocks remain specialized to their consumers. You
   get the consistency benefit without the blast-radius cost.

2. **"Bug fixes propagate automatically when consolidated."** Also
   true. So does the bug. A defect introduced into a consolidated
   DataBlock affects every consumer instantly. A defect in a 1:1
   DataBlock affects one. The "propagation" benefit cuts both
   ways and is often unflattering to the consolidated pattern
   on the unhappy-path side.

3. **"The catalog is too big to navigate."** A catalog the team
   cannot navigate is usually under-tooled, not over-populated.
   The fix is naming conventions, schema search (BSS does this),
   ownership tags, and periodic audits — not consolidation.
   Hiding complexity inside a smaller number of larger
   DataBlocks does not reduce it; it just makes it less
   findable.

4. **"Consolidation forces architectural thinking."** This is
   true and is the strongest consolidation argument. Building
   a consolidated DataBlock requires deciding "what is the
   right column set, what are the right parameters, what are
   the right output contracts" — questions that 1:1 lets you
   dodge. But the same architectural thinking can be applied
   to 1:1 DataBlocks by establishing TEMPLATES and STANDARDS
   for new ones, without forcing the run-time consolidation.

5. **"This is what 'modern' shops do."** Modern shops also
   often have bigger budgets, larger teams, and the discipline
   to do consolidation right. The teams that adopt consolidation
   on a smaller team without proportional governance investment
   end up with monolithic DataBlocks that nobody dares change.
   The right question is not "what do modern shops do" — it is
   "what discipline can our team sustain over five years."

## The one-sentence takeaway

Keep 1:1 as the default; consolidate by exception, not by impulse.
The catalog growing linearly with reports is not the problem people
think it is. The problem people don't anticipate is the complexity
that grows nonlinearly when one DataBlock has to serve every
possible report.

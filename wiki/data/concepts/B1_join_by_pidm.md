---
slug: B1_join_by_pidm
track: B
track_name: "The canonical joins"
title: "Joining by PIDM — SPRIDEN and the Universal Key"
title_es: "JOIN por PIDM — SPRIDEN y la llave universal"
difficulty: 1
tags: [banner, pidm, spriden, join, canonical, foundation]
related: [A1_pidm, E2_spriden_change_ind, E1_phantom_inner_join, B4_double_spriden]
hook_en: "Every report that displays a person's name uses the same three-line SQL incantation. It looks like boilerplate. It is not. Each condition earns its place — and if you move any of them to the wrong clause, you change what the word LEFT means."
hook_es: "Cada reporte que muestra el nombre de una persona usa el mismo conjuro SQL de tres líneas. Parece boilerplate. No lo es. Cada condición se gana su lugar — y si mueves cualquiera de ellas a la cláusula equivocada, cambias lo que la palabra LEFT significa."
takeaway_en: "The canonical SPRIDEN join is three conditions in ON: `spriden_pidm = <source>_pidm AND spriden_change_ind IS NULL AND spriden_entity_ind = 'P'`. All three belong in ON, never in WHERE. The pattern is identical across every person-bearing Banner table — SFRSTCR, PHRHIST, NBRJOBS, GOBEACC, FTVVEND. One idiom, one pattern, every counter."
takeaway_es: "El JOIN canónico a SPRIDEN son tres condiciones en ON: `spriden_pidm = <source>_pidm AND spriden_change_ind IS NULL AND spriden_entity_ind = 'P'`. Las tres van en ON, nunca en WHERE. El patrón es idéntico para cada tabla Banner que contiene personas — SFRSTCR, PHRHIST, NBRJOBS, GOBEACC, FTVVEND. Un solo modismo, un solo patrón, cada mostrador."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A customs counter at an international airport, a passport held open on the desk with its number highlighted in coral; behind the officer, a wall of arrival-form templates in different languages, all sharing the same passport-number lookup."
    scene: >-
      An international airport customs counter at morning light, a uniformed
      officer's hand visible holding open a passport on the polished wooden desk,
      the passport's number page visible with the long passport number
      highlighted in coral ink. On the desk beside the passport, a stack of
      arrival-form papers in different colors and different languages (English,
      Spanish, French, Japanese) — each form has a different layout but a single
      blank field labeled "Passport Number" highlighted with the same coral ink.
      Behind the counter, a wall poster in the background reads "ONE PASSPORT,
      EVERY COUNTRY" in faded amber lettering. No people's faces visible — just
      the gloved hand on the passport. Deep navy customs-hall shadows, amber
      overhead light pooling on the desk. Painterly, customs-counter aesthetic.
  - id: join_pattern
    kind: svg
    beat: "what it really is"
    builder: b1_join_pattern
    caption: "Three source tables (SFRSTCR, PHRHIST, GOBEACC) on the left, each with a `_pidm` column highlighted; a single SPRIDEN box on the right with `spriden_pidm` highlighted; three CORAL arrows converging from the source tables to SPRIDEN, each labeled with the 3-condition ON clause."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Every report that displays a person's name uses the same three-line SQL incantation. It looks like boilerplate. It is not. Each condition earns its place — and if you move any of them to the wrong clause, you change what the word LEFT means.

## The everyday analogy

Fly into a country and the customs officer holds out a hand for one thing: your passport. The form you filled out on the plane is different in every country — different boxes, different languages, different colors of ink — but the passport is the same. The officer matches your passport number to your arrival record, checks the photo against your face, and waves you through.

The customs office does not look up arriving passengers by name. Names are messy — spellings vary, transliterations differ, married/maiden distinctions. Names are how the passenger thinks of themselves; passport numbers are how governments track them. Every country, every airport, every customs counter joins to the same passport database on the same number — and then displays the current name from that database for the form they need to print.

{{figure:hero}}

Banner is the customs office and PIDM is the passport number. Every person-bearing Banner table — `SFRSTCR` (the registration form), `PHRHIST` (the payroll record), `NBRJOBS` (the job assignment), `GOBEACC` (the security badge) — holds the PIDM. To put a human-readable name on the report, you join to `SPRIDEN` (the passport database) on PIDM and pull the current name. The join is identical every time because the contract is identical: same passport, same translation.

A returning citizen presents the same passport as a visiting tourist — the passport database does not care WHY you are entering. A person playing multiple roles in Banner (student + employee + vendor) shows the same PIDM at every counter; the join pattern is unchanged whether the source table is a student record or an employee record. Three conditions, one pattern, every counter.

## What it really is

The canonical SPRIDEN join has three conditions, and they all live INSIDE the `ON` clause:

1. **`s.spriden_pidm = <source>.<col>_pidm`** — the actual join key. The `_pidm` suffix is universal across person-bearing Banner tables: `SFRSTCR_PIDM`, `SGBSTDN_PIDM`, `PHRHIST_PIDM`, `NBRJOBS_PIDM`, `GOBEACC_PIDM`, `FTVVEND_PIDM`.
2. **`s.spriden_change_ind IS NULL`** — restrict to the CURRENT name row. SPRIDEN holds one row per name version per person; without this filter the join multiplies rows by every historical name change. See [[E2_spriden_change_ind]].
3. **`s.spriden_entity_ind = 'P'`** — restrict to people, not companies. The PIDM space is shared with corporations (`'C'`); vendor records can leak into person rosters without this filter.

Why all three belong in ON, not WHERE: with `INNER JOIN`, filters in WHERE behave the same. But the moment someone changes the JOIN to `LEFT JOIN` (to include sources without a SPRIDEN row), a WHERE filter rejects the NULL-extended rows and silently converts the LEFT JOIN back to an INNER. See [[E1_phantom_inner_join]] for the trap. Filters that belong to the join go in ON.

{{figure:join_pattern}}

Common SELECT choices from SPRIDEN: `SPRIDEN_ID` (the 8-digit visible Banner ID — what users recognize); `SPRIDEN_LAST_NAME`, `SPRIDEN_FIRST_NAME`, `SPRIDEN_MI` (current name components). The SSN is not on SPRIDEN: it is `SPBPERS_SSN`, and it stays out of a SELECT unless an audit requires it. Never display the raw PIDM to users (see [[A1_pidm]] gotcha 5).

When you need TWO different people in the same query (student + advisor, employee + supervisor), the pattern extends to two SPRIDEN joins with different aliases. See [[B4_double_spriden]].

## See it — the diagram

Three source tables on the left — `SFRSTCR` (registrations), `PHRHIST` (payroll), `GOBEACC` (security accounts) — each with their `_pidm` column highlighted in coral. Three coral arrows converge from those columns to a single `SPRIDEN` box on the right, its `spriden_pidm` column highlighted. Each arrow carries the full 3-condition ON clause in small mono type below it. The visual says: three different source tables, three different report types, one PIDM, one SPRIDEN join pattern. The passport analogy made structural: same lookup, every counter.

## Show me the code

**The canonical join — course roster:**
```sql
-- Course roster for a specific term: PIDM is the passport,
-- SPRIDEN translates it to a current name.
SELECT s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name,
       r.sfrstcr_crn,
       r.sfrstcr_credit_hr
FROM   sfrstcr r
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  r.sfrstcr_term_code = '202610'
ORDER BY s.spriden_last_name, s.spriden_first_name;
```

**Same pattern, different source — employee payroll line:**
```sql
SELECT s.spriden_id,
       s.spriden_last_name || ', ' || s.spriden_first_name AS name,
       p.phrhist_year,
       p.phrhist_payno,
       p.phrhist_gross
FROM   phrhist p
JOIN   spriden s
       ON  s.spriden_pidm        = p.phrhist_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  p.phrhist_disp >= '60';    -- final pay events only (E3 explains the codes)
```

**Vendor source — individuals vs companies:**
```sql
-- A vendor can be a person ('P') or a company ('C'), so no entity filter here.
SELECT s.spriden_id,
       s.spriden_last_name AS company_or_lastname,
       s.spriden_entity_ind,
       v.ftvvend_eff_date,
       v.ftvvend_term_date
FROM   ftvvend v
JOIN   spriden s
       ON  s.spriden_pidm        = v.ftvvend_pidm
       AND s.spriden_change_ind  IS NULL
WHERE  v.ftvvend_term_date IS NULL          -- still an active vendor
   OR  v.ftvvend_term_date > SYSDATE;
```

## Where intuition fails

1. **All three conditions in ON, never in WHERE.** The single most copied bug. `WHERE spriden_change_ind IS NULL` works for INNER JOIN but converts a LEFT JOIN back to INNER silently. Put the change_ind and entity_ind filters in ON alongside the PIDM equality.

2. **Omitting `entity_ind = 'P'` lets corporations into person rosters.** Most reports never see corporations, but the moment a join chain touches a vendor table, the missing filter shows up as "Acme Office Supplies, Inc." in the student list. The filter is cheap insurance.

3. **`LEFT JOIN spriden` when SPRIDEN might be missing.** A source table can hold a PIDM that has been hard-deleted from SPRIDEN (rare but possible in legacy migrations). Inner-joining drops those rows silently. Use `LEFT JOIN` with `COALESCE(spriden_last_name, 'UNKNOWN')` if completeness matters.

4. **Joining by `SPRIDEN_ID` instead of `SPRIDEN_PIDM`.** The ID is the visible 8-digit number users recognize; the PIDM is the internal surrogate. The ID can change (corrections, re-issues); the PIDM cannot. Always join on PIDM. See [[A1_pidm]].

5. **Joining `SPBPERS` for the SSN without need.** The SSN is not on SPRIDEN; it is `SPBPERS_SSN`, and it is sensitive PII. Including it in a SELECT exposes it to logs, exports, screenshots, and people who should not see it. Default to not selecting it; require an explicit audit-trail justification.

## The one-sentence takeaway

The canonical SPRIDEN join is three conditions in ON: `spriden_pidm = <source>_pidm AND spriden_change_ind IS NULL AND spriden_entity_ind = 'P'`. All three belong in ON, never in WHERE. The pattern is identical across every person-bearing Banner table. One idiom, one pattern, every counter.

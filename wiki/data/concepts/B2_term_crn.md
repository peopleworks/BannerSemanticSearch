---
slug: B2_term_crn
track: B
track_name: "The canonical joins"
title: "TERM_CODE + CRN — The Registration Compound Key"
title_es: "TERM_CODE + CRN — la llave compuesta del registro"
difficulty: 1
tags: [banner, term-code, crn, sfrstcr, ssbsect, compound-key, join]
related: [A1_pidm, A7_term_codes, B1_join_by_pidm, B6_catalog_vs_section, E1_phantom_inner_join]
hook_en: "You write `JOIN ssbsect ON ssbsect_crn = sfrstcr_crn`. The query runs. It returns rows — five times more than expected. The CRN looked global. It is not. CRN is unique only WITHIN a term, and you just joined across every term that ever reused it."
hook_es: "Escribes `JOIN ssbsect ON ssbsect_crn = sfrstcr_crn`. La consulta corre. Devuelve filas — cinco veces más de lo esperado. El CRN parecía global. No lo es. El CRN es único solo DENTRO de un término, y acabas de unir a través de cada término que alguna vez lo reutilizó."
takeaway_en: "CRN is unique within a term, not across terms. Every join involving CRN must include TERM_CODE as a second condition. The compound key is `(term_code, crn)` — two columns in ON, never one. CRN-alone joins silently multiply rows by the number of historical reuses."
takeaway_es: "El CRN es único dentro de un término, no a través de términos. Cada JOIN que involucra CRN debe incluir TERM_CODE como segunda condición. La llave compuesta es `(term_code, crn)` — dos columnas en ON, nunca una. Los JOINs solo por CRN multiplican silenciosamente las filas por el número de reutilizaciones históricas."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A boarding pass on a wooden desk showing flight number 'UA 1234' large in coral, date '2026-03-15' beside it in amber; alongside, a second boarding pass with same flight number 'UA 1234' but different date '2026-03-16' — two different flights, same number."
    scene: >-
      An airline check-in counter at evening light, two boarding passes laid out
      side by side on a polished wooden surface. Both boarding passes show the
      same large flight number "UA 1234" in coral ink. But the dates differ: the
      left one reads "2026-03-15," the right one reads "2026-03-16." Different
      gates, different seat assignments, different aircraft tail numbers visible
      in small print. A baggage tag and a stub-pencil rest beside the passes.
      Deep navy airport shadows in the background, amber check-in counter light.
      No people. Painterly, airport-counter aesthetic.
  - id: compound_join
    kind: svg
    beat: "what it really is"
    builder: b2_compound_join
    caption: "Two table cards (SFRSTCR and SSBSECT) side by side; each card shows two highlighted cells — `term_code` and `crn`; two CORAL arrows connect the two pairs of cells between the cards; below, the ON clause with both equality conditions in mono."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You write `JOIN ssbsect ON ssbsect_crn = sfrstcr_crn`. The query runs. It returns rows — five times more than expected. The CRN looked global. It is not. CRN is unique only WITHIN a term, and you just joined across every term that ever reused it.

## The everyday analogy

Look at a boarding pass. The big number on it — `UA 1234` — is the flight number. Type just `UA 1234` into a flight-status app and the app asks "for which date?" Because flight number `UA 1234` is run almost every day. The flight from Chicago to Denver on March 15 is a completely different flight from the one on March 16 — different crew, different aircraft, different passengers, different weather, different on-time history. The flight number identifies the ROUTE; the date identifies the SPECIFIC FLIGHT.

{{figure:hero}}

To find your seat, the airline's system needs BOTH: flight number AND date. The seat assignment on `UA 1234 / 2026-03-15` is unrelated to the seat assignment on `UA 1234 / 2026-03-16`. The same is true of every operational record — the catering manifest, the fuel order, the gate assignment, the delay log. All keyed on the compound (flight number, date).

Banner's registration system has the same shape. CRN `12345` is the flight number — a Course Reference Number that identifies a specific section pattern. TERM_CODE `'202610'` is the date — the academic session that section was offered in. Together they identify one specific section: CRN 12345 in Fall 2026, with its specific instructor, meeting times, enrolled students, and grade roster. CRN 12345 in Spring 2027 is a different section — possibly the same course taught by the same instructor, possibly something entirely unrelated. The CRN is the route; the term is the date; you need both.

## What it really is

**CRN** (`SFRSTCR_CRN`, `SSBSECT_CRN`) is a 5-digit number unique WITHIN A TERM but reused ACROSS TERMS. CRN 12345 in Fall 2026 has no relationship to CRN 12345 in Spring 2027 even if they share an instructor or a subject code.

**TERM_CODE** (`SFRSTCR_TERM_CODE`, etc.) is the academic session anchor — see [[A7_term_codes]] for the YYYYTT format.

Together they form the **compound primary key** of a course section. `SSBSECT` (the section master) has a composite PK on `(ssbsect_term_code, ssbsect_crn)`. Every joining table — `SFRSTCR`, `SHRGRDE`, `SSRMEET` — references both.

{{figure:compound_join}}

The JOIN pattern is two equality conditions in the ON clause: one on `_term_code`, one on `_crn`. Same shape every time, just paired across different source tables.

Why CRNs are reused: the registration system has finite CRN space (5 digits = max 99,999) and re-uses CRNs across terms by design. A section that ran in Fall 2020 may have its CRN recycled to a completely different course in Fall 2026. Joining on CRN alone treats these as the same section — wrong.

To pull the section's details (title, meeting times, instructor), the canonical chain is `SFRSTCR → SSBSECT → SCBCRSE`. See [[B6_catalog_vs_section]] for the catalog-vs-section distinction and [[B3_effective_max]] for the SCBCRSE effective-dating pattern.

## See it — the diagram

Two table cards side by side — `SFRSTCR` on the left, `SSBSECT` on the right. Each card highlights two cells in coral: `term_code` and `crn`. Two coral arrows connect the matching pairs: one from `sfrstcr_term_code` to `ssbsect_term_code`, one from `sfrstcr_crn` to `ssbsect_crn`. Below, the ON clause is written in monospace: `ON sect.ssbsect_term_code = r.sfrstcr_term_code AND sect.ssbsect_crn = r.sfrstcr_crn`. The visual is the flight-number-plus-date pattern rendered as a SQL join: two columns in the ON, never one.

## Show me the code

**The simple roster — join SFRSTCR to SSBSECT on the compound key:**
```sql
-- Roster for a specific section: TERM_CODE + CRN both required.
SELECT s.spriden_id,
       s.spriden_last_name,
       sect.ssbsect_subj_code,
       sect.ssbsect_crse_numb,
       sect.ssbsect_seq_numb,
       r.sfrstcr_credit_hr
FROM   sfrstcr r
JOIN   ssbsect sect
       ON  sect.ssbsect_term_code = r.sfrstcr_term_code
       AND sect.ssbsect_crn       = r.sfrstcr_crn
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  r.sfrstcr_term_code = '202610'
  AND  r.sfrstcr_crn       = '12345';
```

**The bug — CRN-only join (silent multiplication):**
```sql
-- WRONG: joins on CRN alone, ignoring term_code.
-- If CRN 12345 has been reused in 3 prior terms, this returns
-- 4x the expected rows.
SELECT r.sfrstcr_pidm, sect.ssbsect_subj_code
FROM   sfrstcr r
JOIN   ssbsect sect ON sect.ssbsect_crn = r.sfrstcr_crn
WHERE  r.sfrstcr_term_code = '202610';
```

**Grade history for a section — same compound join:**
```sql
-- Academic history: SHRTCKN holds the course (term + CRN), SHRTCKG the grade.
-- SHRTCKG keeps every grade change, so take the latest one.
SELECT s.spriden_id,
       g.shrtckg_grde_code_final,
       g.shrtckg_credit_hours
FROM   shrtckn n
JOIN   shrtckg g
       ON  g.shrtckg_pidm        = n.shrtckn_pidm
       AND g.shrtckg_term_code   = n.shrtckn_term_code
       AND g.shrtckg_tckn_seq_no = n.shrtckn_seq_no
JOIN   spriden s
       ON  s.spriden_pidm        = n.shrtckn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  n.shrtckn_term_code = '202610'
  AND  n.shrtckn_crn       = '12345'
  AND  g.shrtckg_seq_no = (SELECT MAX(g2.shrtckg_seq_no)
                           FROM   shrtckg g2
                           WHERE  g2.shrtckg_pidm        = g.shrtckg_pidm
                             AND  g2.shrtckg_term_code   = g.shrtckg_term_code
                             AND  g2.shrtckg_tckn_seq_no = g.shrtckg_tckn_seq_no);
```

## Where intuition fails

1. **CRN-alone joins are the single most common multiplication bug in registration reporting.** The query "looks" right — one extra condition in WHERE, one fewer condition in ON — but returns 2x, 5x, 10x the rows depending on how often the CRN has been reused. The BSS SQL Explainer flags `SSBSECT JOIN ... ON crn` without the term_code companion.

2. **Both conditions belong in ON, not WHERE.** Same lesson as [[B1_join_by_pidm]] — putting `AND ssbsect_term_code = sfrstcr_term_code` in WHERE works for INNER JOIN but converts a LEFT JOIN to an effective INNER. See [[E1_phantom_inner_join]].

3. **CRN format varies by installation.** Most Banner sites use 5-digit numeric CRNs. Some sites use 4-digit. Older migrations sometimes have alphanumeric CRNs. The format does not change the compound-key rule — join on both columns regardless.

4. **`SSRMEET` (meeting times) has multiple rows per section.** A section meeting MWF 9-10 might have one row per meeting day. Joining `SSBSECT` to `SSRMEET` on the (term, CRN) compound key returns multiple meeting-time rows per section — expected. Aggregate or filter if you need one row per section.

5. **Sub-sections (lab + lecture pairings) share a linked-section code.** `SSBSECT_LINK_IDENT` connects a lecture section to its required labs. A query wanting both lecture AND linked labs follows this link in addition to the compound key — a separate, more advanced join pattern.

## The one-sentence takeaway

CRN is unique within a term, not across terms. Every join involving CRN must include TERM_CODE as a second condition. The compound key is `(term_code, crn)` — two columns in ON, never one. CRN-alone joins silently multiply rows by the number of historical reuses.

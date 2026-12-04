---
slug: B6_catalog_vs_section
track: B
track_name: "The canonical joins"
title: "Catalog vs Section — SCBCRSE and SSBSECT"
title_es: "Catálogo vs sección — SCBCRSE y SSBSECT"
difficulty: 2
tags: [banner, scbcrse, ssbsect, course-catalog, section, sfrstcr, join]
related: [B2_term_crn, B3_effective_max, A5_effective_dating, E6_effective_date_trap, B1_join_by_pidm]
hook_en: "SCBCRSE has a column called `eff_term`. SSBSECT has a `term_code`. They look related — so people join them. And when they do, three catalog versions of the same course silently multiply the result by three, and a 2020 transcript retroactively shows the 2024 course title. The join needs a bound, not just an equality."
hook_es: "SCBCRSE tiene una columna llamada `eff_term`. SSBSECT tiene un `term_code`. Parecen relacionadas — así que la gente las une. Y cuando lo hacen, tres versiones de catálogo del mismo curso multiplican silenciosamente el resultado por tres, y un transcript de 2020 muestra retroactivamente el título del curso de 2024. El JOIN necesita un límite, no solo una igualdad."
takeaway_en: "SCBCRSE is the course catalog (what the course IS — title, credits, subject). SSBSECT is the section master (a specific OFFERING — CRN, term, instructor). Students enroll in sections, not catalog entries. Join SSBSECT to SCBCRSE on (subj_code, crse_numb) with a MAX-effective bound of `scbcrse_eff_term <= ssbsect_term_code` to get the catalog version current AS OF the section's term."
takeaway_es: "SCBCRSE es el catálogo de cursos (lo que el curso ES — título, créditos, materia). SSBSECT es el maestro de secciones (una OFERTA específica — CRN, término, instructor). Los estudiantes se inscriben en secciones, no en entradas de catálogo. Une SSBSECT a SCBCRSE por (subj_code, crse_numb) con un límite MAX-effective de `scbcrse_eff_term <= ssbsect_term_code` para obtener la versión del catálogo vigente EN EL TÉRMINO de la sección."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A library: a single catalog card pulled from a wooden card-catalog drawer (the descriptive entry) beside three physical copies of the same book on a nearby shelf (the borrowable instances), each copy with its own status sticker."
    scene: >-
      A vintage library at golden hour, a single oak card-catalog drawer pulled
      partially open in the foreground showing one card pulled out and resting on
      top of the drawer — the card hand-typed with "PRIDE AND PREJUDICE /
      Austen, Jane / 823.7 AUS / 1813" in coral typewriter ink. Just behind the
      drawer, a wooden shelf holds three physical copies of the same novel, each
      in slightly different condition: one with a crisp dust jacket, one with a
      torn cover, one with a "REFERENCE — DO NOT REMOVE" coral sticker. A
      library card and an embossing stamp rest on the drawer. Deep navy library
      shadows behind, amber late-day light raking across the drawer and shelf,
      coral accents on the catalog card and the reference sticker. No people.
      Painterly, library-archive aesthetic.
  - id: catalog_section
    kind: svg
    beat: "what it really is"
    builder: b6_catalog_section
    caption: "Left: one SCBCRSE row showing (subj_code='ENGL', crse_numb='201', eff_term='202110', title='Introduction to British Literature') in coral; right: three SSBSECT rows for ENGL 201 in three different terms (each with its own CRN), all joining back to the same catalog entry via subj_code + crse_numb."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

`SCBCRSE` has a column called `eff_term`. `SSBSECT` has a `term_code`. They look related — so people join them. And when they do, three catalog versions of the same course silently multiply the result by three, and a 2020 transcript retroactively shows the 2024 course title. The join needs a bound, not just an equality.

## The everyday analogy

Walk into a library and search the catalog for "Pride and Prejudice." The catalog returns one entry — the book's CATALOG record. Title, author, publication year, ISBN, Dewey class. The catalog entry tells you what the book IS. It does not tell you whether the library has the book available right now.

To borrow the book, you need a PHYSICAL COPY. The library may have three copies on the shelf — Copy #1 in good condition, Copy #2 with a torn cover, Copy #3 reserved for reference. Each copy has its own status (available, checked out, reserved, lost), its own due date if checked out, its own physical location. You borrow A COPY, not the catalog entry.

{{figure:hero}}

The catalog entry persists across all the copies. If the library buys a fourth copy next year, it gets the same catalog entry. If a copy is lost or weeded, the catalog entry stays — pointing now to fewer physical copies. The catalog describes the WORK; the copies are the lend-able INSTANCES.

Banner's course schema works the same way. `SCBCRSE` is the catalog entry — "ENGL 201, Introduction to British Literature, 3 credit hours." Every offering of ENGL 201 across every term shares the same catalog entry. `SSBSECT` is the physical copy — "ENGL 201 CRN 12345, Fall 2026, MWF 9-10, Smith." Students "borrow" sections (enroll in them), not catalog entries. The catalog tells you what the course IS; the section tells you when and where you can take it.

And like the library catalog, SCBCRSE is effective-dated. If the English department renames ENGL 201 in 2024 from "Introduction to British Literature" to "Foundations of British Literature," the catalog gets a new effective row. Sections offered before 2024 still link back to the older catalog version with the older title — see [[E6_effective_date_trap]] for the join-time bound that makes this work correctly.

## What it really is

**`SCBCRSE`** — the course catalog table.
- Key: `(subj_code, crse_numb, eff_term)`. Effective-dated.
- Holds: title, credit hours, course level (UG/GR), subject, department, prerequisites (in `SCRRTST`).
- One LOGICAL course = many catalog rows over time.

**`SSBSECT`** — the section master table.
- Key: `(term_code, crn)`. NOT effective-dated.
- Holds: subject code, course number, section sequence, schedule type, max enrollment, status.
- One section = one row per (term, CRN). When the term ends, the row stays as history.

**The join from section to catalog:**
```sql
SSBSECT.ssbsect_subj_code = SCBCRSE.scbcrse_subj_code
AND SSBSECT.ssbsect_crse_numb = SCBCRSE.scbcrse_crse_numb
AND SCBCRSE.scbcrse_eff_term = (
      SELECT MAX(scbcrse_eff_term)
      FROM scbcrse sc2
      WHERE sc2.scbcrse_subj_code = SSBSECT.ssbsect_subj_code
        AND sc2.scbcrse_crse_numb = SSBSECT.ssbsect_crse_numb
        AND sc2.scbcrse_eff_term <= SSBSECT.ssbsect_term_code
    )
```

The `<= SSBSECT.ssbsect_term_code` bound is the key — catalog version current AS OF the section's term, not today. See [[B3_effective_max]].

{{figure:catalog_section}}

**Companion tables:** `SIRASGN` (instructor per section), `SSRMEET` (meeting times), `SSRXLST` (cross-listed sections).

**Why students enroll in sections, not catalog entries:** the catalog has no schedule, no instructor, no max enrollment, no CRN. Registration needs a specific time-and-place. The section is the lend-able copy.

## See it — the diagram

One SCBCRSE row on the left, showing `(subj_code='ENGL', crse_numb='201', eff_term='202110', title='Introduction to British Literature')` — the catalog card, rendered as a database row, highlighted in coral. Three coral arrows arc from it to three SSBSECT rows on the right: ENGL 201 CRN 12345 in term 202210, ENGL 201 CRN 23456 in term 202310, ENGL 201 CRN 34567 in term 202410. All three sections point back to the SAME catalog entry via `subj_code` and `crse_numb`. A callout below reads "MAX-effective bound on scbcrse_eff_term <= ssbsect_term_code" — the piece that selects the right catalog version for each section's term. The visual says: one catalog entry, many sections; the join is on the course identity, but scoped by term.

## Show me the code

**A student's roster with course titles, joining all three tables:**
```sql
SELECT r.sfrstcr_term_code,
       sect.ssbsect_crn,
       sect.ssbsect_subj_code,
       sect.ssbsect_crse_numb,
       sect.ssbsect_seq_numb,
       cat.scbcrse_title         AS course_title,
       cat.scbcrse_credit_hr_low AS credit_hours,
       r.sfrstcr_credit_hr       AS credit_hours_registered
FROM   sfrstcr r
JOIN   ssbsect sect
       ON  sect.ssbsect_term_code = r.sfrstcr_term_code
       AND sect.ssbsect_crn       = r.sfrstcr_crn
JOIN   scbcrse cat
       ON  cat.scbcrse_subj_code = sect.ssbsect_subj_code
       AND cat.scbcrse_crse_numb = sect.ssbsect_crse_numb
       AND cat.scbcrse_eff_term  = (
           SELECT MAX(c2.scbcrse_eff_term)
           FROM   scbcrse c2
           WHERE  c2.scbcrse_subj_code = cat.scbcrse_subj_code
             AND  c2.scbcrse_crse_numb = cat.scbcrse_crse_numb
             AND  c2.scbcrse_eff_term <= sect.ssbsect_term_code)
WHERE  r.sfrstcr_pidm      = 38201
  AND  r.sfrstcr_term_code = '202610';
```

**The bug — joining straight to today's SCBCRSE (silent revisionism):**
```sql
-- WRONG: no MAX-effective bound on SCBCRSE.
-- Returns TODAY's catalog title for every historical registration.
-- A course retitled in 2024 silently appears with the new title
-- in a 2020 transcript.
SELECT r.sfrstcr_term_code, r.sfrstcr_crn, cat.scbcrse_title
FROM   sfrstcr r
JOIN   ssbsect sect
       ON sect.ssbsect_term_code = r.sfrstcr_term_code
      AND sect.ssbsect_crn       = r.sfrstcr_crn
JOIN   scbcrse cat
       ON cat.scbcrse_subj_code = sect.ssbsect_subj_code
      AND cat.scbcrse_crse_numb = sect.ssbsect_crse_numb;
-- bug: no eff_term bound — all 3 catalog versions match every section
```

## Where intuition fails

1. **The MAX-effective bound on SCBCRSE is mandatory.** Without `<= sect.ssbsect_term_code`, every section joins to every catalog version of that course. Three catalog versions = 3x the rows — silent multiplication AND silent revisionism. See [[E6_effective_date_trap]].

2. **`SSBSECT_SUBJ_CODE` and `SCBCRSE_SUBJ_CODE` are the same vocabulary but separate columns.** The join condition needs BOTH `subj_code` AND `crse_numb` — the catalog is keyed on the (subject, course number) pair, not on either alone.

3. **Section status (`SSBSECT_SSTS_CODE`)** flags inactive sections (cancelled, hidden, lab-only). A roster query that includes cancelled sections inflates totals. Filter `ssbsect_ssts_code = 'A'` (or your local "active" code) when "what is currently being offered" is the question.

4. **Cross-listed sections (`SSRXLST`)** are one logical class taught under multiple CRNs. Naive headcount queries double-count cross-listed enrollments. Recognize the cross-list via `SSRXLST_XLST_GROUP` and pick one representative CRN.

5. **`SCBCRSE_CREDIT_HR_LOW` vs `SCBCRSE_CREDIT_HR_HIGH`** — variable-credit courses have a low/high range. The student's actual credits are in `SFRSTCR_CREDIT_HR`, not in the catalog. Use `SFRSTCR_CREDIT_HR` for registration credit totals; use the SCBCRSE range only as a sanity bound.

## The one-sentence takeaway

SCBCRSE is the course catalog (what the course IS — title, credits, subject). SSBSECT is the section master (a specific OFFERING — CRN, term, instructor). Students enroll in sections, not catalog entries. Join SSBSECT to SCBCRSE on (subj_code, crse_numb) with a MAX-effective bound of `scbcrse_eff_term <= ssbsect_term_code` to get the catalog version current AS OF the section's term.

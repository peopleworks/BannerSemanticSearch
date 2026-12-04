---
slug: A3_validation_tables
track: A
track_name: "What is it, really"
title: "STV* and GTV* — Banner's Code Dictionaries"
title_es: "STV* y GTV* — los diccionarios de códigos de Banner"
difficulty: 1
tags: [banner, validation-tables, stvterm, stvmajr, gtv, lookup, dictionary]
related: [A2_table_names, A7_term_codes, E3_phrhist_disp, E5_soft_deletes]
hook_en: "Banner stores codes — not names, not descriptions, not the words a human reads. `SGBSTDN_MAJR_CODE_1 = 'BIO'`, `SFRSTCR_RSTS_CODE = 'RE'`, `STVTERM_CODE = '202610'`. The code is compact, efficient, and completely opaque. The translation is in a second set of tables — the STV* and GTV* dictionaries — and if you don't know they exist, you're reading a foreign language without the dictionary."
hook_es: "Banner almacena códigos — no nombres, no descripciones, no las palabras que un humano lee. `SGBSTDN_MAJR_CODE_1 = 'BIO'`, `SFRSTCR_RSTS_CODE = 'RE'`, `STVTERM_CODE = '202610'`. El código es compacto, eficiente y completamente opaco. La traducción está en un segundo conjunto de tablas — los diccionarios STV* y GTV* — y si no sabes que existen, estás leyendo un idioma extranjero sin el diccionario."
takeaway_en: "Every Banner column ending in `_CODE` joins to an STV* or GTV* validation table. The convention is universal: `*TV*` in any Banner table name means validation lookup. Join through them with LEFT JOIN to convert opaque codes into human-readable descriptions. The code is the data; the validation table is the glossary at the back of the book."
takeaway_es: "Cada columna Banner que termina en `_CODE` se une a una tabla de validación STV* o GTV*. La convención es universal: `*TV*` en cualquier nombre de tabla Banner significa lookup de validación. Únelas con LEFT JOIN para convertir códigos opacos en descripciones legibles. El código es el dato; la tabla de validación es el glosario al final del libro."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "An open college textbook with chapter 4 visible on the left page (text peppered with abbreviations like 'SR latch' and 'FRC group') and the alphabetical glossary on the right page (the same terms defined); a reader's finger marking the glossary entry."
    scene: >-
      A wooden study desk at warm reading-lamp light, an open thick college
      textbook lying flat. The left-hand page shows the body of chapter 4 —
      dense academic text peppered with abbreviations and codes in coral italic
      ("SR latch," "FRC group," "Type II"). The right-hand page is the
      alphabetical glossary — cleanly typeset, one term per line with its
      definition in shorter type beside it; one entry highlighted with a coral
      underline. A reader's index finger rests on that glossary entry, as if
      just having flipped from the chapter to look up a term. A pencil and a
      pair of reading glasses sit beside the book. Deep navy shadows in the
      corners, warm amber lamp light pooling on the open pages, coral accents on
      the abbreviations and the highlighted glossary entry. No people (just the
      hand and finger). Painterly, study-desk aesthetic.
  - id: validation_join
    kind: svg
    beat: "what it really is"
    builder: a3_validation_join
    caption: "Left side: a SGBSTDN row showing major_code='BIO' (coral cell); right side: the STVMAJR validation row for 'BIO' showing desc='Biology' (coral cell); a coral JOIN arrow connecting the two cells, with `JOIN stvmajr ON stvmajr_code = sgbstdn_majr_code_1` underneath."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Banner stores codes — not names, not descriptions, not the words a human reads. `SGBSTDN_MAJR_CODE_1 = 'BIO'`, `SFRSTCR_RSTS_CODE = 'RE'`, `STVTERM_CODE = '202610'`. The code is compact, efficient, and completely opaque. The translation is in a second set of tables — the STV* and GTV* dictionaries — and if you don't know they exist, you're reading a foreign language without the dictionary.

## The everyday analogy

Open any college textbook to chapter 4. The text uses abbreviations and codes freely: "the FRC group," "Type II diabetes," "Class B amplifier," "the SR latch." The reader follows along, but every few pages they hit a code they don't recognize. They flip to the glossary at the back of the book. Alphabetical, one entry per term, one short definition each. "SR latch — set/reset bistable circuit." "FRC — Free Radical Capture." The text uses codes for brevity; the glossary defines them in one place; the reader joins one to the other in their head as they read.

{{figure:hero}}

Banner has the same structure. The data tables (`SGBSTDN`, `SFRSTCR`, `PHRHIST`) use codes everywhere — major codes, registration status codes, disposition codes, fund codes, organization codes. The validation tables (`STVMAJR`, `STVRSTS`, `PTVEGRP`, `FTVFUND`, `FTVORGN`) are the glossary: one row per code, with the description. To get a human-readable major name out of a student record, you join `SGBSTDN` to `STVMAJR` on the major code — the reader's eye flipping to the back of the book, made into a SQL JOIN.

The convention is so consistent that once you recognize the middle-letter pattern (`TV` in any Banner name), you know exactly what kind of table you are dealing with and how to use it. No guessing.

## What it really is

The **`*TV*` convention** is Banner's most reliable naming rule. Any table name with `TV` in positions 2-3 is a validation table — a code dictionary. The system-area letter still applies: `STV*` = Student system validation, `GTV*` = General, `PTV*` = Payroll, `FTV*` = Finance, `NTV*` = Position Control, `ATV*` = Alumni.

A validation table typically has at least these standard columns:
- `<TABLE>_CODE` — the primary key, the code value (`'BIO'`, `'RE'`, `'202610'`)
- `<TABLE>_DESC` — the human-readable description (`'Biology'`, `'Registered'`, `'Fall 2026'`)
- `<TABLE>_ACTIVITY_DATE` — last modified timestamp
- Often additional metadata: `_VALID_*_IND` flags (valid for Admissions, valid for Recruitment, etc.), sort order columns, parent-code columns for hierarchies, active/obsolete flags

**STV* (Student validation)** — the most numerous family. `STVTERM` (terms), `STVMAJR` (majors), `STVRSTS` (registration statuses), `STVSTST` (student statuses), `STVRELG` (religious affiliations), `STVNATN` (nations) — hundreds of these tables. See [[A7_term_codes]] for the deep dive on `STVTERM`.

**GTV* (General validation)** — cross-system code dictionaries. `GTVZIPC` (ZIP codes), `GTVSDAX` (cross-walk to external systems), `GTVINSTITUTION` (sister/parent institutions).

**PTV*, FTV*, NTV*, ATV*** — same pattern in their respective systems. `PTVEGRP` for employee groups. `FTVORGN` for finance organizations, `FTVFUND` for fund codes.

{{figure:validation_join}}

The join pattern is universal. Every roster query, every financial summary, every enrollment report joins through at least one validation table to convert codes to descriptions. The validation table is usually small (a few hundred rows at most) and well-indexed on the code column — joins are inexpensive. The data table holds the code; the validation table holds the description; the SQL JOIN is the reader's finger on the glossary page.

## See it — the diagram

A single `SGBSTDN` row on the left, one cell highlighted in coral: `SGBSTDN_MAJR_CODE_1 = 'BIO'`. A coral JOIN arrow arcs to the right, where a single `STVMAJR` row sits, one cell highlighted in the same coral: `STVMAJR_DESC = 'Biology'`. The join condition sits written beneath the arrow: `JOIN stvmajr ON stvmajr_code = sgbstdn_majr_code_1`. Below the diagram, a rendered result row shows what the user sees: "Student ID: 900123456, Last Name: Chen, Major: Biology" — the code is gone, the description is present. The visual formula is one diagram that generalizes to every `_CODE` column in Banner.

## Show me the code

**Look up a single code:**
```sql
-- What does 'BIO' mean as a major code?
SELECT stvmajr_code, stvmajr_desc, stvmajr_valid_major_ind
FROM   stvmajr
WHERE  stvmajr_code = 'BIO';
```

**Join a data table to its validation table for the human-readable label:**
```sql
-- Students by major NAME, not just code.
-- The join through STVMAJR is the "flip to the glossary" step.
SELECT s.spriden_id           AS student_id,
       s.spriden_last_name    AS last_name,
       m.stvmajr_desc         AS major
FROM   sgbstdn g
JOIN   spriden s
       ON  s.spriden_pidm        = g.sgbstdn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN stvmajr m
       ON m.stvmajr_code = g.sgbstdn_majr_code_1
WHERE  g.sgbstdn_term_code_eff = '202610';
```

**List every active code in a validation table** (useful for populating an Argos dropdown):
```sql
-- Active terms only — the dropdown's source list.
SELECT stvterm_code, stvterm_desc
FROM   stvterm
WHERE  stvterm_start_date <= SYSDATE + 365
  AND  stvterm_end_date   >= SYSDATE - 365
ORDER BY stvterm_code DESC;
```

**Find which validation table serves a given code column:**
Match the suffix. `SGBSTDN_MAJR_CODE_1` → look for `STVMAJR`. `SFRSTCR_RSTS_CODE` → look for `STVRSTS`. `PEBEMPL_EGRP_CODE` → look for `PTVEGRP`. Not every code column has one: `PHRHIST_DISP` has no validation table (see [[E3_phrhist_disp]]). The naming convention from [[A2_table_names]] makes this predictable: the column suffix and the validation table name are the same root.

## Where intuition fails

1. **Use `LEFT JOIN`, not `JOIN`, when joining to a validation table.** Some data rows carry codes that no longer exist in the validation table (codes retired without cleaning up the data). An inner join silently drops those rows. A `LEFT JOIN` keeps them and shows the description as NULL — which you can `COALESCE` to `'Unknown'` for the report. Dropping rows because their code is stale is silent data loss.

2. **Validation tables sometimes carry usage flags.** `STVMAJR_VALID_MAJOR_IND`, `STVMAJR_VALID_MINOR_IND` and `STVMAJR_VALID_CONCENTRATN_IND` say whether a code may be used as a major, a minor or a concentration. A code may be valid in one role and not another. If you are filtering for "majors a student can declare," check the right `_VALID_*_IND`.

3. **A validation table can point to another one, but not to the org chart.** `STVMAJR_CIPC_CODE` links a major to `STVCIPC`, the federal CIP classification. The major's department and college are not on `STVMAJR`: they live in the curriculum rules (`SORCMJR_DEPT_CODE`, `SOBCURR_COLL_CODE`) and on each student's curriculum record. Group by those, and join `STVDEPT` or `STVCOLL` for the descriptions.

4. **The same code can mean different things in different columns.** `'A'` in `SGBSTDN_STST_CODE` means "Active Student"; `'A'` in `PEBEMPL_EMPL_STATUS` means "Active Employee"; `'A'` in `SFRSTCR_RSTS_CODE` might mean "Approved" depending on the installation. The code is scoped to its own validation table. Never compare codes across columns without joining each through its own STV*/GTV*.

5. **Inactive / obsolete codes still appear in old data.** Banner does not retroactively rename codes when validation table entries are deactivated. A student from 2015 may still have `SGBSTDN_MAJR_CODE_1 = 'ENGZZ'` (an obsolete engineering placeholder) even though `STVMAJR` no longer marks `'ENGZZ'` as valid. The join still finds the row; the `_VALID_*_IND` flag tells you it is inactive. See also [[E5_soft_deletes]].

## The one-sentence takeaway

Every Banner column ending in `_CODE` joins to an STV* or GTV* validation table. The convention is universal: `*TV*` in any Banner table name means validation lookup. Join through them with LEFT JOIN to convert opaque codes into human-readable descriptions — the code is the data, the validation table is the glossary at the back of the book.

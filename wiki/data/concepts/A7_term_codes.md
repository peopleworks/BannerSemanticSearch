---
slug: A7_term_codes
track: A
track_name: "What is it, really"
title: "TERM Codes — The Academic Timestamp Banner Uses Everywhere"
title_es: "Códigos TERM — la marca de tiempo académica que Banner usa en todos lados"
difficulty: 1
tags: [banner, term-code, stvterm, sorting, foundation, academic-calendar]
related: [A1_pidm, A5_effective_dating, B3_effective_max, A3_validation_tables]
hook_en: "You see `'202610'` in every WHERE clause you write. You have used `MAX(sgbstdn_term_code_eff)` a hundred times. But nobody ever told you why the format was chosen, why it sorts correctly without casting, or what `STVTERM` actually holds. The term code is not a magic number. It is ISO 8601 adapted to academic time — and the format IS the feature."
hook_es: "Ves `'202610'` en cada WHERE que escribes. Has usado `MAX(sgbstdn_term_code_eff)` cien veces. Pero nadie te dijo por qué se eligió ese formato, por qué ordena correctamente sin CAST, o qué contiene realmente `STVTERM`. El código de término no es un número mágico. Es ISO 8601 adaptado al tiempo académico — y el formato ES la funcionalidad."
takeaway_en: "Banner term codes are YYYYTT strings engineered so that lexicographic sort equals chronological sort — the same trick ISO 8601 uses. Trust the strings. Join STVTERM for the human-readable label. Never cast to integer."
takeaway_es: "Los códigos de término de Banner son strings YYYYTT diseñados para que el orden lexicográfico equivalga al orden cronológico — el mismo truco de ISO 8601. Confía en los strings. Haz JOIN a STVTERM para la etiqueta legible. Nunca hagas CAST a entero."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A row of ISO-8601-dated file folders on a shelf, sorted naturally because the year-month-day prefix sorts correctly; one folder labeled '202610' shelved among them, showing Banner term codes use the same trick."
    scene: >-
      A polished wooden shelf at golden hour holding a row of manila file
      folders standing upright, each labeled in coral hand-lettering with an
      ISO date — "2024-09-15," "2024-10-02," "2025-01-08," "2025-05-20,"
      "2026-03-15." The folders are naturally in chronological order because
      their labels sort lexicographically left-to-right — the format does the
      work. Tucked between them, one folder has a slightly different label:
      "202610" — a Banner term code, shelved correctly among the ISO dates
      because the YYYYTT format uses the same sorting principle. A small
      handwritten archival card tucked into the shelf edge reads "Format does
      the work" in faded ink. Deep navy shadows pool beyond the shelf, amber
      late-day light rakes across the label tabs making the coral ink glow.
      No people. Painterly, archival-shelf aesthetic — feels like a quiet
      university records room at closing time. Conveys: the format encodes
      the sort order; the strings shelve themselves; Banner's term codes
      inherit the exact same trick ISO 8601 popularized.
  - id: term_anatomy
    kind: svg
    beat: "what it really is"
    builder: a7_term_anatomy
    caption: "Anatomy of `'202610'`: the YYYY prefix highlighted as academic year, the TT suffix highlighted as season (10=Fall), plus the STVTERM row that maps the code to its description, start date, end date, and academic year code."
  - id: term_sort
    kind: svg
    beat: "see it — the diagram"
    builder: a7_term_sort
    caption: "Four term codes sorted lexicographically left-to-right, with a parallel timeline showing they line up chronologically. The visual payoff: format-first design means string sort equals time sort."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You see `'202610'` in every `WHERE` clause you write. You have used `MAX(sgbstdn_term_code_eff)` a hundred times. But nobody ever told you why the format was chosen, why it sorts correctly without casting, or what `STVTERM` actually holds beyond its description column. The term code is not a magic number. It is ISO 8601 adapted to academic time — and the format IS the feature.

## The everyday analogy

ISO 8601 is the international standard for writing dates: `YYYY-MM-DD`. The order is not arbitrary. Year first, then month, then day — all fixed-width, all zero-padded. Why? Because that order means a computer can sort dates correctly with plain string comparison. No date library needed. No parsing. No casting.

`"2026-09-15" < "2026-10-01"` is true. The strings compare lexicographically from left to right. The year prefix matches, so the comparison falls to the month field, where `09` < `10`. The format is engineered so the dumbest possible sort produces the right chronological order. A shelf of file folders labeled in ISO 8601 naturally stays in chronological order just by shelving them alphabetically. Nobody has to re-sort the shelf after adding a new folder. The label does the work.

Banner term codes use the same trick, adapted to academic time. The format is `YYYYTT` — four digits of academic year, two digits of term-within-year. `'202610' < '202620' < '202630' < '202710'` is true by plain string comparison. Fall 2026 sorts before Spring 2027 because `2026 < 2027` — the year prefix comparison resolves before the term suffix is ever examined. Fall 2026 sorts before Spring 2026 because the year prefixes match and `10 < 20`. The `MAX()` subquery you see in every [[A5_effective_dating]] table can operate on `*_term_code_eff` columns without ever calling a date function. Banner's designers picked this format on purpose: lexicographic sort equals chronological sort, for free.

{{figure:hero}}

The trick has the same payoffs as ISO 8601: indexes work without type tricks, comparisons are universal across databases, there is no ambiguity about whether "10" means October or Fall, and human readers learn the pattern after seeing two examples. It has the same gotcha too: you must respect the format. The moment you `CAST` a term code to `INTEGER`, you lose the safety net. The strings are how the system is designed. Trust the strings.

## What it really is

A **term code** is a six-character string in Banner that identifies a specific academic session. The format is `YYYYTT`:

- **`YYYY`** — four-digit academic year. At most institutions, this is the calendar year of the primary Fall term. Fall 2026 is `202610`, and the `2026` prefix anchors it to the academic year that runs Fall 2026 through Summer 2027.
- **`TT`** — two-digit term-within-year identifier. The convention at most Banner installations is `10` = Fall, `20` = Spring, `30` = Summer. This is convention, not law — always verify against your `STVTERM` table.

**`STVTERM`** is the master lookup table. One row per term code. Its key columns:

| Column | What it holds |
|---|---|
| `STVTERM_CODE` | The `YYYYTT` string (PK) |
| `STVTERM_DESC` | Human-readable description ("Fall 2026") |
| `STVTERM_START_DATE` | Calendar start of the term |
| `STVTERM_END_DATE` | Calendar end of the term |
| `STVTERM_ACYR_CODE` | Academic year code — may use its own format, separate from the term code's YYYY prefix |
| `STVTERM_FA_PROC_YR` | Financial aid processing year — follows federal FA calendar rules, not the academic calendar |

Joining to `STVTERM` is how you turn a code like `'202610'` into a human-readable label, a date range, or the correct academic year for reporting.

**Lexicographic sort = chronological sort.** Because the format places YYYY first and both YYYY and TT are zero-padded and fixed-width, `ORDER BY term_code` returns terms in correct chronological order. `MAX(term_code)` returns the latest term. No casting needed. No date library called. This property is what makes the Banner MAX-effective subquery pattern from [[B3_effective_max]] work on `*_term_code_eff` columns.

{{figure:term_anatomy}}

**Term codes appear in MANY columns across Banner, each with its own semantic:**

- **Effective markers:** `SGBSTDN_TERM_CODE_EFF`, `SCBCRSE_EFF_TERM`, `SCRATTR_EFF_TERM`, `SGRADVR_TERM_CODE_EFF` — "the term this version took effect."
- **Transaction markers:** `SFRSTCR_TERM_CODE` (registrations), `SHRTCKN_TERM_CODE` (academic history), `TBRACCD_TERM_CODE` (accounts receivable) — "the term this event belongs to."
- **Admissions pipeline:** `SARADAP_TERM_CODE_ENTRY` — "the term the applicant is applying to."

Each column answers a different question, but the format is universal. The time semantics differ — effective vs. transactional vs. target — but `'202610'` always means Fall 2026, everywhere.

The term code is the third foundational invariant in Banner. After PIDM (the person key, [[A1_pidm]]) and effective dating (the version markers, [[A5_effective_dating]]), term codes are the time axis that every academic transaction lives on.

## See it — the diagram

The sorting property is the whole point.

{{figure:term_sort}}

Four codes laid out left to right — `'202510'`, `'202520'`, `'202530'`, `'202610'` — with a parallel calendar timeline underneath. The string order and the calendar order are identical. This is not a coincidence. The format was chosen so that the string comparison `'202530' < '202610'` is true for the same reason September 30 comes before October 1 in ISO 8601: the year-month prefix dominates, and `2025` is less than `2026`. The TT suffix only matters when the YYYY prefixes match — exactly when it should. The `MAX()` subquery in [[B3_effective_max]] is the single most common consumer of this property: `WHERE sgbstdn_term_code_eff = (SELECT MAX(s2.sgbstdn_term_code_eff) ...)` works because `MAX()` on a `VARCHAR` column produces the chronologically latest term. The format earns that query its correctness.

## Show me the code

**The simplest `STVTERM` query — turn a code into a label:**

```sql
SELECT stvterm_code,
       stvterm_desc,
       stvterm_start_date,
       stvterm_end_date
FROM   stvterm
WHERE  stvterm_code = '202610';
```

**Sort terms chronologically — no casting needed:**

```sql
-- Lexicographic sort = chronological sort, because of YYYYTT.
-- This is the foundation of every MAX(term_code) subquery.
SELECT stvterm_code, stvterm_desc
FROM   stvterm
WHERE  stvterm_code BETWEEN '202410' AND '202710'
ORDER BY stvterm_code;
-- Returns: 202410 (Fall 2024), 202420 (Spring 2025),
-- 202430 (Summer 2025), 202510 (Fall 2025), ...
```

**Find the current term as of today:**

```sql
SELECT stvterm_code, stvterm_desc
FROM   stvterm
WHERE  TRUNC(SYSDATE) BETWEEN stvterm_start_date AND stvterm_end_date;
```

**Use a term code as an effective marker — the canonical pattern from [[B3_effective_max]]:**

```sql
-- Student's current curriculum, using term codes as version markers.
-- This works because MAX() on YYYYTT strings sorts correctly.
SELECT s.sgbstdn_pidm,
       s.sgbstdn_majr_code_1,
       s.sgbstdn_term_code_eff
FROM   sgbstdn s
WHERE  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm);
```

## Where intuition fails

Five gotchas — even experienced Banner SQL writers trip on these:

1. **The TT digits are convention, not law — verify against `STVTERM`.** The 10/20/30 mapping (Fall/Spring/Summer) is universal at most colleges, but some installations use different digits, and some inherited legacy data uses entirely different formats. Always eyeball `STVTERM` to confirm. If you write SQL that assumes `SUBSTR(term, 5, 2) = '10'` means Fall, document that assumption and validate it before shipping the report.

2. **Do not `CAST` term codes to `INTEGER`.** The strings sort correctly without it. Casting to integer defeats any index on the term column and breaks if your installation ever has non-standard 7-character or 8-character term codes in legacy data. The strings are the contract. Trust them.

3. **`STVTERM_ACYR_CODE` is NOT the same as the YYYY prefix.** A term code's first four digits identify the term's anchor year, but the academic year code is a separate column with its own format. Some installations use a six-digit `YYYYYY` academic year (e.g. `202526` for the AY spanning Fall 2025 through Summer 2026). Reports that filter by academic year should join to `STVTERM` and use `STVTERM_ACYR_CODE`, not derive the year from the term code's first four digits.

4. **Financial aid uses its own year.** `STVTERM_FA_PROC_YR` is the FA processing year, which follows federal financial-aid calendar rules and can differ from the term's anchor year. Fall 2025 (`'202510'`) is FA year `2526` — not `2025`. If you are writing financial aid reports, never derive the FA year from the term code yourself; always read `STVTERM_FA_PROC_YR`.

5. **"Current term" is not a column — it is a query.** Banner has no `IS_CURRENT_TERM = 'Y'` flag on `STVTERM`. To find the current term, query `STVTERM` for the row whose date range includes `SYSDATE`. During inter-term gaps (between Spring end and Summer start), there may be zero matching rows. Handle "no current term" gracefully, or extend the query to find the nearest upcoming term.

## The one-sentence takeaway

Banner term codes are `YYYYTT` strings engineered so that lexicographic sort equals chronological sort — the same trick ISO 8601 uses. Trust the strings. Join `STVTERM` for the human-readable label. Never cast to integer.

---
slug: C3_oracle_to_postgres
track: C
track_name: "From generic SQL to Banner"
title: "From Oracle to PostgreSQL — the Banner SaaS Migration"
title_es: "De Oracle a PostgreSQL — la migración a Banner SaaS"
difficulty: 2
tags: [oracle, postgresql, dialect-translation, banner-saas, migration, empty-string-null]
related: [C1_oracle_idioms, C2_sqlserver_to_oracle, C4_legacy_joins, E2_spriden_change_ind]
hook_en: "Ellucian's cloud Banner targets PostgreSQL, not Oracle. Every Argos DataBlock you write today in Oracle SQL will eventually run against a PostgreSQL database. Some of the SQL translates mechanically. Some doesn't. And one difference — `'' = NULL` — will silently change what rows your query returns without raising an error."
hook_es: "El Banner cloud de Ellucian apunta a PostgreSQL, no a Oracle. Cada DataBlock de Argos que escribes hoy en SQL de Oracle eventualmente correrá contra una base de datos PostgreSQL. Parte del SQL se traduce mecánicamente. Otra parte no. Y una diferencia — `'' = NULL` — cambiará silenciosamente las filas que tu consulta devuelve sin lanzar un error."
takeaway_en: "Oracle-to-PostgreSQL translation is mostly mechanical: `SYSDATE`→`CURRENT_TIMESTAMP`, `NVL`→`COALESCE`, `DECODE`→`CASE`, `ROWNUM`→`LIMIT`, `ADD_MONTHS`→`+ INTERVAL`. The semantic minefields: (1) `'' = NULL` in Oracle but `'' ≠ NULL` in PostgreSQL — audit every `IS NULL` and `= ''`; (2) unquoted identifiers fold to lowercase in PostgreSQL; (3) `(+)` outer joins are not supported — every one must be rewritten to ANSI JOIN before migration; (4) `MERGE`→`INSERT ... ON CONFLICT` is a rewrite, not a substitution."
takeaway_es: "La traducción de Oracle a PostgreSQL es mayormente mecánica: `SYSDATE`→`CURRENT_TIMESTAMP`, `NVL`→`COALESCE`, `DECODE`→`CASE`, `ROWNUM`→`LIMIT`, `ADD_MONTHS`→`+ INTERVAL`. Los campos minados semánticos: (1) `'' = NULL` en Oracle pero `'' ≠ NULL` en PostgreSQL — audita cada `IS NULL` y `= ''`; (2) identificadores sin comillas se pliegan a minúsculas en PostgreSQL; (3) los outer joins `(+)` no son soportados — cada uno debe reescribirse a ANSI JOIN antes de la migración; (4) `MERGE`→`INSERT ... ON CONFLICT` es una reescritura, no una sustitución."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "An American passport stamped with a Spanish residency visa on a wooden desk beside a Spanish phrasebook open to a 'cultural differences' page; a half-unpacked moving box visible in the background."
    scene: >-
      An apartment kitchen in a Spanish coastal city at warm evening light, a
      wooden table holding several emigration artifacts: an American passport
      open to a page stamped with a "RESIDENCIA / Spain" visa, a
      Spanish-English phrasebook open to a two-column page showing "vocabulary"
      entries (gas/gasolina, pharmacy/farmacia) on the left and "cultural
      differences" notes (lunch hours, business negotiation style, healthcare
      system) on the right. A half-unpacked cardboard moving box sits in the
      background with "FRAGILE" printed on its side. A glass of red wine and a
      notebook with the day's to-do list rest on the table. Deep navy evening
      shadows from the open window, warm amber kitchen light, coral accents on
      the visa stamp and the cultural-differences notes. No people. Painterly,
      emigration-evening aesthetic.
  - id: migration_table
    kind: svg
    beat: "what it really is"
    builder: c3_migration_table
    caption: "Three-column comparison: Oracle | PostgreSQL | mechanical-or-semantic flag. Rows highlighting `SYSDATE`/`CURRENT_TIMESTAMP` (mechanical), `NVL`/`COALESCE` (mechanical), `(+)`/`ANSI JOIN` (semantic — rewrite), `''=NULL`/`''!=NULL` (semantic — audit), `ROWNUM`/`LIMIT` (mechanical), `MERGE`/`ON CONFLICT` (semantic)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Ellucian's cloud Banner targets PostgreSQL, not Oracle. Every Argos DataBlock you write today in Oracle SQL will eventually run against a PostgreSQL database. Some of the SQL translates mechanically. Some doesn't. And one difference — `'' = NULL` — will silently change what rows your query returns without raising an error.

## The everyday analogy

An American moves to Spain for a new job. Their professional skills carry — they are still a competent project manager, still able to read a budget, still able to lead a meeting. But the daily life around their work changes in dozens of ways. The currency is euros, not dollars — a clean substitution. The address format puts the postcode in a different position — translatable. The driving rules are metric kph instead of mph — translatable but easy to misread.

And then there are the deeper differences. The work day starts and ends later. The default lunch is two hours, not thirty minutes. Negotiation styles favor relationship-first conversation. Healthcare is public and tax-funded, not employer-tied. These are not vocabulary substitutions — they are semantic shifts. The person who treats them as "just translate the words" will end up with problems that look like miscommunication but are actually genre-level mismatch.

{{figure:hero}}

Moving Oracle SQL to PostgreSQL is the same shape of move. Most translations are mechanical: `SYSDATE` → `CURRENT_TIMESTAMP`, `NVL` → `COALESCE`, `DECODE` → `CASE WHEN`. Like swapping currencies. But scattered through Oracle's idioms are semantic differences — the deepest one being Oracle's treatment of empty string as NULL, which PostgreSQL does NOT share. An Oracle query that worked correctly for ten years because `''` and NULL were interchangeable will silently break in PostgreSQL where they are distinct values. The query still RUNS. It just stops returning the right rows. That is the kind of bug you do not catch until users notice the report's numbers drifted.

The translation guide is essential. The warning list is critical.

## What it really is

Translations by category, each marked **mechanical** (1:1 substitute) or **semantic** (rewrite needed):

**Date/time (mostly mechanical):** `SYSDATE` → `CURRENT_TIMESTAMP` (or `NOW()`, or `LOCALTIMESTAMP`). `ADD_MONTHS(d, n)` → `d + n * INTERVAL '1 month'`. `MONTHS_BETWEEN(d1, d2)` → no direct equivalent; compute via `EXTRACT(YEAR FROM age(d1,d2))*12 + EXTRACT(MONTH FROM age(d1,d2))`. `TRUNC(date_col)` → `DATE_TRUNC('day', date_col)::date`.

**NULL handling (mostly mechanical):** `NVL(a, b)` → `COALESCE(a, b)` — clean substitute. **SEMANTIC: `'' = NULL` in Oracle, `'' ≠ NULL` in PostgreSQL.** See gotcha #1.

**String operations (mechanical):** `||` for concat works in both. `INSTR(s, sub)` → `POSITION(sub IN s)` (note argument order change). `SUBSTR` → `SUBSTRING` or `SUBSTR` (PostgreSQL supports both).

**Conditional (mechanical):** `DECODE(...)` → `CASE WHEN ... THEN ... ELSE ... END`.

**Result limiting (mechanical):** `WHERE ROWNUM <= 10` → `LIMIT 10` (add ORDER BY to make it deterministic). `FETCH FIRST N ROWS ONLY` works in both.

**Quote / case sensitivity (semantic):** Oracle folds unquoted identifiers to UPPERCASE; PostgreSQL folds to LOWERCASE. `SPRIDEN_PIDM` in Oracle is `spriden_pidm` in PostgreSQL. Cross-platform code should use quoted identifiers or rely consistently on the fold.

{{figure:migration_table}}

**`MERGE` / UPSERT (semantic):** Oracle's `MERGE INTO ... USING ...` → PostgreSQL's `INSERT ... ON CONFLICT (...) DO UPDATE SET ...`. Different syntax, similar semantics — a rewrite, not a substitution.

**`(+)` outer joins (semantic, mandatory rewrite):** PostgreSQL does NOT support `(+)`. Every legacy Oracle query using `(+)` must be rewritten to ANSI JOIN before migration. See [[C4_legacy_joins]].

**DUAL (mechanical removal):** Oracle's `SELECT SYSDATE FROM dual` → PostgreSQL's `SELECT CURRENT_TIMESTAMP` (no FROM needed).

**Sequence semantics (mechanical):** Oracle's `SEQ.NEXTVAL` → PostgreSQL's `nextval('seq')`. Slightly different syntax; same semantics.

## See it — the diagram

A three-column reference card: "Oracle," "PostgreSQL," and a "mechanical or semantic" flag in the third column. Mechanical rows in ink: `SYSDATE`/`CURRENT_TIMESTAMP`, `NVL`/`COALESCE`, `DECODE`/`CASE`, `ROWNUM`/`LIMIT`. Semantic rows in coral: `(+)`/`ANSI JOIN` (rewrite), `''=NULL`/`''≠NULL` (audit every occurrence), `MERGE`/`ON CONFLICT` (rewrite). The visual says: most of the migration is a phrasebook; the flagged rows are where you stop translating and start auditing.

## Show me the code

**Oracle version:**
```sql
-- Oracle: a typical Banner-flavored query.
SELECT s.spriden_id,
       s.spriden_last_name || ', ' ||
         NVL(s.spriden_first_name, '(blank)')  AS full_name,
       TO_CHAR(p.phrhist_activity_date, 'YYYY-MM-DD') AS posted_dt,
       p.phrhist_gross
FROM   phrhist p
JOIN   spriden s
       ON  s.spriden_pidm        = p.phrhist_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  p.phrhist_disp        = 'P'
  AND  p.phrhist_activity_date >= ADD_MONTHS(SYSDATE, -12)
  AND  ROWNUM <= 100
ORDER BY p.phrhist_activity_date DESC;
```

**PostgreSQL translation:**
```sql
-- PostgreSQL: NVL→COALESCE, SYSDATE→CURRENT_TIMESTAMP,
-- ADD_MONTHS→INTERVAL arithmetic, ROWNUM→LIMIT.
SELECT s.spriden_id,
       s.spriden_last_name || ', ' ||
         COALESCE(s.spriden_first_name, '(blank)') AS full_name,
       TO_CHAR(p.phrhist_activity_date, 'YYYY-MM-DD') AS posted_dt,
       p.phrhist_gross
FROM   phrhist p
JOIN   spriden s
       ON  s.spriden_pidm        = p.phrhist_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  p.phrhist_disp        = 'P'
  AND  p.phrhist_activity_date >= CURRENT_TIMESTAMP - INTERVAL '12 months'
ORDER BY p.phrhist_activity_date DESC
LIMIT 100;
```

## Where intuition fails

1. **`'' = NULL` in Oracle but NOT in PostgreSQL — the most dangerous gotcha.** Oracle treats empty string `''` as NULL. `WHERE x = ''` returns NO rows in Oracle (NULL is never equal to anything). The same query in PostgreSQL returns rows where `x` is literally an empty string. Conversely, `WHERE x IS NULL` in Oracle catches both NULL and empty string; in PostgreSQL it catches only NULL. Audit every `IS NULL` and `= ''` in Banner SQL before migration.

2. **Unquoted identifier case-folding is opposite.** Oracle folds to UPPERCASE; PostgreSQL folds to LOWERCASE. A column created as `Spriden_Pidm` becomes `SPRIDEN_PIDM` in Oracle and `spriden_pidm` in PostgreSQL. Use either consistently lowercase or quote every identifier for cross-database code.

3. **`DATEDIFF`-style intervals are easier in PostgreSQL.** `CURRENT_TIMESTAMP - INTERVAL '12 months'` is clean and readable. The Oracle `ADD_MONTHS` equivalent is more verbose. Use the interval syntax in PostgreSQL.

4. **`MERGE` syntax differs fundamentally.** Oracle's `MERGE INTO target USING source ON (...) WHEN MATCHED THEN UPDATE WHEN NOT MATCHED THEN INSERT` becomes PostgreSQL's `INSERT ... ON CONFLICT (...) DO UPDATE SET ...`. The semantics are similar but the syntax is a rewrite.

5. **`(+)` outer joins are not supported.** PostgreSQL has no equivalent for Oracle's `(+)` syntax. Every Banner query using `(+)` must be rewritten to ANSI JOIN before it will run. See [[C4_legacy_joins]] — audit your DataBlocks early; this is a common SaaS migration blocker.

## The one-sentence takeaway

Oracle-to-PostgreSQL translation is mostly mechanical: `SYSDATE`→`CURRENT_TIMESTAMP`, `NVL`→`COALESCE`, `DECODE`→`CASE`, `ROWNUM`→`LIMIT`, `ADD_MONTHS`→`+ INTERVAL`. The semantic minefields: (1) `'' = NULL` in Oracle but `'' ≠ NULL` in PostgreSQL — audit every `IS NULL` and `= ''`; (2) unquoted identifiers fold to lowercase in PostgreSQL; (3) `(+)` outer joins are not supported — every one must be rewritten to ANSI JOIN before migration; (4) `MERGE`→`INSERT ... ON CONFLICT` is a rewrite, not a substitution.

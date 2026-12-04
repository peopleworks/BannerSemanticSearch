---
slug: C1_oracle_idioms
track: C
track_name: "From generic SQL to Banner"
title: "Banner Runs on Oracle — The Dialect You Will Meet"
title_es: "Banner corre sobre Oracle — el dialecto que vas a encontrar"
difficulty: 1
tags: [oracle, banner, sql-dialect, sysdate, dual, rownum, nvl, decode]
related: [C2_sqlserver_to_oracle, C3_oracle_to_postgres, C4_legacy_joins, A7_term_codes, B3_effective_max]
hook_en: "SQL is a standard. Oracle's version of it has its own vocabulary — small differences scattered through every query, none hard, none avoidable. You can't read Banner SQL for ten minutes without meeting `SYSDATE`, `NVL`, `DUAL`, `||`, `ROWNUM`, and `DECODE`. Learn them once, and the dialect becomes the language."
hook_es: "SQL es un estándar. La versión de Oracle tiene su propio vocabulario — pequeñas diferencias esparcidas en cada consulta, ninguna difícil, ninguna evitable. No puedes leer SQL de Banner por diez minutos sin encontrarte con `SYSDATE`, `NVL`, `DUAL`, `||`, `ROWNUM` y `DECODE`. Apréndelos una vez, y el dialecto se vuelve el idioma."
takeaway_en: "Oracle's SQL dialect differs from generic SQL in ~10 everyday idioms: `SYSDATE` (not `NOW()`), `DUAL` (for SELECT without a real table), `ROWNUM` (legacy row-limiting, applied before ORDER BY), `NVL` (two-argument COALESCE), `DECODE` (pre-CASE conditional), `||` (string concat), `TO_DATE`/`TO_CHAR`/`TO_NUMBER` (explicit type conversion), `ADD_MONTHS`/`MONTHS_BETWEEN` (date arithmetic), `INSTR`/`SUBSTR` (1-indexed string ops), and `TRUNC(date)` (remove time). Learn the ten, and Banner SQL becomes readable."
takeaway_es: "El dialecto SQL de Oracle difiere del SQL genérico en ~10 modismos cotidianos: `SYSDATE` (no `NOW()`), `DUAL` (para SELECT sin tabla real), `ROWNUM` (límite de filas legacy, aplicado antes de ORDER BY), `NVL` (COALESCE de dos argumentos), `DECODE` (condicional pre-CASE), `||` (concatenación), `TO_DATE`/`TO_CHAR`/`TO_NUMBER` (conversión explícita de tipos), `ADD_MONTHS`/`MONTHS_BETWEEN` (aritmética de fechas), `INSTR`/`SUBSTR` (indexados en 1), y `TRUNC(date)` (quitar hora). Aprende los diez, y el SQL de Banner se vuelve legible."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A phrasebook open on a desk with two columns: 'American English' (lift, lorry, biscuit) and 'British English' (elevator, truck, cookie); alongside, a second phrasebook for SQL: 'generic SQL' (NOW(), TOP, ISNULL) vs 'Oracle SQL' (SYSDATE, ROWNUM, NVL)."
    scene: >-
      A polished wooden desk at warm reading-lamp light with TWO open
      phrasebooks laid side by side. The left phrasebook shows two columns:
      "American English" in coral header on the left column (entries: "elevator,"
      "truck," "cookie," "parking lot"), and "British English" in coral header on
      the right column ("lift," "lorry," "biscuit," "car park"). The right
      phrasebook mirrors the format but for SQL: "Generic SQL / SQL Server" on
      the left ("NOW()", "TOP 10", "ISNULL", "+ for concat") and "Oracle SQL" on
      the right ("SYSDATE", "WHERE ROWNUM <= 10", "NVL", "|| for concat"). A
      small Union Jack lapel pin and a US-flag pin rest beside the books. Deep
      navy office shadows, amber lamp light, coral accents on the column headers.
      No people. Painterly, study-desk aesthetic.
  - id: dialect_table
    kind: svg
    beat: "what it really is"
    builder: c1_dialect_table
    caption: "A side-by-side comparison table: left column 'generic SQL / other dialects', right column 'Oracle equivalent', with ~8 rows showing the most common substitutions (NOW→SYSDATE, ISNULL→NVL, +→||, TOP→ROWNUM, GETDATE→SYSDATE, LEN→LENGTH, CONVERT→TO_CHAR, dual not needed→FROM dual)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

SQL is a standard. Oracle's version of it has its own vocabulary — small differences scattered through every query, none hard, none avoidable. You can't read Banner SQL for ten minutes without meeting `SYSDATE`, `NVL`, `DUAL`, `||`, `ROWNUM`, and `DECODE`. Learn them once, and the dialect becomes the language.

## The everyday analogy

An American spends a week in London and notices small differences in the same language. The lift, not the elevator. The lorry, not the truck. The biscuit (sweet, like a cookie), not the biscuit (savory, like small bread). The car park, not the parking lot. Everything is mostly the same — grammar, spelling of common words, conversational patterns — but the small differences are everywhere, and not knowing them produces small puzzlements at every turn.

{{figure:hero}}

After a week the American has internalized the map. Lift = elevator. Lorry = truck. Take the lift to the second floor (which an American would call the third floor). The dialect becomes natural. The language was never unintelligible; it was just unfamiliar.

Oracle's SQL is the same kind of dialect. Most of the `SELECT`/`FROM`/`WHERE`/`GROUP BY` skeleton is identical to any other dialect. But scattered through every Oracle query are small idioms: `SYSDATE` (not `NOW()`), `||` (not `+` for concatenation), `NVL` (not `ISNULL`), `DECODE` (Oracle's `CASE` before `CASE` existed), `ROWNUM` (Oracle's `TOP`/`LIMIT`), the magical `DUAL` table. Each idiom is small. Together they make Oracle code look unmistakably Oracle.

Banner runs on Oracle. Every Banner report, every Argos DataBlock, every Banner Lego recipe in BSS is written in Oracle's dialect. Learn the idioms once, and the dialect becomes the language.

## What it really is

Ten Oracle idioms a Banner writer meets every day:

- **`SYSDATE`** — the current date and time. Used everywhere Banner needs "now": `WHERE x.eff_date <= SYSDATE`.
- **`DUAL`** — a one-row, one-column system table you `SELECT` FROM when you need a result without a real source: `SELECT SYSDATE FROM dual`. Other dialects let you SELECT without a FROM; Oracle requires DUAL.
- **`ROWNUM`** — a pseudo-column that numbers rows as they are produced. Used for "first N rows" via `WHERE ROWNUM <= N`. Modern Oracle (12c+) also supports `FETCH FIRST N ROWS ONLY`; older Banner code uses ROWNUM. Cannot be used with ORDER BY in the same WHERE without a subquery.
- **`NVL(a, b)`** — returns `a` if non-null, else `b`. Oracle also supports the standard `COALESCE` for more than two arguments.
- **`DECODE(expr, v1, r1, v2, r2, ..., default)`** — Oracle's pre-CASE conditional. Older Banner SQL uses DECODE; newer uses CASE.
- **`||` (string concatenation)** — Oracle uses `||`, not `+` (SQL Server): `last_name || ', ' || first_name`.
- **`TO_DATE`, `TO_CHAR`, `TO_NUMBER`** — explicit type conversion. `TO_DATE('2026-09-15', 'YYYY-MM-DD')` parses a string to a date. `TO_CHAR(SYSDATE, 'YYYY-MM-DD')` formats a date back to a string. Format strings are Oracle-specific (uppercase YYYY, MM, DD).
- **`ADD_MONTHS(date, n)` and `MONTHS_BETWEEN(d1, d2)`** — date arithmetic. `ADD_MONTHS` handles end-of-month wraparound. `MONTHS_BETWEEN` returns a fractional float (larger date first).
- **`INSTR(haystack, needle)` and `SUBSTR(s, start, length)`** — 1-indexed string operations. `INSTR` returns 0 if not found. Both named differently from other dialects.
- **`TRUNC(date)`** — drops the time portion, leaving midnight. `WHERE TRUNC(activity_date) = DATE '2026-09-15'`. Also works for numbers: `TRUNC(123.456, 1) = 123.4`.

Brief mention, deferred: the trailing `(+)` for outer joins — Oracle's legacy syntax covered in [[C4_legacy_joins]].

{{figure:dialect_table}}

## See it — the diagram

A side-by-side comparison table: left column "generic SQL / other dialects," right column "Oracle equivalent." Eight rows: `NOW()` → `SYSDATE`, `ISNULL` → `NVL`, `+` for concat → `||`, `TOP 10` → `WHERE ROWNUM <= 10`, `GETDATE()` → `SYSDATE`, `LEN()` → `LENGTH()`, `CONVERT(varchar, ...)` → `TO_CHAR(...)`, `SELECT expr` (no FROM) → `SELECT expr FROM dual`. Each row links the familiar to the Oracle. The visual is the British/American phrasebook rendered as a SQL reference card — same language, different vocabulary, one-to-one once you have the mapping.

## Show me the code

**A typical Banner-flavored query — six idioms in one place:**
```sql
-- SYSDATE, NVL, ||, TO_CHAR, TRUNC, ADD_MONTHS, ROWNUM
SELECT ROWNUM                                  AS line,
       s.spriden_id,
       s.spriden_last_name || ', ' ||
         NVL(s.spriden_first_name, '(no first)') AS full_name,
       TO_CHAR(p.phrhist_year, 'FM9999')       AS fy,
       p.phrhist_gross,
       TRUNC(p.phrhist_activity_date)          AS last_touched
FROM   phrhist p
JOIN   spriden s
       ON  s.spriden_pidm        = p.phrhist_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  p.phrhist_disp >= '60'          -- final pay events only (E3 explains the codes)
  AND  p.phrhist_activity_date >= ADD_MONTHS(SYSDATE, -12)
  AND  ROWNUM <= 100
ORDER BY p.phrhist_activity_date DESC;
```

**DUAL — the one-row table for expression evaluation:**
```sql
SELECT SYSDATE, USER, 1 + 1 FROM dual;
-- Returns one row: current date, current user, the number 2.
```

**DECODE vs CASE for the same logic:**
```sql
-- DECODE (older Banner style):
SELECT DECODE(stvterm_code,
              '202610', 'Fall 2026',
              '202620', 'Spring 2027',
              '202630', 'Summer 2027',
              'Other') AS term_label
FROM stvterm;

-- Modern CASE equivalent:
SELECT CASE stvterm_code
         WHEN '202610' THEN 'Fall 2026'
         WHEN '202620' THEN 'Spring 2027'
         WHEN '202630' THEN 'Summer 2027'
         ELSE 'Other'
       END AS term_label
FROM stvterm;
```

## Where intuition fails

1. **`ROWNUM` is applied BEFORE `ORDER BY`.** `WHERE ROWNUM <= 10 ORDER BY x` returns the first 10 rows the optimizer happens to produce, then sorts them — NOT the top 10 by `x`. To get "top 10 by x" wrap the query in a subquery and apply ROWNUM outside, or use `FETCH FIRST 10 ROWS ONLY`.

2. **`NULL || 'something'` behaves unexpectedly.** Oracle treats NULL as empty string in concatenation (producing just `'something'`), but other functions on the result may still return NULL. Explicit `NVL` is safer.

3. **`''` (empty string) IS NULL in Oracle.** `WHERE x = ''` returns no rows because empty string is treated as NULL and NULL is never equal to anything. Use `WHERE x IS NULL`. This bites hard when migrating to PostgreSQL where `''` and NULL are distinct — see [[C3_oracle_to_postgres]].

4. **DUAL is special — don't query it for production data.** Some installations have customized DUAL or security restrictions on it. Use DUAL only for evaluating expressions or constants.

5. **Date format strings use uppercase tokens (`YYYY`, `MM`, `DD`).** Lowercase tokens like `mm` may parse differently or fail. Oracle's date format is well-documented but Oracle-specific — port to another database and the format strings need adjustment.

## The one-sentence takeaway

Oracle's SQL dialect differs from generic SQL in ~10 everyday idioms: `SYSDATE`, `DUAL`, `ROWNUM`, `NVL`, `DECODE`, `||`, `TO_DATE`/`TO_CHAR`/`TO_NUMBER`, `ADD_MONTHS`/`MONTHS_BETWEEN`, `INSTR`/`SUBSTR`, and `TRUNC(date)`. Learn the ten, and Banner SQL becomes readable.

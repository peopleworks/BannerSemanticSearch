---
slug: C2_sqlserver_to_oracle
track: C
track_name: "From generic SQL to Banner"
title: "From SQL Server to Oracle — Translating Your Instincts"
title_es: "De SQL Server a Oracle — traduciendo tus instintos"
difficulty: 2
tags: [oracle, sql-server, dialect-translation, sysdate, nvl, rownum, identifiers]
related: [C1_oracle_idioms, C3_oracle_to_postgres, C4_legacy_joins]
hook_en: "You know how to write SQL. You've written hundreds of queries on SQL Server. Then you open a Banner DataBlock and see `SYSDATE`, `NVL`, `ROWNUM`, `DUAL`, `||` — and every instinct you have about what to type is a half-second wrong. The skill carries. The syntax doesn't. Here is the translation."
hook_es: "Sabes escribir SQL. Has escrito cientos de consultas en SQL Server. Luego abres un DataBlock de Banner y ves `SYSDATE`, `NVL`, `ROWNUM`, `DUAL`, `||` — y cada instinto que tienes sobre qué escribir está medio segundo equivocado. La habilidad se transfiere. La sintaxis no. Aquí está la traducción."
takeaway_en: "Moving from SQL Server to Oracle is remapping muscle memory: `GETDATE()`→`SYSDATE`, `TOP 10`→`ROWNUM`/`FETCH FIRST`, `ISNULL`→`NVL`, `+`→`||`, `LEN`→`LENGTH`, `CONVERT`→`TO_CHAR`, `DATEADD`→`ADD_MONTHS`, `CHARINDEX`→`INSTR`. Most substitutions are 1:1. The non-1:1 mines: `'' = NULL` in Oracle, ROWNUM applied before ORDER BY, and DATEDIFF vs MONTHS_BETWEEN argument order."
takeaway_es: "Migrar de SQL Server a Oracle es reentrenar memoria muscular: `GETDATE()`→`SYSDATE`, `TOP 10`→`ROWNUM`/`FETCH FIRST`, `ISNULL`→`NVL`, `+`→`||`, `LEN`→`LENGTH`, `CONVERT`→`TO_CHAR`, `DATEADD`→`ADD_MONTHS`, `CHARINDEX`→`INSTR`. La mayoría son sustituciones 1:1. Las minas no-1:1: `'' = NULL` en Oracle, ROWNUM aplicado antes de ORDER BY, y orden de argumentos en DATEDIFF vs MONTHS_BETWEEN."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "View through a rental-car windshield showing the steering wheel on the right side of the cabin, the road ahead with left-side traffic; a small open guidebook on the passenger seat with translation notes."
    scene: >-
      A view from the driver's seat of a rental car in the UK, the camera
      looking out through the windshield at a narrow English country road at
      golden hour. The steering wheel is visible on the right side of the cabin
      (passenger side by American standards), the gear shift on the left. A
      small spiral-bound guidebook lies open on the passenger seat, the visible
      page showing a two-column translation table: "American" / "British" with
      entries like "highway / motorway," "gas / petrol," "hood / bonnet."
      Hedgerows and stone walls line both sides of the road. A small Union Jack
      keychain hangs from the rearview mirror. Deep navy hedgerow shadows, amber
      late-day sun across the road. No people. Painterly, driving-in-the-UK
      aesthetic.
  - id: translation_table
    kind: svg
    beat: "what it really is"
    builder: c2_translation_table
    caption: "Three-column comparison: category | SQL Server | Oracle. Rows for date functions (GETDATE/SYSDATE, DATEADD/ADD_MONTHS), NULL handling (ISNULL/NVL), string ops (+ vs ||, LEN/LENGTH, CHARINDEX/INSTR), result limiting (TOP/ROWNUM), conversion (CONVERT/TO_CHAR), identifiers ([brackets]/\"quotes\")."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You know how to write SQL. You've written hundreds of queries on SQL Server. Then you open a Banner DataBlock and see `SYSDATE`, `NVL`, `ROWNUM`, `DUAL`, `||` — and every instinct you have about what to type is a half-second wrong. The skill carries. The syntax doesn't. Here is the translation.

## The everyday analogy

An American driver flies to London and rents a car at Heathrow. The car looks familiar — steering wheel, pedals, gear shift, windshield wipers. But the steering wheel is on the RIGHT side. The driver is on the LEFT side of the road. The gear shift is operated with the LEFT hand. The turn signal lever is on the OPPOSITE side of the steering column from where the wipers are at home.

The skill of driving translates perfectly. The driver knows how to brake, accelerate, signal, merge, parallel-park. But every motor pattern is mirrored. The first 30 minutes are exhausting — the driver consciously thinks about each action. After a day the new pattern starts to feel natural. After a week the driver is reaching for the gear shift with the correct hand without thinking.

{{figure:hero}}

Moving from SQL Server to Oracle is the same kind of re-mapping. The SQL skill carries — joins, aggregations, window functions, subqueries all work the same way. But the syntax is mirrored everywhere. The instinct to type `GETDATE()` must be redirected to `SYSDATE`. The instinct to write `TOP 10 col` must be redirected to `WHERE ROWNUM <= 10`. Square brackets for quoted identifiers must be unlearned in favor of double quotes. The driver's skill is intact; the muscle memory needs re-training.

And like driving on the other side of the road, a few patterns will not translate by simple substitution — they have actually-different semantics. The empty string equals NULL in Oracle but not in SQL Server. Identity columns work fundamentally differently. Those are the gotchas that bite even after the rest of the muscle memory has been retrained.

## What it really is

The translation table, by category:

**Date/time functions:** `GETDATE()` → `SYSDATE`. `DATEADD(month, n, dt)` → `ADD_MONTHS(dt, n)`. `DATEDIFF(month, d1, d2)` → `MONTHS_BETWEEN(d2, d1)` — note the argument order is REVERSED AND the return type is float in Oracle, integer in SQL Server. `GETUTCDATE()` → `SYS_EXTRACT_UTC(SYSTIMESTAMP)`.

**NULL handling:** `ISNULL(a, b)` → `NVL(a, b)`. `COALESCE(a, b, c)` is the SAME in both databases.

**String operations:** `+` for concat → `||`. `LEN(s)` → `LENGTH(s)`. `CHARINDEX(needle, haystack)` → `INSTR(haystack, needle)` (argument order reversed!). `SUBSTRING(s, start, len)` → `SUBSTR(s, start, len)`.

**Result limiting:** `SELECT TOP 10 *` → wrap in subquery with `WHERE ROWNUM <= 10` OR use `FETCH FIRST 10 ROWS ONLY` (12c+).

**Conversion:** `CONVERT(varchar, date_col, 23)` → `TO_CHAR(date_col, 'YYYY-MM-DD')`. `CAST(s AS INT)` → `TO_NUMBER(s)` or `CAST(s AS NUMBER)`.

**Identifiers:** `[Square Brackets]` → `"Double Quotes"`.

**Control flow:** `IIF(cond, a, b)` → `CASE WHEN cond THEN a ELSE b END`.

**SELECT without FROM:** SQL Server allows `SELECT GETDATE()`. Oracle requires `SELECT SYSDATE FROM dual`.

{{figure:translation_table}}

**Identity / auto-increment:** SQL Server's `IDENTITY(1,1)` is column metadata. Oracle uses a `SEQUENCE` plus a `BEFORE INSERT` trigger (pre-12c) or `GENERATED ALWAYS AS IDENTITY` (12c+). Banner overwhelmingly uses the sequence+trigger pattern — look at the trigger code when reading DDL.

## See it — the diagram

A three-column reference card: "Category," "SQL Server," "Oracle." Rows grouped by category. Date functions: `GETDATE()` / `SYSDATE`, `DATEADD(month,...)` / `ADD_MONTHS(...)`, `DATEDIFF(month,...)` / `MONTHS_BETWEEN(...)`. NULL handling: `ISNULL` / `NVL`, `COALESCE` / `COALESCE` (same). String ops: `+` / `||`, `LEN` / `LENGTH`, `CHARINDEX(x,y)` / `INSTR(y,x)` (reversed). Result limiting: `TOP 10` / `WHERE ROWNUM <= 10` or `FETCH FIRST`. Conversion: `CONVERT(varchar,...)` / `TO_CHAR(...)`. Identifiers: `[brackets]` / `"quotes"`. The visual is the driver's guidebook on the passenger seat, rendered as a SQL reference card.

## Show me the code

**SQL Server version:**
```sql
-- SQL Server: top 10 most recent payroll postings.
SELECT TOP 10
       LEN(s.spriden_last_name)              AS lname_length,
       ISNULL(s.spriden_first_name, '(blank)') AS first_name,
       p.phrhist_gross,
       CONVERT(varchar(10), p.phrhist_activity_date, 23) AS posted_dt
FROM   phrhist p
JOIN   spriden s ON s.spriden_pidm = p.phrhist_pidm
WHERE  p.phrhist_disp >= '60'          -- final pay events only (E3 explains the codes)
  AND  p.phrhist_activity_date >= DATEADD(month, -12, GETDATE())
ORDER BY p.phrhist_activity_date DESC;
```

**Oracle (Banner) translation:**
```sql
-- Oracle: same intent, dialect-translated. ROWNUM wrapped in
-- a subquery to honor the ORDER BY.
SELECT * FROM (
  SELECT LENGTH(s.spriden_last_name)              AS lname_length,
         NVL(s.spriden_first_name, '(blank)')      AS first_name,
         p.phrhist_gross,
         TO_CHAR(p.phrhist_activity_date,
                 'YYYY-MM-DD')                    AS posted_dt
  FROM   phrhist p
  JOIN   spriden s
         ON  s.spriden_pidm        = p.phrhist_pidm
         AND s.spriden_change_ind  IS NULL
         AND s.spriden_entity_ind  = 'P'
  WHERE  p.phrhist_disp >= '60'
    AND  p.phrhist_activity_date >= ADD_MONTHS(SYSDATE, -12)
  ORDER BY p.phrhist_activity_date DESC
) WHERE ROWNUM <= 10;
```

Substitutions: `LEN→LENGTH`, `ISNULL→NVL`, `CONVERT→TO_CHAR`, `DATEADD→ADD_MONTHS`, `GETDATE→SYSDATE`, `TOP 10→ROWNUM-in-subquery`.

## Where intuition fails

1. **`'' = NULL` in Oracle but NOT in SQL Server.** A SQL Server query that used `WHERE x = ''` to find blank rows works fine. The same query in Oracle returns NO rows because Oracle treats `''` as NULL and NULL is never equal to anything. Translate to `WHERE x IS NULL`. See [[C3_oracle_to_postgres]] — PostgreSQL behaves like SQL Server here.

2. **`ROWNUM` is applied BEFORE `ORDER BY`.** SQL Server's `SELECT TOP 10 ... ORDER BY x` does the right thing. Oracle's `WHERE ROWNUM <= 10 ... ORDER BY x` returns the first 10 the optimizer scans and THEN sorts them. Wrap in a subquery, or use `FETCH FIRST 10 ROWS ONLY`.

3. **`DATEDIFF` vs `MONTHS_BETWEEN` have reversed argument order AND different return types.** `DATEDIFF(month, '2024-01-01', '2024-06-01')` returns integer 5. `MONTHS_BETWEEN(DATE '2024-06-01', DATE '2024-01-01')` returns float 5.0 — with the larger date FIRST. Argument order is the most common mistake.

4. **Identity columns require a different mental model.** SQL Server's `IDENTITY(1,1)` is column-level metadata. Oracle's sequence+trigger pattern is two separate objects, and the trigger must be present for INSERTs to populate the column. When reading Banner DDL, look at the trigger code — it is not in the column definition.

5. **Stored procedure syntax is entirely different.** SQL Server's T-SQL and Oracle's PL/SQL share almost no syntax. Translation here is a rewrite, not a substitution. Banner ships thousands of PL/SQL procedures; reading them requires a different mental model.

## The one-sentence takeaway

Moving from SQL Server to Oracle is remapping muscle memory: `GETDATE()`→`SYSDATE`, `TOP 10`→`ROWNUM`/`FETCH FIRST`, `ISNULL`→`NVL`, `+`→`||`, `LEN`→`LENGTH`, `CONVERT`→`TO_CHAR`, `DATEADD`→`ADD_MONTHS`, `CHARINDEX`→`INSTR`. Most substitutions are 1:1. The non-1:1 mines: `'' = NULL` in Oracle, ROWNUM before ORDER BY, and reversed DATEDIFF/MONTHS_BETWEEN argument order.

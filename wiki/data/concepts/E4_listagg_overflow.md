---
slug: E4_listagg_overflow
track: E
track_name: "Where intuition fails"
title: "LISTAGG Overflow: The Report That Works Until One List Gets Too Long"
title_es: "Overflow de LISTAGG: el reporte que funciona hasta que una lista crece demasiado"
difficulty: 2
tags: [banner, listagg, oracle, varchar2, overflow, ora-01489, gotcha]
related: [B5_security_join, E2_spriden_change_ind, C3_oracle_to_postgres]
hook_en: "A DataBlock lists every Banner form each user can open, one comma-separated string per user. It runs fine for months. Then one power user is given a few more forms, and the whole report stops with ORA-01489. Not just that user's row: every row."
hook_es: "Un DataBlock lista cada forma de Banner que cada usuario puede abrir, en un solo texto separado por comas por usuario. Funciona bien durante meses. Un día un usuario avanzado recibe unas pocas formas más y todo el reporte se detiene con ORA-01489. No solo la fila de ese usuario: todas."
takeaway_en: "LISTAGG never shortens a list on its own: past 4000 bytes it raises ORA-01489 and the whole query fails. On Oracle 12.2 and later, add ON OVERFLOW TRUNCATE WITH COUNT so a long list ends in ...(N) instead of stopping the report, or build the list as a CLOB when every value matters."
takeaway_es: "LISTAGG nunca acorta una lista por su cuenta: al pasar de 4000 bytes lanza ORA-01489 y falla toda la consulta. En Oracle 12.2 o posterior, agrega ON OVERFLOW TRUNCATE WITH COUNT para que una lista larga termine en ...(N) en vez de detener el reporte, o arma la lista como CLOB cuando cada valor importa."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A full school bus pulls away and the children who did not fit wait at the curb next to a handwritten sign that says how many were left behind. That sign is what WITH COUNT adds to a truncated list."
    scene: >-
      A small-town curb in front of an elementary school at afternoon light,
      a long yellow school bus pulling away from the curb mid-frame, dust
      rising in its wake. The bus windows are full of seated children, every
      seat taken. On the curb, a handful of children stand with backpacks,
      watching the bus leave. A small handwritten cardboard sign propped on
      the sidewalk reads "+12 left behind" in amber pencil, so everyone knows
      the count. Deep navy shadows under the school's corrugated awning, amber
      afternoon sun. The children are silhouettes or seen from behind, no
      clearly visible faces. Painterly, small-town-American aesthetic.
      Conveys: the bus took everyone it could fit and left a visible count of
      who did not board, which is what ON OVERFLOW TRUNCATE WITH COUNT does.
  - id: overflow_anatomy
    kind: svg
    beat: "what it really is"
    builder: e4_overflow_anatomy
    caption: "A ruler marks the 4000-byte limit. Values concatenate left to right; the ones that fit are coral, the ones past the limit are amber. Without the overflow clause the query fails with ORA-01489; with ON OVERFLOW TRUNCATE WITH COUNT the string ends after the last whole value that fits, followed by ...(15)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

A DataBlock lists every Banner form each user can open, one comma-separated string per user. It runs fine for months. Then one power user is given a few more forms, and the whole report stops with `ORA-01489: result of string concatenation is too long`. Not just that user's row: every row. Nothing else in the data changed, and the error does not say which user broke it.

## The everyday analogy

A school elevator has a weight limit. When too many people step in, it does not quietly leave with some of them. The alarm sounds, the doors stay open, and nobody goes anywhere until someone steps out. That is `LISTAGG` by default: one group that is too long stops the whole query.

Now picture a school bus with 60 seats and 75 children at the curb. A careful driver takes 60, and before pulling away leaves a sign on the curb: "15 still waiting." Nobody is surprised later, because the count is right there. That is `ON OVERFLOW TRUNCATE WITH COUNT`: the list stops at a whole value and says how many it left out.

{{figure:hero}}

What you never want is a third driver, the one who takes 60 and leaves no sign. Oracle only behaves like that driver if you ask it to, with `WITHOUT COUNT`.

## What it really is

`LISTAGG(expr, separator) WITHIN GROUP (ORDER BY ...)` concatenates the rows of a group into one delimited string. It is an aggregate like `SUM` or `COUNT`, but the result is text: courses per student, forms per user, fund codes per position.

**The limit.** The result is a `VARCHAR2`. In SQL that means 4000 bytes, unless the database runs with `MAX_STRING_SIZE = EXTENDED`, where it is 32767. Argos DataBlocks run plain SQL, so the SQL limit applies.

**The default, in every version since LISTAGG appeared in Oracle 11g Release 2:** when a group's string would pass the limit, Oracle raises `ORA-01489` and the whole statement fails. It never returns a shortened string on its own.

**Oracle 12.2 added the overflow clause:** `ON OVERFLOW ERROR` (the default, the same failure) or `ON OVERFLOW TRUNCATE ['indicator'] [WITH COUNT | WITHOUT COUNT]`. With `TRUNCATE`, Oracle keeps as many whole values as fit, then appends the indicator (`...` by default) and, with `WITH COUNT` (also the default), the number of values left out: `...(15)`.

{{figure:overflow_anatomy}}

Banner lists that grow past the limit: forms per user from `GUVUACC` (at about 10 bytes per form name and separator, 400 forms already pass 4000 bytes, and power users can reach many more), courses per student across many terms, fund codes per position, and names per PIDM when the `SPRIDEN_CHANGE_IND` filter is missing (see [[E2_spriden_change_ind]]).

## See it — the diagram

The ruler is the 4000-byte ceiling. Each chip is one value plus its separator. The coral chips fit; the amber chips would push the string past the limit. Without the overflow clause, the query stops with `ORA-01489` and returns nothing. With `ON OVERFLOW TRUNCATE WITH COUNT`, the string ends after the last whole value that fits, followed by `...(15)`, so the reader knows the list is incomplete and by how much.

## Show me the code

**The trap: a list that works until it does not.**

```sql
-- Forms each Banner user can open, one list per user.
-- GUVUACC can repeat a form when a user reaches it by more than one path,
-- so take DISTINCT pairs first.
-- Works on small lists; fails with ORA-01489, for the whole query,
-- as soon as one user's list passes 4000 bytes.
SELECT u.guvuacc_user,
       LISTAGG(u.guvuacc_object, ', ')
         WITHIN GROUP (ORDER BY u.guvuacc_object) AS forms
  FROM (SELECT DISTINCT guvuacc_user, guvuacc_object
          FROM bansecr.guvuacc) u
 GROUP BY u.guvuacc_user;
```

**Fix 1, Oracle 12.2 and later: the list ends in ...(N) instead of failing.**

```sql
SELECT u.guvuacc_user,
       COUNT(*) AS form_count,
       LISTAGG(u.guvuacc_object, ', ' ON OVERFLOW TRUNCATE '...' WITH COUNT)
         WITHIN GROUP (ORDER BY u.guvuacc_object) AS forms
  FROM (SELECT DISTINCT guvuacc_user, guvuacc_object
          FROM bansecr.guvuacc) u
 GROUP BY u.guvuacc_user;
```

**Fix 2, when every value matters: build the list as a CLOB.**

```sql
-- XMLAGG returns a CLOB, so there is no 4000-byte limit.
-- XML escapes & < and > in the values; check that your report tool shows CLOB columns.
SELECT u.guvuacc_user,
       RTRIM(XMLAGG(XMLELEMENT(e, u.guvuacc_object || ', ')
                    ORDER BY u.guvuacc_object).EXTRACT('//text()').getClobVal(),
             ', ') AS forms
  FROM (SELECT DISTINCT guvuacc_user, guvuacc_object
          FROM bansecr.guvuacc) u
 GROUP BY u.guvuacc_user;
```

**Before you trust any LISTAGG: how close is your biggest group?**

```sql
-- Bytes the longest list would need (each value plus a 2-byte separator).
SELECT MAX(list_bytes) AS longest_list_bytes
  FROM (SELECT guvuacc_user, SUM(LENGTHB(guvuacc_object) + 2) AS list_bytes
          FROM (SELECT DISTINCT guvuacc_user, guvuacc_object
                  FROM bansecr.guvuacc)
         GROUP BY guvuacc_user);

-- Which Oracle version are you on? (VERSION_FULL exists only from 18c; VERSION works everywhere.)
SELECT product, version FROM product_component_version;
```

## Where intuition fails

1. **It never failed in testing.** `LISTAGG` works on every group until one group is too long. Test with your biggest group (the user with the most access, the student with the most terms), not a sample. The byte query above tells you how close you are.

2. **One row takes down every row.** `ORA-01489` is not a problem in one row of the output: the statement fails, so the whole Argos report fails, including every user whose list was short.

3. **The limit is in bytes, not characters.** In a UTF-8 database an accented letter takes two bytes. A list of names that fits in plain ASCII can overflow once the accents are counted.

4. **TRUNCATE keeps the first values in the WITHIN GROUP order.** The values dropped are the last ones. Sort so the values that matter most come first, or filter the group before you aggregate.

5. **WITHOUT COUNT is the silent version.** The list ends in `...` with no number. Use it only when the report already shows the count in another column, as Fix 1 does.

6. **On Banner SaaS the limit goes away and the clause breaks.** PostgreSQL's `STRING_AGG` returns `text`, with no 4000-byte limit, and PostgreSQL has no `ON OVERFLOW` clause. Remove it when you convert the DataBlock (see [[C3_oracle_to_postgres]]).

## The one-sentence takeaway

`LISTAGG` never shortens a list on its own: past 4000 bytes it raises `ORA-01489` and the whole query fails. On Oracle 12.2 and later, add `ON OVERFLOW TRUNCATE WITH COUNT` so a long list ends in `...(N)` instead of stopping the report, or build the list as a CLOB when every value matters.

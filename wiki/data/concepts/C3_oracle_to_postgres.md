---
slug: C3_oracle_to_postgres
track: C
track_name: "From generic SQL to Banner"
title: "From Oracle to PostgreSQL: the Loud Breaks and the Quiet Ones"
title_es: "De Oracle a PostgreSQL: los errores que avisan y los que no"
difficulty: 2
tags: [oracle, postgresql, dialect-translation, banner-saas, migration, empty-string-null, argos]
related: [C1_oracle_idioms, C2_sqlserver_to_oracle, C4_legacy_joins, E2_spriden_change_ind]
hook_en: "Argos does not translate Oracle SQL when a DataBlock moves to a PostgreSQL connection. Most of what breaks breaks loudly: PostgreSQL stops with an error and you fix one line. The expensive part is quiet: a concatenation with a NULL runs fine and returns blank values. You can find those before the move without reading a single row."
hook_es: "Argos no traduce el SQL de Oracle cuando un DataBlock pasa a una conexión PostgreSQL. Casi todo lo que se rompe avisa: PostgreSQL se detiene con un error y se arregla una línea. Lo caro es lo silencioso: una concatenación con un NULL corre sin error y devuelve valores en blanco. Se puede encontrar antes de la migración sin leer una sola fila."
takeaway_en: "Fix the loud terms with the replacements Argos accepts (COALESCE, CASE, CAST(NOW() AS timestamp), LIMIT, LEFT JOIN), but hunt the quiet ones first: list the columns your reports concatenate, check their NULL counts in Oracle's optimizer statistics, and wrap them in COALESCE(column, ''), which changes nothing on Oracle and can ship today."
takeaway_es: "Arregle los términos que avisan con los reemplazos que Argos acepta (COALESCE, CASE, CAST(NOW() AS timestamp), LIMIT, LEFT JOIN), pero busque primero los silenciosos: liste las columnas que sus reportes concatenan, revise cuántos NULL tienen en las estadísticas del optimizador de Oracle y envuélvalas en COALESCE(columna, ''), que no cambia nada en Oracle y se puede aplicar hoy."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Moving abroad: the money and the vocabulary change at the border, where everyone notices. The habits that look the same and are not are the ones that surprise you months later."
    scene: >-
      An apartment kitchen in a Spanish coastal city at warm evening light, a
      wooden table holding several emigration artifacts: an American passport
      open to a page stamped with a residency visa, a Spanish-English
      phrasebook open to a two-column page, a half-unpacked cardboard moving
      box in the background. A glass of red wine and a notebook rest on the
      table. Deep navy evening shadows from the open window, warm amber kitchen
      light, coral accents on the visa stamp. No people, no readable text.
      Painterly, emigration-evening aesthetic.
  - id: migration_table
    kind: svg
    beat: "what it really is"
    builder: c3_migration_table
    caption: "Eight Oracle terms as Argos meets them on PostgreSQL. Six stop with an error and take one line to fix; the last two run without an error and return different values."
status: written
author: "Pedro Hernández"
created: 2026-05-26
updated: 2026-11-24
---

## The hook

When a DataBlock's connection changes from Oracle to PostgreSQL, Argos does not translate the SQL. Evisions says so plainly in its own guide (article 000004133, November 2026): Visual Design rewrites the joins, and everything typed by hand stays as it was written.

We ran the question over our whole library before reading that guide. More than half of the queries we scanned used at least one Oracle-only term. That sounds like a large project, and it is the cheap part: those terms make PostgreSQL stop with an error, so nothing gets past unnoticed. The part that costs is the one that does not stop. A concatenation with a NULL runs fine and returns a blank where a name used to be.

## The everyday analogy

Someone moves from the United States to Spain. At the border the obvious things change: dollars become euros, the phone needs a new plan, the car's speedometer reads kilometers. Nobody misses those, because the shop refuses the dollars and the phone has no signal. Each one fails loudly, and each one takes an afternoon to fix.

The surprises come later, from habits that look the same and are not. Dinner at seven finds the restaurant empty. A "see you tomorrow" from a colleague means sometime next week. Nothing refuses you. Things just turn out differently, and you notice only when somebody asks why.

{{figure:hero}}

Oracle SQL moving to PostgreSQL has the same two kinds of change. Most are border changes: the query fails, the error names the problem, and a one-line replacement fixes it. A few are habits that look the same: the query runs, and some values come back different.

## What it really is

**The loud terms.** These make PostgreSQL stop with an error such as `function nvl(character varying, unknown) does not exist`. The replacements below are the ones Evisions tested in Argos, which matters because a replacement that works in plain PostgreSQL can still fail inside Argos.

- `NVL(a, b)` becomes `COALESCE(a, b)`. COALESCE also runs on Oracle, so this change can be made now.
- `DECODE(x, a, b, c)` becomes `CASE WHEN x = a THEN b ELSE c END`. DECODE treats NULL as equal to NULL; in CASE, test it with `WHEN x IS NULL`.
- `SYSDATE` becomes `CAST(NOW() AS timestamp)`. A plain `NOW()` returns a type Argos cannot display, and `NOW()` does not exist on Oracle, so this one changes at cut-over.
- `WHERE ROWNUM <= n` becomes `ORDER BY ... LIMIT n`. `LISTAGG` becomes `STRING_AGG`; two-argument `INSTR` becomes `STRPOS`; `FROM DUAL` is deleted.
- `(+)` outer joins become `LEFT JOIN ... ON`. In Visual Design, Argos does this itself when the connection's SQL Format is ANSI SQL-92; typed SQL has to be rewritten by hand (see C4).
- In Argos, avoid PostgreSQL's `::` cast shorthand. Argos reads the colon as the start of a parameter and stops with "Unexpected ':'". Write `CAST(value AS type)`.

{{figure:migration_table}}

**The quiet terms.** These raise no error:

- **Concatenation with NULL.** Oracle treats an empty string as NULL and skips NULLs in `||`, so `'A' || NULL` is `'A'`. PostgreSQL returns NULL for the whole expression. `last_name || ', ' || first_name || ' ' || middle_initial` comes back empty for everyone without a middle initial.
- **Empty string versus NULL in conditions.** `'' IS NULL` is true in Oracle and false in PostgreSQL. A filter written as `WHERE x IS NULL` stops catching empty strings.
- **Integer division.** `7 / 2` is 3.5 in Oracle and 3 in PostgreSQL when both values are integers. A rate computed from two counts can drop to zero.

The loud list is long and cheap. The quiet list is short and expensive, because nothing tells you which reports it touches. The way to find them is the next section.

## See it: the diagram

The table above sorts eight Oracle terms by how they fail. The first six rows stop with an error the first time the DataBlock runs on PostgreSQL. The last two rows run, and only someone comparing numbers would see the difference. A migration plan that counts errors measures the first group well and the second group not at all.

## Show me the code

**Step 1: list the columns your reports concatenate.** This reads an `.argosexport` and counts every column that sits next to `||`, inside each DataBlock's SQL (revision-controlled DataBlocks included):

```python
import collections
import re
import sys
import xml.etree.ElementTree as ET

OPERAND = re.compile(r"(?:\|\|\s*([a-z_][\w$#]*\.)?([a-z_][\w$#]*)\b(?!\s*\()|([a-z_][\w$#]*\.)?([a-z_][\w$#]*)\s*\|\|)", re.I)
WORDS = {"null", "and", "or", "then", "else", "end", "as", "case", "when", "select", "from", "where"}


def sql_texts(path):
    """Yield (DataBlock name, SQL text) for every DataBlock in an .argosexport."""
    root = ET.parse(path).getroot()
    for db in root.iter("DataBlock"):
        seen = set()
        for data in db.iter("Data"):          # revision-controlled DataBlocks keep theirs in a revision
            if not data.text or not data.text.lstrip().startswith("<"):
                continue
            try:
                inner = ET.fromstring(data.text)
            except ET.ParseError:
                continue
            for node in inner.iter():
                if node.tag in ("Sql", "Lines") and node.text and "||" in node.text and node.text not in seen:
                    seen.add(node.text)
                    yield db.get("Name"), node.text


counts, blocks = collections.Counter(), collections.defaultdict(set)
for name, sql in sql_texts(sys.argv[1]):
    sql = re.sub(r"--[^\n]*|'[^']*'", " ", sql)          # drop comments and string literals
    for m in OPERAND.finditer(sql):
        col = (m.group(2) or m.group(4) or "").upper()
        if col and col.lower() not in WORDS and "_" in col:
            counts[col] += 1
            blocks[col].add(name)
for col, n in counts.most_common(40):
    print(f"{col:32} used next to || {n:4} times in {len(blocks[col]):3} DataBlocks")
```

**Step 2: ask Oracle which of those columns hold NULLs, without reading a row.** The optimizer statistics already count them. Put the column names from step 1 in the list:

```sql
-- NULL counts from optimizer statistics: no table rows are read
SELECT c.table_name, c.column_name, c.num_nulls, t.num_rows,
       ROUND(100 * c.num_nulls / NULLIF(t.num_rows, 0), 1) AS pct_null,
       c.last_analyzed
  FROM all_tab_col_statistics c
  JOIN all_tab_statistics t
    ON t.owner = c.owner AND t.table_name = c.table_name
 WHERE c.owner = 'SATURN'
   AND c.column_name IN ('SPRIDEN_MI', 'SPRIDEN_FIRST_NAME', 'SPRADDR_STREET_LINE2')
   AND c.num_nulls > 0
 ORDER BY pct_null DESC
```

Statistics are estimates as of `last_analyzed`, good enough to rank the work. A column with a high share of NULLs, concatenated in many DataBlocks, goes to the top of the list.

**Step 3: fix it now, on Oracle.** Wrap each nullable operand:

```sql
SELECT s.spriden_last_name || ', ' || s.spriden_first_name || ' ' ||
       COALESCE(s.spriden_mi, '') AS full_name
  FROM spriden s
 WHERE s.spriden_change_ind IS NULL
```

On Oracle, `COALESCE(s.spriden_mi, '')` returns exactly what `s.spriden_mi` returned, because the empty string it falls back to is itself NULL there. The output does not change, so the fix can go into Production today and be ready when the connection moves.

## Where intuition fails

**"Half the queries break, so the migration is huge."** Most of those breaks are one-line replacements, and the error finds them for you. Count the quiet ones separately; that number decides the effort.

**"If it runs without an error, it works."** A concatenation with a NULL runs and returns a blank. A rate from two integer counts runs and returns zero. Compare row counts and a few values between Oracle and PostgreSQL, as Evisions recommends, not only whether the DataBlock opens.

**"COALESCE changes the report, so it needs a full retest."** On Oracle, `COALESCE(column, '')` gives back the same value, NULL included. We compared old and patched output on Oracle row by row and found no difference.

**"NOW() is PostgreSQL's SYSDATE."** In plain PostgreSQL it is. Inside Argos, a plain `NOW()` returns a type Argos cannot display; use `CAST(NOW() AS timestamp)`, and for a month start `CAST(date_trunc('month', NOW()) AS date)`.

**"Visual Design converts my DataBlocks."** It rewrites the joins it built. Calculated fields, conditions, text joins, free-type queries and the SQL behind list boxes stay as written.

**How we know.** The loud terms and their Argos replacements come from Evisions' article 000004133, tested in Argos against PostgreSQL. The scan of our own library (more than half of the queries used at least one Oracle-only term), the statistics method and the row-by-row COALESCE check were run on our Oracle Banner, read only, with no row of data leaving it. PostgreSQL behavior is standard; check the replacements on your own Argos version before a cut-over.

## The one-sentence takeaway

Fix the loud terms with the replacements Argos accepts, but hunt the quiet ones first: list the columns your reports concatenate, check their NULL counts in Oracle's optimizer statistics, and wrap them in `COALESCE(column, '')`, which changes nothing on Oracle and can ship today.

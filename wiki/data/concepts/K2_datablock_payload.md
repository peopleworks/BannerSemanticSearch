---
slug: K2_datablock_payload
track: K
track_name: "Argos inside and out"
title: "Inside the DataBlock Payload: The Query, Its Columns, and the Notes Argos Leaves Itself"
title_es: "Dentro del payload del DataBlock: la consulta, sus columnas y las notas que Argos se deja"
difficulty: 2
tags: [argos, datablock, payload, sql, visual-designer, markers, hidden-variables]
related: [K1_argosexport_opened, K3_form_as_data, D2_argos_assembles, D4_shared_datablocks, K5_what_travels]
hook_en: "Open the second document inside a DataBlock's <Data> and you expect to find its SQL. In the export we measured, one DataBlock in six has none: the query is a model of tables and joins that becomes SQL only when someone runs it. The other five carry the SQL, a list of columns that is not quite the SELECT list, and comment lines that Argos itself reads."
hook_es: "Abres el segundo documento dentro del <Data> de un DataBlock y esperas encontrar su SQL. En el export que medimos, uno de cada seis no tiene: la consulta es un modelo de tablas y joins que se vuelve SQL solo cuando alguien la corre. Los otros cinco traen el SQL, una lista de columnas que no es exactamente el SELECT y líneas de comentario que el propio Argos lee."
takeaway_en: "A DataBlock payload is six fixed parts, and the query part comes in two kinds, free SQL or a designer model, so treat the SQL as the truth, keep the --$ marker lines, and remember that the model kind has no SQL to search until it runs."
takeaway_es: "El payload de un DataBlock tiene seis partes fijas y la consulta viene de dos tipos, SQL libre o modelo del diseñador: trata el SQL como la verdad, conserva las líneas de marcador --$ y recuerda que el tipo modelo no tiene SQL que buscar hasta que corre."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "Two kinds of recipe card: one written out in full, one that is only a checklist of parts the kitchen assembles at the moment of the order."
    scene: >-
      A restaurant kitchen pass in soft morning light, seen from the cook's side.
      On the steel counter, two recipe cards side by side under a coral clip.
      The left card is covered in neat handwritten lines (abstract marks, not
      readable words) with two small amber tabs sticking out of its edge, like
      notes in the margin for the servers. The right card holds no written
      method at all: only a column of small drawn squares (ingredients) joined by
      thin lines, like a parts diagram. Behind them, a row of plates waits under
      warming lights. No people, no readable text, no logos. Painterly, warm
      cream tones, deep navy shadows, one coral accent and one amber accent.
  - id: anatomy
    kind: svg
    beat: "what it really is"
    builder: k2_anatomy
    caption: "The six parts of every payload, in order, and the two kinds of query: free SQL with its column list and markers, or a designer model with no SQL at all."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

[[K1_argosexport_opened]] ended at a door: every DataBlock in an `.argosexport` holds a second XML document inside its `<Data>`. This article walks through that door.

You expect to find the SQL there. In the export we measured, one DataBlock in six has none. Its query is a model of tables and joins that becomes SQL only when somebody runs it. The other five carry their SQL, a list of columns that is close to the SELECT list but not the same thing, and a few comment lines that are not comments at all: Argos reads them. Knowing which kind you are looking at decides whether a search, a conversion or an audit can see the query at all.

## The everyday analogy

A restaurant kitchen keeps a card for every dish. Most cards are written out: the full method, line by line, plus a few marks in the margin where the server may add something at the table, a sauce on the side, no salt. Some cards are different. They hold no method, only a checklist of parts and how they connect, because the kitchen has a machine that assembles the dish from those parts at the moment the order comes in.

{{figure:hero}}

A DataBlock payload is the card. A free-SQL DataBlock is the written-out method, and its `--$` lines are the margin marks where each report adds its own filter or sort. A DataBlock built in the visual query designer is the checklist: tables, conditions and joins, assembled into SQL by Argos at run time. If you go looking for the method on that card, you will not find it, because it does not exist yet.

## What it really is

Everything here was measured on one Development export of Argos 6.13, about 1,200 DataBlocks. To follow along, parse the `<Data>` of any DataBlock the way [[K1_argosexport_opened]] shows.

**Six parts, always in this order.** The payload's root is `<datablock>`, and in 99.9% of DataBlocks its children are exactly these, in this order:

| Part | What it holds |
|---|---|
| `information` | Four fields: `description` (always `Argos Object File`), `development` (the builder that last saved it), `company` (always `Evisions`, the vendor, in every payload we have seen; it does not name your institution) and `date` |
| `query` | The query: free SQL or a designer model (below) |
| `parameter_queries` | Hidden variables: small queries that fill a variable without a control on the form |
| `Pictures` | Empty in every DataBlock we measured |
| `Forms` | The parameter form, usually one form named `Main` ([[K3_form_as_data]]) |
| `ExecutionOrder` | Empty in every DataBlock we measured |

**`development` is a version stamp.** It reads like `Argos Builder Version 6.10 Build 2509`: the version of the builder that last *saved* this DataBlock. In our export, 55% were last saved by 6.10, 20% by 6.9.1, 13% by the current 6.13, and a handful by version 5. Nothing else in Argos gives you that inventory in one place: it tells you which DataBlocks nobody has opened since an upgrade. It follows the last save, not the last import: a file written by a generator kept the generator's own stamp after it was imported, and the first save in the designer replaced it with `Argos Builder Version 6.13 Build 2572`.

**The query comes in two kinds.**

*Free SQL* (84% here). The query element carries `FreeType="True" ExpectRecordSet="True"`, then one `visible_field` per output column, then the statement in `<Sql>`:

```xml
<query FreeType="True" ExpectRecordSet="True">
  <ADOOptions/>
  <visible_field Field="TERM"><DataType>VarChar</DataType></visible_field>
  <visible_field Field="SEATS_OPEN"><DataType>SmallInt</DataType></visible_field>
  <Sql>SELECT data.*
  FROM (SELECT ss.ssbsect_term_code AS term, ... ss.ssbsect_seats_avail AS seats_open
          FROM ssbsect ss
         WHERE ss.ssbsect_term_code = :main_EB_term_code ...
       ) data
--$newfilter
--$beginorder
 ORDER BY data.subject, data.course, data.section
--$endorder</Sql>
</query>
```

(Shown decoded and shortened, from the invented *Section Seats by Term* DataBlock used across this track, as Argos 6.13 saved it.) Argos types each column from the query when it saves: our generator had written `VarChar` for every column, and the first save in the designer turned the three counts into `SmallInt`. Each `visible_field` declares a column and a type. Across the export, about 70% of columns are typed `VarChar`, 17% `Currency` (where most numbers land), then `DBTimeStamp`, `Integer`, `SmallInt` and `Date`. Some also carry a `ShortDescription` and a `Summing` flag.

*Designer model* (15%). No `FreeType`, no `<Sql>`. Instead the query element holds `table` elements, a `Conditional_Group` of `Conditional` entries (each with `Condition`, `Field`, `JoinType` and sometimes `Table`), `orderby_field` entries, and `visible_field`s that name their `Table`. Argos turns that model into SQL when the DataBlock runs. The last 2% have neither: dashboards and blocks built only from hidden variables.

**Hidden variables.** `parameter_queries` holds `parameter_query` elements with three attributes: `VariableName`, `Sql` and `Columns`. Each one runs a small query and exposes its columns as a variable, without any control the user sees. Only about 2% of DataBlocks use them, but the ones that do tend to be the clever ones: a control enabled or hidden by a rule (`Enabled` = `MyVar.COLUMN`, see [[K3_form_as_data]]), or a dashboard assembled from a dozen such queries.

**The markers.** Inside free SQL, four comment lines are instructions to Argos, not notes for people: `--$addfilter`, `--$newfilter`, `--$beginorder` and `--$endorder`. They mark where a report built on the DataBlock may add its own filter or replace the sort, so several reports can share one query and each show its own slice ([[D4_shared_datablocks]]). A report that adds nothing ignores them. In our export, 6% of SQL DataBlocks carry `--$newfilter` and 3% each carry the others.

{{figure:anatomy}}

## See it: the diagram

Read the figure top to bottom: the six parts in their fixed order, then the fork in the `query` part. On the free-SQL side, three things sit together: the column list Argos believes in, the statement, and the marker lines inside it. On the designer side there is a model and nothing else. Everything a tool can learn by reading text lives on the left; the right side has to be run, or opened in the designer, to be seen as SQL.

## Show me the code

An inventory of a whole export by payload kind, builder version, markers and hidden variables, with the trailing-semicolon check that saves an import:

```python
import collections
import sys
import xml.etree.ElementTree as ET

MARKERS = ("--$addfilter", "--$newfilter", "--$beginorder", "--$endorder")


def payload(db):
    data = db.find("Data")
    if data is None:                                   # revision control: the active revision
        data = next(r.find("Data") for r in db.findall("Revisions/Revision") if r.findtext("Active"))
    return ET.fromstring(data.text)


root = ET.parse(sys.argv[1]).getroot()
kinds, builders, markers = collections.Counter(), collections.Counter(), collections.Counter()
for db in root.iter("DataBlock"):
    p = payload(db)
    q = p.find("query")
    sql = p.findtext("query/Sql") or ""
    kind = "free SQL" if sql.strip() else "designer model" if q.find("table") is not None else "other"
    kinds[kind] += 1
    builders[p.findtext("information/development")] += 1
    for m in MARKERS:
        markers[m] += m in sql.lower()
    hidden = [pq.get("VariableName") for pq in p.iter("parameter_query")]
    columns = [vf.get("Field") for vf in q.findall("visible_field")]
    if sql.rstrip().endswith(";"):
        print("trailing semicolon (Argos refuses it on import):", db.get("Name"))
    if hidden:
        print(db.get("Name"), "| hidden variables:", ", ".join(hidden), "| columns:", len(columns))

print(dict(kinds))
print("last saved by:", builders.most_common())
print("markers:", dict(markers))
```

The `last saved by` line is the one to show your team after an upgrade: it is the list of DataBlocks nobody has opened since.

## Where intuition fails

**"Search every DataBlock's SQL and you have searched them all."** You have searched five out of six. The designer-model kind has no SQL text in the file, so a search for a table name, a project to move reports to another database, or an audit of who reads a sensitive table will miss them unless it also reads the model's `table` elements, or runs each one and captures the generated statement.

**"`visible_field` is the SELECT list."** Usually it is the output name. But it is the column list Argos stored when the DataBlock was last saved, and in 9% of columns in our export it holds a source expression, like `n.nobtran_acat_code`, rather than the alias the reports see. When an exact output name matters (a CSV column, a banded field), read it from the SQL's own outermost SELECT.

**"Lines starting with `--` are comments; clean them up."** Not the four `--$` markers. They are where each report's own filter and sort go. Keep them, exactly where they are, in any rewrite.

**"Oracle accepts a trailing semicolon, so Argos does."** It does not: a DataBlock whose SQL ends in `;` was refused on import in our own tests, and none of the 1,000 SQL DataBlocks Argos itself wrote ends in one. SQL that comes from a query tool, or from a conversion tool, usually does. Strip it before the SQL goes into a file.

**"The version stamp tells you when a DataBlock was built."** It tells you which builder last saved it. Creation and modification dates are separate elements in the envelope ([[K1_argosexport_opened]]).

**How we know.** Measured on one Argos 6.13 Development export (about 1,200 DataBlocks): the six parts and their order, the two query kinds and their shares, the version stamps, the hidden variables, the markers, the column types and the 9% of source expressions. Observed in our own imports: the trailing-semicolon refusal, a generator's stamp surviving import and being replaced by the first save in the designer, and that same save retyping the columns (`VarChar` to `SmallInt` for the counts). Documented by the vendor and in [[D2_argos_assembles]]: values are placed into the SQL text before it runs. To check on your own export: run the script above and compare its three counts with what you expected.

## The one-sentence takeaway

A DataBlock payload is six fixed parts, and the query part comes in two kinds, free SQL or a designer model, so treat the SQL as the truth, keep the `--$` marker lines, and remember that the model kind has no SQL to search until it runs.

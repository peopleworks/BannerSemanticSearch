---
slug: K1_argosexport_opened
track: K
track_name: "Argos inside and out"
title: "The .argosexport, Opened: What Argos Writes When You Export"
title_es: "El .argosexport, abierto: lo que Argos escribe cuando exportas"
difficulty: 2
tags: [argos, argosexport, xml, export, import, escaping, security, revisions]
related: [A6_argos_xrayed, D2_argos_assembles, D4_shared_datablocks, K2_datablock_payload, K5_what_travels]
hook_en: "Every Argos shop keeps a folder of .argosexport files: the backup before a change, the copy sent to a colleague, the file that moves a report from Development to Production. Almost nobody opens one. Open it and you find a document inside a document, SQL escaped twice, permissions written by name, and the last time each report ran."
hook_es: "Toda oficina que usa Argos guarda una carpeta de archivos .argosexport: el respaldo antes de un cambio, la copia enviada a un colega, el archivo que mueve un reporte de Development a Production. Casi nadie abre uno. Ábrelo y encuentras un documento dentro de otro documento, SQL escapado dos veces, permisos escritos por nombre y la última vez que corrió cada reporte."
takeaway_en: "An .argosexport is an envelope of plain XML around a second XML document per object, so read it with two parses, compare it by meaning and not by bytes, and remember that it carries permissions only by name and only for the objects inside it."
takeaway_es: "Un .argosexport es un sobre de XML simple alrededor de un segundo documento XML por objeto: léelo con dos análisis, compáralo por significado y no por bytes, y recuerda que lleva permisos solo por nombre y solo de los objetos que contiene."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A letter that quotes a letter that quotes a letter: every layer of quoting marks the punctuation once more."
    scene: >-
      A wooden desk seen from slightly above, warm morning light. In the center,
      a large open kraft-paper envelope. Pulled halfway out of it, a cream sheet
      of paper; laid on that sheet, a smaller opened envelope; pulled out of the
      smaller envelope, a small blue card. Three nested layers, each one clearly
      inside the one before. On each layer, a short column of the same tiny
      angle-bracket marks is drawn in the left margin, one mark on the outer
      sheet, two on the middle one, three on the small card, like the quote
      markers of a forwarded e-mail. No readable words anywhere. A coral
      paperclip holds the outer sheet; an amber letter opener lies beside it.
      Calm, clean, editorial illustration style, soft shadows. Conveys: a
      message quoted inside a message inside a message.
  - id: envelope
    kind: svg
    beat: "what it really is"
    builder: k1_envelope
    caption: "The nesting of an export: the envelope (plain XML) holds folders, DataBlocks and reports; each <Data> holds a whole second document as text."
  - id: escaping
    kind: svg
    beat: "where intuition fails"
    builder: k1_escaping
    caption: "One less-than sign in the SQL, three spellings: as typed, inside the payload, and on disk."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

Every Argos shop keeps a folder of `.argosexport` files. The backup taken before a change. The copy sent to a colleague at another school. The file that moves a report from Development to Production. Almost nobody opens one, because it looks like noise: one line of `&lt;` after another.

It is not noise. It is a very regular document, and once you can read it you can answer questions that the Argos screens never show in one place: which DataBlocks carry their own permissions, which connection each one points at, when every report last ran, and what exactly will change if you import this file over the one that is live. This article opens the file, layer by layer.

## The everyday analogy

You forward an e-mail. Your mail program quotes the original, and marks every quoted line with `>`. Your colleague forwards your message to a third person, and now the original lines carry `>>`: quoted once by you, and once more by your colleague. Nothing in the original text changed. Each layer of quoting simply marked it again, so the reader can tell which words belong to which message.

{{figure:hero}}

An `.argosexport` works the same way, with XML escaping in place of `>`. The file is an envelope written in XML. Inside it, the definition of each DataBlock is a complete second XML document, stored as text, so its angle brackets are escaped once. Inside that definition sits your SQL, which is text within the text, so its own `<` and `&` are escaped a second time. A `WHERE a < b` that you typed in the designer is stored on disk as `a &amp;lt; b`. That is a `<` quoted twice, the XML version of `>>`.

## What it really is

Everything below was measured on exports written by Argos 6.13, and the shares come from one Development export of about 1,200 DataBlocks and 1,800 reports. Open one of your own and check each point; the last beat lists how.

**One document, no declaration.** The file is UTF-8 with no byte-order mark, and it has no `<?xml ... ?>` line. The first characters are `<ArgosObjects>`. Its first child is `<Information>`, with a `<FileVersion>` (1.1 in every export we have) and the `<Date>` of the export. Structural lines are indented by two spaces and end in CRLF.

**Then the objects, as you selected them.** Export a folder and you get nested `<Folder Name="...">` elements; export a single DataBlock and there is no `<Folder>` at all, which matters for permissions (see the last beat). Every folder, DataBlock and report begins with the same three settings, `MaxRevisions`, `RevisionControl` and `WebView`, almost always `10`, `Inherit` and `Inherit`.

{{figure:envelope}}

**A DataBlock is metadata, then a payload, then its reports.** After the three settings, the elements come in a fixed order, close to alphabetical:

| Element | What it holds |
|---|---|
| `Author` | The logon that created it (empty in a few) |
| `Connection` | The connection's **name**, resolved on the server that imports the file |
| `Create_Date` | When it was created |
| `Description` | Optional; about 1 in 11 DataBlocks has one |
| `LastRunDate` | When it last ran: present on 99.9% of DataBlocks |
| `ModifiedBy` | The logon that last saved it |
| `Modify_Date` | When it was last saved |
| `Securities` | Its **own** grants, when it has any: about 1 in 10 |
| `Data` | The definition: query, form and parameters, as one escaped document |
| `DashboardSavedSettings` | Empty in every DataBlock of the large export we measured; a small folder export left it out |
| `Children` | One `<Report>` per report |

**A report repeats the pattern.** `Author`, `Create_Date`, `Description`, a `Guid`, `Modify_Date`, `Private`, `Type`, `LastRunDate` and its own `<Data>`. What that `<Data>` holds depends on the type: a Banded layout (58% of reports) is a Delphi form encoded in base64, a CSV (30%) is a list of fields with an optional filter and sort, then Crosstab (10%), Extract and QuickView. [[K4_reports_inside]] opens each one.

**Permissions are written by name.** A grant looks like this, on a folder, a DataBlock or a report:

```xml
<Securities>
  <Security Class="Group" Name="Registrar-Staff" ChangePermission="Inherit" Execute="Allow" Full="Inherit" Modify="Inherit" Read="Allow" Write="Inherit"/>
</Securities>
```

One self-closed element per grant, on one line, the privileges in alphabetical order. `Class` is `Group` or `User`; each privilege is `Allow`, `Deny` or `Inherit`. There is no id: the name is resolved by the server that imports the file. In the export we measured, 46% of folders carried their own grants, 10% of DataBlocks, and 0.3% of reports.

**Revision control replaces the payload.** A DataBlock with revision control on has no `<Data>` of its own. It has `<Revisions>`, each `<Revision>` with an `Author`, an `ActivityDate`, a `Note` and its own `<Data>`, and the one in use carries `<Active>Yes</Active>`. A report can have revisions too, so look for the DataBlock's own `<Revisions>`, not any `<Revision>` below it.

## See it: the diagram

The figure above is the whole map. Three things to take from it:

- The envelope is ordinary XML. Any XML parser reads it, and every tag name in it is stable from one export to the next.
- Each `<Data>` is a door to a second document. The envelope parser hands you that document as one long string; you parse it again to see the query and the form.
- Permissions, connections and dates live in the envelope, outside `<Data>`. You can audit them without ever touching a payload.

## Show me the code

A complete reader, Python standard library only. It walks the folders, finds each DataBlock, opens the second document (or the active revision), and prints the connection, the number of its own grants, the last run, the first line of the SQL and the reports.

```python
import sys
import xml.etree.ElementTree as ET


def definition(db):
    """The DataBlock's own <Data>, or the active revision's when revision control is on."""
    data = db.find("Data")
    if data is None:
        for rev in db.findall("Revisions/Revision"):   # its own revisions, not its reports
            if rev.findtext("Active"):
                data = rev.find("Data")
    return ET.fromstring(data.text)          # second parse: the payload is a document of its own


def walk(node, path=()):
    for child in node.findall("Children/*") + node.findall("Folder") + node.findall("DataBlock"):
        name = child.get("Name")
        if child.tag == "Folder":
            yield from walk(child, path + (name,))
        elif child.tag == "DataBlock":
            yield path, child


root = ET.parse(sys.argv[1]).getroot()        # first parse: the envelope
print("exported:", root.findtext("Information/Date"))
for path, db in walk(root):
    sql = definition(db).findtext(".//Sql") or ""
    grants = db.findall("Securities/Security")
    reports = [(r.get("Name"), r.findtext("Type")) for r in db.findall("Children/Report")]
    print(" > ".join(path + (db.get("Name"),)))
    print("   connection:", db.findtext("Connection"), "| own grants:", len(grants),
          "| last run:", db.findtext("LastRunDate"))
    print("   SQL:", sql.strip().splitlines()[0] if sql.strip() else "(none)")
    for name, kind in reports:
        print("   report:", kind, name)
```

Two parses do all the unescaping. The first turns `&amp;lt;` into `&lt;` and `&#xD;` into a carriage return; the second turns `&lt;` into `<`. You never decode entities by hand, and you should not: a hand-written replace that runs in the wrong order turns `&amp;lt;` into `&lt;` and stops.

Run it on your own export and one line will surprise you: `SQL: (none)`. In the export we measured, about one DataBlock in six has no SQL text at all. Most of them were built in the visual query designer, where Argos stores the model (tables, joins, conditions) instead of the statement; the rest are dashboards made only of hidden queries. [[K2_datablock_payload]] covers both kinds.

## Where intuition fails

**"Search the file for the SQL I wrote."** Search for `a < b` and you find nothing. On disk it is `a &amp;lt; b`. Line breaks differ too: the envelope's own lines end in a real CRLF, while inside a payload a line break is usually `&#xD;` followed by a plain line feed, or a bare line feed, depending on how the object was last saved. Search the decoded text, or search for the escaped spelling on purpose.

{{figure:escaping}}

**"Two exports differ, so something changed."** Not necessarily. Saving a DataBlock in the designer can rewrite how its payload stores line endings and add a block of default properties to every drop-down and multi-column list, so the same DataBlock can grow by kilobytes with no change in behaviour. Compare by meaning: the decoded SQL, the controls, the reports, the grants. Use bytes only to explain what is left.

**"The dates are timestamps."** They are text: a local clock time with a UTC offset, like `Mon, 17 Feb 2025 12:05:05 -0600`. We exported the same unchanged DataBlocks in October and again in November: on their creation, modification and last-run dates the clock times matched, but the October file said `-0500` and the November file said `-0600`. The offset is the one in force on the day of the export, not on the day of the change. Compare the clock text of those dates; converting both to UTC invents a one-hour change across every daylight-saving boundary. Do not stretch the rule further: one other pair of dates in the same objects moved its clock time by an hour as well, so treat any date as approximate across a daylight-saving change.

**"A name identifies a DataBlock."** Only together with its folder path. Archive folders keep copies with the same name, and so do personal folders. Inside one export, report `Guid`s are unique, but do not use them across environments: when an import replaces a DataBlock, its reports come back with new Guids.

**"The export is a backup of the report's permissions."** It is a backup of the grants written on the objects inside it, by name. A single-DataBlock export carries no folder grants at all. And an import that replaces a DataBlock keeps only the grants in the file: a grant (or a Deny) that someone added on the live object is gone after the import, and the folder's grants take over. [[K5_what_travels]] works through what that means in practice.

**"It is safe to share."** Look before you post one in a forum or send it to a vendor. `Author` and `ModifiedBy` carry logons; `Securities` carry group and user names; descriptions and SQL comments carry whatever people typed. Strip or replace those first.

**How we know.** Measured on Argos 6.13 (one installation, exports of Development and Production): the envelope shape, element order and every share above. Observed, cause not known: the offset change between two exports, and new report Guids after a replacing import. To check on your own file: the first line is `<ArgosObjects>`; count `&#xD;` against real line breaks; search `&amp;lt;`; count `<Security ` and read its `Class` and `Name`; run the reader above and count the `SQL: (none)` lines.

## The one-sentence takeaway

An `.argosexport` is an envelope of plain XML around a second XML document per object, so read it with two parses, compare it by meaning and not by bytes, and remember that it carries permissions only by name and only for the objects inside it.

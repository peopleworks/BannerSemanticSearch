---
slug: K5_what_travels
track: K
track_name: "Argos inside and out"
title: "What Travels on Import, and What Does Not"
title_es: "Qué viaja en un import y qué no"
difficulty: 2
tags: [argos, import, export, security, connection, guid, revisions, deployment]
related: [K1_argosexport_opened, K6_access_algorithm, K7_running_from_outside, K2_datablock_payload, D4_shared_datablocks]
hook_en: "Importing an .argosexport over a live DataBlock feels like copying a file. It is closer to replacing a piece of furniture in an occupied room: what came in the truck arrives, and whatever people had stuck on the old piece since you took its measurements is gone. Including, once, a Deny that was the only thing keeping someone out."
hook_es: "Importar un .argosexport sobre un DataBlock vivo se siente como copiar un archivo. Se parece más a cambiar un mueble en un cuarto ocupado: llega lo que venía en el camión, y lo que la gente le había pegado al mueble viejo desde que le tomaste las medidas se pierde. Incluida, una vez, una negación que era lo único que mantenía fuera a alguien."
takeaway_en: "An import brings exactly what the file carries, by name, and replaces what was there: so build the file from a same-day export of the target, change only what you mean to change, and prove the result with a fresh export, because grants added since, run history, Guids and the active revision do not come with it."
takeaway_es: "Un import trae exactamente lo que lleva el archivo, por nombre, y reemplaza lo que había: arma el archivo desde un export del mismo día del destino, cambia solo lo que quieres cambiar y prueba el resultado con un export nuevo, porque los permisos agregados después, el historial de corridas, los Guid y la revisión activa no vienen con él."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The new piece arrives exactly as it was packed; the notes stuck on the old one leave with it."
    scene: >-
      A bright office room seen from the doorway in soft morning light. Two
      movers' hands (no faces, only gloved hands and forearms) carry an old
      wooden filing cabinet out on the left; small coral and amber sticky notes
      are still stuck to its side. On the right, an identical new filing cabinet
      is being set down in the same spot, clean, wrapped in a strip of
      transparent film, with a single small luggage tag tied to its handle.
      The room's door has its own lock and key, untouched, in the foreground.
      No readable text, no logos. Painterly, warm cream tones, deep navy
      shadows, one coral accent and one amber accent.
  - id: travels
    kind: svg
    beat: "what it really is"
    builder: k5_travels
    caption: "What comes with the file, what stays behind, and what Argos changes on the way in."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

Importing an `.argosexport` over a live DataBlock feels like copying a file over another. It is not. The import replaces the object on the server with the object in the file, and the object in the file knows only what it knew on the day it was exported.

We learned this the slow way, moving dozens of converted DataBlocks between Development and Production. Grants vanished, a connection pointed at the test database, a copy named `(2)` appeared beside the original, and once a Deny that someone had added on the live DataBlock disappeared with the import, and a person who should not have had access had it for about an hour. None of it raised an error. This article lists what travels, what stays behind, what Argos changes on the way in, and the routine that catches all of it.

## The everyday analogy

You replace a filing cabinet in a busy office. You measured the old one last month, ordered an identical one, and the movers swap them. The new cabinet arrives exactly as it was packed. The sticky notes people put on the old one since last month (call before opening, drawer 3 is for Finance only) leave with the old one. The room's own door lock does not move at all: it belongs to the room, not to the cabinet. And the building's inventory gives the new cabinet a new tag number, so the maintenance log of the old one no longer points at anything.

{{figure:hero}}

An import is that swap. The DataBlock in the file is the cabinet as packed on the day of the export. Grants added on the live object since are the sticky notes. Folder permissions are the door lock. The new MAPS id is the new inventory tag.

## What it really is

Everything below was observed in our own imports with Argos 6.13 (Development and Production, dozens of DataBlocks across several waves), and checked with a fresh export after each one.

**What travels with the file.** Everything inside the DataBlock element ([[K1_argosexport_opened]]): the query and the form, the reports and their layouts, descriptions, revisions, and two things that matter more than they look:

- **The connection, by name.** `<Connection>` holds a name, not an address. A DataBlock rebuilt in Development and brought to Production kept its Development connection, which pointed at the test database, and Production users ran it on test data until somebody noticed. The import dialog can override the connection: files that carried the test connection came in on the production one where it was chosen in the dialog, and kept the test one where it was not.
- **Its own grants, by name.** `<Securities>` on the DataBlock and on each report travel as `Group` or `User` plus a name. They are resolved on the server that imports them.

**What stays behind.**

- **Folder grants.** A single-DataBlock export has no `<Folder>` element at all, so the permissions that most people actually get their access through never travel with it. They stay with the folder on the target, which is usually what you want.
- **Grants added on the live object after your copy.** On replace, the DataBlock keeps only the grants in the file. In our estate, replacing two DataBlocks this way removed the access of ten people who had been granted it on the live object; replacing another removed a group of eight people. The dangerous case is the opposite one: a **Deny** that lived only on the live object. When it disappears, the folder's Allow takes over and access is granted, silently ([[K6_access_algorithm]] explains why the next grant up wins).
- **The API id.** A report that an outside system calls by its server-side id (not by path) carries that id only on the server; it is not in the file. We have not measured whether an import over the object keeps it, so we do not replace those by import.

**What Argos changes on the way in.**

- **Report Guids.** Every DataBlock that an import replaced came back with new Guids on its reports. In our latest import, five replaced DataBlocks kept their creation and last-run dates, took the import time as their modification date, and all twelve of their reports came back with new Guids. A Production and a Development copy of the same DataBlock shared no Guids at all in our measurement (0 of about 1,800). Match objects by folder path and name, never by Guid.
- **MAPS ids, and with them the run history.** Five DataBlocks imported over Production came back with new MAPS ids at the same paths. Anything keyed on the id (audit history, "last run", usage counts) starts again from zero for them. Join usage on path and name.
- **Sometimes a copy instead of a replace.** In one wave, 2 of 52 DataBlocks did not replace the original: Argos created a sibling named `<name> (2)` and left the original untouched. Nothing in the file explained it. A fresh export shows it as a second name with ` (2)` at the end.
- **Sometimes a new object.** A replaced DataBlock can come back with a creation date equal to the import time instead of keeping its original one.
- **Revision control is not imported, it is chosen.** For a DataBlock with revision control, an import cannot make your version the active one. Saving in the designer adds a revision that is not active; someone sets it active by hand, and only then does the DataBlock run the new SQL.

{{figure:travels}}

## See it: the diagram

Three columns. On the left, what is inside the DataBlock element and therefore arrives exactly as packed. In the middle, what belongs to the target and is not in the file: folder grants, grants added on the live object, API ids. On the right, what Argos assigns on arrival: new Guids, new MAPS ids, now and then a `(2)` copy, and the active revision, which stays where it was until someone moves it.

## Show me the code

After every import, take a fresh export of the target and compare each DataBlock you sent with what is there now: SQL, connection, own grants, report names, and any `(n)` copy beside it.

```python
import re
import sys
import xml.etree.ElementTree as ET


def datablocks(path):
    """(folder path, name) -> DataBlock element, for every DataBlock in an export."""
    out = {}

    def walk(node, trail):
        for child in node.findall("Children/*") + node.findall("Folder") + node.findall("DataBlock"):
            if child.tag == "Folder":
                walk(child, trail + (child.get("Name"),))
            elif child.tag == "DataBlock":
                out[(" > ".join(trail), child.get("Name"))] = child
    walk(ET.parse(path).getroot(), ())
    return out


def facts(db):
    data = db.find("Data")
    if data is None:
        data = next(r.find("Data") for r in db.findall("Revisions/Revision") if r.findtext("Active"))
    sql = ET.fromstring(data.text).findtext("query/Sql") or ""
    return {
        "sql": re.sub(r"\s+", " ", sql).strip(),
        "connection": db.findtext("Connection"),
        "own grants": sorted(tuple(sorted(s.attrib.items())) for s in db.findall("Securities/Security")),
        "reports": sorted(r.get("Name") for r in db.findall("Children/Report")),
    }


sent, now = datablocks(sys.argv[1]), datablocks(sys.argv[2])     # the import file, a fresh export after import
for (folder, name), db in sent.items():
    hits = {k: v for k, v in now.items() if k[1] == name and (not folder or k[0].endswith(folder))}
    copies = [k for k in now if re.fullmatch(re.escape(name) + r" \(\d+\)", k[1])]
    if len(hits) != 1:
        print(f"{name}: found {len(hits)} times after the import")
        continue
    a, b = facts(db), facts(next(iter(hits.values())))
    diff = [k for k in a if a[k] != b[k]]
    print(f"{name}: {'as sent' if not diff else 'DIFFERS in ' + ', '.join(diff)}"
          + (f"; also a copy named {copies[0][1]!r}" if copies else ""))
```

Run it with the import file and the fresh export. Every line should say `as sent`. A `DIFFERS in sql` means the import did not replace the DataBlock; `own grants` means the server resolved or dropped a grant; a `(2)` copy means you now have two DataBlocks, and users may be running the old one. For DataBlocks with revision control, also check which revision carries `<Active>Yes</Active>`.

## Where intuition fails

**"Export from Development, import into Production."** That carries Development's connection and Development's grants into Production, and removes every grant that was set on the Production object. Build the Production file from a same-day export of *Production*, change only what you mean to change (the SQL, usually), and keep everything else byte for byte. That is how we moved dozens of DataBlocks without losing a grant.

**"I tested it in Development, so I import the tested copy."** The tested copy carries Development's security, not Production's. That is exactly how the Deny in the hook was lost: the file imported was the tested Development copy, not the file prepared from Production.

**"The import would tell me if something was lost."** It never did. Grants, connections, Guids and ids change without a message. Only a fresh export, compared object by object, shows it.

**"A same-name DataBlock in the export is the one I imported."** Check for `(2)`. If Argos created a sibling, the original, untouched, is still the one the folder's users open.

**"The import kept its history."** If the MAPS id changed, the run history starts over. A DataBlock imported last week looks unused in every report built on the audit, unless the report joins on path and name.

**"An export from last month is a fine starting point."** Rebuild from a same-day export. A month is long enough for someone to add a grant on the live object, and the file would remove it.

**How we know.** Observed in our own Argos 6.13 imports and confirmed each time with a fresh export: the connection by name and the dialog override, grants by name, the grants lost on replace (including the Deny), new report Guids, new MAPS ids, the `(2)` copies (cause unknown), the new creation date, revision control. Measured: no folder element in a single-object export; 0 shared Guids between a Production and a Development copy. Not measured: whether an import over a report keeps its server-side API id. To check on your own server: export one test DataBlock, add a grant to the live one, import the file over it, export again and run the script above.

## The one-sentence takeaway

An import brings exactly what the file carries, by name, and replaces what was there: so build the file from a same-day export of the target, change only what you mean to change, and prove the result with a fresh export, because grants added since, run history, Guids and the active revision do not come with it.

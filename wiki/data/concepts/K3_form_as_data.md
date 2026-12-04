---
slug: K3_form_as_data
track: K
track_name: "Argos inside and out"
title: "The Parameter Form Is Data: Controls, Variables, and the Rules Argos Never Checks"
title_es: "El formulario de parámetros es datos: controles, variables y las reglas que Argos nunca revisa"
difficulty: 2
tags: [argos, form, controls, variables, enabled, dataaware, drop-down, geometry]
related: [K1_argosexport_opened, K2_datablock_payload, D1_argos_parameters, D2_argos_assembles, K8_round_trip]
hook_en: "The parameter form looks like a screen. In the file it is a list of controls in alphabetical-order properties, and exactly one of those properties ties a control to the SQL: its VariableName. Everything else is captions, pixels and a few rules that fail without a word, which is why about one DataBlock in thirteen in the export we measured has an input box that nothing reads."
hook_es: "El formulario de parámetros parece una pantalla. En el archivo es una lista de controles con sus propiedades en orden alfabético, y exactamente una de esas propiedades une un control con el SQL: su VariableName. Todo lo demás son textos, píxeles y unas reglas que fallan sin avisar; por eso cerca de uno de cada trece DataBlocks del export que medimos tiene una caja de entrada que nada lee."
takeaway_en: "On an Argos form only the VariableName reaches the SQL, so keep names stable, check both directions (every input read, every bind fed), write rules that can be true and never need a NOT, and size captions with the font Argos uses."
takeaway_es: "En un formulario de Argos solo el VariableName llega al SQL: mantén estables los nombres, revisa en las dos direcciones (cada entrada leída, cada bind alimentado), escribe reglas que puedan ser verdaderas sin necesitar un NOT y mide los textos con la fuente que usa Argos."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The office that processes the form reads the box numbers, not the printed captions."
    scene: >-
      A clerk's desk in soft morning light, seen from above. A printed paper form
      lies in the center: a grid of boxes, each with a small printed number in its
      corner and a caption line beside it (captions are abstract marks, not
      readable words). Some boxes are filled by hand. Next to the form, an
      in-tray holds a stack of index cards, each card marked only with one of the
      same small box numbers; a coral thread runs from three of the boxes on the
      form to their matching cards. One box on the form is filled in but has no
      thread and no card, marked with a small amber sticky dot. A pen and a
      rubber stamp to the side. No people, no readable text, no logos. Painterly,
      warm cream tones, deep navy shadows, one coral accent, one amber accent.
  - id: form_map
    kind: svg
    beat: "what it really is"
    builder: k3_form_map
    caption: "What the user sees and what the file stores: captions, positions and fonts are only for the screen; the VariableName is the one property the SQL reads."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

The parameter form is the part of a DataBlock everybody sees and nobody reads in the file. It looks like a screen: a title, a few captions, an input box or two, a check box, a list of terms.

In the payload ([[K2_datablock_payload]]) it is a list of controls, each a small block of properties written in alphabetical order. Exactly one of those properties connects a control to the SQL: its `VariableName`. Everything else is captions, pixels, colors and a few rules that fail without a word. That is how, in the export we measured, about one DataBlock in thirteen came to have an input on its form that nothing reads: the user types a value, and the value goes nowhere.

## The everyday analogy

Think of a paper form at a government office. Every box has a small printed number in its corner and a caption next to it. The clerk who processes the form never reads the captions. They read box 7 and type its content into field 7 of their system.

{{figure:hero}}

So you can reprint the form with new captions, move the boxes, make one bigger, even replace a blank line with a list of tick boxes, and processing does not change, as long as box 7 is still box 7. Renumber box 7 and nothing complains: the clerk simply finds box 7 empty. And a box that no field in the system reads can stay on the form for years, filled in faithfully by everyone, read by no one.

An Argos form is that paper. The `VariableName` is the box number; the SQL is the clerk.

## What it really is

Measured on one Argos 6.13 Development export (about 1,200 DataBlocks); the control examples come from the invented *Section Seats by Term* DataBlock used across this track, plus one real term list built on the standard `STVTERM` table.

**The form.** `Forms` holds one `Form` per form, and 99% of DataBlocks have exactly one, named `Main`. A form carries a `Font`, `DpiX` and `DpiY` (96 and 96 in every form we measured), its `controls`, a `Color` and a `Tab`. Positions and sizes are pixels at 96 dots per inch.

**Most of a form is decoration.** Of all controls in the export, 70% are `Label`s, and `Image`, `Shape` and `Panel` add another 16%. The controls that take input are about 14%: `Edit` (7%), `MultiColumn` (2.3%), `DateEdit` (1.4%), `DropDown` and `CheckBox` (1.2% each), `ListBox` (0.8%), and a few `Memo`s and `Button`s.

**A control is a small block of alphabetical properties.** The term box of the specimen, decoded:

```xml
<control Type="Edit">
  <Color>clWindow</Color>
  <DataAware>No</DataAware>
  <Font Bold="No" Color="clWindowText" Italics="No" Name="Tahoma" Size="10" Underline="No"/>
  <Height>24</Height>
  <Left>196</Left>
  <MaxLength>0</MaxLength>
  <MultiEntry>No</MultiEntry>
  <ParentColor>No</ParentColor>
  <ParentFont>No</ParentFont>
  <ReadOnly>No</ReadOnly>
  <Required>Yes</Required>
  <Top>168</Top>
  <VariableName>main_EB_term_code</VariableName>
  <Width>129</Width>
</control>
```

The SQL says `:main_EB_term_code`; the control says `<VariableName>main_EB_term_code</VariableName>`. That spelling is the entire connection. The name follows the convention Evisions teaches in its courses, `<form>_<TYPE>_<name>`: `EB` for an edit box, `DD` drop-down, `MC` multi-column list, `LB` list box, `DT` date, `CB` check box ([[D1_argos_parameters]]).

**A check box carries its two values.** `CheckedValue` and `UnCheckedValue` say what reaches the SQL. In our export: `Y`/`N` in 56% of check boxes, `1` with no unchecked value in 39%, `1`/`0` in 4%. When the unchecked value is missing, decide in the SQL what an unchecked box means, for example `NVL(:main_CB_open_only, '0') = '0'`.

**A SQL-fed list is a query inside the form.** A real term list, decoded once:

```xml
<control Type="DropDown">
  <AutoSelect>No</AutoSelect>
  <Choices>&lt;Data&gt;&lt;Lines&gt;SELECT STVTERM_CODE as "TermCode",
       stvterm_code || ' - ' || STVTERM_DESC as "TermDescription"
FROM   STVTERM
where  stvterm_system_req_ind is null
ORDER BY STVTERM_CODE DESC&lt;/Lines&gt;&lt;Query&gt;&lt;ADOOptions/&gt;&lt;/Query&gt;&lt;/Data&gt;</Choices>
  <ChooseField>TermCode</ChooseField>
  <Columns>"TermCode,,,String,0","TermDescription,,,String,0"</Columns>
  <FreeType>No</FreeType>
  <ShowField>TermDescription</ShowField>
  <SqlEntries>Yes</SqlEntries>
  <VariableName>TermDropDown</VariableName>
  <!-- Description, Height, Left, ParentFont, Required, Top and Width omitted here -->
</control>
```

`SqlEntries=Yes` says the choices come from a query; `ShowField` is what the user reads, `ChooseField` is what lands in the variable. Most lists are SQL-fed (71% of multi-column lists, 68% of list boxes, 47% of drop-downs). `FreeType` decides whether the user may type a value that is not in the list: 2 drop-downs out of 291 allow it.

**A label can be a binding.** A label whose `Text` is a macro, like `$DataBlock.Name`, shows the DataBlock's name only when it carries `<DataAware>Yes</DataAware>`. All 1,180 macro labels in our export do; 99% of ordinary captions say `No`.

**Rules are references, never expressions.** `Enabled` and `Visible` are written only when they are not the default, and then they hold either `No` or a reference: the name of another control (a check box), or `Variable.COLUMN` from a hidden variable ([[K2_datablock_payload]]). They are rare: in our export, 9 `Enabled` and 38 `Visible` in total, most of them references.

{{figure:form_map}}

## See it: the diagram

On the left, what the user sees: a caption, a box, a check box, a list. On the right, what the file keeps for each one. Captions are `Label` controls of their own, tied to their box by nothing but position. The box's pixels, font and colors are for the screen. One line crosses to the SQL: the `VariableName`. That is why you can redesign a form freely and why a single changed letter in a name breaks it.

## Show me the code

The check Argos never runs: every input that nothing reads, and every bind that nothing feeds. It reads the main query, the list queries, the hidden queries, the designer model's conditions, the `Enabled` and `Visible` rules, and every report (CSV filters as text, banded layouts decoded from base64).

```python
import base64
import re
import sys
import xml.etree.ElementTree as ET

INPUTS = {"Edit", "DateEdit", "DropDown", "ListBox", "MultiColumn", "CheckBox", "Memo", "RadioGroup"}


def code_only(sql):
    """Drop comments and string literals, so ':x' inside them is not counted as a bind."""
    sql = re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def flat(dfm):
    """Join Delphi string continuations ('...' + newline '...') and #39 quotes, so a split name is found."""
    return re.sub(r"'\s*\+\s*\r?\n\s*'", "", dfm).replace("#39", "'")


def report_text(db):
    """What the reports can read: CSV filters as text, banded layouts decoded from base64."""
    out = []
    for r in db.findall("Children/Report"):
        data = r.findtext("Data") or ""
        out.append(data)
        for b64 in re.findall(r"<Banded>\s*<Data>([A-Za-z0-9+/=\s]+)</Data>", data):
            out.append(flat(base64.b64decode(re.sub(r"\s", "", b64)).decode("latin-1")))
    return "\n".join(out).lower()


def shows_results(c):
    """A SQL-fed multi-column list whose own query reads other inputs is a result grid, not a filter."""
    own = re.findall(r"(?<![:\w]):(\w+)", code_only(c.findtext("Choices") or ""))
    return c.get("Type") == "MultiColumn" and c.findtext("SqlEntries") == "Yes" and bool(own)


root = ET.parse(sys.argv[1]).getroot()
for db in root.iter("DataBlock"):
    data = db.find("Data")
    if data is None:
        continue
    p = ET.fromstring(data.text)
    query = p.find("query")
    queries = [p.findtext("query/Sql") or "",
               " ".join(v for e in query.iter() for v in e.attrib.values())]       # a designer model binds in its conditions
    queries += [c.findtext("Choices") or "" for c in p.iter("control")]          # list queries can bind too
    queries += [q.get("Sql") or "" for q in p.iter("parameter_query")]
    binds = {b.lower() for t in queries for b in re.findall(r"(?<![:\w]):(\w+)", code_only(t))}
    rules = " ".join((c.findtext("Enabled") or "") + " " + (c.findtext("Visible") or "") for c in p.iter("control")).lower()
    reports = report_text(db)
    feeders = {(c.findtext("VariableName") or "").lower() for c in p.iter("control")}
    feeders |= {(q.get("VariableName") or "").lower() for q in p.iter("parameter_query")}
    inputs = {c.findtext("VariableName").lower(): c.get("Type") for c in p.iter("control")
              if c.get("Type") in INPUTS and c.findtext("VariableName")
              and c.findtext("ReadOnly") != "Yes" and not shows_results(c)}
    unread = sorted(v for v in inputs if v not in binds and v not in rules and v not in reports)
    unfed = sorted(b for b in binds if b not in feeders and b.split(".")[0] not in feeders)
    if unread or unfed:
        print(db.get("Name"))
        for v in unread:
            print("   input that no query, report or rule reads:", v, f"({inputs[v]})")
        for b in unfed:
            print("   bind that nothing on the form feeds:", b)
```

On the export we measured it flagged inputs that nothing reads in about 8% of DataBlocks (one in thirteen), and 6 binds that nothing on the form feeds. It sets aside two look-alikes on purpose: read-only boxes, and result grids (multi-column lists whose own query reads the other inputs: they display, they do not filter); counting those, the share would be about twice as high, and wrong. In most of what is left, the name appears nowhere in the DataBlock except in its own `VariableName`. Each one is a question for the report's owner: was this box supposed to filter something?

## Where intuition fails

**"Argos would warn me if a box and the SQL did not match."** It does not, in either direction. Nothing in the file links a control to a bind except the spelling, and nothing checks the spelling. Rename a variable to make it tidier and the SQL keeps asking for the old name. Leave a control behind after a rewrite and users keep filling it in. The script above is the safety net.

**"I can grey out the list when 'All' is checked."** You cannot, not directly. `Enabled` holds a reference and is true when the referenced value is true; there is no NOT. A box captioned "All terms", checked by default, is true exactly when the list should be dead, so it can never disable it. Invert the caption instead of the logic: ship an unchecked box captioned "Limit to the selected terms" and enable the list on it. Same behaviour, same default, and the rule runs with the grain of the product. Do not swap the box's checked and unchecked values to fake a NOT: the screen would look right and the SQL would receive the opposite of what the caption says.

**"The label shows `$DataBlock.Name`, so the macro is broken."** The label is missing `DataAware=Yes`. With `No`, Argos paints the characters literally. The designer even refuses to let you edit the text of a label while Data Aware is on, because the text is no longer text.

**"The caption fits, the file says its width is 111."** Only for the caption that was there at the last save. Labels have `AutoSize=Yes` in 86% of cases, and the stored `Width` describes the old text; change the `Text` in a file and the number does not move, so nothing tells you the new caption now runs into the box beside it. Measure it with the font Argos uses: forms are Tahoma at 96 DPI, and a label at `Size=12` measures at 16 pixels (Argos stores 111 for "Enter Select ID:", and Tahoma at 16 px measures exactly 111).

**"A long paste is read in full."** Not in a Memo. In the Web Viewer (Argos 6.13), a pasted text longer than 32,768 characters wraps around: only its length modulo 32,768 reaches the SQL, with no message. 4,000 values of 11 characters (43,998 characters) came back as 1,021. `MaxLength` on the Memo stops the box from taking more, and the box then shows a live counter such as `29000/29000`, but size it for the Web Viewer: the box counts a line break as one character, while the text reaches the DataBlock with two. With 9-character values, `MaxLength = 29000` took 2,900 values and the report read all 2,900; `31900` took 3,190, sent 35,090 characters, wrapped, and the report read 212. In the designer's test window the same `31900` read 2,900, because there the box counts both characters: test in the Web Viewer. Keep a count of the values read in the output, so a cut is visible.

**"A list's SQL is escaped twice, like the main query."** Three times. The list query sits in `Choices` as a small document of its own (`<Data><Lines>...`), inside the payload, inside the envelope. A `<>` in a list query is `&amp;amp;lt;&amp;amp;gt;` on disk. Parse three times, or let a parser do it.

**"Saving the form changed nothing, so the file did not change."** A save in the designer can add a default `PromptChoice` block to every drop-down and multi-column list, and rewrite line endings ([[K1_argosexport_opened]]). Compare by meaning.

**How we know.** Measured in the Web Viewer and the designer of Argos 6.13 with invented values (2026-11-17, after an Evisions engineer suggested `MaxLength` in the CO-OP community): the Memo wrap and both `MaxLength` results. Measured on one Argos 6.13 Development export (about 1,200 DataBlocks): the control census, the alphabetical properties, the check box pairs, the share of SQL-fed lists, `FreeType`, the 1,180 macro labels with `DataAware=Yes`, the `Enabled` and `Visible` counts, `AutoSize`, 96 DPI, the triple escaping of list queries, and the results of the script above. Measured in an earlier pass and confirmed in the designer: the literal macro text when `DataAware=No`, and the Tahoma calibration (111 pixels). Inferred from the property's shape and confirmed by every example we have: `Enabled` has no negation. To check on your own export: run the script and read its first ten lines with the report owners.

## The one-sentence takeaway

On an Argos form only the `VariableName` reaches the SQL, so keep names stable, check both directions (every input read, every bind fed), write rules that can be true and never need a NOT, and size captions with the font Argos uses.

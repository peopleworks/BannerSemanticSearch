---
slug: K4_reports_inside
track: K
track_name: "Argos inside and out"
title: "Reports Inside the File: CSV Filters, and the Delphi Form Hidden in Every Banded Report"
title_es: "Los reportes dentro del archivo: filtros CSV y el formulario Delphi escondido en cada reporte Banded"
difficulty: 3
tags: [argos, report, csv, banded, delphi, quickreport, layout, setfontcolor, geometry]
related: [K1_argosexport_opened, K2_datablock_payload, K3_form_as_data, D4_shared_datablocks, K8_round_trip]
hook_en: "A CSV report is a short list of fields, sometimes with a filter that quietly drops rows the DataBlock returned. A Banded report is something else entirely: a base64 string that decodes to a Delphi form, with bands, components, measurements in two units, and expressions that name columns and components as plain text. Nothing checks those names, and one missing property prints the word True under every row."
hook_es: "Un reporte CSV es una lista corta de campos, a veces con un filtro que descarta en silencio filas que el DataBlock devolvió. Un reporte Banded es otra cosa: una cadena base64 que se decodifica en un formulario Delphi, con bandas, componentes, medidas en dos unidades y expresiones que nombran columnas y componentes como texto. Nadie revisa esos nombres, y una propiedad que falta imprime la palabra True debajo de cada fila."
takeaway_en: "A CSV report can filter rows on its own, and a Banded report is a Delphi form that binds columns and components by name as text, so decode it before you trust it, search it before you rename a column, and mark every color rule CanPrint = False."
takeaway_es: "Un reporte CSV puede filtrar filas por su cuenta, y un reporte Banded es un formulario Delphi que liga columnas y componentes por nombre como texto: decodifícalo antes de confiar en él, búscalo antes de renombrar una columna y marca cada regla de color con CanPrint = False."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "A printer's composing stick: every line of type set by hand, each piece named and placed, the page assembled from rows."
    scene: >-
      A letterpress print shop bench in soft morning light. In the foreground, a
      wooden type case with small compartments, and a composing stick holding a
      few rows of metal type (the letters are tiny abstract shapes, not readable).
      Beside it, a printed proof sheet on cream paper shows a neat table of rows
      separated by thin rules, a bold heading row, and a small group heading
      above each block of rows; one number in the table is printed in coral
      while the rest are dark navy. A small amber sticky note is stuck on the
      edge of the proof. An ink roller rests on the bench. No people, no
      readable text, no logos. Painterly, warm cream tones, deep navy shadows,
      one coral accent, one amber accent.
  - id: banded
    kind: svg
    beat: "what it really is"
    builder: k4_banded
    caption: "A Banded report: base64 that decodes to a Delphi form of bands and components, bound to the query three ways, all by name."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

Every DataBlock in an export carries its reports as children ([[K1_argosexport_opened]]). In the export we measured, 58% are Banded, 30% CSV, 10% Crosstab, and the rest Extract and QuickView. They look like two kinds of the same thing. Inside the file they could hardly be more different.

A CSV report is a short list of fields, and sometimes a filter that drops rows the DataBlock returned, which is why a report can show fewer rows than its own SQL. A Banded report is a string of base64 that decodes to a Delphi form: bands, components, measurements written twice in two units, and expressions that name columns and components as plain text. Nothing checks those names. And one missing property, as we found while building the example for this article, prints the word `True` under every row of the page.

## The everyday analogy

Before computers, a print shop set each page by hand. The compositor picked metal type from a case, set it line by line in a composing stick, and locked the lines into a frame: a heading row, a block of rows for each group, a total at the bottom. Each piece had a place and a size; a wrong measurement meant a line that ran off the page.

{{figure:hero}}

A CSV report is a typed list: these columns, in this order, maybe only these rows. A Banded report is the composed page. Every heading, every field and every total is a piece placed at a measured position in a band, and every piece that prints data says which column it wants by name, the way a compositor would read a label on the type case.

## What it really is

Measured on one Argos 6.13 Development export (about 1,800 reports, 1,060 of them Banded). The snippets come from the invented *Section Seats by Term* DataBlock used across this track, built for this article and exported by Argos: a CSV report with a filter and a sort, and a Banded report with a group by subject, a total and a color rule.

**A CSV report is a field list, a filter and a sort.** Its `<Data>`, decoded once:

```xml
<CSV IncludeByteOrderMark="No" LastLineBlank="No" SaveHeader="Yes" SkipDuplicateLines="No">
 <Fields>
  <Field ColumnName="Term" Field="TERM"/>
  <Field ColumnName="Subject" Field="SUBJECT"/>
  <Field ColumnName="Open Seats" Field="SEATS_OPEN"/>
 </Fields>
 <Filter Active="Yes">
  <Text>SEATS_OPEN &gt; 0</Text>
 </Filter>
 <Sort Active="Yes">
  <Field Name="SUBJECT" Direction="Ascending"/>
 </Sort>
</CSV>
```

(Five of the eight fields omitted.) The filter is SQL over the DataBlock's output columns. Argos places it where the query carries its `--$newfilter` or `--$addfilter` marker ([[K2_datablock_payload]]), which is why the DataBlock behind this report wraps its query as `SELECT data.* FROM ( ... ) data` and puts `--$newfilter` after it: the filter can then use output names like `SEATS_OPEN`. In our export, 8% of CSV reports carry a filter and 3% a sort. That is how several CSV reports on one DataBlock can each deliver different rows from one query ([[D4_shared_datablocks]]).

**The force-to-text idiom.** 70% of CSV reports in our export have at least one field like this:

```xml
<Field ColumnName="Course" Type="Equation" Equation="'=&quot;' + {COURSE} + '&quot;'"/>
```

It writes `="101"` into the file, an Excel formula that returns text, so a code that looks like a number stays text: it keeps any leading zeros and still matches a text key in a lookup. Variants wrap the column in `FormatDate(...)` first.

**A Banded report is a Delphi form in base64.** Its `<Data>` holds `<Banded><Data>` and a single base64 string. Decoded, it is the text form of a Delphi form (a DFM) for the QuickReport engine, with Windows line ends. Nearly all of the 1,060 layouts in our export start the same way (a handful name the second object `RuntimeDatamodule1`):

```text
object Header: TComponentFileHeader
  ReportTitle = 'Argos Report'
  UserData = {}
end
object RuntimeDatamodule: TRuntimeDatamodule
  ...
end
object QuickReport: TDesignQuickReport
  ...
```

Inside `QuickReport` sit the bands, each with its components. Our example's tree, as Argos wrote it:

```text
QuickReport            TDesignQuickReport
  Detailband           TQRDesignBand       BandType = rbDetail
    QRDBText1..4       TQRDesignDBText     DataField = 'TERM' ... 'SEATS_OPEN'
  Pageheader           TQRDesignBand       BandType = rbPageHeader
  Columnheader         TQRDesignBand       BandType = rbColumnHeader
    QRLabel1..4        TQRDesignLabel      Caption = 'TERM' ... 'SEATS OPEN'
  Group_Header_Subject TQRDesignGroup      Expression = 'ArgosData.SUBJECT'
    Expression1        TQRDesignExpr       Expression = 'ArgosData.SUBJECT'
  Group_Footer_Subject TQRDesignBand       BandType = rbGroupFooter
    Expression2        TQRDesignExpr       Expression = 'Sum(ArgosData.SEATS_OPEN)'
  Band2                TQRDesignLoopband   Height = 1
    Expression3        TQRDesignExpr       SETFONTCOLOR(...)
```

**Three ways to bind, all by name.** A component reaches the data in one of three ways, and every one is a name written as text:

- `DataField = 'SEATS_OPEN'` on a `TQRDesignDBText`: print this column.
- `Expression = 'Sum(ArgosData.SEATS_OPEN)'` on a `TQRDesignExpr`: an Argos expression over the data, with functions such as `Sum`, `IF`, `FormatDate` and `GETVARIABLE`.
- `SETFONTCOLOR('QRDBText4', ...)`, an Argos expression function that colors another component, named as a string. Our example's rule, as Argos stored it:

```text
Expression =
  'SETFONTCOLOR('#39'QRDBText4'#39', IF((ArgosData.SEATS_OPEN=0), RGBCOLOR(' +
  '255, 0, 0), RGBCOLOR(0, 0, 0))) '
```

Read it through the Delphi string rules: `#39` is a single quote, and `' +` at the end of a line joins it to the next one. Decoded, it says: color component `QRDBText4` red when `SEATS_OPEN` is 0, black otherwise. Component names are compared without regard to case: in one real layout every rule names its target in capitals and every component is named in lower case, and the colors work.

**Every position is stored twice.** A component carries `Left`, `Top`, `Width` and `Height` in screen units of 1/96 inch, and again `Size.Values`, the same four numbers in the order (Height, Left, Top, Width), in tenths of a millimetre:

```text
object QRDBText4: TQRDesignDBText
  Left = 498
  Top = 0
  Width = 80
  Height = 15
  Size.Values = (
    39.687500000000000000
    1317.625000000000000000
    0.000000000000000000
    211.666666666666700000)
```

15 x 254 / 96 = 39.6875; 498 x 254 / 96 = 1317.625; 80 x 254 / 96 = 211.67. A band stores only (Height, Width). Fonts are given in pixels: `Font.Height = -11` is an 11-pixel font, about 8 points on paper.

{{figure:banded}}

## See it: the diagram

Read the figure from the top: the base64 string becomes a Delphi form, the form holds bands stacked in print order, and the bands hold components. On the right, the three arrows that cross to the query: a field name, an expression, and a component name quoted inside a color rule. All three are plain text. Rename a column in the SQL and every arrow that named it points at nothing, without a message.

## Show me the code

Decode every Banded layout in an export, list the columns each one binds by name (the list you search before renaming a column), and flag the two color-rule mistakes the file allows:

```python
import base64
import re
import sys
import xml.etree.ElementTree as ET


def layout(report):
    """The Delphi form inside a Banded report: base64 (Argos leaves out the '=' padding), CRLF lines."""
    b64 = ET.fromstring(report.findtext("Data")).findtext("Data")
    text = base64.b64decode(b64 + "=" * (-len(b64) % 4)).decode("latin-1").replace("\r\n", "\n")
    return re.sub(r"'\s*\+\s*\n\s*'", "", text).replace("#39", "'")    # join long strings, decode quotes


root = ET.parse(sys.argv[1]).getroot()
for report in root.iter("Report"):
    if report.findtext("Type") != "Banded":
        continue
    dfm = layout(report)
    names = {n.lower() for n in re.findall(r"^\s*object (\w+):", dfm, re.M)}     # Delphi names ignore case
    binds = sorted(set(re.findall(r"DataField = '(\w+)'", dfm)) | set(re.findall(r"ArgosData\.(\w+)", dfm)))
    problems = []
    for m in re.finditer(r"object (\w+): TQRDesignExpr\n(.*?)\n\s*end\n", dfm, re.S):
        target = re.search(r"SETFONTCOLOR\('+(\w+)'", m.group(2), re.I)   # the name sits in doubled quotes
        if not target:
            continue
        if "CanPrint = False" not in m.group(2):
            problems.append(f"{m.group(1)} sets a color but is not marked CanPrint = False: it prints its own result")
        if target.group(1).lower() not in names:
            problems.append(f"{m.group(1)} colors {target.group(1)}, which is not on the layout")
    print(f"{report.get('Name')}: binds {', '.join(binds)}")
    for p in problems:
        print("   ", p)
```

Two details in it are worth knowing even if you never run it. Argos writes the base64 without the `=` padding that standard decoders expect: not one of the 1,060 layouts in our export carries it, so a plain decode fails on most of them. And the color target is case-insensitive, so the check compares names in lower case. On our example it prints the binds and the one mistake we made on purpose; on the 1,060 real layouts of our export it found no problem at all.

## Where intuition fails

**"A color rule only colors."** It also prints. The component that holds `SETFONTCOLOR` is an expression like any other, and it prints its own result unless it is marked `CanPrint = False`. We left that property out of our example, and the PDF showed the word `True` under every row, while the zeros turned red as intended. All 38 color rules in our real export carry `CanPrint = False`. When you add one, add both.

**"An invisible band costs nothing."** The band that holds color rules prints nothing, but its height is still white space under every record. On one real report, growing that band to fit more rules turned three records per page into two: about half again as many pages, for the same content. Our example's loop band is 1 unit tall. Keep it that way, and put new rules beside the old ones.

**"The caption fits on screen, so it fits on paper."** Our column header `SEATS OPEN` printed as `SEATS`: the label has a fixed width of 80 units with `AutoSize = False`, and the caption is wider than that in Tahoma at that size. Nothing warns you. Measure captions with the font the layout uses, as [[K3_form_as_data]] does for forms.

**"The total is the sum of the lines I see."** A DBText with a mask such as `#,##0.00` prints a rounded value; a `Sum(...)` adds the unrounded ones. On one real payroll report, about 4% of the subtotals did not match their own printed lines for that reason. Round in the SQL, once.

**"Adding a column might break the layout."** It cannot: nothing in the layout names it yet. Removing or renaming a column is what breaks it, silently, for every component that names it. Search the decoded layout (the `binds` line above) before you rename.

**"`Invalid starting position (1235) for object` is a random error."** The number is a line in the decoded form, counted from zero at `object QuickReport`. We traced one to the exact line: an empty line left where a component had been deleted. Argos reads the form line by line, and none of the 1,060 layouts it wrote in our export has an empty line between an `end` and the next `object`.

**"The report shows fewer rows than the SQL, so the SQL is wrong."** Look at the report first: a CSV filter drops rows, and a Banded layout whose fields all sit in a group header prints one line per group. Running the SQL alone can never reproduce either.

**How we know.** Measured on one Argos 6.13 Development export (about 1,800 reports, 1,060 Banded): the report type shares, the CSV filter, sort and equation shares, the base64 without padding, the three header objects, the absence of empty lines, and the 38 color rules with `CanPrint = False`. Measured on the example exported for this article: every snippet, the stored geometry and its two units, the 11-pixel font, and, on its printed PDF, the `True` under each row, the red zeros and the cut caption. Observed on real reports: the case-insensitive color target, the page count that grew with a taller non-printing band, the subtotals that did not tie, the `Invalid starting position` line. To check on your own export: run the script above; then open any layout's decoded text and find one `Size.Values`, and multiply its `Height` by 254/96.

## The one-sentence takeaway

A CSV report can filter rows on its own, and a Banded report is a Delphi form that binds columns and components by name as text, so decode it before you trust it, search it before you rename a column, and mark every color rule `CanPrint = False`.

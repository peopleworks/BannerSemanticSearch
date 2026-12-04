---
slug: K9_chart_clicks
track: K
track_name: "Argos inside and out"
title: "Clickable Charts: Tabs, Drill-Down, and the Horizontal Bar That Picks the Wrong Row"
title_es: "Gráficos que se clican: pestañas, drill-down y la barra horizontal que elige la fila equivocada"
difficulty: 2
tags: [argos, chart, chart2, drill-down, tabs, forms, onclick, web-viewer, argos-x]
related: [K3_form_as_data, K2_datablock_payload, D1_argos_parameters, K4_reports_inside, K8_round_trip]
hook_en: "A click on a chart is a parameter like any other: Argos hands the clicked point to your SQL as :Chart.Series1.COLUMN, and an OnClick event can open another tab with it. It works on every chart type in every client we tried, with one exception: in the web viewers, once a parameter changes how many bars a horizontal bar chart draws, a click lands on the wrong bar."
hook_es: "Un clic en un gráfico es un parámetro como cualquier otro: Argos le entrega el punto clicado a su SQL como :Chart.Series1.COLUMNA, y un evento OnClick puede abrir otra pestaña con él. Funciona con todos los tipos de gráfico en todos los clientes que probamos, con una excepción: en los visores web, cuando un parámetro cambia cuántas barras dibuja un gráfico de barras horizontales, el clic cae en la barra equivocada."
takeaway_en: "A chart click is read as :Chart.Series1.COLUMN and can open another tab, so drill freely with vertical bars and pies, but never make a horizontal bar chart the thing people click if a parameter can change how many bars it draws."
takeaway_es: "Un clic en un gráfico se lee como :Chart.Series1.COLUMNA y puede abrir otra pestaña, así que haga drill-down con barras verticales y pasteles, pero nunca haga que la gente clique un gráfico de barras horizontales si un parámetro puede cambiar cuántas barras dibuja."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "A column of mailboxes and an old strip of labels: three boxes are gone, the strip is not, so every box now carries another box's label."
    scene: >-
      A tall column of small wooden mailboxes in a quiet post office, soft
      morning light. Each box has a small brass frame, but the frames are
      blank shapes, not readable. A long strip of paper tags hangs down the
      right side of the column; the strip is longer than the column, so its
      last three tags dangle below the bottom box over bare wall. One coral
      envelope is halfway into a box; the rest of the envelopes are cream. An
      amber sticky note marks the dangling tags. No people, no readable text,
      no logos. Painterly, warm cream tones, deep navy shadows, one coral
      accent, one amber accent.
  - id: click_path
    kind: svg
    beat: "what it really is"
    builder: k9_click_path
    caption: "One click, two jobs: the clicked point becomes a value any SQL or card can read, and an OnClick event can open another tab."
  - id: offset
    kind: svg
    beat: "where intuition fails"
    builder: k9_offset
    caption: "Eighteen bars, then fifteen: in the web viewers each click is counted as if the chart still had eighteen rows, so the top three find no row and the bottom three cannot be reached."
status: written
author: "Pedro Hernández"
created: 2026-11-20
---

## The hook

A dashboard in Argos is a DataBlock with more than one form. Each form is a tab, and a click on a chart can carry a value from one tab to the next: click a bar, and the next tab shows only that category. Argos has supported this for years, and the vendor's own article on drill-down charts walks through it with a pie.

It works. We built tabbed DataBlocks with vertical bars, pies and horizontal bars, imported them, and clicked them in the desktop client, the Argos Web Viewer and the Argos X viewer. Every combination passed the clicked value along, to the same tab or another one, from the first click. Every combination but one: in the two web viewers, after a parameter changed how many bars a **horizontal** bar chart drew, the click landed on the wrong bar.

## The everyday analogy

Picture a column of 18 mailboxes with a strip of paper labels running down beside it, one label per box. You read the label, you drop the letter in the box next to it. Now three boxes are taken out and the column is closed up, but nobody touches the strip: it still has 18 labels, lined up from the top. Nothing looks broken. Every box still has a label and every letter still goes into a box, just not the right one: the top three boxes carry labels for boxes that are gone, every other box carries the label of the box three places above it, and the last three labels hang below the column with no box at all.

{{figure:hero}}

A clickable chart works the same way. The bars are the boxes, and behind them the viewer keeps a map from a position on the screen to a row of data. When the map and the bars agree, a click finds its row. When they disagree, the click still finds a row, just a different one.

## What it really is

Measured on our export corpus (2,496 DataBlocks, 134 of them with two or more forms) and on seven small DataBlocks built for this article, imported into Argos 6.13 Development.

**Each form is a tab, and only some tabs show.** A multi-form DataBlock writes one form per tab. Only a form whose `Tab` element says `Visible = Yes` shows in the tab strip; the others are pages that a button or a click opens. In the corpus, 17 DataBlocks write the visible form of the tab, 68 a styled one (font, color, size) and 42 an empty one.

**A click is an event that names a form.** Moving between tabs is an `OnClick` event on a control:

```xml
<OnClick><Events><ActivateForm>Detail</ActivateForm></Events></OnClick>
```

The target is the form's **name**, not the caption on its tab. In the corpus, buttons carry 715 of these events, labels 634, charts 137 and images 9.

**The clicked point is a variable.** Every form shares one variable space (VariableName is unique across all forms in 134 of 134 multi-form DataBlocks), and a chart is a variable too. Its clicked point is read as `:ChartName.SeriesName.COLUMN`: the chart, then the series, then a column of the dataset that series reads. All 272 uses in the corpus follow that shape, and the vendor's own drill-down article uses it (`:parm_CT_Gender.Gender_Series.Gender`).

{{figure:click_path}}

**Two kinds of chart.** The classic chart (`Type = Chart`) stores a TeeChart form as text, with the series class in it (`THorizBarSeries` for horizontal bars). The web chart (`Type = Chart2`) stores compact JSON: each series names its dataset, its label and value columns, and a `Type` such as `Bar`, `HorizontalBar` or `Pie`. In the corpus, the 186 web charts split into 100 vertical bars, 56 pies, 40 horizontal bars, 17 stacked bars and 8 lines; 42 of them carry an `OnClick`.

## See it: the diagram

{{figure:offset}}

The chart above is drawn twice. A horizontal bar chart draws the first row at the bottom, so on the left, the first run with no parameter, Item 18 sits at the top and Item 01 at the bottom, and every click reads its own bar. On the right, the same chart after a parameter cut it to 15 bars. In the two web viewers, a click on the top bar, Item 15, selected nothing, and so did the next two; the fourth bar from the top selected Item 15, and every bar below it selected the bar three places above it, down to Item 01, which selected Item 04. It behaves as if the click still counts 18 rows from the top, the row count of the first render: the top three bars land past the last row and find nothing, and the bottom three rows can no longer be reached. The miss is exactly the difference, 18 minus 15. In the desktop client, the same clicks selected the right bar.

## Show me the code

The test needs no tables. Rows come from `DUAL`, and an edit box decides how many:

```sql
-- Probe dataset: N rows, Item 01 .. Item N, no tables read
SELECT 'Item ' || LPAD(LEVEL, 2, '0') AS category,
       LEVEL AS amount
  FROM dual
CONNECT BY LEVEL <= NVL(TO_NUMBER(:main_EB_bars), 18)
 ORDER BY amount
```

Put that dataset under three charts (web vertical bars, web horizontal bars, classic horizontal bars) and one card per chart whose text is `Click_HBar.Series1.CATEGORY`, so you can see what each click selected. Run it with the box empty and click the top bar of each chart. Type 15, leave the box so the charts refresh, and click the top bar again, then the bottom one.

To find the charts in your own export that people click and that draw horizontal bars, run this on an `.argosexport`:

```python
import re
import sys
import xml.etree.ElementTree as ET


def horizontal(c):
    """A web chart (Chart2) keeps its series as JSON; a classic chart keeps a TeeChart form as text."""
    if c.get("Type") == "Chart2":
        return '"Type":"HorizontalBar"' in (c.findtext("Data") or "").replace(" ", "")
    return c.get("Type") == "Chart" and "THorizBarSeries" in (c.findtext("Chart") or "")


root = ET.parse(sys.argv[1]).getroot()
for db in root.iter("DataBlock"):
    data = db.find("Data")
    if data is None or not data.text:
        continue
    p = ET.fromstring(data.text)
    for c in p.iter("control"):
        name = c.findtext("VariableName") or ""
        if not name or not horizontal(c):
            continue
        drills = "ActivateForm" in (c.findtext("OnClick") or "")
        point = re.compile(r"\b%s\.\w+\.\w+" % re.escape(name), re.I)     # Chart.Series.COLUMN, with or without ':'
        read = any(point.search(ET.tostring(o, encoding="unicode")) for o in p.iter() if o is not c)
        if drills or read:
            print(f"{db.get('Name')} | {name} | {c.get('Type')} | drills={drills} | point read={read}")
```

On our 138 exports it listed our own probes and six charts in vendor-supplied content: one web chart in each of the two editions of the Banner SaaS Starter Pack 1.4, and four classic charts in the Banner dashboards bundle. None in our own Production folders. A listed chart is not broken by itself: it only misbehaves if a parameter can change how many bars it draws.

## Where intuition fails

**"If the drill-down works once, it works."** It did work, every time, as long as the number of bars stayed the same. The miss appeared only after a parameter (a term, in the report where we first saw it) reduced the bars. People test a dashboard by opening it and clicking, which is exactly the case that works.

**"The first three bars are just not clickable."** That is how it looked to us at first. The real pattern is a shift: the top three select nothing, and every other bar selects the one three places above it. Click a bar near the bottom and check the value it passes, not only whether it reacts.

**"Switching the chart type fixed it, so it was a refresh glitch."** In one test, switching the chart to another type in the viewer and back made the clicks right again. That fits the shifted map: drawing the chart from scratch builds a new one. It is not a fix you can hand to the people who use the dashboard.

**"Horizontal or vertical is a matter of taste."** For a chart people click, it is not. Vertical bars and pies picked the right row in every test, in every viewer, before and after the parameter changed. Long category names are the usual reason to choose horizontal bars; shorten the labels in the dataset instead (the web chart gives a label a fixed area of about 13 characters).

**Two smaller surprises in the web viewer.** A NULL value is drawn as a bar of 0, so a category you meant to hide shows up empty: drop the row in the SQL. And a label the web chart cannot fit is cut, not wrapped.

**How we know.** Imported in Argos 6.13 Development and tested by hand in the desktop client, the Argos Web Viewer and the Argos X viewer, with seven small DataBlocks built for this article: same-tab and cross-tab drill-down, buttons, cards that read a clicked point, and the horizontal bar test above with 18 and 15 rows. Both web viewers missed the same way, with the web chart and with the classic chart; the desktop client picked the right bar. Only the case where the bars decrease was tested; newer versions were not. The corpus counts come from 2,496 DataBlocks in 138 exports. To check your own site: run the script above, and for each chart it lists, change the parameter that changes its rows and click a bar near the bottom.

## The one-sentence takeaway

A chart click is read as `:Chart.Series1.COLUMN` and can open another tab, so drill freely with vertical bars and pies, but never make a horizontal bar chart the thing people click if a parameter can change how many bars it draws.

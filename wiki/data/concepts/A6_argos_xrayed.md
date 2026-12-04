---
slug: A6_argos_xrayed
track: A
track_name: "What is it, really"
title: "Argos, X-Rayed — The DataBlock, the Report, the Parameters"
title_es: "Argos en rayos X — el DataBlock, el Report, los Parámetros"
difficulty: 1
tags: [argos, datablock, report, parameters, anatomy, foundation]
related: [D1_argos_parameters, D2_argos_assembles, D3_seven_patterns, D4_shared_datablocks]
hook_en: "Everyone calls it 'a report.' But what you see on screen — the columns, the headers, the dropdowns at the top — is only one of three components layered behind the glass. X-ray the thing, and you see a structure that nobody taught you explicitly: the DataBlock, the Report, and the Parameters. Three subsystems, one device, each invisible to the end user."
hook_es: "Todos lo llaman 'un reporte.' Pero lo que ves en pantalla — las columnas, los encabezados, los dropdowns en la parte superior — es solo uno de tres componentes en capas detrás del vidrio. Hazle una radiografía y ves una estructura que nadie te enseñó explícitamente: el DataBlock, el Report y los Parámetros. Tres subsistemas, un dispositivo, cada uno invisible para el usuario final."
takeaway_en: "Every Argos report is three components: the DataBlock (SQL + parameter declarations — the load-bearing layer), the Report (layout + formatting — what the user sees), and the Parameters (widgets — what the user controls). When something breaks, the X-ray tells you where to look: wrong data → DataBlock SQL; ugly layout → Report formatting; user can't enter the right value → Parameter widget config."
takeaway_es: "Cada reporte de Argos son tres componentes: el DataBlock (SQL + declaraciones de parámetros — la capa estructural), el Report (layout + formato — lo que el usuario ve) y los Parámetros (widgets — lo que el usuario controla). Cuando algo falla, la radiografía te dice dónde buscar: datos incorrectos → SQL del DataBlock; formato feo → formato del Report; el usuario no puede ingresar el valor correcto → configuración del widget del Parámetro."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "An X-ray of a modern smartphone showing three labeled subsystems: motherboard + battery (DataBlock), screen + speaker (Report), buttons + touchscreen (Parameters); a hospital-style light box illuminating the X-ray from behind."
    scene: >-
      A radiology room at evening light, a large medical X-ray light box mounted
      on the wall, illuminating a large X-ray film of a modern smartphone laid
      landscape across it. The X-ray shows three distinct internal subsystems
      clearly: a rectangular battery + motherboard region in the upper portion
      labeled with a coral handwritten tag "DataBlock — SQL + Parameters"; a
      thin screen layer + speaker grille in the middle labeled "Report —
      Layout"; the side buttons and touchscreen sensor array along the bottom
      labeled "Parameters — User Inputs." A small wooden desk in the foreground
      has a radiologist's notebook open, the page reading "Argos anatomy: three
      subsystems, one device." A magnifying loupe rests on the notebook. Deep
      navy radiology-room shadows, amber-cool light from the X-ray box, coral
      handwritten labels on the X-ray film. No people. Painterly,
      medical-radiology aesthetic.
  - id: anatomy
    kind: svg
    beat: "what it really is"
    builder: a6_anatomy
    caption: "Three labeled boxes stacked vertically (DataBlock at the bottom with SQL + parameter declarations, Report in the middle with column layout + grouping, Parameters at the top with widget icons); arrows showing data flow downward (parameter values into DataBlock) and rows flowing upward (DataBlock output into Report)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

Everyone calls it "a report." But what you see on screen — the columns, the headers, the dropdowns at the top — is only one of three components layered behind the glass. X-ray the thing, and you see a structure that nobody taught you explicitly: the DataBlock, the Report, and the Parameters. Three subsystems, one device, each invisible to the end user.

## The everyday analogy

Hold up a modern smartphone and you see a sleek slab of glass and metal. The phone "just works" — you tap an app, the screen updates, you swipe and the page moves. The complexity is hidden behind the case.

Now imagine putting that same phone under a hospital X-ray. The image reveals three distinct subsystems layered behind the glass:

1. **The battery and the motherboard** at the back — the load-bearing part where the power and the compute live. Without these, nothing works. The user never sees them, but they are the whole reason the phone functions.
2. **The screen and the speaker** at the front — the user-visible output. Everything you read, everything you hear, comes from here. This is the layer the user thinks of AS the phone.
3. **The buttons and the touchscreen sensors** — the user-input layer. Volume up/down, the side button, the touchscreen surface. These are how the user controls the phone.

{{figure:hero}}

Three subsystems, one device, each invisible to the user unless they X-ray it open. The user knows "I press this button, the screen does that" — they don't think about the motherboard pulling data and the speaker driver translating it into sound.

Argos works the same way. From the outside it looks like "a report." But X-ray the report and you see three components:

- **The DataBlock** = the motherboard and battery. The SQL that retrieves the data, the parameter declarations that accept user inputs, the column-type metadata. Load-bearing, invisible to the end user.
- **The Report** = the screen. The layout the user sees: the columns, the headers, the grouping, the page footers. This is the layer the user calls "the report."
- **The Parameters** = the buttons. The dropdowns, edit boxes, date pickers at the top of the Report. The user's controls.

Knowing the X-ray view tells you where to look when something breaks. The SQL is wrong → DataBlock. The columns look bad → Report layout. The user can't enter the right value → Parameter widget config.

## What it really is

Argos has three core building blocks. They are interlocked — each feeds into the next — but they are separately configurable, separately testable, and separately breakable.

**The DataBlock — the container.** This is where the query lives. A DataBlock holds: the SQL query (the load-bearing part — the only part Oracle ever sees); the form with its controls (each with a variable name, a control type and a default value); and column-type metadata (text, number, date, with display width and format hints). A DataBlock is the unit of REUSE — one DataBlock can feed multiple Reports (see [[D4_shared_datablocks]]). Change the DataBlock, and every consuming Report changes with it.

**The Report — the layout.** Consumes a DataBlock's output rows and formats them for the user. A Report holds: the column-display order, widths, and headers; grouping and sub-totalling rules; page header/footer text and images; export format (CSV, PDF, Excel, HTML); and sub-report bindings for banded child sections (each sub-report is itself a Report consuming a child DataBlock).

**The Parameters — the user controls.** The controls on the DataBlock's form, shown above the report. Each control has a variable name that the SQL uses after a colon (`:main_DD_term_code` = form, control type, name; see [[D1_argos_parameters]]); a control type (edit box, drop-down, multi-column list, date, list box, check box, memo); for lists, a fixed set of choices or a query that fills them; and an optional default value. How the chosen values reach the SQL is [[D2_argos_assembles]].

{{figure:anatomy}}

**The lifecycle of running a Report:**
1. User clicks Run.
2. Argos reads the Parameter widget values the user entered.
3. Argos substitutes the values into the DataBlock's SQL (using the string-substitution mechanism from [[D2_argos_assembles]]).
4. The substituted SQL is sent to Oracle.
5. Oracle returns rows.
6. The Report's layout formats the rows into the user's chosen output (PDF, Excel, etc.).
7. The user sees the formatted result.

The same DataBlock can be wired to multiple Reports — a one-DataBlock-to-many-Reports relationship that [[D4_shared_datablocks]] explains in depth via the UNION ALL + discriminator pattern.

## See it — the diagram

Three labeled boxes stacked vertically, reading bottom-to-top as data flows: DataBlock at the bottom (containing SQL code, parameter declarations, column-type metadata — coral background), Report in the middle (containing column layout, grouping rules, export formats — ink background), Parameters at the top (containing widget icons: a dropdown, an edit box, a date picker — coral accent). A downward coral arrow from Parameters to DataBlock reads "parameter values flow in via string substitution." An upward amber arrow from DataBlock to Report reads "rows flow out — Oracle result set." The visual is a data-flow diagram that doubles as an anatomy chart: three components, two flows, one report.

## Show me the code

A single concrete example — a course-roster Argos object — shown as its three parts.

**The DataBlock (the SQL + parameters):**
```sql
-- DataBlock "CourseRosterByTerm": holds the SQL and two controls,
-- a term drop-down and a subject edit box that defaults to * (all).
SELECT r.sfrstcr_term_code,
       r.sfrstcr_crn,
       c.ssbsect_subj_code,
       c.ssbsect_crse_numb,
       s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name
FROM   sfrstcr r
JOIN   ssbsect c                    -- subject and course live on the section
       ON  c.ssbsect_term_code   = r.sfrstcr_term_code
       AND c.ssbsect_crn         = r.sfrstcr_crn
JOIN   spriden s
       ON  s.spriden_pidm        = r.sfrstcr_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  r.sfrstcr_term_code = :main_DD_term_code
  AND  (:main_EB_subj_code = '*'
        OR c.ssbsect_subj_code = :main_EB_subj_code)
```

The two controls on the form: `main_DD_term_code` (a drop-down filled from `STVTERM`) and `main_EB_subj_code` (an edit box whose default is `*`). In the SQL they appear with a colon; in the comments of a real DataBlock, write them without it, because Argos treats any `:name` in the text, comments included, as a variable to prompt for.

**The Report (the layout that consumes the DataBlock):**
```
Report "Course Roster"
  DataBlock: CourseRosterByTerm
  Columns shown:
    - Term  (sfrstcr_term_code) - hidden if only one term
    - CRN   (sfrstcr_crn) - width 80
    - Subject (ssbsect_subj_code) - width 80
    - Course# (ssbsect_crse_numb) - width 80
    - Student ID (spriden_id) - width 100
    - Student Name (combine last_name + ', ' + first_name) - width 200
  Grouping: by CRN (page break between courses)
  Page Footer: "Page {{page}} of {{pages}}"
  Export: CSV, PDF, Excel
```

**The Parameters (what the user sees at the top of the Report):**
```
Parameter 1: Term (dropdown)
  Widget: Drop Down
  Bound to: :main_DD_term_code
  Options query: SELECT stvterm_code, stvterm_desc
                 FROM stvterm
                 WHERE stvterm_start_date <= SYSDATE + 365
                 ORDER BY stvterm_code DESC

Parameter 2: Subject (optional)
  Widget: Edit Box
  Bound to: :main_EB_subj_code
  Default: (empty)
  Validation: 3-4 letter subject code
```

The three parts are separate but interlocked — the Parameter flows into the DataBlock's SQL via substitution, the DataBlock produces rows, the Report formats them. Change one, the others stay stable. That stability is the design: you can fix the SQL without touching the layout, or add a Parameter without rewriting the Report.

## Where intuition fails

1. **A "broken report" is rarely the Report layout's fault.** Most user-reported problems ("the report shows wrong numbers," "I selected a term and got no rows") are DataBlock or Parameter issues, not layout issues. Diagnose in this order: Parameter (did the user's value reach the DataBlock correctly?) → DataBlock (does the SQL return the expected rows in a test query?) → Report (is the layout hiding or grouping rows in a misleading way?).

2. **A DataBlock can be shared across Reports.** Changing the DataBlock changes EVERY consuming Report. If you add or remove a column from the DataBlock, every Report that references that column breaks. Use the BSS Argos export feature or the Argos designer's "where is this DataBlock used?" view before editing. See [[D4_shared_datablocks]].

3. **A banded layout repeats sections, but it reads one DataBlock.** Group and sub-detail bands inside a banded report repeat over the same DataBlock's rows; they are not separate DataBlocks with their own variables. In one production estate of about 1,150 DataBlocks, no query refers to a variable of another DataBlock. See [[D1_argos_parameters]].

4. **Parameter options queries are separate from the main SQL.** The dropdown population query (e.g., "list every active term") runs at REPORT-OPEN time, not at run time. If a new term is added to STVTERM after the user opens the Report, the new term won't appear in the dropdown until the Report is re-opened. Refresh fixes it.

5. **Report formatting tricks have export-format consequences.** A column hidden in the PDF export may still be visible in the CSV export (or vice versa). Page-footer images render in PDF but disappear in Excel. Test each export format independently before declaring the Report done.

## The one-sentence takeaway

Every Argos report is three components: the DataBlock (SQL + parameter declarations — the load-bearing layer the user never sees), the Report (layout + formatting — what the user calls "the report"), and the Parameters (widgets — what the user controls). When something breaks, the X-ray tells you where to look: wrong data → DataBlock SQL; ugly layout → Report formatting; user can't enter the right value → Parameter widget config.

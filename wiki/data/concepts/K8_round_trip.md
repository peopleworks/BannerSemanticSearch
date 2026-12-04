---
slug: K8_round_trip
track: K
track_name: "Argos inside and out"
title: "Writing an .argosexport From a Spec: What a Generator Must Get Right"
title_es: "Escribir un .argosexport desde una especificación: lo que un generador debe hacer bien"
difficulty: 3
tags: [argos, argosexport, generator, round-trip, validation, form, pyodide]
related: [K1_argosexport_opened, K3_form_as_data, J1_how_we_built_bss, D1_argos_parameters, D2_argos_assembles]
hook_en: "You can describe a DataBlock in forty lines of JSON: the query, three parameters, the columns of a CSV. Turning those forty lines into a file that Argos imports, binds and paints correctly is a different job. Argos rarely complains. Nothing flags a form variable the SQL never reads, a caption can run under the next box, and a label can print the name of a macro instead of its value. A generator is only worth trusting if it refuses those mistakes before it writes a byte, and if it can prove it reads and writes the format without losing anything."
hook_es: "Puedes describir un DataBlock en cuarenta líneas de JSON: la consulta, tres parámetros, las columnas de un CSV. Convertir esas cuarenta líneas en un archivo que Argos importe, enlace y dibuje bien es otro trabajo. Argos casi nunca se queja: manda en silencio un valor vacío, dibuja una etiqueta debajo de la caja vecina o imprime el nombre de una macro en vez de su valor. Un generador solo merece confianza si rechaza esos errores antes de escribir un byte, y si puede demostrar que lee y escribe el formato sin perder nada."
takeaway_en: "A generator earns trust by refusing the mistakes Argos accepts in silence, by building the rest by construction, and by proving its reader and writer with a round trip over real exports that compares trees for meaning and counts markers for bytes, and then by importing the file and looking at it."
takeaway_es: "Un generador se gana la confianza rechazando los errores que Argos acepta en silencio, construyendo lo demás por diseño y demostrando su lector y su escritor con una ida y vuelta sobre exports reales que compara árboles por significado y cuenta marcadores por bytes; y después importando el archivo y mirándolo."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Back-translation: if the meaning comes home intact, nothing was lost, even when the words differ."
    scene: >-
      A translator's desk seen from slightly above, soft afternoon light. Two
      open notebooks side by side. The left notebook holds a short handwritten
      paragraph in neat lines of abstract scribbles; the right notebook holds the
      same paragraph shape in a visibly different script, also abstract, with no
      readable letters in either. A coral ribbon bookmark runs out of the left
      notebook, loops across the desk in a wide circle around a small brass
      magnifying glass, and comes back into the left notebook at the same line,
      closing the loop. An amber pencil lies across the right notebook. A cup of
      tea, a stack of two dictionaries with blank spines. Calm, clean editorial
      illustration style, warm cream paper tones, soft shadows. No readable words
      anywhere. Conveys: a text sent out and brought back, checked for meaning.
  - id: pipeline
    kind: svg
    beat: "what it really is"
    builder: k8_pipeline
    caption: "From a spec to a file: validation refuses the silent failures, the emitter builds the rest by construction, and a round trip over real exports proves the reader and writer."
  - id: two_proofs
    kind: svg
    beat: "where intuition fails"
    builder: k8_two_proofs
    caption: "A tree comparison says three files are equal; counting markers shows which one lost the carriage returns and the CRLF line ends."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

You can describe a DataBlock in forty lines of JSON: the query, three parameters, the columns of a CSV report. Turning those forty lines into a file that Argos imports, binds and paints correctly is a different job, because Argos rarely complains. Nothing flags a form variable that the SQL never reads. A caption runs under the next box. A label prints `$DataBlock.Name` instead of the DataBlock's name. None of these raise an error.

This article is about what a generator has to get right: what it must refuse before it writes a byte, what it builds by construction so nobody can get it wrong, and how it proves that it reads and writes the format without losing anything. Everything here comes from building one, `argosgen`, and from importing what it wrote into real Argos and looking at the result.

## The everyday analogy

Professional translators check a translation with a back-translation. A second person, who never saw the original, translates the new text back into the first language. Then both versions are compared, not word for word, but for meaning. If the meaning comes home intact, nothing was lost, even if every word is different. If a sentence comes back saying something else, the first translation dropped it.

{{figure:hero}}

A generator has two jobs that map onto this. Writing a new file from a spec is the translation: it has to follow the target language's grammar exactly, including the rules nobody wrote down. Proving the reader and writer is the back-translation: read a real export, write it back, and compare the two for meaning. And like a back-translation, comparing for meaning hides some things on purpose. A good translator also checks the punctuation, which is the byte-level part of this story.

## What it really is

**The spec carries intent, not layout.** No pixel positions, no font names, no XML. This is the invented specimen used across this track, on a standard Banner table (abridged: five of the eight fields and two of the three controls):

```json
{
  "datablock": {
    "name": "Section Seats by Term",
    "connection": "Banner Production",
    "sql": "SELECT ss.ssbsect_term_code AS term, ... ss.ssbsect_seats_avail AS seats_open\n  FROM ssbsect ss\n WHERE ss.ssbsect_term_code = :main_EB_term_code\n   AND (:main_EB_subject IS NULL OR ss.ssbsect_subj_code = UPPER(:main_EB_subject))\n   AND (NVL(:main_CB_open_only, '0') = '0' OR ss.ssbsect_seats_avail > 0)",
    "fields": ["TERM", "SUBJECT", "COURSE", "SECTION", "SEATS_OPEN"],
    "form": {
      "controls": [
        {"kind": "edit", "name": "main_EB_term_code", "label": "Enter Term Code:", "required": true},
        {"kind": "checkbox", "name": "main_CB_open_only", "text": "Only sections with open seats", "checked": false}
      ]
    }
  },
  "reports": [
    {"type": "csv", "name": "Section Seats - CSV",
     "fields": [{"column": "Term", "field": "TERM"}, {"column": "Open Seats", "field": "SEATS_OPEN"}]}
  ]
}
```

**The generator writes the envelope and the payloads described in [[K1_argosexport_opened]].** The envelope in Argos's own element order; the DataBlock definition as a second XML document stored as text inside `<Data>`, with the SQL escaped twice; each CSV report as its own small payload; the parameter form with every control's position, size and font computed, never typed. It leaves out what Argos owns: `LastRunDate`, `ModifiedBy`, report `Guid`s and grants are filled in by the server that imports the file. Argos accepts a file without them (observed: generated files imported cleanly and ran in Development). The generator also stamps one fixed date in every date field and names itself in the payload's `information` block, so the same spec always produces the same bytes and a generated file can be told apart from one Argos wrote, which names the Argos Builder version instead.

{{figure:pipeline}}

**Validation refuses what Argos would accept in silence.** These are errors, not warnings, because each one ships a report that runs and is wrong:

| Refused | What Argos does instead | Status |
|---|---|---|
| A form control whose variable never appears in the SQL | Nothing: no message on save, import or run; the control is decoration, and if it was a typo the real bind is left unfilled | Observed (no message); what the unfilled bind receives: inferred |
| A report that exports or sorts on a field the query does not return, or a declared field missing from the SQL | The column comes out empty or the report misbehaves with no message | Inferred from the format; refused on principle |
| A CSV filter on a variable with no control behind it, or naming none of the block's columns | A dead variable matches everything; a filter over missing columns matches nothing | Inferred from how filters are injected |
| `Enabled` gated on something that is not an unchecked check box with an explicit unchecked value | `Enabled` is truthy and cannot be negated: a box checked by default enables its target exactly when it should be grey, and a box with no unchecked value has nothing to be false | Measured: across a production estate, every `Enabled` is a plain `No` or a bare reference, never an expression |
| A control that would run under the form's description panel | The control paints under the panel and looks broken | Inferred from the same failure seen on import with a caption |

**Some rules are built in, so there is nothing to forget.** A label whose text is a macro such as `$DataBlock.Name` only resolves with `DataAware=Yes`; with `No`, Argos paints the literal characters. Measured over every macro label in a production estate (more than two thousand), every one carried `DataAware=Yes`, so the generator derives the flag from the text and never takes it as an input. Caption widths are measured, not guessed: Argos stores Tahoma at `Font.Size 12` as 16 pixels at 96 DPI, and the generator's stored Tahoma metrics give the width Argos itself stores for the caption `Enter Select ID:`, which is 111. With that ruler the generator places every input after the longest caption, so no caption runs under its own box.

**One rule is only a note.** A `:name` written inside a SQL comment. An older Argos build was seen listing such a name as a parameter to fill in; current versions may not, and neither the vendor nor our own Development could reproduce it. Dropping the colon from a comment is harmless, so the generator mentions it and builds anyway.

## See it: the diagram

The figure above has three layers. The top row is the path of one spec. Under `validate`, the two outcomes: refuse, or note and continue. Under `emit`, what is decided by construction. The strip at the bottom is a different proof altogether: it does not test a spec, it tests the generator's reader and writer against files Argos wrote.

Read the last box of the top row carefully: import and look. Every structural check above proves the file is written correctly. Only the product shows whether it is painted correctly. Every defect we found in the generated forms (a caption cut short by its own box, a macro printed literally, a block name clipped by a fixed-width label) was found by importing the file and looking at it, then fixed in the generator and turned into a check that runs on its own.

## Show me the code

The round trip, small enough to run on your own exports. It parses two files, the original and one your tool wrote back, and compares every DataBlock and report as a tree, parsing each payload as the document it is. Then it counts four byte markers the tree comparison cannot see.

```python
import sys
import xml.etree.ElementTree as ET


def canon(el):
    """Tag, attributes, text and children, with every payload parsed as the document it is."""
    text = (el.text or "").strip()
    if el.tag == "Data" and text.startswith("<"):
        text = canon(ET.fromstring(el.text))
    return (el.tag, sorted(el.attrib.items()), text, [canon(c) for c in el])


def objects(path):
    root = ET.parse(path).getroot()
    return [(el.tag, el.get("Name"), canon(el)) for el in root.iter() if el.tag in ("DataBlock", "Report")]


def markers(path):
    raw = open(path, encoding="utf-8", newline="").read()
    return {m: raw.count(m) for m in ("\r\n", "&#xD;", "&amp;quot;", " />")}


before, after = objects(sys.argv[1]), objects(sys.argv[2])
for (tag, name, a), (_, _, b) in zip(before, after):
    print("same" if a == b else "DIFF", tag, name)
print("objects:", len(before), "vs", len(after))
print("before:", markers(sys.argv[1]))
print("after: ", markers(sys.argv[2]))
```

The four markers are the ones that bite. `\r\n` is the envelope's own line ending. `&#xD;` is a carriage return inside a payload. `&amp;quot;` is a double quote inside a payload attribute, which the force-to-text idiom of a CSV column depends on: a writer that escapes it once more turns the quote into six literal characters and the idiom stops working. And ` />`, a space before a self-closing slash, is something Argos never writes: not once across three full exports, payloads included.

Run over the whole corpus, the generator's own reader and writer came back with several thousand objects and zero differing as trees, on exports written by Argos (measured; the corpus includes the generator's own output, so the reader is proven against it too).

## Where intuition fails

**"The round trip passed, so the writer is faithful."** A tree comparison proves the parser agrees with itself. We read a real file holding two DataBlocks and their three reports and wrote it back two ways: with the standard library's plain serializer, and with a writer that keeps Argos's byte shape. The tree comparison called all three files equal. The markers did not: the plain rewrite turned all 60 payload carriage returns from `&#xD;` into raw characters that the next parser silently discards, ended every envelope line with a bare line feed, and added ten spaces before `/>`.

{{figure:two_proofs}}

**"Aim for byte-identical."** Not reachable, and not worth chasing. Argos's own writer is inconsistent about empty elements: in one corpus the same element appeared as an open-and-close pair about four times as often as self-closed. Matching it would mean guessing which of its serializers wrote each region. Both forms parse identically. What is unambiguous is reproduced: no space before `/>`, and the three line-ending conventions of one file (CRLF on envelope lines; `&#xD;` before a line feed inside a DataBlock payload; a bare line feed inside a banded layout). Even those are not fixed per object: the convention inside a payload is a property of its last save, so a careful writer reads it from the text it replaces instead of choosing one.

**"Measure captions in the browser."** We tried. A browser's canvas text measure does not reproduce the font engine that sized Argos's own captions: unhinted, fractional advances, and the best rounding rule we could find agreed on about a third of the test captions. The generator ships stored Tahoma advance tables instead, which reproduce the reference measure exactly on 172 test captions, accents and trailing spaces included. That is also what lets the same engine run in a browser and still place every control where the command line would.

**"Non-ASCII is fine in SQL."** An em dash written into a SQL comment came back from Argos as three garbage characters. Keep DataBlock SQL in plain ASCII (observed once, and cheap to avoid).

**"A caption is just text."** In a multi-column list, the `Columns` property is itself a list inside a string, and a caption with a space must be wrapped in doubled quotes the way Argos writes it. Unquoted, the column type landed in the size slot and the DataBlock would not open at all (observed). This is the rare case where Argos does complain, and only when someone opens the object.

**How we know.** Measured on Argos 6.13 exports: the element order and escaping, the absence of a space before `/>`, the mixed empty-element forms, the three line-ending conventions, `DataAware` on every macro label, the 16-pixel Tahoma calibration and the stored-metrics check on 172 captions, and the tree round trip over several thousand objects. Observed: generated files importing and running in Development, the defects found by looking at imported forms, the non-ASCII and multi-column caption failures, the canvas measure disagreeing with the font engine. Inferred and refused on principle: report fields and filters that name nothing. Not stated as fact: the comment-bind prompt. The browser edition of the generator runs the same engine under Pyodide; the file it builds in the browser has the same SHA-256 as the command-line build of the same spec (measured on three real specs). Whether that browser tool is offered publicly is a separate decision.

To check a writer of your own: export one of your DataBlocks, read it and write it back with your tool, and run the script above on the two files. Every object should say `same`, and the four marker counts should match. Then import the rewritten file into a test environment, open the DataBlock in the designer, and look at the form.

## The one-sentence takeaway

A generator earns trust by refusing the mistakes Argos accepts in silence, by building the rest by construction, and by proving its reader and writer with a round trip over real exports that compares trees for meaning and counts markers for bytes, and then by importing the file and looking at it.

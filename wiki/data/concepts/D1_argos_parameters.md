---
slug: D1_argos_parameters
track: D
track_name: "The craft of Argos"
title: "Argos Variables: Where the Name Comes From and What Reaches the SQL"
title_es: "Variables de Argos: de dónde sale el nombre y qué llega al SQL"
difficulty: 1
tags: [argos, parameters, variables, datablock, forms, reports]
related: [A6_argos_xrayed, D2_argos_assembles, D3_seven_patterns, D4_shared_datablocks]
hook_en: "You open someone else's DataBlock and the WHERE clause says `= :main_MC_ecls.Code`. Four pieces, and each one tells you something: which form, which kind of control, what the writer called it, and which column of the list. Read them in order and the report explains itself."
hook_es: "Abres el DataBlock de otra persona y el WHERE dice `= :main_MC_ecls.Code`. Son cuatro piezas y cada una dice algo: qué formulario, qué tipo de control, cómo lo llamó quien lo escribió y qué columna de la lista. Léelas en orden y el reporte se explica solo."
takeaway_en: "An Argos variable is a name with a recipe: the form it sits on, the kind of control, what the writer called it, and, after the dot, a column of the list's own query. There are no scopes to learn; the name in the SQL must match the control exactly, and Argos reads it everywhere, comments included."
takeaway_es: "Una variable de Argos es un nombre con receta: el formulario donde está, el tipo de control, cómo la llamó quien la escribió y, después del punto, una columna de la consulta de la lista. No hay alcances que aprender; el nombre en el SQL debe coincidir exactamente con el control, y Argos lo lee en todas partes, también en los comentarios."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A front-desk intake form on a clipboard, every box with a small printed label underneath, next to a letter template whose blanks carry the same labels. One box's label is misprinted, and the matching blank in the letter stays empty."
    scene: >-
      A tidy front desk at a small clinic in soft morning light. In the
      foreground, a clipboard holds a printed intake form: a column of boxes,
      each with a short printed label in small caps beneath it, some boxes
      filled in by hand, one with a tick mark in a checkbox. Beside the
      clipboard lies a typed letter template whose blanks are marked with the
      same small printed labels. A coral paperclip holds the two sheets
      together. One label on the form is visibly misprinted (a smudged,
      doubled letter) and the matching blank in the letter is still empty,
      marked with a small amber sticky note. A pen, a rubber stamp and a mug
      sit to the side. No people. Warm cream paper, deep navy shadows,
      painterly office aesthetic. No legible words.
  - id: variable_anatomy
    kind: svg
    beat: "what it really is"
    builder: d1_variable_anatomy
    caption: "`:main_DD_term_code.Description` read left to right: the form (Main on every DataBlock), the control type (DD = drop-down), the writer's name, and after the dot a column of the drop-down's own query. Counts from one production estate of about 1,150 DataBlocks."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You open someone else's DataBlock and the WHERE clause says `= :main_MC_ecls.Code`. It looks like noise. It is four pieces, and each one tells you something: which form the control sits on, what kind of control it is, what the writer called it, and which column of the list it reads. Read them in order and the report explains itself.

## The everyday analogy

Think of an intake form at a front desk. Every box has a small label printed under it, and the clerk who types the letter never looks at the patient. They look for the label: the box labeled "phone" goes into the blank labeled "phone". If a label is misprinted, nothing complains. The clerk finds no matching blank, the letter goes out with an empty space, and nobody notices until a reader does.

{{figure:hero}}

An Argos DataBlock works the same way. The form at the top of the report is the intake form, the variable names are the printed labels, and the SQL is the letter. Argos copies each value into the SQL by name. The label carries all the meaning, so it pays to read it carefully and to write it exactly.

## What it really is

**A DataBlock has a form, and every control on it has a variable name.** The controls are what the user sees above the report: edit boxes, drop-downs, lists, date pickers, check boxes. The SQL uses the variable name after a colon: `:main_DD_term_code`.

**The name has three parts: form, control type, name.** It is the naming Evisions teaches in its trainings, so most Argos sites follow it. In one production estate of about 1,150 DataBlocks:

- **The form.** Every DataBlock has a form called Main, so 2,149 variables in 814 DataBlocks start with `main_`. The seven DataBlocks that have a second form name its controls after that form (`Report_`, `Schedule_`, `Folder_`). The form name is not a scope: every variable is visible to the whole DataBlock.
- **The control type.** Two letters: `EB` edit box (1,387), `MC` multi-column list (244), `DT` date picker (240), `DD` drop-down (127), `LB` list box (75), `CB` check box (64), and a few `MEMO` boxes for pasted lists. It is a convention, not a rule Argos enforces: 49 check boxes carry `EB`.
- **The name.** Free text that describes the value. It does not have to follow the pattern at all: `:parm_DD_term` and `:Report_Term` work the same way. What matters is that the SQL spells it exactly as the control does.

**After the dot: a column of the list's own query.** A drop-down or multi-column list can be filled by a query; 550 lists in the estate are. When the user picks a row, the variable remembers the whole row, and a suffix picks one column of it. `.Code` reads the column called CODE (129 uses, because lists usually return CODE and DESCRIPTION), `.Description` reads DESCRIPTION (18), and any other column name works too: `.STVTERM_CODE` (11), `.SCRLEVL_LEVL_CODE` (6). With no suffix, you get the column the list is set to return. On drop-downs you will also meet `.Main` (62 uses): Argos adds it when you pick the variable from its own list in the designer, and the name typed by hand works the same without it.

**There are no scopes.** Every variable on the form is available to the DataBlock's SQL, to the queries that fill its lists (59 lists use another variable, which is how cascading lists work), and to the report layouts, where a banded report prints one with `GETVARIABLE('MAIN_EB_ORG_CODE')`. Argos has no cross-DataBlock variables: a DataBlock's SQL sees only its own form.

{{figure:variable_anatomy}}

## See it — the diagram

The figure takes one variable, `:main_DD_term_code.Description`, and reads it left to right. The coral box is the form: Main, on every DataBlock in the estate. The amber box is the control type: DD, a drop-down, with the census of the other types beneath it. The grey box is the writer's own name, the only part that is truly free. The dashed box after the dot is a column of the drop-down's query, here the description of the term the user picked. At the bottom, the fact that replaces a lot of older advice: there are no scopes to learn.

## Show me the code

**A term drop-down filled by its own query.** This SQL lives on the control, not in the DataBlock:

```sql
-- The term list: CODE goes into the variable, DESCRIPTION is what the user reads.
SELECT stvterm_code AS code,
       stvterm_desc AS description
FROM   stvterm
WHERE  stvterm_code >= '202010'
ORDER BY stvterm_code DESC
```

**The DataBlock SQL uses the pick twice:** the code to filter, the description to print it.

```sql
-- Registrations for the chosen term, with the term's name on every row.
-- The subject box defaults to * (all subjects).
SELECT :main_DD_term_code.Description AS term_label,
       r.sfrstcr_crn,
       c.ssbsect_subj_code,
       c.ssbsect_crse_numb,
       s.spriden_id
FROM   sfrstcr r
JOIN   ssbsect c
       ON  c.ssbsect_term_code = r.sfrstcr_term_code
       AND c.ssbsect_crn       = r.sfrstcr_crn
JOIN   spriden s
       ON  s.spriden_pidm       = r.sfrstcr_pidm
       AND s.spriden_change_ind IS NULL
WHERE  r.sfrstcr_term_code = :main_DD_term_code
  AND  (:main_EB_subj_code = '*'
        OR c.ssbsect_subj_code = :main_EB_subj_code)
```

**A multi-column list where the user may pick several rows.** Write `=`, and Argos handles the list:

```sql
-- Employee classes: the list's first row is * (All).
SELECT pe.pebempl_pidm,
       pe.pebempl_ecls_code
FROM   pebempl pe
WHERE  (:main_MC_ecls = '*'
        OR pe.pebempl_ecls_code = :main_MC_ecls.Code)
```

Notice what is not there: no `;` at the end (Argos rejects it, and none of the 967 production queries in the estate has one), and no variable name with a colon inside a comment.

## Where intuition fails

1. **A typo is not an error.** If the SQL says `:main_DD_term` and the control is `main_DD_term_code`, Argos does not stop. Nothing checks the spelling: the SQL name is simply a variable that no control on the form fills. Copy names from the form; never retype them, and check both directions with the script in [[K3_form_as_data]].

2. **A `:name` in a comment: harmless today, cheap to avoid.** An older Argos build was seen listing a name written inside a comment (`-- filtered by :term`) as a parameter to fill in. On Argos 6.13 neither Evisions nor we could reproduce it. In the estate, 13 DataBlocks carry a `:name` that appears only in a comment. Writing variable names in comments without the colon costs nothing and removes the question.

3. **The suffix is a column name, so it breaks with the list's query.** `.Code` only works while the list's query returns a column called CODE. Rename it to TERM_CODE and every `.Code` that reads it has nothing to read. Change the list's query and the SQL that reads it together.

4. **Check boxes do not all speak Y/N.** In the estate, boxes are compared with `'1'` (100 times), `1` (60), `'Y'` (17) and `'N'` (9). Look at the box's checked value before you write the test; a box that sends `'Y'` never equals `'1'`.

5. **Write `=` for a multi-select.** Other SQL dialects teach `IN (:list)`. Of 270 multi-select variables in the estate, 260 are compared with `=` and one with `IN`. See [[D2_argos_assembles]] for what Oracle receives, and [[D3_seven_patterns]] for the `*` that makes a filter optional.

## The one-sentence takeaway

An Argos variable is a name with a recipe: the form it sits on, the kind of control, what the writer called it, and, after the dot, a column of the list's own query. There are no scopes to learn; the name in the SQL must match the control exactly, and Argos reads it everywhere, comments included.

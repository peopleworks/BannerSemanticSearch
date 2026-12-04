---
slug: A2_table_names
track: A
track_name: "What is it, really"
title: "Reading a Banner Table Name — The Seven-Letter Code"
title_es: "Leyendo un nombre de tabla Banner — el código de siete letras"
difficulty: 1
tags: [banner, table-naming, convention, schema, prefix, ellucian]
related: [A1_pidm, A3_validation_tables, A4_schemas]
hook_en: "You see `SPRIDEN`, `SFRSTCR`, `NBBPOSN`, `GOBEACC` every day. They look like random seven-letter strings. They are not. Each one is a road map — and once you can read it, you can guess what domain any Banner table belongs to without opening a data dictionary."
hook_es: "Ves `SPRIDEN`, `SFRSTCR`, `NBBPOSN`, `GOBEACC` todos los días. Parecen cadenas aleatorias de siete letras. No lo son. Cada una es un mapa — y una vez que puedes leerlo, puedes adivinar a qué dominio pertenece cualquier tabla Banner sin abrir un diccionario de datos."
takeaway_en: "Banner table names are seven-letter positional codes. The first letter is the system area (S=Student, F=Finance, P=Payroll, N=Position Control, G=General, R=Research/Aid, T=AR, A=Alumni). Letters 2-3 narrow to the application. The rest name the object. Read one, and you know what domain it belongs to before you even look at the columns."
takeaway_es: "Los nombres de tabla Banner son códigos posicionales de siete letras. La primera letra es el área del sistema (S=Student, F=Finance, P=Payroll, N=Position Control, G=General, R=Research/Aid, T=AR, A=Alumni). Las letras 2-3 reducen a la aplicación. El resto nombra el objeto. Lee uno, y sabes a qué dominio pertenece antes de mirar las columnas."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A postal sorter's wall map of the US showing ZIP code regions colored by first digit; below it, a sorted stack of envelopes with ZIP codes highlighted in coral; alongside, a small handwritten card showing `SPRIDEN` decoded into 'S = Student / PR = Person / IDEN = identification'."
    scene: >-
      A USPS regional sorting room at evening light, a large wall-mounted map of
      the contiguous United States colored by ZIP code first digit (zones 0-9 in
      differing earth tones), a sorter's wooden bench in the foreground holding a
      neat stack of envelopes. The topmost envelope has its ZIP code "10001"
      hand-highlighted in coral, with three small arrows pointing to the digits
      labeled "1=NY-PA-DE / 00=Manhattan / 01=Penn Station." Beside the envelopes, a
      small handwritten index card pinned to the bench reads "SPRIDEN: S=Student
      · PR=Person · IDEN=identification" in the same hand. Deep navy room
      shadows, amber sodium light from above. No people. Painterly,
      postal-sorting-room aesthetic.
  - id: prefix_anatomy
    kind: svg
    beat: "what it really is"
    builder: a2_prefix_anatomy
    caption: "Four real Banner table names (SPRIDEN, SFRSTCR, NBBPOSN, FTVORGN) decoded into their three positional parts (system area / application / object), each part colored to match a system-area legend on the side."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You see `SPRIDEN`, `SFRSTCR`, `NBBPOSN`, `GOBEACC` every day. They look like random seven-letter strings. They are not. Each one is a road map — and once you can read it, you can guess what domain any Banner table belongs to without opening a data dictionary.

## The everyday analogy

Type a U.S. ZIP code into a search box: `10001`. To anyone who knows the convention, that string encodes structure. The first digit (`1`) identifies a large region of the country: `0` for New England, `1` for New York, Pennsylvania and Delaware, `9` for the West Coast. The next two digits (`00`) narrow to a sectional center: Manhattan. The last two digits (`01`) identify a local delivery area: the blocks around Penn Station. Five characters, three levels of geographic precision, all encoded so that a sorter reading them left to right gets progressively more specific.

{{figure:hero}}

Banner table names are the same trick applied to data domains. Seven characters, encoded so that a SQL writer reading them left to right gets progressively more specific. The first letter is the "ZIP region" — it tells you the system area: Student, Finance, Payroll, Position Control. The next two letters narrow to the application within that system. The remaining letters name the object the table stores. By the time you have read all seven, you know what domain the table belongs to, what application produced it, and what kind of record it holds — all without looking anything up.

Like ZIP codes, the convention is not perfect. Some prefixes are exceptions (the `G` for General is the cross-system catch-all, like ZIP codes that don't follow the regional grid cleanly). Some installations have custom tables that don't follow the rule at all (like a private courier service with its own routing codes). But the overwhelming majority of Banner tables follow the seven-letter rule, and learning to read it pays for itself the first day.

## What it really is

Banner table names follow a positional convention — typically 7 characters, occasionally 6 or 8 for older or newer additions. Standard format: `SAAOOOO`.

- **Position 1 — System area (one letter).** The most useful single character. `S` = Student (registration, academic history, admissions, course catalog, advising). `F` = Finance (general ledger, accounts payable, purchasing, grants). `T` = Accounts Receivable / Bursar (student finance). `P` = Payroll (wage history, deductions, pay events). `N` = Position Control (HR positions, labor distribution, jobs). `R` = Research / Financial Aid (`RPRAWRD` for award). `G` = General (cross-system: security, addresses, audit). `A` = Alumni / Advancement. `W` = Custom institutional tables (the convention at most installations; not part of Banner's distributed schema).
- **Positions 2-3 — Application within the system.** Varies by area. In Student: `B` for Banner base, `F` for Registration (`SFRSTCR`), `G` for General Person/Student (`SGBSTDN`, `SGRADVR`), `H` for Academic History (`SHRGRDE`), `R` for Course catalog (`SCBCRSE`), `P` for Person (`SPRIDEN`, `SPRADDR`). In Finance: `TV` for validation, `TB` for base tables.
- **Positions 4-7 — Object.** Names the specific record. `B*` = base/master table (`NBBPOSN`). `R*` = repeating/detail/rules table. `TV` = validation lookup (`STVTERM`, `STVMAJR`). `V*` = view. Common suffixes: `IDEN` (identification), `EMPL` (employee), `STDN` (student), `POSN` (position), `TERM` (term), `CRSE` (course).

There is a valuable sub-convention: any table name with `TV` in the middle two positions (`*TV*`) is a validation lookup table. `STVTERM` = Student validation TERM. `GTVZIPC` = General validation ZIP Code. `PTVEGRP` = Payroll validation Employee GRouP. See [[A3_validation_tables]] for the deep dive.

{{figure:prefix_anatomy}}

The convention is consistent enough that you can decode a new table name in seconds. `NBRJOBS` → `N` = Position Control, `BR` = Base Rules, `JOBS` = jobs (the position-to-job assignment table). `FTMFUND` → `F` = Finance, `TM` = Transaction Management, `FUND` = fund. `RPRAWRD` → `R` = Research/Financial Aid, `PR` = Prospective, `AWRD` = award. You don't need a data dictionary to know which domain a table lives in.

## See it — the diagram

Four Banner table names decoded into their three positional parts, each part color-coded: system area (coral), application (ink), object (medium gray). A system-area legend along the right side shows all eight system letters with their full names. `SPRIDEN` splits into S / PR / IDEN (Student → Person → identification). `SFRSTCR` splits into S / FR / STCR (Student → Faculty/Registration → student course registration). `NBBPOSN` splits into N / BB / POSN (Position Control → Base Banner → position). `FTVORGN` splits into F / TV / ORGN (Finance → validation table → organization). The visual makes the positional structure obvious: reading left to right, the domain gets more specific — exactly like the ZIP code on the envelope on the facing page.

## Show me the code

Decode real Banner table names by walking through their prefixes:

```
SPRIDEN  →  S  = Student system
            PR = Person record
            IDEN = identification
         (current name + ID per person)

SFRSTCR  →  S  = Student
            FR = Faculty/Registration
            STCR = student course registration

NBBPOSN  →  N  = Position Control
            BB = Base Banner (position master)
            POSN = position

FTVORGN  →  F  = Finance
            TV = validation table
            ORGN = organization

PHRHIST  →  P  = Payroll
            HR = HR History
            HIST = history (per pay event)

GOBEACC  →  G  = General (cross-system)
            OB = Banner Object
            EACC = e-account (security user)

STVTERM  →  S  = Student
            TV = validation table
            TERM = term code lookup

SCBCRSE  →  S  = Student
            CB = Course Base
            CRSE = course
```

The exercise is the point: decoding the prefix tells you what domain, what application, what kind of record — without any data dictionary lookup. Once you've decoded ten of these, the eleventh is guessable.

## Where intuition fails

1. **The prefix does NOT always tell you the schema.** `GOBEACC` starts with `G` (suggesting General data), and indeed it lives in the `GENERAL` schema — but the rule is not universal. Some `G`-prefixed tables live in `SATURN` because they predate the schema split. The only reliable schema lookup is `ALL_TABLES.OWNER` or the BSS schema search. See [[A4_schemas]].

2. **Custom tables don't always follow the rule.** Institution-specific tables created by a local developer might use any prefix — common conventions are `W*` or `Z*`, but local developers sometimes use Banner-style prefixes that accidentally collide with future Ellucian additions. Check the BSS schema search when you encounter an unfamiliar table.

3. **Some prefixes overlap by accident.** `SPRADDR` starts with `S` (Student system) but stores person addresses, which are cross-system in practice. The prefix tells you where the table was originally housed; the table's actual use may be broader. `SPRIDEN` itself is `S`-prefixed but is the cross-system person-identification table that every system joins through.

4. **The 4-letter object suffix is not always a noun.** Some suffixes are abbreviations (`IDEN` for identification, `EMPL` for employee, `STDN` for student). Others are exact words (`POSN` for position, `TERM` for term, `CRSE` for course). Learn the common ones and the rest become guessable — none are truly random.

5. **The `*TV*` sub-convention is the most reliable rule.** Any Banner name with `TV` in positions 2-3 is a validation lookup table. `STV*`, `GTV*`, `PTV*`, `FTV*`, `NTV*`, `ATV*` — the system-area letter changes but the `TV` middle holds across every system. This is the first thing to check when you see an unfamiliar table name.

## The one-sentence takeaway

Banner table names are seven-letter positional codes. The first letter is the system area (S=Student, F=Finance, P=Payroll, N=Position Control, G=General, R=Research/Aid, T=AR, A=Alumni). Letters 2-3 narrow to the application. The rest name the object. Read one, and you know what domain it belongs to before you even look at the columns.

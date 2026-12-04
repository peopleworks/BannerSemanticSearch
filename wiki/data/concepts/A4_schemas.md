---
slug: A4_schemas
track: A
track_name: "What is it, really"
title: "Schemas — Which Drawer the Table Lives In"
title_es: "Schemas — en qué cajón vive la tabla"
difficulty: 1
tags: [banner, oracle, schema, saturn, general, synonym, grant, namespace]
related: [A1_pidm, A2_table_names, A3_validation_tables]
hook_en: "You type `SELECT * FROM gobeacc` in your SQL editor. Oracle returns `ORA-00942: table or view does not exist`. The table definitely exists — you saw it in BSS. The problem is not whether it exists. The problem is which drawer it lives in."
hook_es: "Escribes `SELECT * FROM gobeacc` en tu editor SQL. Oracle devuelve `ORA-00942: table or view does not exist`. La tabla definitivamente existe — la viste en BSS. El problema no es si existe. El problema es en qué cajón vive."
takeaway_en: "Banner's tables are organized into Oracle schemas — SATURN (Student), GENERAL (cross-system), PAYROLL, FIMSMGR (Finance), TAISMGR (AR), FAISMGR (Financial Aid). To query a table from outside its schema, you need the schema prefix (`GENERAL.GOBEACC`) or a public synonym. `ORA-00942` is not the same as 'the table does not exist' — it means Oracle cannot find or access the table with the name you gave. Check the BSS schema search first."
takeaway_es: "Las tablas de Banner están organizadas en schemas de Oracle — SATURN (Student), GENERAL (cross-system), PAYROLL, FIMSMGR (Finance), TAISMGR (AR), FAISMGR (Financial Aid). Para consultar una tabla desde fuera de su schema, necesitas el prefijo de schema (`GENERAL.GOBEACC`) o un sinónimo público. `ORA-00942` no es lo mismo que 'la tabla no existe' — significa que Oracle no puede encontrar o acceder a la tabla con el nombre que diste. Revisa el buscador de schemas de BSS primero."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A wall of vintage wooden filing cabinets with labeled drawers ('SATURN', 'GENERAL', 'PAYROLL', 'FIMSMGR'); one drawer pulled out showing folders (table names) inside; a small index card sticking out reading 'GOBEACC → GENERAL drawer'."
    scene: >-
      A small office records room at golden hour, a wall of vintage wooden
      filing cabinets stretching across the frame, each drawer labeled in coral
      with a different Banner schema name on a brass nameplate ("SATURN,"
      "GENERAL," "PAYROLL," "FIMSMGR," "TAISMGR"). One drawer — labeled
      "GENERAL" — is pulled partway out, revealing a row of manila folders
      standing upright, their tabs visible: "GOBEACC," "GORADID," "GOREMAL,"
      "GTVZIPC." A small handwritten index card on a desk in the foreground
      reads "Looking for GOBEACC? Not in SATURN — it's in GENERAL." A brass
      desk lamp casts warm amber light across the cabinets, deep navy shadows in
      the corners. No people. Painterly, records-room aesthetic.
  - id: schema_map
    kind: svg
    beat: "what it really is"
    builder: a4_schema_map
    caption: "Five labeled boxes representing schemas (SATURN, GENERAL, PAYROLL, FIMSMGR, TAISMGR), each containing chips of the tables that live there; an arrow showing a cross-schema join (SATURN.SPRIDEN to GENERAL.GOBEACC on PIDM); a strip at the bottom showing the public synonym that lets the unqualified name resolve."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You type `SELECT * FROM gobeacc` in your SQL editor. Oracle returns `ORA-00942: table or view does not exist`. The table definitely exists — you saw it in BSS. The problem is not whether it exists. The problem is which drawer it lives in.

## The everyday analogy

Walk into the records room of any office that still keeps paper files. The wall is lined with filing cabinets. Each cabinet has multiple drawers, and each drawer has a label: "Personnel A-G," "Personnel H-M," "Personnel N-Z," "Vendor Contracts," "Old Tax Returns 2010-2019."

Now imagine you are sent to find the personnel file for "Margaret Chen." You walk in knowing two things: her name, and that you need her personnel file. You can find it because you know the file is in the personnel drawers, and you know alphabetical order. But if you didn't know it was in the "personnel" drawers, you might pull the "Vendor Contracts" drawer first, find nothing, and conclude "Margaret Chen has no file" — when really the file exists, you were just searching the wrong drawer.

{{figure:hero}}

Banner is the records room. Each Oracle **schema** is a drawer. The drawers are labeled — `SATURN`, `GENERAL`, `PAYROLL`, `FIMSMGR`. The tables are the folders inside the drawers. To find a specific table, you need to know which drawer it lives in. A `SELECT * FROM gobeacc` is "open the default drawer and look for GOBEACC" — and if your default drawer is `SATURN`, the file is not there. The folder exists, but in another drawer. You need to either name the drawer explicitly (`SELECT * FROM general.gobeacc`) or have the filing system set up to look in multiple drawers automatically — Oracle **synonyms**, the records room's cross-reference index.

Like the records room, knowing which drawer holds what is half the job. The other half is having the keys to open the drawer — Oracle **grants**, the permissions that say which users can read which schemas.

## What it really is

An Oracle **schema** is a namespace — a collection of tables, views, sequences, and other objects owned by a specific database user. Every table belongs to exactly one schema. The fully-qualified name is `SCHEMA.TABLE`.

The most common Banner schemas:

- **`SATURN`** — the Student system. Most `S*`-prefixed tables (`SPRIDEN`, `SGBSTDN`, `SFRSTCR`, `SCBCRSE`, `STVTERM`, etc.) live here. The biggest schema by both row count and table count.
- **`GENERAL`** — cross-system tables. `GOBEACC` (Banner username to PIDM), `GORADID` (additional IDs), `GOREMAL` (email addresses), `GTVEMAL` (email types), `GTVZIPC` (ZIP codes). The `GOBEACC`-in-`GENERAL` pitfall: `GOBEACC`'s prefix looks like it should be in `GENERAL` (and it is), but many newcomers assume it lives in `SATURN` alongside other person tables — and get `ORA-00942`.
- **`BANSECR`** — Banner security. `GURUCLS` (class membership), `GURUOBJ` (object grants), `GUVUACC` (every path to every object).
- **`PAYROLL`** — payroll tables. `PHRHIST` (pay history), `PEBEMPL` (employee base). Some installations place these under different schema names; verify locally.
- **`FIMSMGR`** — Finance Management. Finance and General Ledger tables.
- **`TAISMGR`** — Accounts Receivable / Tax. `TBRACCD` (AR transactions), `TBBDETC` (detail codes).
- **`POSNCTL`** — Position Control. `NBBPOSN`, `NBRJOBS`, `NBRPLBD`.
- **`FAISMGR`** — Financial Aid. `RPRAWRD`, `RORSTAT`, etc.

**Synonyms** are aliases that map an unqualified name to a fully-qualified one. `CREATE PUBLIC SYNONYM gobeacc FOR general.gobeacc` lets every user write `SELECT * FROM gobeacc` and have Oracle automatically resolve to `general.gobeacc`. Most Banner installations create public synonyms for the most-used tables, which is why `SELECT * FROM sgbstdn` "just works" — there's a synonym pointing to `saturn.sgbstdn`.

**Grants** are permissions. Your database user must have `SELECT` privileges on a table to read it. Banner ships with standard role-based grants (`BAN_DEFAULT_M` etc.), and reporting users typically have read access to most tables through these roles. If you get `ORA-00942` and the table exists in BSS, the most likely causes are: (1) missing synonym in the current environment, or (2) missing grants for your user.

{{figure:schema_map}}

**`ALL_TABLES`** is the Oracle data dictionary view that lists every table you have access to. `SELECT owner, table_name FROM all_tables WHERE table_name = 'GOBEACC'` returns the schema. The BSS schema search at `bss.peopleworksservices.com` is faster and more readable, but `ALL_TABLES` is the SQL fallback when you are already in the database.

## See it — the diagram

Five labeled boxes, one per schema: `SATURN` (with `SGBSTDN`, `SPRIDEN`, `SFRSTCR`, `SCBCRSE` chips), `GENERAL` (with `GOBEACC`, `GORADID`, `GOREMAL` chips), `PAYROLL` (with `PHRHIST`, `PEBEMPL` chips), `FIMSMGR` (with `FOBAPPD`, `FTVORGN` chips) and `TAISMGR` (with `TBRACCD`, `TBBDETC` chips). A coral arrow labeled `JOIN PIDM` runs from `SATURN.SPRIDEN` to `GENERAL.GOBEACC`: the cross-schema join behind security reports. At the bottom, a strip reads `PUBLIC SYNONYM gobeacc -> general.gobeacc`. The visual says: the tables don't all live in one bucket; cross-schema joins are normal; synonyms make them practical.

## Show me the code

**Find which schema owns a table:**
```sql
-- Oracle's data dictionary — the system catalog.
-- ALL_TABLES lists tables your current user can see.
SELECT owner, table_name
FROM   all_tables
WHERE  table_name = 'GOBEACC';
-- Returns: GENERAL  GOBEACC
```

**Query a table by its fully-qualified name:**
```sql
-- The schema prefix is the drawer name.
-- This works regardless of synonyms.
SELECT g.gobeacc_username, g.gobeacc_pidm
FROM   general.gobeacc g
WHERE  g.gobeacc_username = 'JSMITH';
```

**Query the same table via synonym (the usual case):**
```sql
-- A PUBLIC synonym makes the unqualified name work for everyone.
-- Most Banner installations have these for common tables.
SELECT gobeacc_username, gobeacc_pidm
FROM   gobeacc                       -- resolved via synonym
WHERE  gobeacc_username = 'JSMITH';
```

**Cross-schema join (when the synonym is missing or for safety):**
```sql
-- A security-audit query joining SATURN tables to a GENERAL table.
-- Use schema prefix on the GENERAL one for safety.
SELECT s.spriden_id, s.spriden_last_name, g.gobeacc_username
FROM   saturn.spriden s
JOIN   general.gobeacc g
       ON g.gobeacc_pidm = s.spriden_pidm
WHERE  s.spriden_change_ind IS NULL
  AND  s.spriden_entity_ind = 'P';
```

The **BSS schema search** at `bss.peopleworksservices.com` lets you type any table name and returns its schema, description, and column list. Use it as the primary lookup — it is more reliable than guessing the schema from the table-name prefix (see [[A2_table_names]] for why the prefix alone is not enough).

## Where intuition fails

1. **The table-name prefix does NOT always tell you the schema.** `GOBEACC` starts with `G` (suggesting General), and indeed it lives in `GENERAL` — but the rule is not universal. Some `G`-prefixed tables live in `SATURN` because they predate the schema split. The only reliable lookup is `ALL_TABLES.OWNER` or the BSS schema search.

2. **Missing synonyms break old reports moving to new environments.** A report that works in production (where a PUBLIC SYNONYM exists) breaks in test (where the synonym was never created). The error is `ORA-00942 table or view does not exist` — same as if the table genuinely didn't exist. Always test reports in the target environment before promoting.

3. **`ORA-00942` does not distinguish "no such table" from "you don't have permission."** Oracle deliberately returns the same error to avoid revealing the existence of tables you can't read. If you know a table exists (via BSS) and your query errors with `ORA-00942`, the next thing to check is your user's grants on that schema.

4. **Cross-schema joins work but can be slow.** Oracle handles them, but the optimizer may not have statistics on tables in schemas it doesn't usually consider together. If a cross-schema query is slow, run `EXPLAIN PLAN` and look for surprising full-table scans. Sometimes manually pre-filtering one side via a subquery helps.

5. **Schema names sometimes differ by installation.** Banner ships with standard schemas, but DBAs can rename them or create custom schemas for institution-specific data. Your institution may have its own schema, often named after the college, for custom tables. The BSS schema search covers the institution-specific names alongside the Ellucian-standard ones.

## The one-sentence takeaway

Banner's tables are organized into Oracle schemas — SATURN (Student), GENERAL (cross-system), PAYROLL, FIMSMGR (Finance), TAISMGR (AR), FAISMGR (Financial Aid). To query a table from outside its schema, you need the schema prefix (`GENERAL.GOBEACC`) or a public synonym. `ORA-00942` is not the same as "the table does not exist" — it means Oracle cannot find or access the table with the name you gave. Check the BSS schema search first.

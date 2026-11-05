---
slug: J1_how_we_built_bss
track: J
track_name: "Under the hood: build your own"
title: "How We Built Banner Schema Search, and How You Can Build Your Own"
title_es: "Cómo construimos Banner Schema Search, y cómo puede construir el suyo"
difficulty: 2
tags: [bss, data-dictionary, all_tab_comments, all_col_comments, foreign-keys, bm25, search, python, jinja2, build-your-own, postgres]
related: [A2_table_names, A4_schemas, C3_oracle_to_postgres, H2_finding_consolidation_candidates]
hook_en: "Banner Schema Search is three plain SQL queries against the Oracle data dictionary, a Python build of under 2,000 lines, and one HTML file that searches more than a hundred thousand columns in the browser. No server, no database connection when people use it. This article shows every step, the architecture, the search technology, and how to point the same build at your own database."
hook_es: "Banner Schema Search son tres consultas SQL simples contra el diccionario de datos de Oracle, un build en Python de menos de 2,000 líneas y un solo archivo HTML que busca en más de cien mil columnas dentro del navegador. Sin servidor y sin conexión a la base de datos cuando la gente lo usa. Este artículo muestra cada paso, la arquitectura, la tecnología de búsqueda y cómo apuntar el mismo build a su propia base de datos."
takeaway_en: "Banner already documents itself: every table and column carries an Ellucian description in the Oracle data dictionary. Export it with three queries, index it once with BM25 plus Banner-aware synonyms, embed the result in one HTML file, and the whole schema becomes searchable in plain English, with no server and no access to anyone's data."
takeaway_es: "Banner ya se documenta solo: cada tabla y cada columna trae una descripción de Ellucian en el diccionario de datos de Oracle. Expórtelo con tres consultas, indéxelo una vez con BM25 y sinónimos de Banner, incrústelo en un solo HTML, y todo el esquema se vuelve buscable en inglés simple, sin servidor y sin acceso a los datos de nadie."
figures:
  - id: architecture
    kind: svg
    beat: "The architecture"
    builder: j1_architecture
    caption: "Three dictionary queries become three text files. A Python build parses, categorizes, indexes, relates and validates them, then embeds everything in one HTML file. The browser does the rest; an AI provider is optional and only ever sees schema context."
  - id: search_pipeline
    kind: svg
    beat: "How the search works"
    builder: j1_search_pipeline
    caption: "What happens to the query 'employee hire date': tokens, Banner synonyms, a BM25 lookup over one document per table and per column, name boosts, a fuzzy rescue for misspelled words, and a ranked list. PEBEMPL.PEBEMPL_FIRST_HIRE_DATE comes first."
status: written
author: "Pedro Hernández"
created: 2026-11-04
---

## Contents

- [Goal](#beat-goal)
- [The idea: Banner already documents itself](#beat-the-idea-banner-already-documents-itself)
- [Step 1: three queries against the data dictionary](#beat-step-1-three-queries-against-the-data-dictionary)
- [Step 2: the Python build](#beat-step-2-the-python-build)
- [The architecture](#beat-the-architecture)
- [How the search works](#beat-how-the-search-works)
- [What else rides on the same data](#beat-what-else-rides-on-the-same-data)
- [Build your own in six steps](#beat-build-your-own-in-six-steps)
- [Feed it something else](#beat-feed-it-something-else)
- [Public and internal builds](#beat-public-and-internal-builds)
- [Watch out](#beat-watch-out)
- [The one-sentence takeaway](#beat-the-one-sentence-takeaway)

## Goal

Every report writer at a Banner school has asked the same question a thousand times: *which table has this, and what is the column called?* The answer is usually tribal knowledge, an old spreadsheet, or a search through Ellucian documentation that does not know your local objects.

Banner Schema Search (BSS) answers it in a search box. Type `employee hire date` and the first result is `PEBEMPL.PEBEMPL_FIRST_HIRE_DATE`, with its description, its table, the module it belongs to, and the tables it joins to.

This article is the full recipe. When you finish it you will know exactly how BSS is made, why it needs no server and no database connection, and what you would change to build your own version for your school, for Banner SaaS on PostgreSQL, or for a completely different database.

## The idea: Banner already documents itself

Ellucian ships a description for almost every Banner table and column, and Oracle stores those descriptions in its data dictionary, next to the definitions. `PEBEMPL_FIRST_HIRE_DATE` carries a comment that says what it means. `SPRIDEN` carries one that says it is the person identification table. Nobody has to write a data dictionary for Banner: it is already in the database, waiting to be read.

So BSS does not read your data. It reads the database's description of itself: names, comments and declared relationships. That decision drives everything else. Because there are no rows, there is nothing private to protect at run time, the result can be a static file, and anyone at any Banner school can build the same thing from their own dictionary.

## Step 1: three queries against the data dictionary

Run these as any account that can see the Banner owners (SQL Developer, SQL*Plus, or any Oracle client) and export each result as a pipe-delimited text file. The owner list matters, see [Watch out](#beat-watch-out).

**File 1, `table_info.txt`: every table and view, with its description.**

```sql
SELECT TRIM(table_name) || '|' || table_type || '|' ||
       TRIM(NVL(comments, '(no comments)'))
FROM   all_tab_comments
WHERE  owner IN ('SATURN','GENERAL','PAYROLL','POSNCTL','FIMSMGR',
                 'FAISMGR','TAISMGR','ALUMNI','BANINST1','BANSECR')
ORDER BY table_name;
```

**File 2, `field_info.txt`: every column, with its description.** This is the big one, well over a hundred thousand rows.

```sql
SELECT TRIM(c.table_name) || '|' || c.column_name || '|' ||
       TRIM(NVL(c.comments, '(no comments)'))
FROM   all_col_comments c
WHERE  c.owner IN ('SATURN','GENERAL','PAYROLL','POSNCTL','FIMSMGR',
                   'FAISMGR','TAISMGR','ALUMNI','BANINST1','BANSECR')
ORDER BY c.table_name, c.column_name;
```

**File 3, `relationships.txt`: the foreign keys Oracle knows about** (optional).

```sql
SELECT cc.table_name || '|' || cc.column_name || '|' ||
       rc.table_name || '|' || rc.column_name || '|' || c.constraint_name
FROM   all_constraints  c
JOIN   all_cons_columns cc ON cc.constraint_name = c.constraint_name
                          AND cc.owner           = c.owner
JOIN   all_cons_columns rc ON rc.constraint_name = c.r_constraint_name
                          AND rc.owner           = c.r_owner
                          AND rc.position        = cc.position
WHERE  c.constraint_type = 'R'
  AND  c.owner IN ('SATURN','GENERAL','PAYROLL','POSNCTL','FIMSMGR',
                   'FAISMGR','TAISMGR','ALUMNI','BANINST1','BANSECR')
ORDER BY cc.table_name, cc.column_name;
```

In SQL*Plus, spool each one to a file:

```sql
SET LINESIZE 2000 PAGESIZE 0 FEEDBACK OFF HEADING OFF TRIMSPOOL ON
SPOOL table_info.txt
-- paste query 1 here
SPOOL OFF
```

In SQL Developer: run the query, right-click the grid, Export, format Text, delimiter `|`.

That is all the input BSS needs. Three text files with lines like these:

```text
PEBEMPL|TABLE|Employee Base Table
PEBEMPL|PEBEMPL_FIRST_HIRE_DATE|The date the employee was first hired.
GURAOBJ|GURAOBJ_SYSI_CODE|GTVSYSI|GTVSYSI_CODE|FK1_GURAOBJ_INV_GTVSYSI_CODE
```

**On Banner SaaS (PostgreSQL)** the same information lives in the PostgreSQL catalog. These are a starting point; we have not yet run them against a Banner SaaS instance, so check the schema names there first.

```sql
-- tables and views
SELECT UPPER(c.relname) || '|' ||
       CASE c.relkind WHEN 'v' THEN 'VIEW' WHEN 'm' THEN 'VIEW' ELSE 'TABLE' END || '|' ||
       COALESCE(obj_description(c.oid, 'pg_class'), '(no comments)')
FROM   pg_class c
JOIN   pg_namespace n ON n.oid = c.relnamespace
WHERE  n.nspname IN ('saturn','general','payroll','posnctl','fimsmgr',
                     'faismgr','taismgr','alumni','baninst1','bansecr')
  AND  c.relkind IN ('r','p','v','m')
ORDER BY 1;

-- columns
SELECT UPPER(c.relname) || '|' || UPPER(a.attname) || '|' ||
       COALESCE(col_description(c.oid, a.attnum), '(no comments)')
FROM   pg_attribute a
JOIN   pg_class c     ON c.oid = a.attrelid
JOIN   pg_namespace n ON n.oid = c.relnamespace
WHERE  n.nspname IN ('saturn','general','payroll','posnctl','fimsmgr',
                     'faismgr','taismgr','alumni','baninst1','bansecr')
  AND  c.relkind IN ('r','p','v','m')
  AND  a.attnum > 0 AND NOT a.attisdropped
ORDER BY 1;
```

## Step 2: the Python build

`python build.py` turns the three files into the site in a few seconds. It is plain Python plus one library (Jinja2), in six stages:

1. **Parse** (`src/parser.py`). Reads the pipe-delimited files, joins descriptions that were wrapped onto a second line, and builds one record per table with its columns in order.
2. **Categorize** (`src/categorizer.py`). Assigns each object to a Banner module from its name. Banner names are not random: the first letter is the system (S Student, P Payroll and HR, F Finance, R Financial Aid, T Accounts Receivable, A Advancement, G General, N Position Control), and a few longer prefixes are mapped explicitly. See [[A2_table_names]]. The home page groups the schema into 14 modules this way.
3. **Index** (`src/indexer.py`). Builds the search index described below: a BM25 inverted index where every table and every column is a document, 81 Banner-aware synonym entries, and a trigram index for misspellings.
4. **Relate** (`src/relationships.py`). Banner declares very few foreign keys, so BSS does not depend on them. It reads the ones that exist from `relationships.txt` and adds 62 naming rules that Banner follows everywhere: a column ending in `_PIDM` points to `SPRIDEN`, `_TERM_CODE` to `STVTERM`, `_CAMP_CODE` to `STVCAMP`, and so on. Declared and inferred relationships are merged, and each table learns which tables it points to and which tables point to it.
5. **Validate**. Before anything ships, the build checks that every column used by the visual query builder's blocks really exists in the schema. A typo stops the build instead of reaching a user.
6. **Render** (`src/generator.py`). Loads the knowledge files (business cases, security cases, ready-to-run reports), serializes the schema, the index, the relationships and the knowledge as JSON, and lets Jinja2 place all of it inside one HTML template that also carries the application's JavaScript.

The output is `docs/index.html`: one self-contained file of about 20 MB. Open it from a laptop, a shared drive or any static web host; it needs nothing else.

## The architecture

{{figure:architecture}}

Read it left to right. The database is touched once, when someone runs the three queries. Everything after that is files. The person using BSS only ever downloads a web page, and the page never opens a connection to any database. The optional AI feature is the only thing that talks to the outside, it uses the visitor's own key, and it is off until they turn it on.

## How the search works

{{figure:search_pipeline}}

Search is classic information retrieval, not AI. It runs entirely in the browser, in milliseconds:

1. **Tokenize and stem.** The query is lowercased, split into words, stop words are dropped, and a light stemmer first turns plurals into singulars and then trims one common ending, so `employees` meets `employee` and `dates` meets `date`. The browser and the build use the same stemmer, word for word.
2. **Expand with Banner synonyms.** People type `employee`; Banner says `EMPL` and `PEBEMPL`. A dictionary of 81 Banner-aware entries adds those terms at a lower weight (0.4, against 1.0 for the words the user typed). The search page shows every added term as a chip you can switch off.
3. **BM25 lookup.** BM25 is the ranking formula behind most search engines: a word counts more when it is rare across the schema (inverse document frequency) and when it is a large part of a short description (term frequency, normalized by length). BSS uses the standard parameters k1 = 1.5 and b = 0.75. Each table is a document (its name plus its description) and so is each column, which is why a search can land directly on a column. The scores are computed once at build time and stored in the index, so the browser only adds numbers.
4. **Name boosts.** If what you typed is a table or column name, or part of one, that object gets a large boost (+15 for an exact name, +3 or +4 for a partial one). Typing `SPRIDEN` always puts SPRIDEN first.
5. **Fuzzy rescue.** A word that is not in the index at all (`emplyee`) is matched to known words by character trigrams; candidates with a similarity above 0.25 and a similar length are used at half weight. Words that are in the index are never fuzzed, so correct queries stay precise.
6. **Rank.** Table and column scores are summed and sorted, and each result shows its module, its description and its joins.

Two details keep the index small enough for a browser: words that appear in more than 40% of all documents carry no information and are left out, and each word keeps only its best 150 matches.

## What else rides on the same data

Once the whole schema is in the page, other tools come almost for free, because they all reuse the same embedded dictionary:

- **SQL Explainer and validator.** Paste a query and BSS parses it, explains each join in plain English, and checks every table and column against the schema, so a phantom column is caught before Argos or Oracle reports it. Set the target to PostgreSQL and it also flags Oracle-only syntax that would break on Banner SaaS (see [[C3_oracle_to_postgres]]).
- **Banner Lego.** A visual query builder whose blocks are validated against the schema at build time.
- **Ready-to-run reports and knowledge cases.** Plain files (`data/reports/*.sql`, `data/business_cases.txt`, `data/security_cases.txt`) that the build embeds. Anyone can add one; the header format is the contract.
- **Ask in Plain English (optional).** With an AI key of your own, BSS picks the ten or so most relevant tables using the same search, adds their columns, joins and the matching knowledge cases, and asks the model for SQL. The model receives your question and that slice of the dictionary. It never receives rows, because the page has no connection to a database, and the page redacts things like email addresses and ids from anything you paste before it is sent.

## Build your own in six steps

1. **Get the source.** BSS is free; the link to the code is on the BSS Help page. You need Python 3.8 or later and `pip install jinja2`.
2. **Run the three queries** from Step 1 against your Banner database and export the pipe-delimited files.
3. **Put the files in `data/`**, replacing the ones that are there.
4. **Build:** `python build.py`. It prints how many tables, columns, modules and relationships it found, and stops if a builder block references a column your schema does not have.
5. **Open `docs/index.html`** in a browser and search for something you know is there.
6. **Share it.** Copy the file to a shared drive, put it on an internal web server, or publish it as a static site. There is nothing to install for the people who use it.

To make it yours: add your local synonyms to `BANNER_SYNONYMS` in `src/indexer.py`, add naming rules for your local columns in `src/relationships.py`, and add your own reports to `data/reports/` with the header block (`REPORT_ID`, `TITLE`, `CATEGORY`, `TABLES`, `SEVERITY`, `DESCRIPTION`, `WHEN_TO_USE`, `CAVEATS`). `python scripts/check_example.py your_report.sql` checks a new report before you add it: header, tables and columns that exist, no local objects, portable SQL, no personal data.

## Feed it something else

Nothing in the build is specific to Oracle. It only needs three files in the same shape: `NAME|TABLE or VIEW|description`, `TABLE|COLUMN|description`, `CHILD|COLUMN|PARENT|COLUMN|constraint`. Anything that can produce them can feed it:

- **Banner SaaS on PostgreSQL**: the catalog queries above.
- **SQL Server**: `sys.tables`, `sys.views`, `sys.columns` and the `MS_Description` extended property, plus `sys.foreign_key_columns`.
- **A data warehouse or an operational data store**: its own catalog, or a spreadsheet of documented columns exported as pipe-delimited text.
- **Another ERP**: the same three queries against its dictionary. Replace the synonyms, the naming rules and the module prefixes with that system's conventions, and the search, the validator and the builder work unchanged.

## Public and internal builds

The schema is the same for every Banner school, so it is safe to publish. What one school has measured about itself is not. BSS keeps the two apart on purpose:

- `python build.py` makes the **public** build: schema, technique, examples. It is the default, so forgetting a flag leaks nothing, and a guard scans the finished page and refuses to write it if anything institution-specific slipped in.
- An **internal** build adds facts measured on a school's own database, such as columns that exist but are always empty. Those come from Oracle's optimizer statistics (`ALL_TAB_COL_STATISTICS.NUM_NULLS`), which describe the data without reading a single row, and they stay inside the institution.

## Watch out

1. **The account decides what you see.** The dictionary views starting with `ALL_` only show objects the account has privileges on. Our first extract used a security account with no grants on Financial Aid, Accounts Receivable and Advancement, so `RPRAWRD`, `TBRACCD` and `AMRCONT` were simply missing. Compare your table count per owner with what you expect before you build.
2. **Local objects have no comments.** Tables your school created often carry `(no comments)`, so search can only find them by name. Adding comments to local objects (`COMMENT ON TABLE ... IS ...`) makes them searchable for everyone.
3. **Inferred joins are hints.** The naming rules are right for Banner's own objects, but a local column that happens to end in `_CODE` may point somewhere else. Most joins BSS shows come from the naming rules, not from declared keys; check them before you trust them in a report.
4. **Refresh after every Banner upgrade.** Upgrades add tables and columns. Re-run the three queries and rebuild; it takes minutes.
5. **Keep measured data out of the public build.** Row counts, null profiles and audit findings describe your institution, not Banner. They belong in an internal build only.

## The one-sentence takeaway

Banner already documents itself: every table and column carries an Ellucian description in the Oracle data dictionary. Export it with three queries, index it once with BM25 plus Banner-aware synonyms, embed the result in one HTML file, and the whole schema becomes searchable in plain English, with no server and no access to anyone's data.

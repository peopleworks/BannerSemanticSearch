# Banner & Argos — Feynman Wiki

> **Plain-English, diagram-rich explanations of how Banner and Argos actually work.**
> The learning companion to [Banner Semantic Search](https://bss.peopleworksservices.com).

This is **wiki #2** built on the Feynman Wiki engine — wiki #1 was Windmill.
This file is the *catalog*: the map of every planned article. It is meant to
live in the new wiki repo as `data/concepts/_README.md`.

---

## What this wiki is — and how it relates to Banner Semantic Search

Banner Semantic Search (BSS) is a **reference and tooling** product: search a
table, validate a query, build SQL with Banner Lego, run a security audit. It
answers *"find it, check it, build it."*

This wiki answers the other half: ***"understand it."*** It teaches how Banner
and Argos actually work — the mental models, the canonical joins, the gotchas —
in short, illustrated, seven-beat articles. The two are **siblings, not
rivals**:

- **BSS → Wiki.** A pitfall flagged by the BSS SQL Explainer links to the wiki
  article that *teaches* that pitfall — the same `ref` cross-link pattern the
  Windmill Explainer's `rules.py` already uses.
- **Wiki → BSS.** An article that names a table or a join links into BSS so the
  reader can look it up or build it with Banner Lego.

The wiki is a **separate site**, built by the Feynman Wiki engine — *not* bolted
into the BSS HTML. BSS launches on its own; the wiki is its teaching companion.

---

## The content already exists

Most of this catalog is not new writing — it is **distillation**. BSS already
encodes the entire Banner/Argos curriculum, tersely: 15+ SQL Explainer pitfall
rules, the Argos Cheatsheet patterns, the canonical joins Banner Lego teaches,
45 business/security cases, and (via the Argos pilot) 195 production reports.

Every article below names where its raw material already lives. The job is to
turn a *terse rule* into a *taught lesson*.

---

## How each article is built — the seven beats

Every article body is seven `## ` sections (see the engine's `_TEMPLATE.md`):

1. **The hook** — one provocative line.
2. **The everyday analogy** — something physical and familiar.
3. **What it really is** — the Banner/Argos mechanism, in plain words.
4. **See it — the diagram** — the structural picture.
5. **Show me the code** — the minimal real SQL.
6. **Where intuition fails** — the gotcha.
7. **The one-sentence takeaway.**

3–5 figures per article, each placed at the beat it serves. SVG diagrams are
code-generated (`figures.py`); analogy scenes are raster. The house style
carries over from wiki #1. Slugs start with the track letter + number: `A1_`,
`E3_`, …

---

## The seven tracks

- **A — What is it, really** · the mental models Banner assumes you already have
- **B — The canonical joins** · how Banner data actually connects
- **C — From generic SQL to Banner** · the translation guide for a SQL Server brain
- **D — The craft of Argos** · writing reports that survive production
- **E — Where intuition fails** · the gotchas — the heart of the wiki
- **F — From Banner to a warehouse** · OLTP vs OLAP, facts and dimensions, the
  star schema — the theory the college warehouse will be built on (Kimball-flavored)
- **G — Building a college warehouse** · the ordered playbook · the
  college's Data Warehouse initiative, written as a guide. Each step is a
  Windmill flow; cross-links into wiki #1 (WindmillExplainer) freely

---

## The catalog

Status: ✅ written · ✍️ drafted · ⬜ planned   ·   ★ = Slice 1 (start here)

### Track A — What is it, really

| Slug | Article | Seeded from |
|---|---|---|
| ★ `A1_pidm` | PIDM — the number behind every person | BSS · every Banner Lego join is on PIDM |
| `A2_table_names` | Reading a Banner table name — the seven-letter code | new — the convention implicit across all of BSS |
| `A3_validation_tables` | STV\* and GTV\* — Banner's code dictionaries | BSS · Ask Banner module grid · schema search |
| `A4_schemas` | Schemas — which drawer the table lives in | BSS · the `GOBEACC`-in-`GENERAL` pitfall · README extraction list |
| ★ `A5_effective_dating` | Effective dating — why Banner never forgets | BSS · Banner Lego `MAX(eff_term)` blocks |
| `A6_argos_xrayed` | Argos, X-rayed — the DataBlock, the Report, the parameters | BSS · Argos Cheatsheet · the `argos_tool` project |

### Track B — The canonical joins

| Slug | Article | Seeded from |
|---|---|---|
| `B1_join_by_pidm` | Joining by PIDM — SPRIDEN and the universal key | BSS · Banner Lego · SR003 / SR012 |
| `B2_term_crn` | TERM_CODE + CRN — the registration compound key | BSS · Banner Lego "Student + Courses + Term" recipe |
| ★ `B3_effective_max` | The MAX() subquery — getting the row that's current | BSS · Banner Lego `NBRJOBS` / `SCBCRSE` recipes |
| `B4_double_spriden` | The double SPRIDEN — naming two people in one query | BSS · Banner Lego "Student + Primary Advisor" recipe |
| `B5_security_join` | The security audit join — GURACLS done right | BSS · SR003 / SR012 · "Security User + Classes" recipe |
| `B6_catalog_vs_section` | Catalog vs section — SCBCRSE and SSBSECT | BSS · Banner Lego course recipes |

### Track C — From generic SQL to Banner

| Slug | Article | Seeded from |
|---|---|---|
| `C1_oracle_idioms` | Banner runs on Oracle — the dialect you'll meet | BSS · SQL Explainer dialect hints · Argos Cheatsheet |
| `C2_sqlserver_to_oracle` | From SQL Server to Oracle — translating your instincts | BSS · SQL Explainer (16-pattern detector) |
| `C3_oracle_to_postgres` | From Oracle to PostgreSQL — the Banner SaaS migration | BSS · SQL Explainer (15-pattern detector) · "Cloud reality check" |
| `C4_legacy_joins` | From (+) to ANSI — retiring Oracle's old outer join | BSS · SQL Explainer · the STU1044D legacy-join cleanup |

### Track D — The craft of Argos

| Slug | Article | Seeded from |
|---|---|---|
| ★ `D1_argos_parameters` | Argos parameters — `:main_`, `:lcl_`, `:dbn_` | BSS · Argos Cheatsheet |
| `D2_argos_assembles` | How Argos assembles your query — filters on the WHERE | BSS · Argos behavior · §6 of the SQL deep-dive |
| `D3_seven_patterns` | Seven patterns every Argos report needs | BSS · Argos Cheatsheet (the 7 copy-ready patterns) |
| `D4_shared_datablocks` | Shared DataBlocks — one SQL, many reports | a financial aid multi-layout report family (UNION ALL + discriminator) |
| `D5_ledger_balances` | Ledger balances you can prove: FGBGENL, FGBOPAL and FGBTRND, the operating sign, five checks, the All funds box with Auto Select, a Banded report's print flags | written 2026-12-04, from the Harmony Falls Ledger Balances and Ledger Transactions DataBlocks (a GASB question on the Evisions forum) |

### Track E — Where intuition fails

| Slug | Article | Seeded from |
|---|---|---|
| ★ `E1_phantom_inner_join` | The phantom INNER JOIN — when a WHERE breaks your LEFT JOIN | ✅ **written** — the May 2026 SQL deep-dive · the STU1044D bug |
| ★ `E2_spriden_change_ind` | SPRIDEN without CHANGE_IND — the duplicate-name trap | BSS · SQL Explainer pitfall rule |
| `E3_phrhist_disp` | PHRHIST without DISP — in-progress vs posted payroll | BSS · SQL Explainer pitfall rule |
| `E4_listagg_overflow` | LISTAGG overflow — the list that silently truncates | BSS · SQL Explainer rule · SR reports use `ON OVERFLOW` |
| `E5_soft_deletes` | Soft deletes — the rows that aren't really gone | BSS · SQL Explainer · SR reports (`audit_action <> 'D'`) |
| `E6_effective_date_trap` | The effective-date trap — joining to yesterday's row | BSS · SQL Explainer · pairs with `A5` / `B3` |
| `E7_positive_filter_trap` | The `> 0` trap — the filter that drops reversals | BSS · SQL Explainer rule (`PHRHIST_GROSS > 0`) |

### Track F — From Banner to a warehouse · concept articles

| Slug | Article | Status |
|---|---|---|
| ★ `F0_what_a_college_reports` | What one college actually reports today — and where the warehouse should land first | ✅ **written** — refreshed against the 670-DataBlock production extract |
| `F1_why_a_warehouse` | Why a warehouse? OLTP vs OLAP — and the cost of asking Banner an analytic question | ✅ **written** — workshop/exhibit analogy |
| `F2_facts_dimensions` | Facts, dimensions, measures — the multidimensional view | ✅ **written** — photograph + EXIF analogy |
| `F3_star_schema` | The star schema — one fact, many dimensions, and the grain | ✅ **written** — bicycle-wheel analogy |
| `F4_slowly_changing` | Slowly-changing dimensions — keeping history (types 1/2/3) · pairs with `A5` | ⬜ planned (G4 cross-links to it as "if it exists") |
| `F5_etl_from_banner` | ETL from Banner — moving data on a schedule, with Windmill | ⬜ planned |
| `F6_semantic_layer` | The semantic layer — where Argos, Power BI & dashboards sit | ⬜ planned |

### Track H — DataBlock architecture & engineering decisions

| Slug | Article | Status |
|---|---|---|
| `H1_one_to_one_vs_consolidated` | One-to-one vs consolidated DataBlocks — the architectural choice | ✅ written |
| ★ `H2_finding_consolidation_candidates` | Finding consolidation candidates — programmatic similarity across the catalog (v1 architecture + v2.3 evolution note) | ✅ written |
| `H3_safe_consolidation_migration` | The safe migration recipe — 5 phases from inventory to deprecation | ✅ written |
| `H4_when_one_to_one_wins` | When one-to-one wins — governance, audit, divergence, cadence | ✅ written |
| ★ `H5_running_argos_similarity` | Running Argos Similarity v2.3 — the operational guide (how to run, recommended workflow, every output column explained, six gotchas) | ✅ written |

### Track I — Beyond direct SQL: Ethos & the integration layer

> Track I was added 2026-06-03 in response to external Banner-community discovery of BSS.
> A senior Banner admin from another institution asked about Ethos-to-Banner integration;
> BSS focuses on direct SQL/Argos, so Ethos became a teaching gap worth closing.
> Audience: the Banner SQL/Argos practitioner who has never touched Ethos but needs to
> engage credibly with peers and make architecture decisions.

| Slug | Article | Status |
|---|---|---|
| ★ `I1_what_is_ethos` | What Ethos actually is — the products, the 2026 rebrand to "Ellucian Platform", EEDM as a spec | ✅ written |
| `I2_eedm_rest_mechanics` | EEDM REST mechanics — auth flow, version negotiation, kebab-plural endpoints, JSON | ✅ written |
| ★ `I3_guids_vs_pidm` | GUIDs vs PIDM — the impedance Banner SQL writers feel first; `GORGUID` and shadow columns | ✅ written |
| `I4_when_ethos_when_sql` | When Ethos, when SQL/Argos — the honest decision frame | ✅ written |
| `I5_transcript_import_pattern` | Transcript import end-to-end — the concrete pattern (`/qapi/transfer-*`, `/api/transfer-*-maintenance`, SHRTRIT/SHRTRCE) | ✅ written |

### Track K: Argos inside and out

> Track K was added 2026-11-16 (Pedro: publish everything, the .argosexport explained in full). Every snippet comes
> from an invented specimen or a generic Banner table; every claim is labeled measured (Argos 6.13, one installation,
> shares not counts), observed or documented; every article ends with a check the reader can run on their own export.
> Plan, measuring scripts and the name guard: request/Wiki_ArgosInside/ (local).

| Slug | Article | Status |
|---|---|---|
| ★ `K1_argosexport_opened` | The .argosexport, opened: envelope, two parses, element order, grants by name, dates | written |
| `K2_datablock_payload` | Inside the payload: six parts, free SQL vs designer model, version stamp, markers, hidden variables | written |
| `K3_form_as_data` | The parameter form is data: VariableName is the contract, Enabled has no NOT, DataAware, list SQL escaped three times | written |
| `K4_reports_inside` | Reports inside the file: CSV filter and sort, Banded = Delphi layout in base64 bound by name | written |
| `K5_what_travels` | What travels on import, and what does not | written |
| `K6_access_algorithm` | The algorithm behind Argos access (measured against real runs) | written (group vs group: 700+ real runs, 11-17) |
| `K7_running_from_outside` | Running a DataBlock from outside: Datablock.Run | written |
| `K8_round_trip` | Writing an .argosexport from a spec: what a generator must refuse | written |

### Track L: Argos security, measured

> Added 2026-11-17. Sources: the Argos Access Helper engine (validated against real runs), Evisions' MAPS Security
> Overview (precedence rules, documented) and Reporting Against MAPS and Argos Databases (tables), the MAPS DW copy.

| Slug | Article | Status |
|---|---|---|
| ★ `L1_who_can_run_sql` | Who can run what: one SQL query over the MAPS Data Warehouse (equal to the engine on 53,314 of 53,314 pairs) | written |
| `L2_guracls_is_history` | GURACLS is history, not a second grant table | written |
| `L3_inb_active_to_switch` | INB_ACTIVE_TO is a switch, not a window | written |
| `L4_like_ban_trap` | Two traps in one LIKE: 'BAN_%' and the module by its first letter | written |
| `L5_least_privilege` | Least privilege in practice: one group per target, the peer norm | written |
| `L6_audit_as_evidence` | The audit as evidence: every run proves a permission; count runs, not rows (a web run writes two) | written |
| `L7_manual_vs_runs` | What the manual says, and what a month of runs shows (people 99.7%; API-enabled reports as a door of their own) | written |
| `L8_banner_access_paths` | Banner security in one picture: four ways in, and the column that is not the user | written |
| `L9_access_review_columns` | The Banner access review, column by column (two doors: Banner and Oracle) | written |
| `L10_access_debt` | Access debt: change rights on modules nobody uses | planned |
| `L11_security_scorecard` | A security scorecard in SQL | planned |

### Track G — Building a college warehouse · ordered playbook

> Track G is a **playbook** read step-by-step (guide mode), not a card grid.
> Every step is a Windmill flow; cross-link into wiki #1 freely. The first
> star is **Position-Budget**, not Registration — see `F0` for why.

| # | Slug | Step | Status |
|---|---|---|---|
| ★ 1 | `G1_pick_a_process` | Pick a process: why Position-Budget is the first star | ✍️ drafted |
| 2 | `G2_declare_the_grain` | Declare the grain · one row = one position-month-fund | ✍️ drafted |
| 3 | `G3_date_dimension` | Build the Date dimension · with the academic and fiscal calendar | ✍️ drafted |
| 4 | `G4_position_dimension` | Build the Position dimension from `NBBPOSN` · with SCD Type 2 | ✍️ drafted |
| 5 | `G5_position_budget_fact` | Build the Position-Budget fact from `NBBPOSN` × `NBRPLBD` × `dim_*` | ⬜ planned (next session) |
| 6 | `G6_etl_with_windmill` | The ETL job · extract from Banner, load, schedule (a Windmill flow) | ⬜ planned |
| 7 | `G7_validate` | Validate against Banner · the Argos reports it replaces should agree to the cent | ⬜ planned |
| 8 | `G8_second_star` | The second star & the bus matrix · conformed dimensions for HR/Payroll, Registration, AR | ⬜ planned |

**Catalog (original plan): 42 articles** — A:6 · B:6 · C:4 · D:4 · E:7 · F:7 · G:8.
**Track H added mid-2026: +5 articles** covering DataBlock consolidation architecture.
**Track I added 2026-06-03: +5 articles** covering Ethos & the integration layer. The build sees ~50 `.md` files on disk (some F/A articles have been added since the original plan); use the build output as the source of truth for current count.
**Currently in the build: 9 articles · 24 SVG figures · `docs/index.html` 292 KB.**

---

## Two slices to start

### What is already in the repo (end of session 2026-05-25)

Track F is **4/7 done and Track G is 4/8 done**. Nine articles live in
`docs/index.html`; the build is at 292 KB with 24 SVG figures. The
warehouse spike has matured into a substantial first cut:

- ✅ `E1_phantom_inner_join` (written) — the original anchor piece.
- ✅ `F0_what_a_college_reports` (written) — the evidence article,
  refreshed against the 670-DataBlock May 2026 production extract.
- ✅ `F1_why_a_warehouse` (written) — OLTP vs OLAP, workshop/exhibit
  analogy, real Banner SQL with MAX subquery contrasted to a clean
  warehouse query.
- ✅ `F2_facts_dimensions` (written) — photograph + EXIF analogy.
- ✅ `F3_star_schema` (written) — bicycle-wheel analogy + DDL with
  REFERENCES constraints.
- ✍️ `G1_pick_a_process` (drafted) — picks Position-Budget on Kimball's
  four criteria (rescored against production data).
- ✍️ `G2_declare_the_grain` (drafted) — declares `(position, fund,
  month)` grain, scores 5 candidates.
- ✍️ `G3_date_dimension` (drafted) — `dim_date` with YYYYMMDD surrogate
  key and three calendars (calendar / academic / fiscal, FY starts Jul 1).
- ✍️ `G4_position_dimension` (drafted) — SCD Type 2 dim_position with
  partial-unique-index enforcement, initial + incremental load patterns.

**Slice 1 figures pre-built but articles not yet written:** Codex built
`a1_pidm_ring`, `a5_effective_stack`, `b3_max_subquery`,
`d1_parameter_scopes`, `e2_change_ind_stack` on 2026-05-24. When those
Banner-foundation articles get written, the figures are already there.

Plus the engine extension: `type: guide` + `order: N` frontmatter, the
"Step N of M" kicker, prev/next playbook navigation, and the ordered-list
catalog layout for guide tracks. `src/argos_ingest.py` rolls the Argos
production export into `data/argos_catalog.json`; rerun it whenever the
production extract changes.

### Banner Slice 1 — the next 5 articles

Banner/Argos is vast. **Do not write all 42 up front.** Prove the engine on
this vertical slice — one or two per track — then let the duplication between
this wiki and the Windmill wiki tell you what to lift into the shared engine.

| Order | Slug | Why it's in the slice |
|---|---|---|
| 1 | `E1_phantom_inner_join` | Already drafted — reshape the SQL deep-dive to the 7-beat template first. It proves the template on a real piece. |
| 2 | `A1_pidm` | Nothing else in Banner makes sense without it. The foundation. |
| 3 | `A5_effective_dating` | The *why* behind half the gotchas in Track E. |
| 4 | `B3_effective_max` | The single most-needed Banner SQL pattern — pays off `A5`. |
| 5 | `D1_argos_parameters` | The entry point for the Argos community — the audience BSS already reaches. |
| 6 | `E2_spriden_change_ind` | Short, ubiquitous, and a textbook Track-E gotcha. |

Why this slice: it spans all five tracks (A×2, B×1, D×1, E×2), it starts from a
piece already written, and Track E articles — each one concrete gotcha — are the
shortest to write and the highest value to the community. Track E is the
spearhead; A and B give it the foundation it stands on.

---

## Notes for whoever builds this

- **The seed is real.** `E1_phantom_inner_join` exists as a finished article in
  another style (the standalone `articulo.html`, May 2026). Step 1 is a
  reshape, not a blank page: split it into the seven beats, port its hand-drawn
  SVGs into `figures.py` builders, add the analogy raster.
- **The cross-link is the payoff.** As each Track E article lands, wire the
  matching BSS SQL Explainer rule's `ref` to it. A confused user goes from a
  red warning in BSS straight into the lesson — that loop is the whole point.
- **One engine, two wikis.** Building this is also the forcing function for
  generalizing the Feynman Wiki engine: the Banner tracks differ from Windmill's,
  the theme may differ, `figures.py` splits into a reusable toolkit + per-wiki
  builders. Generalize on what *this* wiki and the Windmill wiki actually
  duplicate — not on what you imagine they might.

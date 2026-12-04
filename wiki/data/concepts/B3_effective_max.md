---
slug: B3_effective_max
track: B
track_name: "The canonical joins"
title: "The MAX() Subquery — Getting the Row That's Current"
title_es: "El subquery MAX() — obtener la fila que es la actual"
difficulty: 2
tags: [banner, sql-pattern, effective-dating, correlated-subquery, sgbstdn, scbcrse, nbrjobs]
related: [A1_pidm, A5_effective_dating, E6_effective_date_trap, F4_slowly_changing]
hook_en: "You will write this pattern a hundred times in your Banner career. Four lines of SQL that look like noise the first time you see them, and like the only thing holding the report together every time after. It is the most important SQL idiom in the entire Banner codebase, and once you can read it in your sleep, every effective-dated table in the ERP opens up."
hook_es: "Escribirás este patrón cien veces en tu carrera con Banner. Cuatro líneas de SQL que parecen ruido la primera vez que las ves, y lo único que sostiene el reporte cada vez después. Es el modismo SQL más importante en todo el código de Banner, y una vez que puedes leerlo dormido, cada tabla con effective-date en el ERP se abre."
takeaway_en: "Correlate on the full entity key. Take the MAX of the effective-date column. Add a <= bound for as-of queries. That is the whole pattern."
takeaway_es: "Correlaciona sobre la llave de entidad completa. Toma el MAX de la columna effective-date. Agrega un límite <= para consultas as-of. Ese es todo el patrón."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "The Wayback Machine calendar: a URL typed in, a date pin stuck on March 15 2014, a vertical stack of dated snapshots behind — the one whose capture date is the most recent on-or-before the pin is highlighted in coral. The snapshot that was current at the moment you asked."
    scene: >-
      An archivist's desk at night under warm amber lamplight. A printed
      calendar page lies flat on the desk, a coral pin stuck through "March
      15, 2014." A URL is handwritten at the top of the page in dark ink.
      Behind the calendar, a vertical stack of polaroid-style snapshots
      floats in space, each one labeled with a capture date in small
      typewriter font — "2014-03-01," "2014-03-10," "2014-03-15,"
      "2014-04-02." A thin coral line traces from the pinned date backward
      through the stack to the "2014-03-15" snapshot — the most recent one
      whose date is on or before the pin. That snapshot glows faintly in
      coral; the other snapshots are muted, grayed out, receding into the
      dark navy background. No people. Painterly, archival-research
      aesthetic — feels like a historian's workspace after midnight. Conveys:
      the URL is the identity; the snapshots are the history; you find the
      one version that was current at the moment you asked about.
  - id: max_subquery
    kind: svg
    beat: "what it really is"
    builder: b3_max_subquery
    caption: "Anatomy of the correlated subquery: outer alias, inner alias on the same table, the entity correlation predicates that scope the MAX to one entity, the MAX over the effective column, and the optional <= bound that turns 'current' into 'as-of.'"
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You will write this pattern a hundred times in your Banner career. Four lines
of SQL — a self-join alias, a `MAX()` over an effective-date column, a
correlation predicate, and an optional `<=` bound — that look like noise the
first time you see them, and like the only thing holding the report together
every time after. It is the single most important SQL idiom in the entire
Banner codebase: the correlated subquery on `MAX(effective_date)`. Master it
once, and every effective-dated table — `SGBSTDN`, `SCBCRSE`, `NBRJOBS`,
`SGRADVR` — opens up. Skip it, and your reports silently multiply rows and
mislabel history. There is no middle ground.

## The everyday analogy

Open the Wayback Machine at archive.org. Type a URL. Then pick a date — say,
March 15, 2014. The Wayback Machine does not show you today's version of that
website. It does not show you the oldest snapshot it has. It looks at every
snapshot ever captured of that URL, filters to the ones whose capture date is
on or before March 15, 2014, and shows you the **most recent** one of those.
The snapshot that was current as of the date you asked about.

{{figure:hero}}

The mechanics inside that query are exactly what your Banner SQL is doing. The
**URL** is the entity — a student's PIDM in `SGBSTDN`, a course's subject-plus-
number in `SCBCRSE`, an employee's position in `NBRJOBS`. The **snapshots**
are the rows in those tables — one per effective-date version, stacked like the
geological strata from [[A5_effective_dating]]. The **capture date** on each
snapshot is the effective-date column. The "find the most recent snapshot at or
before X" operation is the correlated subquery:

```sql
outer.eff_column = (
    SELECT MAX(inner.eff_column)
    FROM   same_table inner
    WHERE  inner.entity_columns = outer.entity_columns
      AND  inner.eff_column <= target_date   -- the "as-of" bound
)
```

You are running a Wayback Machine over rows that look like a flat table. The
correlated subquery is doing the entity filter ("only snapshots of THIS URL"),
the date bound ("on or before THIS date"), and the aggregation ("the MAX of
what remains") all in one go. That is why it looks busier than a normal
`WHERE` clause. It is not noise. It is three operations compressed into four
lines.

## What it really is

The pattern has four pieces, and you can point to each one and say what it
does:

1. **The outer alias** — the row you are testing. `FROM sgbstdn s` — every
   row in the table is a candidate. The subquery decides which one survives.

2. **The inner alias** — a self-join scoped to ONE entity. `FROM sgbstdn s2`
   — but the `WHERE` inside the subquery restricts `s2` to rows that share
   the same entity as `s`. For `SGBSTDN` the entity is PIDM alone:
   `s2.sgbstdn_pidm = s.sgbstdn_pidm`. For `NBRJOBS` the entity is three
   columns: `(pidm, posn, suff)` — an employee can hold multiple positions,
   each with its own version history. For `SCBCRSE` the entity is
   `(subj_code, crse_numb)`. Getting the entity correlation wrong is the
   most common mistake in this pattern.

3. **The `MAX()`** — over the effective column of the scoped inner set. Among
   the rows that belong to this entity, which one has the highest effective
   date? That row is the current one — the top of the stratum stack.

4. **The `<=` bound** (optional) — turns "current" into "as of." Without it,
   the `MAX()` returns the latest effective date for the entity, period —
   the row that is current *today*. With it — `AND s2.eff_column <=
   target_date` — the `MAX()` only considers rows whose effective date is on
   or before the target. That is how you answer "what was this student's
   major in Fall 2022?" instead of "what is this student's major right now?"

{{figure:max_subquery}}

The pattern is **read-time work**. Every query that touches an effective-dated
table re-computes the `MAX()`. In a warehouse with SCD Type 2 surrogate keys
(see [[F4_slowly_changing]]), this work moves to load time — the fact row
stores the surrogate key that was current at the fact's date, and the query
does a plain equi-join. The Banner source has no such luxury. You pay the
`MAX()` cost at query time because Banner stores history by stacking rows, not
by giving you a pre-resolved current pointer.

## See it — the diagram

The anatomy diagram labels each of the four pieces on a real subquery. The
outer alias on the left, the inner alias scoped by entity on the right, the
`MAX()` aggregating over the scoped set, and the `<=` bound slicing the set to
a point in time. Once you can point to each piece and name it, the pattern
stops looking like magic and starts looking like a tool. Every effective-dated
Banner table uses the same tool; only the entity columns and the effective-date
column name change.

## Show me the code

Here is the pattern on three different tables. Notice the shape is identical;
only the columns differ.

**Student curriculum — the `SGBSTDN` pattern.** Entity is PIDM alone. No as-of
bound means "the latest version, period":

```sql
-- Current curriculum for every student.
-- Correlation: pidm only. No bound = the most recent version.
SELECT s.sgbstdn_pidm,
       s.sgbstdn_majr_code_1   AS major,
       s.sgbstdn_term_code_eff AS effective_term
FROM   sgbstdn s
WHERE  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm);
```

**Course catalog as it was at registration time — the `SCBCRSE` pattern.**
Entity is `(subj_code, crse_numb)`. The as-of bound is `<=
sr.sfrstcr_term_code` — the catalog row that was current in the term the
student registered, not the catalog row that is current today:

```sql
-- Course title and credits as they were WHEN THE STUDENT TOOK THE COURSE.
-- Correlation: (subj_code, crse_numb), reached through the section (SSBSECT).
-- Bound: <= the registration's term.
SELECT sr.sfrstcr_term_code,
       sr.sfrstcr_crn,
       sc.scbcrse_subj_code,
       sc.scbcrse_crse_numb,
       sc.scbcrse_title,
       sc.scbcrse_credit_hr_low
FROM   sfrstcr sr
JOIN   ssbsect ss
       ON ss.ssbsect_term_code = sr.sfrstcr_term_code
      AND ss.ssbsect_crn       = sr.sfrstcr_crn
JOIN   scbcrse sc
       ON sc.scbcrse_subj_code = ss.ssbsect_subj_code
      AND sc.scbcrse_crse_numb = ss.ssbsect_crse_numb
      AND sc.scbcrse_eff_term = (
          SELECT MAX(sc2.scbcrse_eff_term)
          FROM   scbcrse sc2
          WHERE  sc2.scbcrse_subj_code = sc.scbcrse_subj_code
            AND  sc2.scbcrse_crse_numb = sc.scbcrse_crse_numb
            AND  sc2.scbcrse_eff_term <= sr.sfrstcr_term_code);
```

The `<= sr.sfrstcr_term_code` bound is the piece that makes this historically
correct. Without it, every registration row — Fall 2020, Spring 2022, Summer
2024 — joins to the 2024 catalog row. The course titles silently update to
whatever they are today. [[E6_effective_date_trap]] covers exactly this gotcha.

**Employee job — the `NBRJOBS` pattern.** Entity is `(pidm, posn, suff)` — one
employee can hold multiple positions (primary job, chair stipend, overload),
each with its own version history. The bound is `<= SYSDATE` because the
effective column is a `DATE`, not a term code:

```sql
-- Current job assignment per position per employee.
-- Correlation: (pidm, posn, suff). Bound: <= today.
SELECT nj.nbrjobs_pidm,
       nj.nbrjobs_posn        AS position_code,
       nj.nbrjobs_suff        AS suffix,
       nj.nbrjobs_ann_salary  AS current_salary,
       nj.nbrjobs_effective_date
FROM   nbrjobs nj
WHERE  nj.nbrjobs_effective_date = (
       SELECT MAX(nj2.nbrjobs_effective_date)
       FROM   nbrjobs nj2
       WHERE  nj2.nbrjobs_pidm = nj.nbrjobs_pidm
         AND  nj2.nbrjobs_posn = nj.nbrjobs_posn
         AND  nj2.nbrjobs_suff = nj.nbrjobs_suff
         AND  nj2.nbrjobs_effective_date <= SYSDATE);
```

Three tables, three entity keys, one shape. Learn the shape, and you can apply
it to any effective-dated Banner table without looking it up.

## Where intuition fails

Six lessons that will save you from the most common Banner SQL disasters:

1. **Wrong correlation columns = wrong row, no error message.** For `NBRJOBS`,
   correlating only on `pidm` — forgetting `posn` and `suff` — makes the
   subquery return the MAX effective date across ALL of that employee's jobs.
   The result is typically one job row with another job's effective date
   attached. The salary looks right. The date looks plausible. The data is
   silently corrupt. Always correlate on the full entity key — every column
   that defines a distinct version stream.

2. **`<` vs `<=` is a business decision, not a typo.** If a course catalog
   change is effective Fall 2022 (`'202210'`) and a student registered in Fall
   2022, does the new catalog row apply to that registration? `<=` says yes;
   `<` says no. Most Banner teams use `<=` — the change effective IN a term
   applies TO that term — but confirm the business rule with the Registrar's
   Office before embedding it in every query. Document the choice.

3. **Term codes are strings, and that is fine.** `MAX()` on
   `SGBSTDN_TERM_CODE_EFF` works because `'YYYYTT'` sorts lexicographically
   in the correct chronological order. Do not `CAST` to integer inside the
   subquery — the `CAST` defeats any index on the effective column and the
   string sort has been reliable for decades. The only edge case is
   installations that use non-standard term codes; know your own setup.

4. **The correlated subquery can be slow on large tables.** On a table with
   millions of rows, the nested-loop self-join implicit in the correlated
   subquery can drag. An index on `(entity_columns, eff_column)` is critical
   — for `NBRJOBS`, that means `(nbrjobs_pidm, nbrjobs_posn, nbrjobs_suff,
   nbrjobs_effective_date)`. If the query is still slow, rewrite to an
   analytic function: `ROW_NUMBER() OVER (PARTITION BY entity_columns ORDER BY
   eff_column DESC)` with `WHERE rn = 1` in an outer query. Both Oracle and
   PostgreSQL optimize the window-function form better on large row counts.

5. **Duplicate effective dates produce duplicate rows.** If two rows for the
   same entity share the maximum effective date — a data quality bug that
   happens in `NBRJOBS` when a payroll run is botched and re-entered — the
   `MAX()` subquery returns both, and your row count is silently inflated. Add
   a tiebreaker: `ROW_NUMBER() OVER (PARTITION BY entity ORDER BY eff DESC,
   activity_date DESC)` with `WHERE rn = 1`, or fix the source data.

6. **`<=` belongs inside the subquery, never outside it.** Inside, `<=` picks
   the latest version as of the term. Outside, as in `s.eff_column <= (SELECT
   MAX(...))`, the condition keeps every version up to that latest one, so
   each older version joins again. Rows repeat, and any SUM counts the same
   hours twice or more. There is no error, and a person with a single version
   looks right, which is why it survives testing. We found this shape on
   `SIBINST` in a faculty assignments DataBlock that many sites run. Before
   you trust a report with it, count the instructors assigned in the term who
   have more than one version up to that term:

   ```sql
   -- Instructors assigned in a term with more than one SIBINST version up to it (counts only).
   SELECT COUNT(*) AS instructors,
          SUM(CASE WHEN v.versions > 1 THEN 1 ELSE 0 END) AS with_history
   FROM  (SELECT i.sibinst_pidm, COUNT(*) AS versions
          FROM   sibinst i
          WHERE  i.sibinst_term_code_eff <= '202610'
            AND  i.sibinst_pidm IN (SELECT a.sirasgn_pidm
                                    FROM   sirasgn a
                                    WHERE  a.sirasgn_term_code = '202610')
          GROUP  BY i.sibinst_pidm) v;
   ```

   If `with_history` is above zero, those instructors' assignments repeat. The
   fix is one character: `=` on the outside, `<=` kept inside the subquery.

## The one-sentence takeaway

Correlate on the full entity key. Take the MAX of the effective-date column.
Add a `<=` bound for as-of queries. That is the whole pattern.

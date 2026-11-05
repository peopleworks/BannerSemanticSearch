---
slug: B4_double_spriden
track: B
track_name: "The canonical joins"
title: "The Double SPRIDEN — Naming Two People in One Query"
title_es: "El doble SPRIDEN — nombrando dos personas en una consulta"
difficulty: 2
tags: [banner, spriden, double-join, advisor, supervisor, alias, sgradvr]
related: [B1_join_by_pidm, A1_pidm, B3_effective_max, E2_spriden_change_ind]
hook_en: "You need a student's name and their advisor's name on the same row. Both live in SPRIDEN. You join SPRIDEN once and try to get both — and Oracle returns the same name twice. The fix is not a different table. The fix is a second alias."
hook_es: "Necesitas el nombre del estudiante y el de su asesor en la misma fila. Ambos viven en SPRIDEN. Haces JOIN a SPRIDEN una vez e intentas obtener ambos — y Oracle devuelve el mismo nombre dos veces. La solución no es una tabla diferente. La solución es un segundo alias."
takeaway_en: "When a query needs two different people on one row, join SPRIDEN twice with two different aliases. Each alias gets its own full 3-condition ON clause. The intermediate table (SGRADVR, NBRJOBS) supplies the second PIDM. Use LEFT JOIN when the second person might be missing and filter SGRADVR_PRIM_IND = 'Y' for primary advisors."
takeaway_es: "Cuando una consulta necesita dos personas diferentes en una fila, haz JOIN a SPRIDEN dos veces con dos alias diferentes. Cada alias tiene su propia cláusula ON completa de 3 condiciones. La tabla intermedia (SGRADVR, NBRJOBS) proporciona el segundo PIDM. Usa LEFT JOIN cuando la segunda persona podría faltar y filtra SGRADVR_PRIM_IND = 'Y' para asesores primarios."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A calligraphed wedding invitation laid open with bride and groom names visible side by side; a stationer's reference card off to the side noting two lookup IDs (one per name) into the same family registry."
    scene: >-
      A wedding invitation laid open on a polished wooden desk under warm
      reading-lamp light, the calligraphed text visible: "Margaret Chen and
      Daniel Park request the honor of your presence." Both names rendered in
      elegant coral ink. Beside the invitation, a stationer's reference card
      pinned to a cork board shows two handwritten entries: "Bride lookup:
      registry ID 38201" and "Groom lookup: registry ID 47828" — both citing
      the same "Family Registry, Vol. III." A small fountain pen and a stack of
      blank invitations rest beside the open one. Deep navy shadows in the
      corners, amber lamp light pooling on the desk, coral accents on the
      calligraphy and the two lookup IDs. No people. Painterly,
      stationer's-workshop aesthetic.
  - id: two_aliases
    kind: svg
    beat: "what it really is"
    builder: b4_two_aliases
    caption: "Center: an intermediate table (SGRADVR) with two PIDM columns highlighted (`sgradvr_pidm` and `sgradvr_advr_pidm`); left and right: two separate SPRIDEN boxes labeled `s` (student) and `ai` (advisor identity); coral arrows from each intermediate PIDM column to the matching SPRIDEN box."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You need a student's name and their advisor's name on the same row. Both live in SPRIDEN. You join SPRIDEN once and try to get both — and Oracle returns the same name twice. The fix is not a different table. The fix is a second alias.

## The everyday analogy

Open a wedding invitation. The names appear on the same line: "Margaret Chen and Daniel Park request the honor of your presence." Two people, one invitation, one line of text. To print this invitation, the stationer needed to look up TWO records in the same registry — the bride's record (for her current legal name) and the groom's record (for his). Same registry, two queries, two names typed side by side.

Now imagine the stationer made a mistake: looked up the bride's record TWICE and printed the result. The invitation would read "Margaret Chen and Margaret Chen request..." A visible bug. But in a SQL roster — student name and advisor name displayed side by side — the equivalent bug is silent unless someone notices the names are duplicated.

{{figure:hero}}

The fix is to consult the registry TWICE explicitly, with two different lookups, and label the results so they don't get confused. In SQL terms: join SPRIDEN twice, with two different aliases, one for each PIDM. The bride's lookup is `s` (student). The groom's lookup is `ai` (advisor identity). Each gets its own ON clause. Each returns its own name. The query knows which is which because the aliases label them.

The pattern extends to any "two people on one row" report: applicant + recruiter, employee + supervisor, donor + solicitor, vendor + buyer. Same registry, two lookups, two aliases.

## What it really is

The recipe: when a query needs two different names from SPRIDEN, write TWO SPRIDEN joins, each with its own alias, each with the full 3-condition ON clause from [[B1_join_by_pidm]].

**Picking aliases:** the Banner Lego convention uses a short suffix that hints at the role:
- `s` = the "main" person (student, employee, applicant)
- `ai` = "advisor identity" (for the second-person lookup)
- `mi` = "manager identity" (for supervisor lookups)
- `ri` = "recruiter identity" (for applicant-recruiter)

**Each alias gets its own ON clause** with the same three conditions: pidm equality + change_ind IS NULL + entity_ind = 'P'. The conditions are NOT shared across aliases. Each join is a complete, independent lookup — copy-paste the filter set.

**SELECT columns are disambiguated by alias prefix:** `s.spriden_last_name AS student_lname` and `ai.spriden_last_name AS advisor_lname`. Without the prefix, Oracle errors with "ambiguous column."

{{figure:two_aliases}}

**The intermediate join** that supplies the second PIDM is often `SGRADVR` (advisor assignment), `NBRJOBS` (supervisor chain), or `SARAPRSP` (applicant prospect). Each holds both the main PIDM (in `*_pidm`) and the second person's PIDM (in `*_advr_pidm`, `*_supv_pidm`, etc.).

**Primary-advisor filter:** `SGRADVR_PRIM_IND = 'Y'` selects the student's PRIMARY advisor. Without it, the join returns one row per advisor — silently multiplying the result by the number of advisors a student has.

## See it — the diagram

An intermediate table (`SGRADVR`) sits in the center with two PIDM columns highlighted in coral: `sgradvr_pidm` (the student) and `sgradvr_advr_pidm` (the advisor). On the left, a SPRIDEN box labeled `s` (student) with its `spriden_pidm` highlighted. On the right, a second SPRIDEN box labeled `ai` (advisor identity) with its `spriden_pidm` highlighted. A coral arrow arcs from `sgradvr_pidm` to the left SPRIDEN. A second coral arrow arcs from `sgradvr_advr_pidm` to the right SPRIDEN. Each arrow carries the 3-condition ON clause. The visual says: two lookups, same table, different aliases — the wedding invitation rendered as a SQL join graph.

## Show me the code

**Student + Primary Advisor — the canonical double SPRIDEN:**
```sql
-- Student name + primary advisor name in one row.
-- Two SPRIDEN aliases, each with its own 3-condition ON.
SELECT s.spriden_id           AS student_id,
       s.spriden_last_name    AS student_lname,
       s.spriden_first_name   AS student_fname,
       ai.spriden_last_name   AS advisor_lname,
       ai.spriden_first_name  AS advisor_fname,
       sv.sgradvr_advr_code   AS advisor_role
FROM   sgbstdn sb
JOIN   spriden s                        -- student identity
       ON  s.spriden_pidm        = sb.sgbstdn_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN sgradvr sv
       ON  sv.sgradvr_pidm           = sb.sgbstdn_pidm
       AND sv.sgradvr_term_code_eff  = (SELECT MAX(sv2.sgradvr_term_code_eff)
                                        FROM sgradvr sv2
                                        WHERE sv2.sgradvr_pidm = sv.sgradvr_pidm)
       AND sv.sgradvr_prim_ind       = 'Y'
LEFT JOIN spriden ai                    -- advisor identity
       ON  ai.spriden_pidm        = sv.sgradvr_advr_pidm
       AND ai.spriden_change_ind  IS NULL
       AND ai.spriden_entity_ind  = 'P'
WHERE  sb.sgbstdn_term_code_eff = '202610';
```

Three things to notice:
1. Two SPRIDEN joins: `s` (student) and `ai` (advisor identity).
2. Each SPRIDEN alias has the full 3-condition ON clause.
3. `LEFT JOIN` on `sgradvr` and `spriden ai` is deliberate — students without a primary advisor still appear, with advisor columns NULL.

**Employee + Supervisor — same pattern:**
```sql
SELECT s.spriden_id          AS empl_id,
       s.spriden_last_name   AS empl_lname,
       mi.spriden_last_name  AS supv_lname
FROM   nbrjobs j
JOIN   spriden s
       ON  s.spriden_pidm        = j.nbrjobs_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN spriden mi
       ON  mi.spriden_pidm        = j.nbrjobs_supervisor_pidm
       AND mi.spriden_change_ind  IS NULL
       AND mi.spriden_entity_ind  = 'P'
WHERE  j.nbrjobs_effective_date = (SELECT MAX(j2.nbrjobs_effective_date)
                                   FROM nbrjobs j2
                                   WHERE j2.nbrjobs_pidm = j.nbrjobs_pidm
                                     AND j2.nbrjobs_posn = j.nbrjobs_posn
                                     AND j2.nbrjobs_effective_date <= SYSDATE);
```

## Where intuition fails

1. **The two ON clauses are independent — copy/paste both filter sets.** New writers sometimes write the second SPRIDEN join without the change_ind / entity_ind filters because "they're already on the first one." Wrong — each alias is its own join, each needs its own filter set. Otherwise the advisor or supervisor lookup returns duplicates from historical names.

2. **Forgetting the alias prefix in SELECT creates "ambiguous column" errors.** Oracle cannot guess whether `spriden_last_name` means the student's or the advisor's when both aliases are joined. Always prefix every column with its alias.

3. **`SGRADVR_PRIM_IND = 'Y'` is mandatory for "the advisor" reports.** Students can have multiple advisors. Without the primary-indicator filter, the join returns one row per advisor, silently multiplying the result. Same trap as missing `change_ind` — duplicates that look identical except in the advisor column.

4. **`LEFT JOIN` vs `INNER JOIN` is a business decision.** "Students without an advisor" → LEFT JOIN preserves them with NULL advisor columns. INNER JOIN drops them. Pick the business rule explicitly and document it.

5. **Three or more SPRIDEN joins are possible but rare.** A query needing student + advisor + recruiter on one row uses THREE SPRIDEN aliases (`s`, `ai`, `ri`). Pattern scales; just keep the aliases clearly named.

## The one-sentence takeaway

When a query needs two different people on one row, join SPRIDEN twice with two different aliases. Each alias gets its own full 3-condition ON clause. The intermediate table (SGRADVR, NBRJOBS) supplies the second PIDM. Use LEFT JOIN when the second person might be missing and filter `SGRADVR_PRIM_IND = 'Y'` for primary advisors.

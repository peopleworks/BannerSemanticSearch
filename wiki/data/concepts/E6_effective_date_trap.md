---
slug: E6_effective_date_trap
track: E
track_name: "Where intuition fails"
title: "The Effective-Date Trap — Joining to Yesterday's Row"
title_es: "La trampa de fechas efectivas — hacer JOIN con la fila de ayer"
difficulty: 2
tags: [banner, effective-dating, sgbstdn, scbcrse, historical-reports, gotcha, max-eff]
related: [A5_effective_dating, B3_effective_max, E1_phantom_inner_join, F4_slowly_changing]
hook_en: "You run a report: 'Fall 2022 enrollment by current major.' The row count is right. The CRNs match. Every student has exactly one major. What nobody told you is that the major is from today — not from Fall 2022. You used the unbounded MAX-effective subquery from B3, and it silently tagged every historical registration with present-tense labels. The report is a history book whose author walked into the archive and swapped all the old placards for new ones."
hook_es: "Ejecutas un reporte: 'Inscripción de Fall 2022 por carrera actual.' El conteo de filas es correcto. Los CRN coinciden. Cada estudiante tiene exactamente una carrera. Lo que nadie te dijo es que la carrera es de hoy — no de Fall 2022. Usaste el MAX-effective sin límite de B3, y silenciosamente etiquetó cada inscripción histórica con etiquetas en tiempo presente. El reporte es un libro de historia cuyo autor entró al archivo y cambió todas las placas viejas por nuevas."
takeaway_en: "The unbounded MAX-effective subquery returns today's version of every effective-dated attribute. For historical reports, bound it: `AND term_code_eff <= :report_term`. Otherwise every student's major, every course's title, and every employee's job appears as what it is NOW, not what it was THEN."
takeaway_es: "El MAX-effective sin límite devuelve la versión de hoy de cada atributo con fecha efectiva. Para reportes históricos, delimítalo: `AND term_code_eff <= :report_term`. De lo contrario, la carrera de cada estudiante, el título de cada curso y el puesto de cada empleado aparecen como lo que son AHORA, no como lo que eran ENTONCES."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A museum exhibit case with two placards visible: a faded 1990 placard partially behind the current one which reads a different species name; a researcher squinting at the new placard while leafing through a 1990 visitor catalog."
    scene: >-
      A natural history museum exhibit case under warm gallery light, a
      triceratops skull mounted inside on a polished wooden case. Two placards
      are visible on the case rim: a faded yellowed one in the background,
      partially obscured, reading "Triceratops horridus, acquired 1947 —
      catalog #TH-0003" in aged serif type; and a crisp new one in the
      foreground reading "Triceratops prorsus (reclassified 2023 — see
      Curator's Note #47)." The new placard's coral border contrasts with the
      old one's amber patina. A leather-bound visitor catalog from 1990 lies
      open on a velvet rope to one side of the case, the handwritten entry on
      the open page reading: "June 12, 1990 — Saw the T. horridus today.
      Three horns, magnificent." A magnifying glass and a small notebook rest
      nearby. Deep navy gallery shadows pool behind the case, warm amber
      spotlight on the skull casting long shadows, coral accent on the
      catalog's handwritten entry. No people. Painterly, museum-archival
      aesthetic — feels like the quiet hour before opening. Conveys: the
      placard changed; the 1990 visitor's record is correct for 1990; reading
      today's placard for a 1990 history is silent revisionism.
  - id: eff_trap_anatomy
    kind: svg
    beat: "what it really is"
    builder: e6_eff_trap_anatomy
    caption: "Same student SGBSTDN stack as A5/B3 figures, with two target dates marked: 'today' (the unbounded MAX hits the top Health Sciences row) and 'Fall 2022' (the bounded MAX hits the middle Nursing row). Same student, same query shape, different result depending on the bound."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You run a report: "Fall 2022 enrollment by current major." The row count is right. The CRNs match. Every student has exactly one major. What nobody told you is that the major is from today — not from Fall 2022. You used the unbounded MAX-effective subquery from [[B3_effective_max]], and it silently tagged every historical registration with present-tense labels. The report is a history book whose author walked into the archive and swapped all the old placards for new ones.

## The everyday analogy

Walk through a natural history museum and you read the placards: "This dinosaur is *Triceratops horridus*." Three years later the curators decide the specimen is actually *Triceratops prorsus* — different species, refined analysis. They print a new placard. The old one is recycled. The display case still shows the same skeleton; only the label changed.

Now imagine you are a researcher writing about the museum's 1990 holdings. You walk into the exhibit hall today, look at the placards, and write: "In 1990 the museum displayed a *Triceratops prorsus*." You quoted today's placard. But in 1990 the placard said *Triceratops horridus* — a visitor's notebook from 1990 confirms it. Your 1990 history book is now silently wrong — it describes the past using the present's labels.

{{figure:hero}}

The fix is to consult a **dated archive** — the museum's acquisition records from 1990 — instead of walking into the current exhibit. The acquisition record from 1990 says *Triceratops horridus*; the placard today says *Triceratops prorsus*; both are correct for their respective dates.

Banner is the museum. The student's major in `SGBSTDN` is the placard. The MAX-effective subquery is "walk into the exhibit hall and read the current placard." For "what is Maria's major right now?" that is correct. For "what was Maria's major in Fall 2022?" it is silent revisionism — Maria changed her major in Fall 2024, and today's placard says her current one. Your Fall 2022 enrollment-by-major report tags Maria with the wrong major. The fix is the dated archive: bound the MAX by the report's term. `AND s2.sgbstdn_term_code_eff <= '202210'`. Now you are reading the placard that was on the case in Fall 2022.

## What it really is

Banner's effective-dating system (see [[A5_effective_dating]]) stores attribute versions in stacked rows — each change inserts a new row. The MAX-effective subquery (see [[B3_effective_max]]) resolves which row is "current" — but "current" is always relative to a date.

**The unbounded MAX** — `WHERE same_pidm` with no date bound — returns the row that is current **right now**, across all time. The topmost stratum. For operational reports ("what is each student's major today?") this is correct.

**The bounded MAX** — `WHERE same_pidm AND eff <= target_date` — returns the row that was current **as of the target date**. For historical reports ("Fall 2022 enrollment by major"), the target date is the report's period — the term the facts are about, not the date the report runs.

{{figure:eff_trap_anatomy}}

The bug is silent because the report still returns one row per student, each with a major. The shape is right. The label is just from the wrong stratum. A student who was Nursing in Fall 2022 but changed to Health Sciences in Fall 2024 appears in the historical report as "Health Sciences" — four semesters before they declared it. Spot-checking unchanged students finds nothing wrong. The only way to catch it is to audit a student you know changed.

Tables most commonly affected: `SGBSTDN` (curriculum — major, minor, concentration), `SCBCRSE` (course catalog — retitled courses), `NBRJOBS` (job title and salary — promoted since), `SGRADVR` (advisor — reassigned since).

## See it — the diagram

The same SGBSTDN stack from [[A5_effective_dating]], with two different arrows drawn through it. The unbounded arrow — labeled "today" — cuts through the top row: Health Sciences, declared Fall 2024. The bounded arrow — labeled "Fall 2022" — stops at the middle row: Nursing, declared Fall 2021. Same student. Same stack. Same MAX subquery shape. The only difference is the `<=` bound. Without it, the arrow always hits the top. With it, the arrow stops at the stratum that was current when the report's period happened.

## Show me the code

**Bug — unbounded MAX in a historical report:**

```sql
-- WRONG: "Fall 2022 enrollment by current major."
-- The MAX-effective subquery has no date bound.
-- Every student's major is TODAY's value, not what they had in 2022.
SELECT s.sgbstdn_majr_code_1 AS major, COUNT(*) AS enrolled
FROM   sfrstcr r
JOIN   sgbstdn s
       ON  s.sgbstdn_pidm = r.sfrstcr_pidm
       AND s.sgbstdn_term_code_eff = (
           SELECT MAX(s2.sgbstdn_term_code_eff)
           FROM   sgbstdn s2
           WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm)
WHERE  r.sfrstcr_term_code = '202210'
GROUP BY s.sgbstdn_majr_code_1;
```

**Fix — bound the MAX by the report's term:**

```sql
-- RIGHT: bound the MAX to <= the report's term.
-- Now each student's major is what they had in Fall 2022.
SELECT s.sgbstdn_majr_code_1 AS major, COUNT(*) AS enrolled
FROM   sfrstcr r
JOIN   sgbstdn s
       ON  s.sgbstdn_pidm = r.sfrstcr_pidm
       AND s.sgbstdn_term_code_eff = (
           SELECT MAX(s2.sgbstdn_term_code_eff)
           FROM   sgbstdn s2
           WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm
             AND  s2.sgbstdn_term_code_eff <= '202210')
WHERE  r.sfrstcr_term_code = '202210'
GROUP BY s.sgbstdn_majr_code_1;
```

One extra line inside the subquery — `AND s2.sgbstdn_term_code_eff <= '202210'` — and the report switches from silent revisionism to historical accuracy.

## Where intuition fails

1. **The bug only appears for students who changed.** A student who never changed majors has the same major in every stratum; bounded and unbounded MAX return the same row. The bug is invisible in spot-checks of unchanged students. Audit by deliberately running the report for a term where you know a student changed since — verify their major matches their then-current declaration.

2. **The bound is the report's PERIOD, not the report's RUN DATE.** A report run today about Fall 2022 needs `<= '202210'`, not `<= SYSDATE`. New writers sometimes substitute `SYSDATE` because "that's what 'current as of' means." It means current as of the period the report covers — which is not today.

3. **Multi-term reports need a JOIN-time bound, not a literal.** "Enrollment by current major, Fall 2020 through Fall 2024" needs the MAX bound to vary per row — `<= r.sfrstcr_term_code`, not `<= '202410'`. Otherwise every row of every term uses Fall 2024's major.

4. **Course catalog (`SCBCRSE`) has the same trap.** A historical transcript that lists "courses with their current titles" silently relabels courses that have been retitled since the student took them. The bound is the term the student registered. The [[B3_effective_max]] article shows the SCBCRSE pattern with `<= sr.sfrstcr_term_code` — same fix, different table.

## The one-sentence takeaway

The unbounded MAX-effective subquery returns today's version of every effective-dated attribute. For historical reports, bound it: `AND term_code_eff <= :report_term`. Otherwise every student's major, every course's title, and every employee's job appears as what it is NOW, not what it was THEN.

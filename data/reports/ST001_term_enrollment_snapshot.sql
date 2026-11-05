-- REPORT_ID: ST001
-- TITLE: Term Enrollment Snapshot by Level and Student Type
-- CATEGORY: Student Enrollment
-- TABLES: SFRSTCR, STVRSTS, SGBSTDN, STVLEVL, STVSTYP
-- SEVERITY: INFO
-- DESCRIPTION: Headcount, full-time and part-time counts, and credit hours for one term, grouped by the student's level and student type as of that term. Each student counts once, however many sections they hold. A registration counts when its status is one Banner itself counts in section enrollment (STVRSTS_INCL_SECT_ENRL = 'Y'), so no status codes are hard-coded and drops or withdrawals your school excludes stay excluded.
-- WHEN_TO_USE: Census-day and end-of-term headcount, weekly tracking while registration is open, and a cross-check against official IR numbers. Parameters: :term_code is the Banner term code (STVTERM_CODE); :full_time_hours is the credit-hour threshold your school uses for full time (12 is common for undergraduates). In Argos, bind :term_code to a drop-down whose SQL reads STVTERM and :full_time_hours to an edit box.
-- CAVEATS: Level and student type come from the latest SGBSTDN row whose effective term is on or before the parameter term. SGBSTDN is effective-dated, so a row created years ago still applies today if nothing changed since. Registered students with no SGBSTDN row at all are grouped as "(no student record)". The full-time flag uses one threshold for everyone; graduate, summer and part-of-term rules differ by school, so treat it as indicative and use SFRTHST (time status history) when your school runs time-status processing. Credit hours are SFRSTCR_CREDIT_HR as registered, including zero-credit and continuing-education sections. Numbers move daily during registration; official census numbers usually come from a frozen snapshot. Students whose only sections are waitlisted or dropped are not counted.

WITH enrolled AS (
    -- one row per student with their counted registrations in the term
    SELECT r.sfrstcr_pidm                          AS pidm,
           SUM(COALESCE(r.sfrstcr_credit_hr, 0))   AS credit_hours
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code      = :term_code
       AND s.stvrsts_incl_sect_enrl = 'Y'
     GROUP BY r.sfrstcr_pidm
),
student_row AS (
    -- latest SGBSTDN row on or before the term (effective-dated table)
    SELECT g.sgbstdn_pidm      AS pidm,
           g.sgbstdn_levl_code AS levl_code,
           g.sgbstdn_styp_code AS styp_code,
           ROW_NUMBER() OVER (PARTITION BY g.sgbstdn_pidm
                              ORDER BY g.sgbstdn_term_code_eff DESC) AS rn
      FROM sgbstdn g
     WHERE g.sgbstdn_term_code_eff <= :term_code
       AND EXISTS (SELECT 1 FROM enrolled e WHERE e.pidm = g.sgbstdn_pidm)
),
labelled AS (
    SELECT COALESCE(sr.levl_code, '(none)')                   AS level_code,
           COALESCE(lv.stvlevl_desc, '(no student record)')   AS level_desc,
           COALESCE(sr.styp_code, '(none)')                   AS student_type_code,
           COALESCE(ty.stvstyp_desc, '(no student record)')   AS student_type_desc,
           e.credit_hours
      FROM enrolled e
      LEFT JOIN student_row sr ON sr.pidm = e.pidm
                              AND sr.rn   = 1
      LEFT JOIN stvlevl lv     ON lv.stvlevl_code = sr.levl_code
      LEFT JOIN stvstyp ty     ON ty.stvstyp_code = sr.styp_code
)
SELECT level_code,
       level_desc,
       student_type_code,
       student_type_desc,
       COUNT(*)                                                         AS headcount,
       SUM(CASE WHEN credit_hours >= :full_time_hours THEN 1 ELSE 0 END) AS full_time,
       SUM(CASE WHEN credit_hours <  :full_time_hours THEN 1 ELSE 0 END) AS part_time,
       SUM(credit_hours)                                                AS credit_hours,
       ROUND(AVG(credit_hours), 2)                                      AS avg_credit_hours
  FROM labelled
 GROUP BY level_code, level_desc, student_type_code, student_type_desc
 ORDER BY level_code, student_type_code;

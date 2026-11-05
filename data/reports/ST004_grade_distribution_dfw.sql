-- REPORT_ID: ST004
-- TITLE: Course Success and DFW Rates for a Term
-- CATEGORY: Student Grades
-- TABLES: SFRSTCR, STVRSTS, SSBSECT, SHRGRDE
-- SEVERITY: INFO
-- DESCRIPTION: For each course in a term: how many students succeeded, how many earned an unsuccessful grade, how many withdrew, how many have no grade yet, and the resulting DFW rate. "Success" is defined from the grade rules in SHRGRDE, not from grade letters, so the same SQL works whatever grading scale your school uses: a grade counts as success when it is marked as passed and is either a non-GPA grade (pass/fail style) or carries at least the quality points you choose (2.0 means C or better on a 4-point scale).
-- WHEN_TO_USE: End of term for program review, gateway-course monitoring and accreditation evidence; mid-term with grades still missing to see where grading is late. Parameters: :term_code (STVTERM_CODE); :min_success_points, the lowest quality points that count as success (2.0 is the usual "C or better"); :subj_code, one subject, or 'ALL' for every subject. The 'ALL' default is the Argos do-nothing pattern: a shared report keeps its old behaviour until someone narrows it.
-- CAVEATS: Grades are read from SFRSTCR_GRDE_CODE, the grade entered for the registration. After grades roll to academic history, later grade changes are recorded in SHRTCKG and may not be reflected here; for an official after-the-fact distribution, rebuild this from SHRTCKN and the latest SHRTCKG row per course. Grade rules come from the latest SHRGRDE row for the grade and level whose effective term is on or before the term. A grade with no matching SHRGRDE rule is counted in grade_rule_missing rather than guessed. Withdrawals are registrations whose status has STVRSTS_WITHDRAW_IND = 'Y'; a "W" entered as a grade on a still-enrolled registration is counted by its SHRGRDE rule instead. Rows are courses (subject plus number), so all sections of a course are combined.

WITH regs AS (
    SELECT r.sfrstcr_pidm,
           r.sfrstcr_term_code,
           r.sfrstcr_crn,
           r.sfrstcr_levl_code,
           r.sfrstcr_grde_code,
           s.stvrsts_withdraw_ind
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code = :term_code
       AND (s.stvrsts_incl_sect_enrl = 'Y' OR s.stvrsts_withdraw_ind = 'Y')
),
grade_rule AS (
    -- latest grade rule per grade code and level on or before the term
    SELECT g.shrgrde_code,
           g.shrgrde_levl_code,
           g.shrgrde_passed_ind,
           g.shrgrde_gpa_ind,
           g.shrgrde_quality_points,
           ROW_NUMBER() OVER (PARTITION BY g.shrgrde_code, g.shrgrde_levl_code
                              ORDER BY g.shrgrde_term_code_effective DESC) AS rn
      FROM shrgrde g
     WHERE g.shrgrde_term_code_effective <= :term_code
),
classified AS (
    SELECT ss.ssbsect_subj_code AS subject,
           ss.ssbsect_crse_numb AS course_number,
           ss.ssbsect_crn       AS crn,
           CASE
               WHEN rg.stvrsts_withdraw_ind = 'Y'          THEN 'WITHDRAWN'
               WHEN rg.sfrstcr_grde_code IS NULL            THEN 'NO GRADE YET'
               WHEN gr.shrgrde_code IS NULL                 THEN 'RULE MISSING'
               WHEN gr.shrgrde_passed_ind = 'Y'
                AND (gr.shrgrde_gpa_ind = 'N'
                     OR gr.shrgrde_quality_points >= :min_success_points)
                                                            THEN 'SUCCESS'
               ELSE                                              'UNSUCCESSFUL'
           END                  AS outcome
      FROM regs rg
      JOIN ssbsect ss         ON ss.ssbsect_term_code = rg.sfrstcr_term_code
                             AND ss.ssbsect_crn       = rg.sfrstcr_crn
      LEFT JOIN grade_rule gr ON gr.shrgrde_code      = rg.sfrstcr_grde_code
                             AND gr.shrgrde_levl_code = rg.sfrstcr_levl_code
                             AND gr.rn = 1
     WHERE (:subj_code = 'ALL' OR ss.ssbsect_subj_code = :subj_code)
),
by_course AS (
    SELECT subject,
           course_number,
           COUNT(DISTINCT crn)                                         AS sections,
           COUNT(*)                                                    AS registrations,
           SUM(CASE WHEN outcome = 'SUCCESS'      THEN 1 ELSE 0 END)   AS success,
           SUM(CASE WHEN outcome = 'UNSUCCESSFUL' THEN 1 ELSE 0 END)   AS unsuccessful,
           SUM(CASE WHEN outcome = 'WITHDRAWN'    THEN 1 ELSE 0 END)   AS withdrawn,
           SUM(CASE WHEN outcome = 'NO GRADE YET' THEN 1 ELSE 0 END)   AS no_grade_yet,
           SUM(CASE WHEN outcome = 'RULE MISSING' THEN 1 ELSE 0 END)   AS grade_rule_missing
      FROM classified
     GROUP BY subject, course_number
)
SELECT subject,
       course_number,
       sections,
       registrations,
       success,
       unsuccessful,
       withdrawn,
       no_grade_yet,
       grade_rule_missing,
       CASE WHEN success + unsuccessful + withdrawn > 0
            THEN ROUND(100.0 * (unsuccessful + withdrawn)
                       / (success + unsuccessful + withdrawn), 1)
       END AS dfw_pct
  FROM by_course
 ORDER BY dfw_pct DESC NULLS LAST,
          registrations DESC;

-- REPORT_ID: ST006
-- TITLE: Enrolled Students with No Advisor, No Primary Advisor, or a Departed Advisor
-- CATEGORY: Student Advising
-- TABLES: SFRSTCR, STVRSTS, SGRADVR, PEBEMPL, SGBSTDN, SPRIDEN
-- SEVERITY: MEDIUM
-- DESCRIPTION: Students enrolled in a term whose advisor assignment needs attention: no advisor in effect, advisors but none marked primary, more than one primary, or a primary advisor whose employee record is terminated (PEBEMPL_EMPL_STATUS = 'T'). Advisor assignments are read the way Banner applies them: the set of SGRADVR rows at the latest effective term on or before the term you ask about.
-- WHEN_TO_USE: Start of each term, after advisor reassignments, and whenever an advisor leaves. Parameter: :term_code (STVTERM_CODE). Group the output by program in Argos to hand each department its own list.
-- CAVEATS: SGRADVR is effective-dated as a set: the advisors in effect for a term are all rows at the single latest SGRADVR_TERM_CODE_EFF on or before that term, and rows at earlier effective terms no longer apply. Older installations also carry a single advisor in SGBSTDN_ADVR_PIDM; this report ignores that column. "Departed" only catches advisors who have a PEBEMPL row; advisors who were never employees in Banner HR (adjuncts paid elsewhere, external staff) cannot be checked this way. Level and program come from the latest SGBSTDN row on or before the term. Banner ID is from the current SPRIDEN row (SPRIDEN_CHANGE_IND IS NULL).

WITH enrolled AS (
    SELECT DISTINCT r.sfrstcr_pidm AS pidm
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code      = :term_code
       AND s.stvrsts_incl_sect_enrl = 'Y'
),
advisor_eff AS (
    -- the one effective term whose advisor set applies
    SELECT a.sgradvr_pidm              AS pidm,
           MAX(a.sgradvr_term_code_eff) AS eff_term
      FROM sgradvr a
     WHERE a.sgradvr_term_code_eff <= :term_code
       AND EXISTS (SELECT 1 FROM enrolled e WHERE e.pidm = a.sgradvr_pidm)
     GROUP BY a.sgradvr_pidm
),
advisors_now AS (
    SELECT a.sgradvr_pidm                                              AS pidm,
           COUNT(*)                                                    AS advisors,
           SUM(CASE WHEN a.sgradvr_prim_ind = 'Y' THEN 1 ELSE 0 END)   AS primary_advisors,
           SUM(CASE WHEN a.sgradvr_prim_ind = 'Y'
                     AND pe.pebempl_empl_status = 'T' THEN 1 ELSE 0 END) AS primary_terminated
      FROM sgradvr a
      JOIN advisor_eff ae  ON ae.pidm     = a.sgradvr_pidm
                          AND ae.eff_term = a.sgradvr_term_code_eff
      LEFT JOIN pebempl pe ON pe.pebempl_pidm = a.sgradvr_advr_pidm
     GROUP BY a.sgradvr_pidm
),
student_row AS (
    SELECT g.sgbstdn_pidm      AS pidm,
           g.sgbstdn_levl_code AS levl_code,
           g.sgbstdn_program_1 AS program,
           ROW_NUMBER() OVER (PARTITION BY g.sgbstdn_pidm
                              ORDER BY g.sgbstdn_term_code_eff DESC) AS rn
      FROM sgbstdn g
     WHERE g.sgbstdn_term_code_eff <= :term_code
       AND EXISTS (SELECT 1 FROM enrolled e WHERE e.pidm = g.sgbstdn_pidm)
),
findings AS (
    SELECT e.pidm,
           COALESCE(an.advisors, 0)         AS advisors_in_effect,
           COALESCE(an.primary_advisors, 0) AS primary_advisors,
           CASE
               WHEN an.pidm IS NULL               THEN 'NO ADVISOR'
               WHEN an.primary_advisors = 0       THEN 'NO PRIMARY ADVISOR'
               WHEN an.primary_advisors > 1       THEN 'MORE THAN ONE PRIMARY'
               WHEN an.primary_terminated > 0     THEN 'PRIMARY ADVISOR TERMINATED'
           END                              AS finding
      FROM enrolled e
      LEFT JOIN advisors_now an ON an.pidm = e.pidm
)
SELECT i.spriden_id          AS banner_id,
       sr.levl_code          AS level_code,
       sr.program            AS program,
       f.advisors_in_effect,
       f.primary_advisors,
       f.finding
  FROM findings f
  JOIN spriden i           ON i.spriden_pidm = f.pidm
                          AND i.spriden_change_ind IS NULL
  LEFT JOIN student_row sr ON sr.pidm = f.pidm
                          AND sr.rn   = 1
 WHERE f.finding IS NOT NULL
 ORDER BY f.finding, sr.program, i.spriden_id;

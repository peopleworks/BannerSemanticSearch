-- REPORT_ID: ST003
-- TITLE: Registration Holds on Current Students, and Who Has Not Registered Yet
-- CATEGORY: Student Registration
-- TABLES: SFRSTCR, STVRSTS, SPRHOLD, STVHLDD, SPRIDEN
-- SEVERITY: MEDIUM
-- DESCRIPTION: Students enrolled in one term who carry a hold, active today, whose hold type blocks registration (STVHLDD_REG_HOLD_IND = 'Y'). Each row shows the hold, the office that placed it, the amount owed, how long it has been in place, and whether the student is already registered for the next term. Students with a blocking hold and no registration for next term are the ones to contact first.
-- WHEN_TO_USE: Two to four weeks before priority registration opens, and weekly while it is open. Parameters: :term_code, the current term whose students you want to reach; :next_term_code, the term they should be registering for. Both are STVTERM codes. In Argos, two drop-downs fed by STVTERM work well, with :next_term_code defaulting to the next term.
-- CAVEATS: A hold counts as active when its from-date is on or before now and its to-date is empty or later than now; Banner closes a hold by moving the to-date, so a hold released today drops out. A student with two blocking holds appears on two rows. Only hold types flagged to block registration are shown; transcript, graduation and AR holds without that flag are not. The population is students enrolled in :term_code, so new and returning-after-absence students are not here. Banner ID comes from the current SPRIDEN row (SPRIDEN_CHANGE_IND IS NULL); older IDs and names live on rows where that column is filled. SPRHOLD_REASON is free text and can hold sensitive notes, so it is left out on purpose.

WITH current_students AS (
    SELECT DISTINCT r.sfrstcr_pidm AS pidm
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code      = :term_code
       AND s.stvrsts_incl_sect_enrl = 'Y'
),
next_term AS (
    SELECT DISTINCT r.sfrstcr_pidm AS pidm
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code      = :next_term_code
       AND s.stvrsts_incl_sect_enrl = 'Y'
)
SELECT i.spriden_id                                  AS banner_id,
       h.sprhold_hldd_code                           AS hold_code,
       hd.stvhldd_desc                               AS hold_desc,
       h.sprhold_orig_code                           AS placed_by_office,
       h.sprhold_from_date                           AS hold_from,
       h.sprhold_to_date                             AS hold_to,
       h.sprhold_amount_owed                         AS amount_owed,
       CASE WHEN h.sprhold_from_date >= CURRENT_DATE - 30  THEN '0-30 days'
            WHEN h.sprhold_from_date >= CURRENT_DATE - 90  THEN '31-90 days'
            WHEN h.sprhold_from_date >= CURRENT_DATE - 365 THEN '91-365 days'
            ELSE 'over 1 year'
       END                                           AS hold_age,
       CASE WHEN nt.pidm IS NULL THEN 'N' ELSE 'Y' END AS registered_next_term
  FROM current_students cs
  JOIN sprhold h      ON h.sprhold_pidm = cs.pidm
  JOIN stvhldd hd     ON hd.stvhldd_code = h.sprhold_hldd_code
  JOIN spriden i      ON i.spriden_pidm = cs.pidm
                     AND i.spriden_change_ind IS NULL
  LEFT JOIN next_term nt ON nt.pidm = cs.pidm
 WHERE hd.stvhldd_reg_hold_ind = 'Y'
   AND h.sprhold_from_date <= CURRENT_DATE
   AND (h.sprhold_to_date IS NULL OR h.sprhold_to_date > CURRENT_DATE)
 ORDER BY registered_next_term,
          hold_code,
          hold_from;

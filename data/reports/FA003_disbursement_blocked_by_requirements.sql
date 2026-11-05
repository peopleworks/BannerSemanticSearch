-- REPORT_ID: FA003
-- TITLE: Accepted Aid Held Back by Unsatisfied Disbursement Requirements
-- CATEGORY: Financial Aid Tracking
-- TABLES: RVQ_STUDENT_REQUIREMENTS, RVQ_AWARD
-- SEVERITY: HIGH
-- DESCRIPTION: For one aid year, each tracking requirement that is not satisfied and must be satisfied before disbursement (DISB_IND = 'Y'), with the number of students it holds back, the number of accepted awards affected, the accepted dollars on those awards, and the oldest status date. A requirement attached to a fund only blocks that fund; a requirement with no fund blocks every accepted award the student has.
-- WHEN_TO_USE: Weekly before each disbursement run, and the week before the term starts, to decide which requirements to chase first. Parameter: :aidy_code, the four-character aid year code. In Argos, add a drill-down from a requirement row to the student list by keeping the blocked CTE and selecting PIDM instead of grouping.
-- CAVEATS: Built on the delivered RVQ views that support Ethos and Student Financial Aid self-service, so it needs no grants on the tracking or award base tables. Check once that RVQ_STUDENT_REQUIREMENTS returns requirements that are hidden from the web at your school (compare one student with RRAAREQ); if it only returns web-visible requirements, the base table RRRAREQ is the full source. Totals per requirement do not add up across requirements: a student held by two requirements is counted under both. Accepted amount includes any part already paid in an earlier period, so this is accepted aid touched by the requirement, not unpaid aid. Duplicate requirement rows for the same student, requirement and fund (for example one per period) are collapsed before amounts are summed.

WITH open_req AS (
    SELECT q.pidm,
           q.treq_code,
           q.treq_desc,
           q.fund_code,
           MIN(q.stat_date) AS status_date
      FROM rvq_student_requirements q
     WHERE q.aidy_code = :aidy_code
       AND q.disb_ind  = 'Y'
       AND COALESCE(q.sat_ind, 'N') <> 'Y'
     GROUP BY q.pidm, q.treq_code, q.treq_desc, q.fund_code
),
accepted AS (
    SELECT w.pidm,
           w.award_fund_code,
           w.accepted_amount
      FROM rvq_award w
     WHERE w.aid_year_code   = :aidy_code
       AND w.accepted_amount > 0
),
blocked AS (
    -- one row per requirement and blocked award, however many requirement rows matched
    SELECT r.treq_code,
           r.treq_desc,
           r.pidm,
           a.award_fund_code,
           a.accepted_amount,
           MIN(r.status_date) AS status_date
      FROM open_req r
      JOIN accepted a ON a.pidm = r.pidm
                     AND (r.fund_code IS NULL OR r.fund_code = a.award_fund_code)
     GROUP BY r.treq_code, r.treq_desc, r.pidm, a.award_fund_code, a.accepted_amount
)
SELECT b.treq_code                   AS requirement_code,
       b.treq_desc                   AS requirement_desc,
       COUNT(DISTINCT b.pidm)        AS students_held,
       COUNT(*)                      AS awards_held,
       SUM(b.accepted_amount)        AS accepted_amount_held,
       MIN(b.status_date)            AS oldest_status_date
  FROM blocked b
 GROUP BY b.treq_code, b.treq_desc
 ORDER BY accepted_amount_held DESC;

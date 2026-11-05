-- REPORT_ID: HR002
-- TITLE: Budgeted Positions with No Incumbent Today
-- CATEGORY: Position Control
-- TABLES: NBBPOSN, NBRPTOT, NBRBJOB, NBRJOBS
-- SEVERITY: MEDIUM
-- DESCRIPTION: Positions that are active, carry a position budget for the fiscal year, and have nobody in an active job on them today. Shows title, employee class, position class, budget organization, budgeted amount and budgeted FTE, so a budget office can see vacant money at a glance and a hiring manager can see which seats are open.
-- WHEN_TO_USE: Monthly vacancy review, budget building (vacant positions are the first source of savings), and before any position freeze. Parameters: :fiscal_year, the Position Control fiscal year exactly as stored in NBRPTOT_FISC_CODE; :posn_status, the NBBPOSN_STATUS value that means active at your school ('A' in a baseline install); :budget_status, the NBRPTOT_STATUS value for an approved budget ('A' in a baseline install). Both status meanings are not spelled out in the delivered column comments, so confirm them on the position and budget forms before relying on them.
-- CAVEATS: Pooled positions (NBBPOSN_TYPE other than single) can hold many people and are only listed here when nobody at all is in them; use the budgeted FTE against the sum of job FTE for those. A position counts as filled when any job on it is in effect today (NBRBJOB begin date on or before today, end date empty or later) and its latest NBRJOBS row is active or on leave; a person on leave therefore keeps the seat filled. NBRPTOT can hold several rows for one position and fiscal year (one per budget ID and phase, NBRPTOT_OBUD_CODE and NBRPTOT_OBPH_CODE, and a new row for each budget change), so the status filter is applied first and only then is the latest row by effective date kept; filtering after the ranking would let a newer working-phase row hide an approved vacancy. Positions budgeted at zero are excluded. Budget organization is NBRPTOT_ORGN_CODE, which can differ from the organization of the person who last held the job.

WITH budget_now AS (
    SELECT t.nbrptot_posn,
           t.nbrptot_coas_code,
           t.nbrptot_orgn_code,
           t.nbrptot_budget,
           t.nbrptot_fte,
           t.nbrptot_status,
           ROW_NUMBER() OVER (PARTITION BY t.nbrptot_posn, t.nbrptot_fisc_code
                              ORDER BY t.nbrptot_effective_date DESC) AS rn
      FROM nbrptot t
     WHERE t.nbrptot_fisc_code      = :fiscal_year
       AND t.nbrptot_status         = :budget_status
       AND t.nbrptot_effective_date <= CURRENT_DATE
),
job_now AS (
    SELECT j.nbrjobs_pidm,
           j.nbrjobs_posn,
           j.nbrjobs_suff,
           j.nbrjobs_status,
           ROW_NUMBER() OVER (PARTITION BY j.nbrjobs_pidm, j.nbrjobs_posn, j.nbrjobs_suff
                              ORDER BY j.nbrjobs_effective_date DESC) AS rn
      FROM nbrjobs j
     WHERE j.nbrjobs_effective_date <= CURRENT_DATE
),
filled AS (
    SELECT DISTINCT b.nbrbjob_posn AS posn
      FROM nbrbjob b
      JOIN job_now jn ON jn.nbrjobs_pidm = b.nbrbjob_pidm
                     AND jn.nbrjobs_posn = b.nbrbjob_posn
                     AND jn.nbrjobs_suff = b.nbrbjob_suff
                     AND jn.rn = 1
     WHERE b.nbrbjob_begin_date <= CURRENT_DATE
       AND (b.nbrbjob_end_date IS NULL OR b.nbrbjob_end_date > CURRENT_DATE)
       AND jn.nbrjobs_status <> 'T'
)
SELECT p.nbbposn_posn              AS position,
       p.nbbposn_title             AS title,
       p.nbbposn_type              AS single_or_pooled,
       p.nbbposn_ecls_code         AS employee_class,
       p.nbbposn_pcls_code         AS position_class,
       bn.nbrptot_coas_code        AS coas_code,
       bn.nbrptot_orgn_code        AS budget_orgn,
       bn.nbrptot_budget           AS budgeted_amount,
       bn.nbrptot_fte              AS budgeted_fte
  FROM nbbposn p
  JOIN budget_now bn ON bn.nbrptot_posn = p.nbbposn_posn
                    AND bn.rn = 1
 WHERE p.nbbposn_status  = :posn_status
   AND COALESCE(bn.nbrptot_budget, 0) > 0
   AND NOT EXISTS (SELECT 1 FROM filled f WHERE f.posn = p.nbbposn_posn)
 ORDER BY bn.nbrptot_orgn_code, bn.nbrptot_budget DESC;

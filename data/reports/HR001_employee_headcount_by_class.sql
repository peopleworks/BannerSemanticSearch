-- REPORT_ID: HR001
-- TITLE: Employee Headcount and FTE by Employee Class, with Job Record Gaps
-- CATEGORY: HR Headcount
-- TABLES: PEBEMPL, PTRECLS, NBRBJOB, NBRJOBS
-- SEVERITY: INFO
-- DESCRIPTION: One row per employee class with active employees, employees on any kind of leave, total FTE of the jobs in effect today, and two data-quality counts that explain most headcount disagreements: active employees with no job in effect today, and employees with more than one primary job in effect. Job status is read from the latest NBRJOBS row effective on or before today for each position and suffix.
-- WHEN_TO_USE: Monthly headcount for leadership, before IPEDS Human Resources and state reporting, and whenever two offices quote different employee counts. No parameters; it reports as of the day it runs. To report as of another date, replace CURRENT_DATE with a date parameter (for example one named as_of_date) in the three places it appears.
-- CAVEATS: PEBEMPL_EMPL_STATUS values are A (active), T (terminated) and four leave codes (B, L, F, P); leave is counted separately and terminated employees are excluded. FTE counts only jobs whose current NBRJOBS status is A, so jobs on leave do not add FTE. A job is in effect when its NBRBJOB begin date is on or before today and its end date is empty or later. NBRJOBS is effective-dated: an old row still applies until a newer one replaces it, which is why the latest row per position and suffix is taken instead of filtering on a date range. Employee class is the employee-level class on PEBEMPL; individual jobs can carry a different class on NBRJOBS_ECLS_CODE. Student workers and adjuncts are included when your school gives them PEBEMPL records; split them out by class.

WITH job_now AS (
    -- latest job record per person, position and suffix, effective today
    SELECT j.nbrjobs_pidm,
           j.nbrjobs_posn,
           j.nbrjobs_suff,
           j.nbrjobs_status,
           j.nbrjobs_fte,
           ROW_NUMBER() OVER (PARTITION BY j.nbrjobs_pidm, j.nbrjobs_posn, j.nbrjobs_suff
                              ORDER BY j.nbrjobs_effective_date DESC) AS rn
      FROM nbrjobs j
     WHERE j.nbrjobs_effective_date <= CURRENT_DATE
),
jobs_in_effect AS (
    SELECT b.nbrbjob_pidm                                              AS pidm,
           COUNT(*)                                                    AS jobs,
           SUM(CASE WHEN b.nbrbjob_contract_type = 'P' THEN 1 ELSE 0 END) AS primary_jobs,
           SUM(CASE WHEN jn.nbrjobs_status = 'A'
                    THEN COALESCE(jn.nbrjobs_fte, 0) ELSE 0 END)       AS active_fte
      FROM nbrbjob b
      JOIN job_now jn ON jn.nbrjobs_pidm = b.nbrbjob_pidm
                     AND jn.nbrjobs_posn = b.nbrbjob_posn
                     AND jn.nbrjobs_suff = b.nbrbjob_suff
                     AND jn.rn = 1
     WHERE b.nbrbjob_begin_date <= CURRENT_DATE
       AND (b.nbrbjob_end_date IS NULL OR b.nbrbjob_end_date > CURRENT_DATE)
       AND jn.nbrjobs_status <> 'T'
     GROUP BY b.nbrbjob_pidm
),
per_employee AS (
    SELECT e.pebempl_ecls_code                      AS ecls_code,
           e.pebempl_empl_status                    AS empl_status,
           COALESCE(je.jobs, 0)                     AS jobs,
           COALESCE(je.primary_jobs, 0)             AS primary_jobs,
           COALESCE(je.active_fte, 0)               AS active_fte
      FROM pebempl e
      LEFT JOIN jobs_in_effect je ON je.pidm = e.pebempl_pidm
     WHERE e.pebempl_empl_status <> 'T'
)
SELECT pe.ecls_code                                                        AS employee_class,
       c.ptrecls_long_desc                                                 AS class_desc,
       SUM(CASE WHEN pe.empl_status = 'A' THEN 1 ELSE 0 END)               AS active_employees,
       SUM(CASE WHEN pe.empl_status <> 'A' THEN 1 ELSE 0 END)              AS on_leave,
       SUM(pe.active_fte)                                                  AS active_fte,
       SUM(CASE WHEN pe.empl_status = 'A' AND pe.jobs = 0 THEN 1 ELSE 0 END) AS active_with_no_job,
       SUM(CASE WHEN pe.primary_jobs > 1 THEN 1 ELSE 0 END)                AS more_than_one_primary
  FROM per_employee pe
  LEFT JOIN ptrecls c ON c.ptrecls_code = pe.ecls_code
 GROUP BY pe.ecls_code, c.ptrecls_long_desc
 ORDER BY pe.ecls_code;

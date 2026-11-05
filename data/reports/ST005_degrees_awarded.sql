-- REPORT_ID: ST005
-- TITLE: Degrees Awarded in a Graduation Term by Level, College, Degree and Major
-- CATEGORY: Student Outcomes
-- TABLES: SHRDGMR, STVDEGS, STVLEVL, STVCOLL, STVDEGC, STVMAJR
-- SEVERITY: INFO
-- DESCRIPTION: Counts degree records and distinct graduates for one graduation term, grouped by level, college, degree and first major, with descriptions. Whether a degree counts as awarded comes from the degree status validation (STVDEGS_AWARD_STATUS_IND = 'A'), so no local status codes are hard-coded. Pending degrees can be included for commencement planning.
-- WHEN_TO_USE: After degrees are conferred, for commencement programs, board reports, IPEDS Completions preparation and program review; before conferral with pending included, to size the graduating class. Parameters: :grad_term_code, the term stored in SHRDGMR_TERM_CODE_GRAD; :include_pending, 'Y' to add degrees whose status is pending (STVDEGS_AWARD_STATUS_IND = 'P'), 'N' for awarded only.
-- CAVEATS: One student can hold several SHRDGMR rows (one per degree sought, numbered by SHRDGMR_SEQ_NO), so degrees and graduates differ when someone earns two credentials in the same term. Only the first major (SHRDGMR_MAJR_CODE_1) is used; second majors, minors and concentrations sit in other columns, and in curriculum-managed installations the full set is in SORLCUR and SORLFOS outcome records. Grouping is by graduation term, not by SHRDGMR_GRAD_DATE; schools that confer on several dates within a term see them combined. IPEDS counts follow CIP codes and first or second major rules that this summary does not apply (STVMAJR_CIPC_CODE is available if you need it).

WITH degrees AS (
    SELECT d.shrdgmr_pidm,
           d.shrdgmr_levl_code,
           d.shrdgmr_coll_code_1,
           d.shrdgmr_degc_code,
           d.shrdgmr_majr_code_1,
           ds.stvdegs_award_status_ind AS award_status
      FROM shrdgmr d
      JOIN stvdegs ds ON ds.stvdegs_code = d.shrdgmr_degs_code
     WHERE d.shrdgmr_term_code_grad = :grad_term_code
       AND (ds.stvdegs_award_status_ind = 'A'
            OR (:include_pending = 'Y' AND ds.stvdegs_award_status_ind = 'P'))
)
SELECT dg.shrdgmr_levl_code                 AS level_code,
       lv.stvlevl_desc                      AS level_desc,
       dg.shrdgmr_coll_code_1               AS college_code,
       co.stvcoll_desc                      AS college_desc,
       dg.shrdgmr_degc_code                 AS degree_code,
       dc.stvdegc_desc                      AS degree_desc,
       dg.shrdgmr_majr_code_1               AS major_code,
       mj.stvmajr_desc                      AS major_desc,
       dg.award_status,
       COUNT(*)                             AS degree_records,
       COUNT(DISTINCT dg.shrdgmr_pidm)      AS graduates
  FROM degrees dg
  LEFT JOIN stvlevl lv ON lv.stvlevl_code = dg.shrdgmr_levl_code
  LEFT JOIN stvcoll co ON co.stvcoll_code = dg.shrdgmr_coll_code_1
  LEFT JOIN stvdegc dc ON dc.stvdegc_code = dg.shrdgmr_degc_code
  LEFT JOIN stvmajr mj ON mj.stvmajr_code = dg.shrdgmr_majr_code_1
 GROUP BY dg.shrdgmr_levl_code, lv.stvlevl_desc,
          dg.shrdgmr_coll_code_1, co.stvcoll_desc,
          dg.shrdgmr_degc_code, dc.stvdegc_desc,
          dg.shrdgmr_majr_code_1, mj.stvmajr_desc,
          dg.award_status
 ORDER BY level_code, college_code, degree_code, major_code, dg.award_status;

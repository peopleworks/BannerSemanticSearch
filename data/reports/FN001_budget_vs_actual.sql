-- REPORT_ID: FN001
-- TITLE: Budget vs Actual vs Encumbrance by Organization and Account
-- CATEGORY: Finance Budget
-- TABLES: FGBOPAL, FTVORGN, FTVACCT, FTVATYP
-- SEVERITY: INFO
-- DESCRIPTION: For one chart and fiscal year, one row per organization and account with adopted budget, budget adjustments, current budget, year-to-date actual, open encumbrances, budget reservations, available balance and percent used. Read from the operating ledger (FGBOPAL), the same summary table the budget inquiry forms use, so it matches what department managers see on screen. Each account carries its internal account type (revenue, labor, expense and so on) so revenue and expense lines can be read separately.
-- WHEN_TO_USE: Monthly budget review with department heads, year-end spending checks, and any "how much do I have left" question. Parameters: :coas_code, the chart of accounts code; :fiscal_year, the two-character FSYR_CODE (check FTVFSYR for your codes); :orgn_code, one organization, or 'ALL' for every organization (the Argos do-nothing default). In Argos, a drop-down of organizations from FTVORGN with an extra 'ALL' row is the usual control.
-- CAVEATS: Uses the period 14 columns, which Banner documents as accumulated from period 00 to 14, so this is the full fiscal year to date including any accrual period. For a month-end view, replace every _14_ with the period you want (01 to 12); each period column also accumulates from 00. Rolls up across fund, program, activity, location and commitment type; add those columns to the CTE and GROUP BY for more detail. Organization and account titles come from the latest FTVORGN and FTVACCT rows effective today, so a code renamed since the fiscal year shows its new title. Available balance is meaningful for expense and labor accounts; for revenue accounts read it as budget not yet earned, and check the sign convention against the budget inquiry form before publishing totals. Budget-only rows with no activity are kept; rows that are zero in every column are dropped.

WITH ledger AS (
    SELECT p.fgbopal_coas_code                                   AS coas_code,
           p.fgbopal_orgn_code                                   AS orgn_code,
           p.fgbopal_acct_code                                   AS acct_code,
           SUM(COALESCE(p.fgbopal_14_adopt_bud, 0))              AS adopted_budget,
           SUM(COALESCE(p.fgbopal_14_bud_adjt, 0))               AS budget_adjustments,
           SUM(COALESCE(p.fgbopal_14_ytd_actv, 0))               AS ytd_actual,
           SUM(COALESCE(p.fgbopal_14_encumb, 0))                 AS encumbrances,
           SUM(COALESCE(p.fgbopal_14_bud_rsrv, 0))               AS reservations
      FROM fgbopal p
     WHERE p.fgbopal_coas_code = :coas_code
       AND p.fgbopal_fsyr_code = :fiscal_year
       AND (:orgn_code = 'ALL' OR p.fgbopal_orgn_code = :orgn_code)
     GROUP BY p.fgbopal_coas_code, p.fgbopal_orgn_code, p.fgbopal_acct_code
),
orgn_now AS (
    -- FTVORGN is effective-dated: keep the latest row in effect today
    SELECT o.ftvorgn_coas_code,
           o.ftvorgn_orgn_code,
           o.ftvorgn_title,
           ROW_NUMBER() OVER (PARTITION BY o.ftvorgn_coas_code, o.ftvorgn_orgn_code
                              ORDER BY o.ftvorgn_eff_date DESC) AS rn
      FROM ftvorgn o
     WHERE o.ftvorgn_coas_code = :coas_code
       AND o.ftvorgn_eff_date <= CURRENT_DATE
),
acct_now AS (
    SELECT a.ftvacct_coas_code,
           a.ftvacct_acct_code,
           a.ftvacct_title,
           a.ftvacct_atyp_code,
           ROW_NUMBER() OVER (PARTITION BY a.ftvacct_coas_code, a.ftvacct_acct_code
                              ORDER BY a.ftvacct_eff_date DESC) AS rn
      FROM ftvacct a
     WHERE a.ftvacct_coas_code = :coas_code
       AND a.ftvacct_eff_date <= CURRENT_DATE
),
atyp_now AS (
    SELECT t.ftvatyp_coas_code,
           t.ftvatyp_atyp_code,
           t.ftvatyp_internal_atyp_code,
           ROW_NUMBER() OVER (PARTITION BY t.ftvatyp_coas_code, t.ftvatyp_atyp_code
                              ORDER BY t.ftvatyp_eff_date DESC) AS rn
      FROM ftvatyp t
     WHERE t.ftvatyp_coas_code = :coas_code
       AND t.ftvatyp_eff_date <= CURRENT_DATE
)
SELECT l.orgn_code,
       o.ftvorgn_title                                           AS orgn_title,
       l.acct_code,
       a.ftvacct_title                                           AS acct_title,
       t.ftvatyp_internal_atyp_code                              AS internal_acct_type,
       l.adopted_budget,
       l.budget_adjustments,
       l.adopted_budget + l.budget_adjustments                   AS current_budget,
       l.ytd_actual,
       l.encumbrances,
       l.reservations,
       l.adopted_budget + l.budget_adjustments
         - l.ytd_actual - l.encumbrances - l.reservations        AS available_balance,
       CASE WHEN l.adopted_budget + l.budget_adjustments <> 0
            THEN ROUND(100.0 * (l.ytd_actual + l.encumbrances)
                       / (l.adopted_budget + l.budget_adjustments), 1)
       END                                                       AS pct_used
  FROM ledger l
  LEFT JOIN orgn_now o ON o.ftvorgn_coas_code = l.coas_code
                      AND o.ftvorgn_orgn_code = l.orgn_code
                      AND o.rn = 1
  LEFT JOIN acct_now a ON a.ftvacct_coas_code = l.coas_code
                      AND a.ftvacct_acct_code = l.acct_code
                      AND a.rn = 1
  LEFT JOIN atyp_now t ON t.ftvatyp_coas_code = a.ftvacct_coas_code
                      AND t.ftvatyp_atyp_code = a.ftvacct_atyp_code
                      AND t.rn = 1
 WHERE l.adopted_budget <> 0
    OR l.budget_adjustments <> 0
    OR l.ytd_actual <> 0
    OR l.encumbrances <> 0
    OR l.reservations <> 0
 ORDER BY l.orgn_code, internal_acct_type, l.acct_code;

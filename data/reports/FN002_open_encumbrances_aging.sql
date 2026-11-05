-- REPORT_ID: FN002
-- TITLE: Open Encumbrances with a Remaining Balance, Aged by Date Established
-- CATEGORY: Finance Encumbrances
-- TABLES: FGBENCH, FGBENCD, FGBENCP
-- SEVERITY: MEDIUM
-- DESCRIPTION: Every open encumbrance document (FGBENCH_STATUS_IND = 'O') that still has money left in a fiscal year, one row per document and organization, with its type (purchase order, requisition, general, labor, memo), description, date established, age band, number of lines and remaining balance. Remaining balance is the original amount plus adjustments minus liquidations, summed over the period rows in FGBENCP.
-- WHEN_TO_USE: Monthly, and above all before year-end roll, to find old purchase orders and general encumbrances that should be liquidated or closed so budget can be released. Parameters: :coas_code, the chart of accounts; :fiscal_year, the two-character FSYR_CODE; :min_age_days, only show documents established at least this many days ago (0 shows everything).
-- CAVEATS: Check the balance arithmetic against the encumbrance inquiry form for a handful of documents before using totals; local practice for manual adjustments can differ. Open or closed is FGBENCH_STATUS_IND; the similarly named FGBENCH_STATUS is document completion (complete or incomplete), not open or closed, and mixing them up is a common mistake. Labor encumbrances (type L) are created and liquidated by payroll and position control; filter them out if you only want purchasing documents. A document split across several organizations appears once per organization. Vendor is left out because FGBENCH_VENDOR_PIDM can point to a person; join SPRIDEN on it if your audience may see vendor names. Rolled-forward documents carry a row per fiscal year, so always keep the fiscal year filter.

WITH line_balance AS (
    SELECT p.fgbencp_num,
           p.fgbencp_item,
           p.fgbencp_seq_num,
           SUM(COALESCE(p.fgbencp_orig_encb_amt, 0)
             + COALESCE(p.fgbencp_sum_encb_adjt, 0)
             - COALESCE(p.fgbencp_sum_encb_liq, 0)) AS remaining
      FROM fgbencp p
     WHERE p.fgbencp_fsyr_code = :fiscal_year
     GROUP BY p.fgbencp_num, p.fgbencp_item, p.fgbencp_seq_num
),
open_lines AS (
    SELECT h.fgbench_num,
           h.fgbench_type,
           h.fgbench_desc,
           h.fgbench_estab_date,
           d.fgbencd_orgn_code,
           b.remaining
      FROM fgbench h
      JOIN fgbencd d      ON d.fgbencd_num       = h.fgbench_num
      JOIN line_balance b ON b.fgbencp_num       = d.fgbencd_num
                         AND b.fgbencp_item      = d.fgbencd_item
                         AND b.fgbencp_seq_num   = d.fgbencd_seq_num
     WHERE h.fgbench_status_ind = 'O'
       AND d.fgbencd_coas_code  = :coas_code
       AND d.fgbencd_fsyr_code  = :fiscal_year
       AND h.fgbench_estab_date <= CURRENT_DATE - CAST(:min_age_days AS INTEGER)
)
SELECT ol.fgbench_num                                     AS document,
       CASE ol.fgbench_type
            WHEN 'P' THEN 'Purchase order'
            WHEN 'R' THEN 'Requisition'
            WHEN 'E' THEN 'General encumbrance'
            WHEN 'L' THEN 'Labor'
            WHEN 'M' THEN 'Memo'
            ELSE ol.fgbench_type
       END                                                AS encumbrance_type,
       ol.fgbench_desc                                    AS description,
       ol.fgbench_estab_date                              AS established,
       CASE WHEN ol.fgbench_estab_date >= CURRENT_DATE - 90  THEN '0-90 days'
            WHEN ol.fgbench_estab_date >= CURRENT_DATE - 180 THEN '91-180 days'
            WHEN ol.fgbench_estab_date >= CURRENT_DATE - 365 THEN '181-365 days'
            ELSE 'over 1 year'
       END                                                AS age_band,
       ol.fgbencd_orgn_code                               AS orgn_code,
       COUNT(*)                                           AS lines,
       SUM(ol.remaining)                                  AS remaining_balance
  FROM open_lines ol
 GROUP BY ol.fgbench_num, ol.fgbench_type, ol.fgbench_desc,
          ol.fgbench_estab_date, ol.fgbencd_orgn_code
HAVING SUM(ol.remaining) <> 0
 ORDER BY established, document, orgn_code;

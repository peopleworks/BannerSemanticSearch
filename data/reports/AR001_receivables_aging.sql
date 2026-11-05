-- REPORT_ID: AR001
-- TITLE: Accounts Receivable Aging: Open Charges and Unapplied Credits by Age Band
-- CATEGORY: Accounts Receivable
-- TABLES: TBVAGES
-- SEVERITY: INFO
-- DESCRIPTION: Open receivables grouped into age bands (not yet due, 0-30, 31-60, 61-90, 91-180, 181-365 days, over one year), with the number of accounts, open charges, unapplied credits and the net per band. Built on TBVAGES, the delivered Banner reporting view for AR aging, which already computes the age of every transaction, so the SQL stays short and needs no grants on the AR base tables.
-- WHEN_TO_USE: Month-end for the Business Office and the controller, before sending accounts to collections, and to size bad-debt reserves. Parameters: :term_code, one term, or 'ALL' for every term (the Argos do-nothing default); :dcat_code, one detail category such as tuition or fees, or 'ALL'. Both lists can be fed from the view itself (TERM_CODE_B2 and DCAT_CODE_B2) in Argos drop-downs.
-- CAVEATS: AGED_DAYS_B2 is counted from the current date, and the view's own documentation says future-dated charges show negative values; those are reported as "not yet due". A negative BALANCE_B2 is a credit not yet applied to a charge; aging only charges (TYPE_IND_B2 = 'C' with a positive balance) is what most collections policies mean, so the credits are shown in their own column instead of netted silently. The view covers every AR entity, including third-party sponsors and non-student accounts, not only students. Balances move every time application of payment runs, so totals taken minutes apart can differ. The view reads the AR detail table (TBRACCD) and detail code tables; if your reporting account can see TBRACCD, the same bands can be built from TBRACCD_BALANCE and TBRACCD_EFFECTIVE_DATE.

WITH open_items AS (
    SELECT a.pidm_b2          AS pidm,
           a.type_ind_b2      AS type_ind,
           a.balance_b2       AS balance,
           CASE WHEN a.aged_days_b2 < 0    THEN '0 not yet due'
                WHEN a.aged_days_b2 <= 30  THEN '1 0-30 days'
                WHEN a.aged_days_b2 <= 60  THEN '2 31-60 days'
                WHEN a.aged_days_b2 <= 90  THEN '3 61-90 days'
                WHEN a.aged_days_b2 <= 180 THEN '4 91-180 days'
                WHEN a.aged_days_b2 <= 365 THEN '5 181-365 days'
                ELSE                            '6 over 1 year'
           END                AS age_band
      FROM tbvages a
     WHERE a.balance_b2 <> 0
       AND (:term_code = 'ALL' OR a.term_code_b2 = :term_code)
       AND (:dcat_code = 'ALL' OR a.dcat_code_b2 = :dcat_code)
)
SELECT age_band,
       COUNT(DISTINCT CASE WHEN type_ind = 'C' AND balance > 0 THEN pidm END) AS accounts_with_open_charges,
       SUM(CASE WHEN type_ind = 'C' AND balance > 0 THEN balance ELSE 0 END) AS open_charges,
       SUM(CASE WHEN balance < 0 THEN balance ELSE 0 END)                   AS unapplied_credits,
       SUM(balance)                                                         AS net_balance
  FROM open_items
 GROUP BY age_band
 ORDER BY age_band;

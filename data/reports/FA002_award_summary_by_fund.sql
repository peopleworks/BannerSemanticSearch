-- REPORT_ID: FA002
-- TITLE: Aid Year Award Summary by Fund: Offered, Accepted, Declined, Cancelled, Paid
-- CATEGORY: Financial Aid Awards
-- TABLES: RPVFAWD, RVQ_RFRBASE_FUND_AVAILABLE
-- SEVERITY: INFO
-- DESCRIPTION: One row per fund for an aid year with the number of students awarded and the total offered, accepted, declined, cancelled, authorized, memoed and paid, plus accepted-but-not-yet-paid. Built only on delivered Financial Aid reporting views (RPVFAWD, the Fund Award Inquiry view, and the RVQ fund view for titles), so it runs for a reporting account that has view grants but no grants on the award base tables.
-- WHEN_TO_USE: Weekly during packaging and disbursement; at aid-year close to reconcile with Finance and the Business Office; before any report that lists "other aid" in one column, to see every fund that carries money (FA001 then shows which of them such a report misses). Parameter: :aidy_code, the four-character aid year code (for example 2627 for 2026-27 at schools that follow the usual convention).
-- CAVEATS: Banner clears the offered amount on an award that is later cancelled or declined, so offered totals understate what was first offered; read the declined and cancelled columns next to it. Student counts are distinct IDs from the view (the current Banner ID), not PIDMs. A fund with no row in RVQ_RFRBASE_FUND_AVAILABLE still appears, with an empty title; the title view is pre-grouped so a fund with more than one row there can never multiply the totals. Paid is what Banner has disbursed to the student account, not what has cleared Finance. If your dictionary does include the award base tables, the same totals can be built from RPRAWRD and RFRBASE; the view is used here because many reporting accounts cannot see those tables.

WITH fund_title AS (
    SELECT b.rfrbase_fund_code,
           MIN(b.rfrbase_fund_title) AS fund_title
      FROM rvq_rfrbase_fund_available b
     GROUP BY b.rfrbase_fund_code
)
SELECT a.rpvfawd_aidy_code                          AS aid_year,
       a.rpvfawd_fund_code                          AS fund_code,
       ft.fund_title,
       COUNT(DISTINCT a.rpvfawd_id)                 AS students,
       SUM(COALESCE(a.rpvfawd_offer_amt, 0))        AS offered,
       SUM(COALESCE(a.rpvfawd_accept_amt, 0))       AS accepted,
       SUM(COALESCE(a.rpvfawd_decline_amt, 0))      AS declined,
       SUM(COALESCE(a.rpvfawd_cancel_amt, 0))       AS cancelled,
       SUM(COALESCE(a.rpvfawd_authorize_amt, 0))    AS authorized,
       SUM(COALESCE(a.rpvfawd_memo_amt, 0))         AS memoed,
       SUM(COALESCE(a.rpvfawd_paid_amt, 0))         AS paid,
       SUM(COALESCE(a.rpvfawd_accept_amt, 0))
         - SUM(COALESCE(a.rpvfawd_paid_amt, 0))     AS accepted_not_paid
  FROM rpvfawd a
  LEFT JOIN fund_title ft ON ft.rfrbase_fund_code = a.rpvfawd_fund_code
 WHERE a.rpvfawd_aidy_code = :aidy_code
 GROUP BY a.rpvfawd_aidy_code, a.rpvfawd_fund_code, ft.fund_title
 ORDER BY accepted DESC, fund_code;

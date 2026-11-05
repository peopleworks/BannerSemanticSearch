-- REPORT_ID: SR002
-- TITLE: Terminated Employees with Active Banner Access
-- CATEGORY: Access Review
-- TABLES: PEBEMPL, GOBEACC, GUVUACC, GURUCLS, SPRIDEN, GURLOGN
-- SEVERITY: HIGH
-- DESCRIPTION: Employees whose PEBEMPL_TERM_DATE is in the past and who still hold any Banner grant, by any of the four paths (class, direct object grant, security-group class, security-group object), read from GUVUACC. This is the first finding every auditor looks for and the most common control failure in access reviews. Each row also says whether the Banner login is still enabled: disabling a login is not revoking a grant, and usually only one of the two happens (SC005, SC014).
-- WHEN_TO_USE: Monthly at least. Rows that read "login enabled" are the urgent ones: a terminated person who can still sign in and still holds grants. Rows that read "DISABLED (Banner)" still need their grants revoked before the account is ever re-enabled. File the output as access-review evidence (GLBA Safeguards Rule 16 CFR 314.4(c)(1) for Title IV schools) and share it with the HR-to-IT offboarding team to find where the handoff breaks.
-- CAVEATS: Confirm your institution's grace period after termination (commonly 7 to 30 days) before calling a row a violation; days_since_term helps. A rehired employee can carry an old term date: check PEBEMPL_EMPL_STATUS before acting. Banner has a second login door, the Oracle account (SC017): if the reporting account can read DBA_USERS, add account_status LIKE '%LOCKED%' to see who truly cannot sign in; EXPIRED is not a lock. Never filter on GURLOGN_INB_ACTIVE_TO: it is a disable switch, so a filter on it hides exactly the rows this report exists to find.

SELECT
    pe.pebempl_pidm                                      AS pidm,
    si.spriden_id                                        AS banner_id,
    si.spriden_last_name || ', ' || COALESCE(si.spriden_first_name, '') AS full_name,
    ga.gobeacc_username                                  AS username,
    pe.pebempl_empl_status                               AS empl_status,
    pe.pebempl_term_date                                 AS terminated_on,
    FLOOR(CAST(CURRENT_DATE AS DATE) - CAST(pe.pebempl_term_date AS DATE)) AS days_since_term,
    CASE WHEN gl.gurlogn_inb_active_to < CURRENT_DATE
         THEN 'DISABLED (Banner)' ELSE 'login enabled' END AS banner_login,
    gl.gurlogn_inb_last_logon_date                       AS last_banner_logon,
    (SELECT COUNT(*)
       FROM bansecr.gurucls uc
      WHERE uc.gurucls_userid = ga.gobeacc_username)     AS classes_held,
    (SELECT COUNT(DISTINCT gu.guvuacc_object)
       FROM bansecr.guvuacc gu
      WHERE gu.guvuacc_user = ga.gobeacc_username)       AS objects_reachable
FROM        payroll.pebempl pe
JOIN        general.gobeacc ga ON ga.gobeacc_pidm   = pe.pebempl_pidm
JOIN        spriden si         ON si.spriden_pidm   = pe.pebempl_pidm
                              AND si.spriden_change_ind IS NULL
                              AND si.spriden_entity_ind = 'P'
LEFT JOIN   bansecr.gurlogn gl ON gl.gurlogn_user   = ga.gobeacc_username
WHERE  pe.pebempl_term_date < CURRENT_DATE
  AND  EXISTS (SELECT 1
                 FROM bansecr.guvuacc gu
                WHERE gu.guvuacc_user = ga.gobeacc_username)
ORDER BY CASE WHEN gl.gurlogn_inb_active_to < CURRENT_DATE THEN 1 ELSE 0 END,
         pe.pebempl_term_date;

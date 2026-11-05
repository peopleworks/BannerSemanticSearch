-- REPORT_ID: SR014
-- TITLE: Banner Security Posture Scorecard (one-row dashboard feed)
-- CATEGORY: Monitoring
-- TABLES: GOBEACC, GURLOGN, PEBEMPL, GUVUACC, GURUCLS, GURUOBJ, GURCGRP, GURUGRP, GURALOG, GURACLS, GTVCLAS
-- SEVERITY: INFO
-- DESCRIPTION: A single SELECT that returns ONE row with every key metric used by the Security Posture dashboard in this tool. Run it in Argos or SQL Developer, copy the output row (tab, pipe or comma delimited, with or without headers), paste it into the Security Posture view, and the dashboard paints itself with traffic-light gauges: Dormant, Terminated with Access, Terminated with Login Enabled, Super Users, Direct Grants, PII Broad Access, Violations, Unused Classes, plus baseline totals.
-- WHEN_TO_USE: Monthly: paste one new row into the scorecard each month and track the trend. Before every audit meeting: print the scorecard page and bring it as a cover sheet. After every large access change: run this and see whether any metric moved into the red.
-- CAVEATS: Every sub-metric uses the same logic as its report (SR001, SR002, SR004, SR005, SR006, SR008, SR011), so the numbers match when you drill down. Point-in-time snapshot. Green/yellow/red thresholds live in the dashboard and suit a mid-sized Banner site; tune them in the scorecard view for yours. Portable SQL: the one-row FROM is an aggregate instead of DUAL, so the same text runs on Oracle and on PostgreSQL.

SELECT
    -- ======  Baseline denominators  ======
    (SELECT COUNT(*) FROM general.gobeacc)                 AS total_accounts,
    (SELECT COUNT(DISTINCT guvuacc_user)
       FROM bansecr.guvuacc)                               AS users_with_access,
    (SELECT COUNT(*) FROM bansecr.guvuacc)                 AS total_effective_grants,

    -- ======  SR001: Dormant accounts (no logon 180+ days on any path)  ======
    (SELECT COUNT(*)
       FROM general.gobeacc ga
       LEFT JOIN bansecr.gurlogn gl ON gl.gurlogn_user = ga.gobeacc_username
      WHERE (gl.gurlogn_last_logon_date      IS NULL OR gl.gurlogn_last_logon_date      < CURRENT_DATE - 180)
        AND (gl.gurlogn_inb_last_logon_date  IS NULL OR gl.gurlogn_inb_last_logon_date  < CURRENT_DATE - 180)
        AND (gl.gurlogn_hrzn_last_logon_date IS NULL OR gl.gurlogn_hrzn_last_logon_date < CURRENT_DATE - 180)
    )                                                      AS dormant_accounts,

    -- ======  SR002: Terminated employees who still hold any grant  ======
    (SELECT COUNT(DISTINCT pe.pebempl_pidm)
       FROM payroll.pebempl pe
       JOIN general.gobeacc ga ON ga.gobeacc_pidm = pe.pebempl_pidm
      WHERE pe.pebempl_term_date < CURRENT_DATE
        AND EXISTS (SELECT 1 FROM bansecr.guvuacc gu
                     WHERE gu.guvuacc_user = ga.gobeacc_username)
    )                                                      AS terminated_with_access,

    -- ======  SR004: Users with 10+ direct grants (bypassing the class model)  ======
    (SELECT COUNT(*) FROM (
        SELECT guruobj_userid
          FROM bansecr.guruobj
         GROUP BY guruobj_userid
        HAVING COUNT(*) >= 10
    ) d)                                                   AS users_bypassing_classes,

    -- ======  SR008: Super users, 5+ maintenance-level direct grants  ======
    (SELECT COUNT(*) FROM (
        SELECT guruobj_userid
          FROM bansecr.guruobj
         WHERE guruobj_role LIKE '%\_M' ESCAPE '\'
         GROUP BY guruobj_userid
        HAVING COUNT(*) >= 5
    ) s)                                                   AS super_users,

    -- ======  SR011: PII broad access, 5+ sensitive objects  ======
    (SELECT COUNT(*) FROM (
        SELECT guvuacc_user
          FROM bansecr.guvuacc
         WHERE guvuacc_object IN ('SPAIDEN','SOAIDEN','SPAAPIN','SPACMNT',
                                  'PPAIDEN','GOAINTL','PPAGENL','SPBPERS')
         GROUP BY guvuacc_user
        HAVING COUNT(DISTINCT guvuacc_object) >= 5
    ) p)                                                   AS pii_broad_users,

    -- ======  SR005: Security violations, last 30 days  ======
    (SELECT COUNT(*) FROM bansecr.guralog
      WHERE guralog_activity_date >= CURRENT_DATE - 30)    AS violations_30d,

    -- ======  SR006: Unused security classes (nobody holds them)  ======
    (SELECT COUNT(*)
       FROM bansecr.gtvclas tc
      WHERE NOT EXISTS (SELECT 1 FROM bansecr.gurucls uc
                         WHERE uc.gurucls_class_code = tc.gtvclas_class_code)
        AND NOT EXISTS (SELECT 1
                          FROM bansecr.gurcgrp cg
                          JOIN bansecr.gurugrp ug ON ug.gurugrp_sgrp_code = cg.gurcgrp_sgrp_code
                         WHERE cg.gurcgrp_class = tc.gtvclas_class_code)
    )                                                      AS unused_classes,

    -- ======  SR002 sharpest case: terminated, still granted, Banner login enabled  ======
    (SELECT COUNT(DISTINCT pe.pebempl_pidm)
       FROM payroll.pebempl pe
       JOIN general.gobeacc ga ON ga.gobeacc_pidm = pe.pebempl_pidm
       LEFT JOIN bansecr.gurlogn gl ON gl.gurlogn_user = ga.gobeacc_username
      WHERE pe.pebempl_term_date < CURRENT_DATE
        AND (gl.gurlogn_inb_active_to IS NULL OR gl.gurlogn_inb_active_to >= CURRENT_DATE)
        AND EXISTS (SELECT 1 FROM bansecr.guvuacc gu
                     WHERE gu.guvuacc_user = ga.gobeacc_username)
    )                                                      AS terminated_login_enabled,

    -- ======  Rate of change: audited class grants and changes, last 30 days  ======
    (SELECT COUNT(*) FROM bansecr.guracls
      WHERE guracls_audit_time >= CURRENT_DATE - 30)       AS access_changes_30d,

    -- ======  Timestamp of this scorecard  ======
    TO_CHAR(CURRENT_TIMESTAMP, 'YYYY-MM-DD HH24:MI')       AS snapshot_taken_at
FROM (SELECT COUNT(*) AS one_row FROM bansecr.gtvclas) single_row;

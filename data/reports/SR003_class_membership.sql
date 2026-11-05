-- REPORT_ID: SR003
-- TITLE: Class Membership Report
-- CATEGORY: Access Review
-- TABLES: GURUCLS, GURACLS, GTVCLAS, GOBEACC, SPRIDEN
-- SEVERITY: INFO
-- DESCRIPTION: Who belongs to which class today, read from GURUCLS (current state), with the grant date recovered from the GURACLS audit trail. The baseline for every class-level access review — the one you hand to an auditor who asks 'show me who has class X'.
-- WHEN_TO_USE: Any class-level access review. Pivot by class_code for 'who is in this class', or by userid for 'what classes does this user have'. For direct object grants that bypass the class model, use SR004. For access earned through a SECURITY GROUP, neither this report nor SR004 can see it — use GUVUACC (see SC001).
-- CAVEATS: REWRITTEN 2026-07-13, measured on a live Banner instance. The previous version made GURACLS the spine and rebuilt current membership as 'latest audit row per pair, minus the D rows'. That over-reports: for some pairs the audit rows are years old and the last action logged is 'U' or 'I', never 'D', because the audit trigger never recorded those deletions. Some of those users are not Oracle accounts anymore. The old CAVEATS also advised UNIONing GURUCLS 'for a truly complete picture'; that would have re-added every REVOKED class membership still in the audit trail to an access review. GURUCLS is current state. GURACLS is a lossy history. See SC001 and SC009.
-- NOTE: granted_on comes back NULL when the audit trail has no surviving row for a pair. That is a missing date, not a missing person, which is the whole reason GURUCLS is the spine.

SELECT
    gu.gurucls_userid                                     AS username,
    ga.gobeacc_pidm                                       AS pidm,
    si.spriden_id                                         AS banner_id,
    COALESCE(si.spriden_first_name, '') || ' '
        || COALESCE(si.spriden_last_name, '')             AS full_name,
    gu.gurucls_class_code                                 AS class_code,
    tc.gtvclas_comments                                   AS class_description,
    aud.granted_on                                        AS granted_on,
    gu.gurucls_activity_date                              AS last_activity
FROM        bansecr.gurucls gu
LEFT JOIN   general.gobeacc ga ON ga.gobeacc_username   = gu.gurucls_userid
LEFT JOIN   saturn.spriden  si ON si.spriden_pidm       = ga.gobeacc_pidm
                              AND si.spriden_change_ind IS NULL
                              AND si.spriden_entity_ind = 'P'
LEFT JOIN   bansecr.gtvclas tc ON tc.gtvclas_class_code = gu.gurucls_class_code
-- History, recovered from the audit shadow. LEFT JOIN, so a gap in the trail
-- costs us a date and never invents a member.
LEFT JOIN (
    SELECT gc.guracls_userid          AS userid,
           gc.guracls_class_code      AS class_code,
           MAX(gc.guracls_audit_time) AS granted_on
      FROM bansecr.guracls gc
     WHERE gc.guracls_audit_action <> 'D'
     GROUP BY gc.guracls_userid, gc.guracls_class_code
) aud ON aud.userid     = gu.gurucls_userid
     AND aud.class_code = gu.gurucls_class_code
ORDER BY gu.gurucls_userid, gu.gurucls_class_code;

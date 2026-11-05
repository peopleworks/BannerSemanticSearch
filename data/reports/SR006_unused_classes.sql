-- REPORT_ID: SR006
-- TITLE: Unused Security Classes (cleanup candidates)
-- CATEGORY: Access Review
-- TABLES: GTVCLAS, GURUCLS, GURUOBJ, GURCGRP, GURUGRP
-- SEVERITY: INFO
-- DESCRIPTION: Security classes defined in GTVCLAS that nobody holds: no user in GURUCLS (current class membership) and no security group that has both the class and at least one member. These are deprecated classes that were never cleaned up, placeholders, or classes created by mistake. Candidates for removal.
-- WHEN_TO_USE: Annual class catalog cleanup. Also run after a Banner upgrade to find classes delivered by Ellucian that your institution never used. objects_in_class separates an empty shell (0 objects, safe to drop) from a class that is configured but unassigned (has objects, no holders: ask why before dropping it).
-- CAVEATS: Membership comes from GURUCLS, which is current state (SC009). GURACLS is only the audit trail: a class can have old GURACLS rows and no holders today, or holders whose grant was never audited (SC001). A class held only through a security group (GURCGRP + GURUGRP) counts as used and is excluded here; security_groups shows where that is close. Classes tied to scheduled jobs or APIs may look idle but still matter.

SELECT
    tc.gtvclas_class_code     AS class_code,
    tc.gtvclas_comments       AS description,
    tc.gtvclas_sysi_code      AS system_code,
    tc.gtvclas_activity_date  AS last_touched,
    (SELECT COUNT(*) FROM bansecr.guruobj o
      WHERE o.guruobj_userid = tc.gtvclas_class_code)      AS objects_in_class,
    (SELECT COUNT(*) FROM bansecr.gurcgrp cg
      WHERE cg.gurcgrp_class = tc.gtvclas_class_code)      AS security_groups
FROM bansecr.gtvclas tc
WHERE NOT EXISTS (
        SELECT 1
          FROM bansecr.gurucls uc
         WHERE uc.gurucls_class_code = tc.gtvclas_class_code)
  AND NOT EXISTS (
        SELECT 1
          FROM bansecr.gurcgrp cg
          JOIN bansecr.gurugrp ug ON ug.gurugrp_sgrp_code = cg.gurcgrp_sgrp_code
         WHERE cg.gurcgrp_class = tc.gtvclas_class_code)
ORDER BY tc.gtvclas_sysi_code NULLS LAST, tc.gtvclas_class_code;

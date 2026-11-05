-- REPORT_ID: DQ002
-- TITLE: Enrolled Students Missing a Preferred Email or an Active Address
-- CATEGORY: Data Quality
-- TABLES: SFRSTCR, STVRSTS, GOREMAL, SPRADDR, SPRIDEN
-- SEVERITY: MEDIUM
-- DESCRIPTION: Students enrolled in a term who cannot be reached the normal way: no active email marked preferred, or no active address of the type you name. Each row shows how many active emails and how many active addresses of that type the student does have, which separates "nothing on file" from "on file but not flagged".
-- WHEN_TO_USE: The week before the term starts and again at census, before mass communications, emergency-notification loads and 1098-T or other mailings. Parameters: :term_code (STVTERM_CODE); :atyp_code, the address type your school uses for student mail (check STVATYP; MA is common but not universal).
-- CAVEATS: An email counts when GOREMAL_STATUS_IND = 'A'; a preferred flag on an inactive email does not count. An address counts when it is not marked inactive (SPRADDR_STATUS_IND is empty or anything but 'I') and today falls inside its from and to dates; seasonal addresses outside their window count as missing today. A student with two preferred emails is not flagged here; that is a separate data-quality question. The address is not validated for completeness (street, city, ZIP); add those tests if you mail to it. Banner ID is from the current SPRIDEN row.

WITH enrolled AS (
    SELECT DISTINCT r.sfrstcr_pidm AS pidm
      FROM sfrstcr r
      JOIN stvrsts s ON s.stvrsts_code = r.sfrstcr_rsts_code
     WHERE r.sfrstcr_term_code      = :term_code
       AND s.stvrsts_incl_sect_enrl = 'Y'
),
email AS (
    SELECT m.goremal_pidm                                                  AS pidm,
           COUNT(*)                                                        AS active_emails,
           SUM(CASE WHEN m.goremal_preferred_ind = 'Y' THEN 1 ELSE 0 END)  AS preferred_emails
      FROM goremal m
     WHERE m.goremal_status_ind = 'A'
       AND EXISTS (SELECT 1 FROM enrolled e WHERE e.pidm = m.goremal_pidm)
     GROUP BY m.goremal_pidm
),
address AS (
    SELECT a.spraddr_pidm AS pidm,
           COUNT(*)       AS active_addresses
      FROM spraddr a
     WHERE a.spraddr_atyp_code = :atyp_code
       AND COALESCE(a.spraddr_status_ind, 'A') <> 'I'
       AND (a.spraddr_from_date IS NULL OR a.spraddr_from_date <= CURRENT_DATE)
       AND (a.spraddr_to_date   IS NULL OR a.spraddr_to_date   >= CURRENT_DATE)
       AND EXISTS (SELECT 1 FROM enrolled e WHERE e.pidm = a.spraddr_pidm)
     GROUP BY a.spraddr_pidm
)
SELECT i.spriden_id                                    AS banner_id,
       COALESCE(em.active_emails, 0)                   AS active_emails,
       COALESCE(em.preferred_emails, 0)                AS preferred_emails,
       COALESCE(ad.active_addresses, 0)                AS active_addresses_of_type,
       CASE WHEN COALESCE(em.preferred_emails, 0) = 0
             AND COALESCE(ad.active_addresses, 0) = 0  THEN 'NO PREFERRED EMAIL AND NO ADDRESS'
            WHEN COALESCE(em.preferred_emails, 0) = 0  THEN 'NO PREFERRED EMAIL'
            ELSE                                            'NO ACTIVE ADDRESS OF TYPE'
       END                                             AS finding
  FROM enrolled e
  JOIN spriden i      ON i.spriden_pidm = e.pidm
                     AND i.spriden_change_ind IS NULL
  LEFT JOIN email em  ON em.pidm = e.pidm
  LEFT JOIN address ad ON ad.pidm = e.pidm
 WHERE COALESCE(em.preferred_emails, 0) = 0
    OR COALESCE(ad.active_addresses, 0) = 0
 ORDER BY finding, i.spriden_id;

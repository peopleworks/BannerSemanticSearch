-- REPORT_ID: DQ001
-- TITLE: Possible Duplicate Person Records
-- CATEGORY: Data Quality
-- TABLES: SPRIDEN, SPBPERS
-- SEVERITY: HIGH
-- DESCRIPTION: Pairs of person records (two different PIDMs) that probably belong to the same human being, found by two rules: (1) same normalized last name, same normalized first name and same birth date; (2) same SSN/TIN with different names. For every pair the report says which rule matched and how the other evidence compares (SSN same, different or unknown for rule 1), without ever showing the SSN itself. Names are compared through SPRIDEN_SEARCH_LAST_NAME and SPRIDEN_SEARCH_FIRST_NAME, which Banner stores capitalized with spaces and punctuation removed.
-- WHEN_TO_USE: Monthly, and always after a large load (admissions applications, test scores, continuing-education imports, HR onboarding), because loads are where duplicates are born. Parameter: :ignore_ssn, one placeholder value your school stores when the real number is unknown (for example nine zeros), so placeholders do not pair everyone who has them. Hand the pairs to whoever runs your person-merge process; this report only finds candidates.
-- CAVEATS: Only current names are compared (SPRIDEN_CHANGE_IND IS NULL); a person whose name changed may match on an old name you will not see here. Persons without a birth date are skipped by rule 1. Blank SSNs and blank names are skipped with LENGTH(...) > 0, which drops both NULL and the empty string, because Oracle stores '' as NULL but PostgreSQL does not. Non-person entities (SPRIDEN_ENTITY_IND = 'C') are excluded. Twins with the same name pattern and nicknames ("ROBERT" against "BOB") are the usual false positive and false negative. Rule 2 can be slow on large person tables because SSN is often not indexed; run it off-hours or comment out the second half of the UNION. Banner IDs are shown so the pair can be opened in the identification form; review them in a restricted audience because the output links identity records.

WITH person AS (
    SELECT i.spriden_pidm              AS pidm,
           i.spriden_id                AS banner_id,
           i.spriden_search_last_name  AS last_key,
           i.spriden_search_first_name AS first_key,
           p.spbpers_birth_date        AS birth_date,
           p.spbpers_ssn               AS ssn
      FROM spriden i
      JOIN spbpers p ON p.spbpers_pidm = i.spriden_pidm
     WHERE i.spriden_change_ind IS NULL
       AND i.spriden_entity_ind = 'P'
),
pairs AS (
    SELECT a.pidm AS pidm_1,
           b.pidm AS pidm_2,
           'NAME + BIRTH DATE' AS rule_matched
      FROM person a
      JOIN person b ON b.last_key   = a.last_key
                   AND b.first_key  = a.first_key
                   AND b.birth_date = a.birth_date
                   AND b.pidm       > a.pidm
     WHERE LENGTH(a.last_key)  > 0
       AND LENGTH(a.first_key) > 0
    UNION
    SELECT a.pidm,
           b.pidm,
           'SAME SSN, DIFFERENT NAME'
      FROM person a
      JOIN person b ON b.ssn  = a.ssn
                   AND b.pidm > a.pidm
     WHERE LENGTH(a.ssn) > 0
       AND a.ssn <> :ignore_ssn
       AND (a.last_key <> b.last_key OR a.first_key <> b.first_key)
)
SELECT pa.rule_matched,
       a.banner_id                                     AS banner_id_1,
       b.banner_id                                     AS banner_id_2,
       a.last_key                                      AS last_name_1,
       b.last_key                                      AS last_name_2,
       a.first_key                                     AS first_name_1,
       b.first_key                                     AS first_name_2,
       CASE WHEN a.birth_date IS NULL OR b.birth_date IS NULL THEN 'UNKNOWN'
            WHEN a.birth_date = b.birth_date                  THEN 'SAME'
            ELSE 'DIFFERENT'
       END                                             AS birth_date_check,
       CASE WHEN a.ssn IS NULL OR b.ssn IS NULL       THEN 'UNKNOWN'
            WHEN a.ssn = :ignore_ssn OR b.ssn = :ignore_ssn THEN 'UNKNOWN'
            WHEN a.ssn = b.ssn                          THEN 'SAME'
            ELSE 'DIFFERENT'
       END                                             AS ssn_check
  FROM pairs pa
  JOIN person a ON a.pidm = pa.pidm_1
  JOIN person b ON b.pidm = pa.pidm_2
 ORDER BY pa.rule_matched, a.last_key, a.first_key;

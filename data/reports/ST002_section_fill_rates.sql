-- REPORT_ID: ST002
-- TITLE: Section Fill Rates and Waitlists for a Term
-- CATEGORY: Student Scheduling
-- TABLES: SSBSECT, SCBCRSE, STVSSTS, STVSUBJ, STVCAMP
-- SEVERITY: INFO
-- DESCRIPTION: One row per section open for registration in a term, with maximum enrollment, current enrollment, seats left, waitlist count and fill rate, plus the course title (the section's own title when it overrides the catalog, the catalog title otherwise). The fullest sections and the longest waitlists sort first.
-- WHEN_TO_USE: Daily during registration to decide where to add seats or sections, and after add/drop to find low-enrolled sections to combine or cancel. Parameters: :term_code (STVTERM_CODE); :subj_code, the subject or subjects to show; :all_subjects, 'Y' to ignore the subject filter. Argos multi-select pattern (the idiom observed across one school's estate of about 670 Argos reports, not an Evisions product spec): bind :subj_code to a multi-select list box fed by STVSUBJ and keep the SQL as "= :subj_code", and Argos expands the selection at run time. An empty multi-select matches nothing, so ship the companion check box :all_subjects checked ('Y') by default. In SQL Developer or any other tool, pass one subject with 'N', or any value with 'Y'.
-- CAVEATS: SSBSECT_ENRL, SSBSECT_SEATS_AVAIL and SSBSECT_WAIT_COUNT are counters Banner maintains as students register; they are not a live count of SFRSTCR rows and can drift when registrations are loaded outside the normal process. Cross-listed sections are shown one by one; a shared cross-list capacity is not combined. Sections with a maximum enrollment of 0 show a NULL fill rate instead of failing on division by zero. The catalog title comes from the latest SCBCRSE row whose effective term is on or before the section term, because SSBSECT_CRSE_TITLE is empty unless the section overrides it. Sections are kept when their status allows registration (STVSSTS_REG_IND = 'Y'), so cancelled and closed-status sections drop out; change that line to see them.

WITH course_title AS (
    -- latest catalog row on or before the term (SCBCRSE is effective-dated)
    SELECT c.scbcrse_subj_code,
           c.scbcrse_crse_numb,
           c.scbcrse_title,
           ROW_NUMBER() OVER (PARTITION BY c.scbcrse_subj_code, c.scbcrse_crse_numb
                              ORDER BY c.scbcrse_eff_term DESC) AS rn
      FROM scbcrse c
     WHERE c.scbcrse_eff_term <= :term_code
)
SELECT ss.ssbsect_term_code                                   AS term_code,
       ss.ssbsect_crn                                         AS crn,
       ss.ssbsect_subj_code                                   AS subject,
       sj.stvsubj_desc                                        AS subject_desc,
       ss.ssbsect_crse_numb                                   AS course_number,
       ss.ssbsect_seq_numb                                    AS section,
       COALESCE(ss.ssbsect_crse_title, ct.scbcrse_title)      AS title,
       cp.stvcamp_desc                                        AS campus,
       ss.ssbsect_ptrm_code                                   AS part_of_term,
       ss.ssbsect_max_enrl                                    AS max_enrollment,
       ss.ssbsect_enrl                                        AS enrolled,
       ss.ssbsect_seats_avail                                 AS seats_available,
       ss.ssbsect_wait_count                                  AS waitlisted,
       ss.ssbsect_wait_capacity                               AS waitlist_capacity,
       CASE WHEN ss.ssbsect_max_enrl > 0
            THEN ROUND(100.0 * ss.ssbsect_enrl / ss.ssbsect_max_enrl, 1)
       END                                                    AS fill_pct
  FROM ssbsect ss
  JOIN stvssts st          ON st.stvssts_code = ss.ssbsect_ssts_code
  LEFT JOIN course_title ct ON ct.scbcrse_subj_code = ss.ssbsect_subj_code
                           AND ct.scbcrse_crse_numb = ss.ssbsect_crse_numb
                           AND ct.rn = 1
  LEFT JOIN stvsubj sj     ON sj.stvsubj_code = ss.ssbsect_subj_code
  LEFT JOIN stvcamp cp     ON cp.stvcamp_code = ss.ssbsect_camp_code
 WHERE ss.ssbsect_term_code = :term_code
   AND st.stvssts_reg_ind   = 'Y'
   AND (:all_subjects = 'Y' OR ss.ssbsect_subj_code = :subj_code)
 ORDER BY fill_pct DESC NULLS LAST,
          waitlisted DESC,
          subject,
          course_number,
          section;

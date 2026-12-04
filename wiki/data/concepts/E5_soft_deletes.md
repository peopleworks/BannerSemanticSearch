---
slug: E5_soft_deletes
track: E
track_name: "Where intuition fails"
title: "Soft Deletes — The Rows That Aren't Really Gone"
title_es: "Soft deletes — las filas que no se borraron de verdad"
difficulty: 1
tags: [banner, soft-delete, sfrstcr, sgbstdn, audit, gotcha, stvrsts]
related: [E1_phantom_inner_join, E2_spriden_change_ind, A1_pidm]
hook_en: "You withdraw a student in Banner. The row in SGBSTDN does not disappear — it gets a status code. You drop a registration. SFRSTCR keeps the row with a drop flag. You delete a security role. The audit log keeps an entry with AUDIT_ACTION = 'D'. Banner does not hard-delete. The rows stay in the table forever. Every report that does not filter them out is silently counting ghosts."
hook_es: "Das de baja a un estudiante en Banner. La fila en SGBSTDN no desaparece — recibe un código de estado. Cancelas una inscripción. SFRSTCR conserva la fila con una bandera de baja. Eliminas un rol de seguridad. El log de auditoría guarda una entrada con AUDIT_ACTION = 'D'. Banner no hace hard-delete. Las filas se quedan en la tabla para siempre. Cada reporte que no las filtra está contando fantasmas en silencio."
takeaway_en: "Banner soft-deletes rows instead of removing them. Registration drops, student withdrawals, and audit-log deletions all leave data in the table flagged with a status code. Identify the soft-delete column for every table you query. Filter it out. Every time."
takeaway_es: "Banner hace soft-delete de filas en lugar de eliminarlas. Las bajas de inscripción, los retiros de estudiantes y las eliminaciones en logs de auditoría dejan datos en la tabla marcados con un código de estado. Identifica la columna de soft-delete de cada tabla que consultas. Fíltrala. Cada vez."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "An email client showing a search across 'All Folders' returning results from both Inbox (coral, current) and Deleted Items (amber, with strikethrough); a confused user squinting at a stale quote pulled from a deleted thread."
    scene: >-
      A laptop screen at evening light showing an email client's search
      interface. The search results list shows ten emails, half labeled with
      a coral "INBOX" badge and half with an amber "DELETED ITEMS" badge.
      The deleted-folder results have a faint strikethrough on the subject
      lines. At the top of the search bar, the scope toggle reads "Searching:
      All Folders" highlighted in amber — the user forgot to limit to Inbox.
      A sticky note stuck to the laptop bezel reads in hurried handwriting:
      "Wrong number in the report — quoted from a deleted email." A coffee
      mug and reading glasses sit beside the laptop. Deep navy office shadows
      behind the screen, warm amber desk lamp light on the keyboard. No
      people. Painterly, modern-office aesthetic. Conveys: the deleted items
      are not really gone; searching across both folders silently pulls in
      stale data alongside current; the scope filter matters.
  - id: soft_delete_anatomy
    kind: svg
    beat: "what it really is"
    builder: e5_soft_delete_anatomy
    caption: "Three Banner tables side by side, each with one live row (coral) and one soft-deleted row (amber, strikethrough): SFRSTCR with RSTS_CODE='DD', SGBSTDN with STST_CODE='WD', and the GURACLS audit trail, where AUDIT_ACTION='D' marks a removal. The filter or the right source for each is shown beneath."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You withdraw a student in Banner. The row in `SGBSTDN` does not disappear — it gets a status code. You drop a registration. `SFRSTCR` keeps the row with a drop flag. You delete a security role. The audit log keeps an entry with `AUDIT_ACTION = 'D'`. Banner does not hard-delete. The rows stay in the table forever. Every report that does not filter them out is silently counting ghosts.

## The everyday analogy

You hit "Delete" on an email about last quarter's budget. The email disappears from your inbox. It feels gone. Conceptually it is gone — it is not cluttering your view, it is not in your unread count, you cannot accidentally reply to it from the inbox view.

Then you go to "Search all folders" for a related thread. The search returns 47 results — half from your active inbox, half from Deleted Items. The same email you "deleted" last week shows up in the search alongside this week's live correspondence. If you scan results and pick the most recent one, you might quote a budget number that was wrong, that you corrected the next day, that you thought you had retired.

The email is not gone. It is **soft-deleted** — moved to a different folder, flagged "deleted," kept for thirty days or forever. A search across "all folders" ignores the flag and treats deleted items as if they were live. To get a clean answer you have to scope the search: "Inbox only," not "All folders."

{{figure:hero}}

Banner does the same with several tables. Withdraw a student and the row in `SGBSTDN` does not disappear — it gets a status code that means "withdrawn." Drop a registration and `SFRSTCR` keeps the row with `SFRSTCR_RSTS_CODE = 'DD'` ("drop, no grade") or `'DW'` ("drop with W"). Delete a security role assignment and the audit log keeps an entry with `AUDIT_ACTION = 'D'`. Naive queries return everything — live and withdrawn and dropped and deleted — and the report's "active enrollment" count silently includes people who left last semester.

The fix is the email's "Inbox only" toggle, expressed as SQL: one WHERE filter per soft-delete pattern. Know which tables have them. Filter every time.

## What it really is

Banner uses at least three distinct soft-delete patterns across its schema. No universal `is_deleted` flag exists. Every table needs its own filter pattern.

1. **Registration status codes** in `SFRSTCR_RSTS_CODE`. The validation table `STVRSTS` defines the codes. Typical drops: `'DD'` (drop-no-grade), `'DW'` (drop with a W). To count "currently registered," exclude these. Some codes mean "re-enrolled after drop" (`'RE'`); decide whether those count as live or not, and document the decision.

2. **Student status codes** in `SGBSTDN_STST_CODE`. `STVSTST` defines the vocabulary. Typical withdrawn students have status codes that mean "no longer active." Confirm your local codes — some installations distinguish "withdrawn – voluntary," "withdrawn – academic," and "dismissed" as separate statuses.

3. **Audit trails** — tables such as `GURACLS` record every insert (`'I'`), update (`'U'`) and delete (`'D'`) of another table. They are history, not current state. Filtering out the `'D'` rows does not turn a log into today's list: a removal that bypassed the audit trigger is never logged. For current state, read the base table (`GURUCLS` for class membership); see [[B5_security_join]].

The discipline: for every Banner table you query, ask "does this table do soft deletes?" If yes, identify the column and the values; filter them out. The BSS schema search and SQL Explainer rules flag the major ones. [[E2_spriden_change_ind]] is itself a specialized soft-delete pattern — historical name rows are kept but flagged.

{{figure:soft_delete_anatomy}}

Soft deletes serve real purposes: audit trail, FERPA compliance, the ability to reinstate a withdrawn student, reconciliation against historical reports that included the now-deleted rows. They are a feature — but the feature requires filtering discipline in every consumer query.

## See it — the diagram

Three tables side by side, three soft-delete patterns. `SFRSTCR`: one live row (coral, `RSTS_CODE = 'RE'`) and one dropped row (amber strikethrough, `RSTS_CODE = 'DD'`), with the filter `WHERE rsts_code NOT IN ('DD', 'DW')` beneath. `SGBSTDN`: one active row (coral, `STST_CODE = 'AS'`) and one withdrawn row (amber strikethrough, `STST_CODE = 'WD'`), with `WHERE stst_code <> 'WD'` beneath. `GURACLS`: one grant row (coral, `AUDIT_ACTION = 'I'`) and one removal row (amber strikethrough, `AUDIT_ACTION = 'D'`); beneath it, the reminder that today's members come from `GURUCLS`. For the first two, the pattern is: find the flag column and exclude the deleted value. For an audit trail, read the base table instead.

## Show me the code

**Bug #1 — Registration count includes drops:**

```sql
-- WRONG: counts dropped registrations as if they were live.
SELECT r.sfrstcr_crn, COUNT(*) AS enrolled
FROM   sfrstcr r
WHERE  r.sfrstcr_term_code = '202610'
GROUP BY r.sfrstcr_crn;
```

**Fix — exclude drop codes:**

```sql
-- RIGHT: only currently-active registrations. Verify the exact
-- drop codes against STVRSTS at your installation.
SELECT r.sfrstcr_crn, COUNT(*) AS enrolled
FROM   sfrstcr r
WHERE  r.sfrstcr_term_code = '202610'
  AND  r.sfrstcr_rsts_code NOT IN ('DD', 'DW')
GROUP BY r.sfrstcr_crn;
```

**Bug #2 — Student roster includes withdrawn students:**

```sql
-- WRONG: withdrawn students still have rows in SGBSTDN.
SELECT s.sgbstdn_pidm, s.sgbstdn_majr_code_1
FROM   sgbstdn s
WHERE  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm);
```

**Fix — add the status filter:**

```sql
-- RIGHT: exclude withdrawn students. Confirm the withdrawal code
-- against STVSTST at your installation.
SELECT s.sgbstdn_pidm, s.sgbstdn_majr_code_1
FROM   sgbstdn s
WHERE  s.sgbstdn_term_code_eff = (
       SELECT MAX(s2.sgbstdn_term_code_eff)
       FROM   sgbstdn s2
       WHERE  s2.sgbstdn_pidm = s.sgbstdn_pidm)
  AND  s.sgbstdn_stst_code NOT IN ('WD', 'DD');
```

**Find the soft-delete vocabulary on your installation:**

```sql
-- Registration status codes
SELECT stvrsts_code, stvrsts_desc
FROM   stvrsts ORDER BY stvrsts_code;

-- Student status codes
SELECT stvstst_code, stvstst_desc
FROM   stvstst ORDER BY stvstst_code;
```

## Where intuition fails

1. **The "deleted" semantics vary by table.** `SFRSTCR_RSTS_CODE` uses domain-specific codes (`'DD'`, `'DW'`, `'RE'`). `*_AUDIT_ACTION` uses single letters (`'I'`, `'U'`, `'D'`). Status columns like `SGBSTDN_STST_CODE` are their own vocabulary. No universal `is_deleted` flag exists. Every table needs its own filter pattern.

2. **The filter is `NOT IN`, not `<>`.** Most soft deletes use multiple codes. `NOT IN ('DD', 'DW')` is the correct shape — `<> 'DD'` misses `'DW'` and any other drop variants. Always enumerate the full set of exclusion codes from the validation table.

3. **Some status codes mean "in-between" — neither fully active nor fully deleted.** Beyond the obvious drops, some statuses mean "in-progress," "incomplete," or "pending." Decide explicitly whether to include them. Document the choice in the SQL comment so the next developer knows it was intentional.

4. **Hard deletes happen too — at unpredictable times.** Some Banner installations periodically purge old audit log rows for storage reasons. A report that counted deleted history yesterday may return fewer rows today because the rows were finally hard-deleted. Reports that depend on soft-deleted rows should LEFT JOIN defensively rather than assuming the row will always be there.

## The one-sentence takeaway

Banner soft-deletes rows instead of removing them. Registration drops, student withdrawals, and audit-log deletions all leave data in the table flagged with a status code. Identify the soft-delete column for every table you query. Filter it out. Every time.

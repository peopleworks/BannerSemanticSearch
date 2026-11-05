---
slug: B5_security_join
track: B
track_name: "The canonical joins"
title: "The Security Audit Join — GURACLS Done Right"
title_es: "El JOIN de auditoría de seguridad — GURACLS bien hecho"
difficulty: 2
tags: [banner, guracls, gobeacc, gubalog, security, audit, join]
related: [B1_join_by_pidm, A1_pidm, E2_spriden_change_ind, E5_soft_deletes, E4_listagg_overflow]
hook_en: "An auditor asks: 'Show me everyone who has the STUDENT_RECORDS access class.' The answer lives in a single table — GURACLS. But GURACLS doesn't know anyone's name. It only knows user IDs. To answer the auditor's question, you need a three-table chain, and if you miss the active-account filter, the report includes people who left in 2018."
hook_es: "Un auditor pregunta: 'Muéstrame todos los que tienen la clase de acceso STUDENT_RECORDS.' La respuesta vive en una sola tabla — GURACLS. Pero GURACLS no conoce el nombre de nadie. Solo conoce IDs de usuario. Para responder la pregunta del auditor, necesitas una cadena de tres tablas, y si olvidas el filtro de cuenta activa, el reporte incluye personas que se fueron en 2018."
takeaway_en: "The security audit join chains GURACLS → GOBEACC → SPRIDEN. GURACLS is keyed by USERID, not PIDM — always route through GOBEACC. Add `gobeacc_status_ind = 'A'` to exclude terminated users. For the audit trail of who-granted-what-when, extend to GUBALOG with `audit_action <> 'D'`."
takeaway_es: "El JOIN de auditoría de seguridad encadena GURACLS → GOBEACC → SPRIDEN. GURACLS está indexado por USERID, no por PIDM — siempre enruta a través de GOBEACC. Agrega `gobeacc_status_ind = 'A'` para excluir usuarios terminados. Para la pista de auditoría de quién-otorgó-qué-cuándo, extiende a GUBALOG con `audit_action <> 'D'`."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "An office security desk binder open to a page listing one employee's keycard access (Floor 12, Floor 8, Floor 5) with a small auditor's note in the margin asking 'who else can access Floor 12?'"
    scene: >-
      An office building security desk under warm late-evening light, a heavy
      three-ring binder open in the center showing a typewritten page titled
      "Keycard Access Roster." The visible page lists one employee's name in
      coral header type: "Chen, Margaret — Employee #38201" with three indented
      rows beneath: "Floor 12 (Executive) · granted 2024-06-15," "Floor 8 (HR) ·
      granted 2023-01-08," "Floor 5 (Warehouse) · granted 2022-09-14." A small
      handwritten note in amber pencil in the margin reads "Auditor asked: who
      else has Floor 12?" — flagged with a coral question mark. A brass desk
      lamp, a numbered keycard, and a paper visitor log sit beside the binder.
      Deep navy security-desk shadows, amber lamp light pooling on the open
      binder. No people. Painterly, security-desk aesthetic.
  - id: security_chain
    kind: svg
    beat: "what it really is"
    builder: b5_security_chain
    caption: "Left to right: GURACLS box (binder of role assignments) → GOBEACC box (userid to PIDM mapping) → SPRIDEN box (PIDM to current name); arrows labeled with the join conditions; a side note showing the active-status filter at the GOBEACC step."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

An auditor asks: "Show me everyone who has the STUDENT_RECORDS access class." The answer lives in a single table — `GURACLS`. But `GURACLS` doesn't know anyone's name. It only knows user IDs. To answer the auditor's question, you need a three-table chain, and if you miss the active-account filter, the report includes people who left in 2018.

## The everyday analogy

In a multi-tenant office building, the security desk has a binder. Each page is one employee. Each page lists which floors their keycard opens: Floor 12 (Executive), Floor 8 (HR), Floor 5 (Warehouse). Some pages have one entry, some have a dozen. The binder is alphabetical by employee name.

Now imagine the building auditor walks in and asks: "Show me every employee who has access to Floor 12, the executive floor." The security officer cannot answer from the binder directly — the binder is keyed by employee, not by floor. The officer has to flip through every page, scan each employee's access list, and pull out the names whose lists include Floor 12.

{{figure:hero}}

Banner's security model is the same. `GURACLS` is the binder — one row per (userid, class) pair. To answer "who has the STUDENT_RECORDS class?" you scan `GURACLS` for rows where the class_code matches, then JOIN out to identify each user. The binder's USERID column is the entry point, not PIDM — so to get the user's name, you go USERID → `GOBEACC_PIDM` → `SPRIDEN_LAST_NAME`. Three-table chain to put one auditor's question into a one-page report.

The keycard analogy also captures the audit gotcha: just because a name is in the binder does not mean the person is still employed. Terminated employees stay in the binder until someone removes them. Banner has the same problem: inactive users keep their GURACLS rows until somebody runs the cleanup. Audit reports always join through to an active-account filter to exclude ghosts.

## What it really is

**`GURACLS`** — the central security assignment table. One row per (userid, class_code). The class_code is the role; the userid is the person who holds it. A user with 12 access roles has 12 rows in GURACLS.

**`GOBEACC`** — the e-account / user-account table. One row per userid, with `GOBEACC_PIDM` linking back to the person in SPRIDEN. The userid is the security identity; the PIDM is the human identity; GOBEACC maps between them.

**The class description** typically lives in `GTVCLAS` or `STVCLAS` (validation tables) or `GUBCLAS` (the class definition table). Verify your local installation — the table name varies.

**The canonical join chain:**
```
GURACLS (the binder)
  → GOBEACC (userid to PIDM)
  → SPRIDEN (PIDM to current name)
GURACLS
  → class lookup (class_code to description)
```

{{figure:security_chain}}

**The active-user filter:** `GOBEACC_STATUS_IND = 'A'` excludes terminated users. Without it, every former employee who once had access still appears.

**`GUBALOG`** is the audit log — a history of every permission grant and revoke. For "when did this user gain access?" or "who revoked this role?" the join extends to GUBALOG (see [[E5_soft_deletes]] for the AUDIT_ACTION convention).

## See it — the diagram

Three boxes in a chain, left to right. `GURACLS` on the left — the binder, keyed by userid — with two rows visible: `(MCHEN, STUDENT_RECORDS)` and `(DPARK, STUDENT_RECORDS)`. A coral arrow labeled `gobeacc_userid = guracls_userid` arcs to the `GOBEACC` box in the center, which holds the userid-to-PIDM mapping and an active-status filter callout. A second coral arrow arcs from GOBEACC to `SPRIDEN` on the right, labeled with the 3-condition ON clause. The result at the far right shows two resolved names: "Margaret Chen" and "Daniel Park" — the user IDs translated into human identities.

## Show me the code

**"Who has the STUDENT_RECORDS access class — with names?":**
```sql
-- Chain: GURACLS -> GOBEACC -> SPRIDEN, plus active filter.
SELECT g.guracls_userid,
       s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name,
       g.guracls_class_code,
       g.guracls_activity_date
FROM   guracls g
JOIN   gobeacc a
       ON  a.gobeacc_userid     = g.guracls_userid
       AND a.gobeacc_status_ind = 'A'
JOIN   spriden s
       ON  s.spriden_pidm        = a.gobeacc_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
WHERE  g.guracls_class_code = 'STUDENT_RECORDS'
ORDER BY s.spriden_last_name, s.spriden_first_name;
```

**Full access list per user (LISTAGG'd):**
```sql
SELECT a.gobeacc_userid,
       s.spriden_last_name || ', ' || s.spriden_first_name AS name,
       LISTAGG(g.guracls_class_code, ', '
               ON OVERFLOW TRUNCATE '...' WITH COUNT)
         WITHIN GROUP (ORDER BY g.guracls_class_code) AS roles
FROM   gobeacc a
JOIN   spriden s
       ON  s.spriden_pidm        = a.gobeacc_pidm
       AND s.spriden_change_ind  IS NULL
       AND s.spriden_entity_ind  = 'P'
LEFT JOIN guracls g
       ON g.guracls_userid = a.gobeacc_userid
WHERE  a.gobeacc_status_ind = 'A'
GROUP BY a.gobeacc_userid, s.spriden_last_name, s.spriden_first_name
ORDER BY a.gobeacc_userid;
```

**The audit-trail question — when was access granted?**
```sql
SELECT b.gubalog_userid,
       b.gubalog_audit_date,
       b.gubalog_audit_action
FROM   gubalog b
WHERE  b.gubalog_class_code  = 'STUDENT_RECORDS'
  AND  b.gubalog_audit_action <> 'D';
```

## Where intuition fails

1. **GURACLS is keyed by USERID, not PIDM.** New writers sometimes try to join GURACLS directly to SPRIDEN on PIDM — no PIDM column exists on GURACLS. Always route through GOBEACC.

2. **`GOBEACC_STATUS_IND = 'A'` is the active-user filter.** Without it, every terminated employee from the last decade appears in the audit. The filter is cheap and the report's credibility depends on it.

3. **The class description table name varies.** `GTVCLAS`, `STVCLAS`, `GUBCLAS`, or institution-specific. Check the BSS schema search to confirm your local lookup table.

4. **A user with no GURACLS rows is not "no access" — they may have access via group membership (`GUBGRPS` / `GURGRPS`).** Banner's security model has both direct user grants and group-mediated grants. A complete audit checks both.

5. **GUBALOG is append-only — old grants accumulate.** The audit log keeps every change forever. For "current access" reports, query GURACLS (the current state), not GUBALOG (the history). Use GUBALOG only for the audit-trail question.

## The one-sentence takeaway

The security audit join chains GURACLS → GOBEACC → SPRIDEN. GURACLS is keyed by USERID, not PIDM — always route through GOBEACC. Add `gobeacc_status_ind = 'A'` to exclude terminated users. For the audit trail of who-granted-what-when, extend to GUBALOG with `audit_action <> 'D'`.

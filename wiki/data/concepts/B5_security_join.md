---
slug: B5_security_join
track: B
track_name: "The canonical joins"
title: "The Security Audit Join: Who Really Holds a Banner Class"
title_es: "El JOIN de auditoría de seguridad: quién tiene de verdad una clase de Banner"
difficulty: 2
tags: [banner, gurucls, guracls, guvuacc, gobeacc, security, audit, join]
related: [B1_join_by_pidm, A1_pidm, E2_spriden_change_ind, E5_soft_deletes, E4_listagg_overflow]
hook_en: "An auditor asks: 'Show me everyone who holds the STUDENT_RECORDS class.' Most of us reach for GURACLS, and the report is wrong twice: GURACLS is the log of changes, not today's members, and people can open the same forms without ever holding the class."
hook_es: "Un auditor pregunta: 'Muéstrame a todos los que tienen la clase STUDENT_RECORDS.' Casi todos vamos a GURACLS, y el reporte sale mal dos veces: GURACLS es el registro de cambios, no los miembros de hoy, y hay personas que abren las mismas formas sin tener la clase."
takeaway_en: "Read today's class members from GURUCLS and every path to a form from GUVUACC; keep GURACLS for the history of changes. Route user IDs to people through GOBEACC (username to PIDM), and measure 'active' where it lives: employment in PEBEMPL and Banner login in GURLOGN."
takeaway_es: "Lee los miembros actuales de una clase en GURUCLS y todos los caminos a una forma en GUVUACC; deja GURACLS para la historia de los cambios. Pasa de usuario a persona a través de GOBEACC (username a PIDM), y mide 'activo' donde vive: el empleo en PEBEMPL y el acceso a Banner en GURLOGN."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A security desk binder listing one employee's keycard access, with an auditor's note in the margin asking who else can open Floor 12. The binder answers 'what does this person have'; the auditor needs 'who can open this door', and that needs every way a door gets opened."
    scene: >-
      An office building security desk under warm late-evening light, a heavy
      three-ring binder open in the center showing a typewritten page titled
      "Keycard Access Roster." The visible page lists one employee's name in
      coral header type with three indented rows beneath: "Floor 12
      (Executive)," "Floor 8 (HR)," "Floor 5 (Warehouse)," each with a granted
      date. A small handwritten note in amber pencil in the margin reads
      "Auditor asked: who else has Floor 12?" flagged with a coral question
      mark. A brass desk lamp, a numbered keycard, and a paper visitor log sit
      beside the binder. Deep navy security-desk shadows, amber lamp light
      pooling on the open binder. No people. Painterly, security-desk
      aesthetic.
  - id: security_chain
    kind: svg
    beat: "what it really is"
    builder: b5_security_chain
    caption: "Left to right: GURUCLS (today's class members, keyed by user ID), GOBEACC (Banner username to PIDM) and SPRIDEN (PIDM to current name). GOBEACC has no status column; employment status is in PEBEMPL and the Banner login in GURLOGN."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

An auditor asks: "Show me everyone who holds the STUDENT_RECORDS class." Most of us reach for `GURACLS`, and the report is wrong twice. `GURACLS` is the log of changes to class membership, not today's members. And people can open the same forms without ever holding the class.

## The everyday analogy

A building's badge system has two records. One is the list of what each badge opens today. The other is a logbook where the clerk writes every change: "badge 381 added to Floor 12, June 15", "badge 381 removed from Floor 12, March 2". If the clerk forgets to log a removal, the logbook says the person still has Floor 12, while the badge system knows better.

Now the auditor asks: "Who can open Floor 12?" The badge list answers for people with a Floor 12 badge. But some people open Floor 12 because their department's group badge includes it, and a few carry a one-off key from facilities. A complete answer counts every way the door opens.

{{figure:hero}}

Banner has the same pieces. `GURUCLS` is the badge list: who holds each class today. `GURACLS` is the logbook: every insert, update and delete, with when and who. Security groups are the department badges, and direct grants are the one-off keys. The view `GUVUACC` is the building's master answer: every user who can open each form, by every path.

## What it really is

**`GURUCLS`**: current class membership. One row per user ID and class code. A user with 12 classes has 12 rows. This is the table for "who holds this class today".

**`GURACLS`**: the audit trail of `GURUCLS`. Each change writes a row with `GURACLS_AUDIT_TIME`, `GURACLS_AUDIT_ACTION` (I insert, U update, D delete) and `GURACLS_USER_ID` (who made the change; the person who received it is `GURACLS_USERID`). Use it for "when was this granted, and by whom". Rebuilding today's members from it over-reports: a removal that bypassed the audit trigger was never logged as a D.

**Four ways to reach a form.** Banner grants access through a class (`GURUCLS`), a direct grant to the user (`GURUOBJ`), a class given to a security group (group class) and an object given to a security group (group direct), with group membership in `GURUGRP`. The view **`GUVUACC`** resolves all four: one row per user, object and path, with `GUVUACC_TYPE` saying which path it was.

**`GOBEACC`** (in the GENERAL schema) maps a Banner username to a PIDM: `GOBEACC_USERNAME` and `GOBEACC_PIDM`, plus audit columns. It has no status column. Some Banner accounts have no PIDM at all: service and generic accounts.

**`GTVCLAS`** describes each class: `GTVCLAS_COMMENTS` and the module code `GTVCLAS_SYSI_CODE`.

**"Active" lives in other places.** Employment status is in `PEBEMPL` (`PEBEMPL_EMPL_STATUS`, `PEBEMPL_TERM_DATE`). The Banner login is in `GURLOGN` (last logon dates, and `GURLOGN_INB_ACTIVE_TO`, which works as a disable switch). The Oracle account itself can be locked, which only the database's user list shows.

{{figure:security_chain}}

## See it — the diagram

Three boxes, left to right. `GURUCLS` holds today's members, keyed by user ID. A coral arrow joins its user ID to `GOBEACC_USERNAME`, which maps to a PIDM. An amber arrow joins the PIDM to `SPRIDEN`, with the usual current-name conditions. Under `GOBEACC`, a note: it has no status column, so employment comes from `PEBEMPL` and the Banner login from `GURLOGN`. At the bottom: `GURACLS` is only the change log.

## Show me the code

**Who holds the STUDENT_RECORDS class today, with names.**

```sql
-- GURUCLS is current membership. LEFT JOINs keep accounts that have no PIDM
-- (service and generic accounts), which an auditor wants to see.
SELECT uc.gurucls_userid,
       s.spriden_id,
       s.spriden_last_name,
       s.spriden_first_name,
       uc.gurucls_class_code,
       tc.gtvclas_comments AS class_description
  FROM bansecr.gurucls uc
  LEFT JOIN general.gobeacc ga
         ON ga.gobeacc_username = uc.gurucls_userid
  LEFT JOIN spriden s
         ON s.spriden_pidm       = ga.gobeacc_pidm
        AND s.spriden_change_ind IS NULL
        AND s.spriden_entity_ind = 'P'
  LEFT JOIN bansecr.gtvclas tc
         ON tc.gtvclas_class_code = uc.gurucls_class_code
 WHERE uc.gurucls_class_code = 'STUDENT_RECORDS'
 ORDER BY s.spriden_last_name, s.spriden_first_name;
```

**Everyone who can open a form, by every path.**

```sql
-- GUVUACC resolves class, direct, group class and group direct grants.
SELECT gu.guvuacc_user,
       gu.guvuacc_type,
       gu.guvuacc_class,
       gu.guvuacc_role,
       s.spriden_last_name || ', ' || s.spriden_first_name AS name
  FROM bansecr.guvuacc gu
  LEFT JOIN general.gobeacc ga
         ON ga.gobeacc_username = gu.guvuacc_user
  LEFT JOIN spriden s
         ON s.spriden_pidm       = ga.gobeacc_pidm
        AND s.spriden_change_ind IS NULL
 WHERE gu.guvuacc_object = 'SPAIDEN'
 ORDER BY gu.guvuacc_type, gu.guvuacc_user;
```

**Terminated employees who can still open Banner forms.**

```sql
SELECT ga.gobeacc_username,
       s.spriden_id,
       pe.pebempl_term_date,
       COUNT(DISTINCT gu.guvuacc_object) AS forms
  FROM payroll.pebempl pe
  JOIN general.gobeacc ga ON ga.gobeacc_pidm = pe.pebempl_pidm
  JOIN bansecr.guvuacc gu ON gu.guvuacc_user = ga.gobeacc_username
  JOIN spriden s
    ON s.spriden_pidm       = pe.pebempl_pidm
   AND s.spriden_change_ind IS NULL
 WHERE pe.pebempl_empl_status = 'T'
 GROUP BY ga.gobeacc_username, s.spriden_id, pe.pebempl_term_date
 ORDER BY pe.pebempl_term_date;
```

**The history question: when was the class granted or removed, and by whom?**

```sql
SELECT gc.guracls_userid,
       gc.guracls_audit_action,
       gc.guracls_audit_time,
       gc.guracls_user_id AS changed_by
  FROM bansecr.guracls gc
 WHERE gc.guracls_class_code = 'STUDENT_RECORDS'
 ORDER BY gc.guracls_audit_time DESC;
```

## Where intuition fails

1. **GURACLS looks like the membership table, but it is the log.** Reading "latest row per user and class, minus the D rows" over-reports whenever a removal bypassed the audit trigger. Read `GURUCLS` for today; read `GURACLS` for history.

2. **Holding a class is one of four paths.** People also reach forms through direct grants and through security groups. An audit that reads only class membership misses them; `GUVUACC` does not.

3. **GURUOBJ also lists each class's own objects.** Those rows carry the class code in `GURUOBJ_USERID`. Leave out user IDs that are class codes (`NOT EXISTS` in `GTVCLAS`) or classes get counted as people.

4. **GOBEACC has no status column.** There is no `GOBEACC_STATUS_IND`. "Active" means three different things: still employed (`PEBEMPL`), allowed into Banner (`GURLOGN`), and an open database account. A terminated employee can be all three, which is exactly what an audit is for.

5. **Some accounts have no PIDM.** Service and generic accounts never reach `SPRIDEN`. Inner joins drop them silently, and they are often the accounts an auditor most wants to see. Use LEFT JOINs, as the examples do.

## The one-sentence takeaway

Read today's class members from `GURUCLS` and every path to a form from `GUVUACC`; keep `GURACLS` for the history of changes. Route user IDs to people through `GOBEACC` (username to PIDM), and measure "active" where it lives: employment in `PEBEMPL` and Banner login in `GURLOGN`.

---
slug: L3_inb_active_to_switch
track: L
track_name: "Argos security, measured"
title: "INB_ACTIVE_TO Is a Switch, Not a Window"
title_es: "INB_ACTIVE_TO es un interruptor, no una ventana"
difficulty: 2
tags: [banner, security, gurlogn, access-review, deprovisioning, audit]
related: [L2_guracls_is_history, L4_like_ban_trap, L1_who_can_run_sql, E7_positive_filter_trap]
hook_en: "Almost every Banner access query carries the same polite filter: keep the accounts whose INB_ACTIVE_TO is empty or still in the future. It reads like 'only current accounts'. Where the column is used to switch logins off, it deletes exactly the people an access review exists to find."
hook_es: "Casi toda consulta de accesos de Banner lleva el mismo filtro educado: quedarse con las cuentas cuyo INB_ACTIVE_TO está vacío o todavía en el futuro. Se lee como 'solo cuentas vigentes'. Donde la columna se usa para apagar accesos, borra exactamente a las personas que una revisión de accesos existe para encontrar."
takeaway_en: "Where nobody has a future INB_ACTIVE_TO, the column is an off switch, so never filter on it in an access review: report it as a column, because a disabled login still carries every grant it had."
takeaway_es: "Donde nadie tiene un INB_ACTIVE_TO futuro, la columna es un interruptor de apagado: nunca filtres por ella en una revisión de accesos; muéstrala como columna, porque un acceso deshabilitado conserva todos los permisos que tenía."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "Turning off the badge reader does not take the keys back."
    scene: >-
      An office building's side entrance in soft morning light. A badge reader
      beside a glass door shows a small dark screen and an amber light, switched
      off. On a hook next to it hangs a full ring of brass keys, still there.
      A coral lanyard with a blank badge lies on the floor tiles. No people, no
      readable text, no logos. Painterly, warm cream tones, deep navy shadows,
      one coral accent, one amber accent.
  - id: switch
    kind: svg
    beat: "what it really is"
    builder: l3_switch
    caption: "Three possible values, two in use: the usual filter keeps only the empty ones and drops every switched-off login, grants and all."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Open almost any query that lists who has access to what in Banner and you will find a line like this one:

```sql
AND (g.gurlogn_inb_active_to IS NULL OR g.gurlogn_inb_active_to >= SYSDATE)
```

It looks responsible: only count logins that are still valid. Banner describes the column as the last date the user may log on to Banner INB, which reads like the end of a validity window. At institutions that use it to switch logins off, it is not a window at all, and that filter removes, silently, the one population an access review is meant to look at.

## The everyday analogy

When someone leaves, the front desk turns off their badge at the side door. The reader stops opening for them. Nobody walks to their old office to collect the ring of keys hanging on the hook.

{{figure:hero}}

Now someone asks for a list of everyone who can get into the records room, and the list is built from "badges that are switched on". The person who left is not on it. Their keys still open the records room.

`GURLOGN_INB_ACTIVE_TO` is the badge reader. Setting it to a past date stops the login. It does not touch a single class membership, object grant or security group: those are the keys.

## What it really is

`GURLOGN` holds one row per Banner login, with `GURLOGN_INB_ACTIVE_FROM` and `GURLOGN_INB_ACTIVE_TO`. A validity window would use both ends: logins scheduled to start, logins scheduled to expire. Measure what your institution actually stores before you trust that reading:

```sql
SELECT CASE WHEN gurlogn_inb_active_to IS NULL      THEN 'empty'
            WHEN gurlogn_inb_active_to > SYSDATE    THEN 'future'
            ELSE 'past' END AS inb_active_to,
       COUNT(*) AS logins
FROM   bansecr.gurlogn
GROUP  BY CASE WHEN gurlogn_inb_active_to IS NULL      THEN 'empty'
               WHEN gurlogn_inb_active_to > SYSDATE    THEN 'future'
               ELSE 'past' END;
```

In the instance we measured there were only two answers: empty, and past. Not one login had a future date. Nobody schedules an expiry there; someone sets the date when a login is switched off. That makes the column a switch with two positions, empty (on) and past (off), and the familiar filter keeps exactly the "on" position.

{{figure:switch}}

The grants live elsewhere: class memberships in `GURUCLS`, direct object grants in `GURUOBJ`, security groups in `GURUGRP` and their classes and objects ([[L2_guracls_is_history]]). Switching the login off changes none of them. So a person who left keeps every grant until someone removes it, and the "only current accounts" filter makes sure no report ever shows it.

## See it: the diagram

The column can hold three kinds of value. Where nobody has a future date, only two are in use, and the filter keeps one of them. Everything in the other one, the switched-off logins, disappears from the report together with the grants still attached to it. Those are the rows an auditor asks about first: people who are gone and could still be given their access back by turning the switch on again.

## Show me the code

Report the switch; never filter on it. One column turns a hidden population into a visible one:

```sql
SELECT g.gurlogn_user                                         AS banner_user,
       CASE WHEN g.gurlogn_inb_active_to IS NULL        THEN 'login on'
            WHEN g.gurlogn_inb_active_to > SYSDATE      THEN 'login on (scheduled end)'
            ELSE 'LOGIN SWITCHED OFF ' || TO_CHAR(g.gurlogn_inb_active_to, 'YYYY-MM-DD')
       END                                                     AS login_status,
       COUNT(DISTINCT c.gurucls_class_code)                    AS classes_still_held
FROM   bansecr.gurlogn g
LEFT JOIN bansecr.gurucls c ON c.gurucls_userid = g.gurlogn_user
GROUP  BY g.gurlogn_user, g.gurlogn_inb_active_to
ORDER  BY 2 DESC, 3 DESC;
```

The rows that say `LOGIN SWITCHED OFF` with classes still held are the start of the conversation, not the end: join employment status (for employees, `PEBEMPL`) to tell a person who left from a login that was paused, and decide with the owners of each area which grants to remove.

## Where intuition fails

**"The filter only removes expired accounts, and expired accounts cannot log in."** It removes switched-off logins, and switched-off logins are where former employees with grants still attached live. The filter does not make the report safer; it makes the report blind in exactly the place it exists to look.

**"Disabling the login is the same as removing access."** It is the same until someone turns the login back on, by mistake or on a rehire, and then every old grant comes back at once. Removing grants is a separate step.

**"Banner documents it as a date, so it is a date."** It is a date where an institution uses it as one. The query above takes a minute and tells you which kind of column you have. If you find future dates, you have a real window and the filter can make sense; if you find none, you have a switch.

**"The Oracle account is the same login."** Banner has a second door: the Oracle database account behind the user. An account can be locked in the database and still show a live `GURLOGN` row, or the other way round. Where your reporting account can read `DBA_USERS`, report both, and remember that `EXPIRED` there is not a lock.

**How we know.** Measured on one live Banner instance (read-only account, counts only, 2026): no login had a future `INB_ACTIVE_TO`, and the switched-off population still held class memberships and object grants. Documented by Ellucian: the column as the last date a user may log on to Banner INB. The fix in our own tools: the access reports in Banner Semantic Search now flag the column instead of filtering on it. To check on your own instance: run the first query; if `future` does not appear, the column is a switch.

## The one-sentence takeaway

Where nobody has a future `INB_ACTIVE_TO`, the column is an off switch, so never filter on it in an access review: report it as a column, because a disabled login still carries every grant it had.

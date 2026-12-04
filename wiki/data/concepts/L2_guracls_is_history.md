---
slug: L2_guracls_is_history
track: L
track_name: "Argos security, measured"
title: "GURACLS Is History, Not a Second Grant Table"
title_es: "GURACLS es historia, no una segunda tabla de permisos"
difficulty: 2
tags: [banner, security, gurucls, guracls, guvuacc, audit-trail, access-review]
related: [L3_inb_active_to_switch, L4_like_ban_trap, L1_who_can_run_sql, E5_soft_deletes]
hook_en: "GURUCLS says who is in each Banner security class; GURACLS has the same columns plus two more. A popular piece of advice says to UNION them 'for a complete picture'. That puts every revoked class membership back into the access review, and even the careful version, rebuilding today from the audit trail, invents people."
hook_es: "GURUCLS dice quién está en cada clase de seguridad de Banner; GURACLS tiene las mismas columnas y dos más. Un consejo popular dice unirlas 'para tener el panorama completo'. Eso devuelve a la revisión de accesos cada membresía revocada, y hasta la versión cuidadosa, reconstruir el presente desde la auditoría, inventa personas."
takeaway_en: "Read today's class memberships from GURUCLS, read every way of getting access from GUVUACC, and use GURACLS only to date a grant, joined so that a gap in the trail costs you a date and never invents a person."
takeaway_es: "Lee las membresías de hoy en GURUCLS, todas las formas de tener acceso en GUVUACC, y usa GURACLS solo para fechar un permiso, unida de forma que un hueco en la auditoría te cueste una fecha y nunca invente una persona."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The guest book records who checked in and who checked out; the room keys on the board say who is staying tonight."
    scene: >-
      A small hotel reception desk in warm evening light. On the counter, a
      thick open guest book with handwritten rows (abstract marks, not readable
      words); a few rows have a neat line through them, and one row near the
      bottom has no line though its key hook is empty. Behind the desk, a wooden
      board of room-key hooks, some with keys, some empty. A coral pen lies on
      the book; an amber bell sits at the edge of the counter. No people, no
      readable text, no logos. Painterly, warm cream tones, deep navy shadows,
      one coral accent, one amber accent.
  - id: trail
    kind: svg
    beat: "what it really is"
    builder: l2_trail
    caption: "Three class memberships through time: kept, revoked with a 'D', and revoked without one. The live table is right about all three; the union and the rebuild are not."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Banner security classes are where most access lives. `GURUCLS` says which user is in which class. Next to it sits `GURACLS`, with the same columns plus `GURACLS_AUDIT_ACTION` and `GURACLS_AUDIT_TIME`, and a lot more rows. The obvious reading is "two grant tables", and a common piece of advice follows from it: UNION them for a complete picture.

In an access review that advice is wrong in the dangerous direction. It puts revoked memberships back on the list. The careful-looking alternative, rebuilding today's memberships from the latest audit row of each pair, is wrong too, more quietly: it invents memberships the trail forgot to close.

## The everyday analogy

A hotel keeps a guest book. Every check-in gets a line; every check-out gets a line through it. The board behind the desk shows which room keys are out tonight.

{{figure:hero}}

If you want to know who is staying tonight, you look at the board. The guest book tells you when someone arrived, and it is the right place to ask "who stayed here in March". Adding every name in the book to tonight's list would fill the hotel with people who left years ago. Rebuilding tonight's list from the book is almost right, until you hit the night someone left by the back door and nobody drew the line: the book says they are still upstairs.

`GURUCLS` is the board. `GURACLS` is the guest book.

## What it really is

`GURACLS` is an audit shadow of `GURUCLS`: a trigger writes a row each time a membership is inserted (`I`), updated (`U`) or deleted (`D`), with the time. It keeps rows for memberships that no longer exist, because recording them is its job. In the instance we measured it was about four times the size of the live table, and most of the difference was revocations.

Two checks tell you which table is which, at your own site:

```sql
-- live memberships missing from the audit trail: expect (close to) none
SELECT gurucls_userid, gurucls_class_code FROM bansecr.gurucls
MINUS
SELECT guracls_userid, guracls_class_code FROM bansecr.guracls;

-- pairs the trail knows that are not live today: your revoked population
SELECT guracls_userid, guracls_class_code FROM bansecr.guracls
MINUS
SELECT gurucls_userid, gurucls_class_code FROM bansecr.gurucls;
```

The trail is also lossy. A deletion that bypassed the trigger is never logged as `D`. Rebuilding "today" as "the latest audit row of each pair, unless it is a `D`" therefore reports memberships that are gone: in the instance we measured, a few dozen pairs whose last logged action was an insert or update from years earlier, some for users who were no longer database accounts at all.

{{figure:trail}}

And a class is only one way in. Banner grants access through a class (`GURUCLS`), a direct object grant (`GURUOBJ`), and security groups that carry users, classes and objects (`GURUGRP`, `GURCGRP`, `GUROGRP`). The view `GUVUACC` resolves all of them and says how each grant was earned: Class, Direct, Group Class or Group Direct. The group paths are the ones homemade reports forget.

## See it: the diagram

Three memberships over time. The first is still live: both tables agree. The second was revoked and the trail recorded the `D`: the live table drops it, the union brings it back. The third was revoked by a path the trigger never saw: the live table drops it, and the rebuild from the trail keeps it alive forever. Only the live table is right about all three.

## Show me the code

Today from the live table, the date from the trail, joined so that a gap costs a date and never adds a person:

```sql
SELECT c.gurucls_userid                      AS banner_user,
       c.gurucls_class_code                  AS class_code,
       MAX(a.guracls_audit_time)             AS granted_on      -- empty when the trail has no record
FROM   bansecr.gurucls c
LEFT JOIN bansecr.guracls a
       ON  a.guracls_userid     = c.gurucls_userid
       AND a.guracls_class_code = c.gurucls_class_code
       AND a.guracls_audit_action <> 'D'
GROUP  BY c.gurucls_userid, c.gurucls_class_code
ORDER  BY 1, 2;
```

For "who can reach this object today, by any path", go to `GUVUACC` instead and keep its type column: it already covers the group paths, and it tells an auditor how the access was earned.

## Where intuition fails

**"Same columns, so same meaning."** Same columns because it is a copy of each change, not a second source. The two extra columns (`AUDIT_ACTION`, `AUDIT_TIME`) are the giveaway.

**"A UNION can only add rows that should be there."** It adds every revoked membership the trail still remembers. In an access review that is the worst kind of error: it makes people look like they still have access they lost, and it buries the real exceptions under noise.

**"The trail is complete, so rebuilding from it is exact."** It is complete only for changes that went through the trigger. Anything else, a bulk script, a restore, a direct delete, leaves a membership that the trail says is still open. Rebuilding from the trail turns every such gap into a person who seems to have access.

**"Classes are the whole story."** Direct object grants and security groups grant access too, and a report built only on classes misses them. `GUVUACC` exists to resolve all four paths.

**"A class code is a user."** `GURUOBJ` also holds each class's own list of objects, keyed by the class code in the user column. Count users there without excluding codes found in `GTVCLAS`, and every class is counted as a person.

**How we know.** Measured on one live Banner instance (read-only account, counts only, 2026): the audit table several times the size of the live one, mostly revocations; the two `MINUS` checks; the few dozen pairs the trail never closed, some for users who were no longer database accounts; the four grant paths in `GUVUACC`. Documented by Ellucian: `GURACLS` as the audit table of `GURUCLS`. The correction in our own tools: Banner Semantic Search taught the UNION until 2026; its security cases and class-membership report were rewritten after this measurement. To check on your own instance: run the two `MINUS` queries, then count the pairs whose latest audit row is not a `D` but which are not in `GURUCLS`.

## The one-sentence takeaway

Read today's class memberships from `GURUCLS`, read every way of getting access from `GUVUACC`, and use `GURACLS` only to date a grant, joined so that a gap in the trail costs you a date and never invents a person.

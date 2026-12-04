---
slug: L8_banner_access_paths
track: L
track_name: "Argos security, measured"
title: "Banner Security in One Picture: Four Ways In, and the Column That Is Not the User"
title_es: "La seguridad de Banner en un dibujo: cuatro formas de entrar, y la columna que no es el usuario"
difficulty: 2
tags: [banner, security, guvuacc, gurucls, guruobj, gurugrp, gurcgrp, gurogrp, gubrole, access-review]
related: [L2_guracls_is_history, L3_inb_active_to_switch, L4_like_ban_trap, L1_who_can_run_sql]
hook_en: "Banner gives a person access to a form in four ways: through a class, by a direct grant, through a security group that carries a class, or through a group that carries the form directly. Most homemade access reports read one or two of them. And three of the tables involved carry two user columns each, one for the person who holds the grant and one for the person who last edited the row."
hook_es: "Banner le da a una persona acceso a un formulario de cuatro maneras: por una clase, por un permiso directo, por un grupo de seguridad que trae una clase, o por un grupo que trae el formulario directamente. La mayoría de los reportes caseros de accesos lee una o dos. Y tres de las tablas involucradas tienen dos columnas de usuario cada una: la de quien tiene el permiso y la de quien editó la fila por última vez."
takeaway_en: "Banner grants access four ways and GUVUACC already resolves all of them with the path in GUVUACC_TYPE, so read access there, read change or view from the role (and check it once against GUBROLE_MOD_ACCESS_IND), and never mistake a _USER_ID column (the last editor) for the user who holds the grant."
takeaway_es: "Banner da acceso de cuatro maneras y GUVUACC ya las resuelve todas, con el camino en GUVUACC_TYPE: lee los accesos ahí, toma cambiar o consultar del rol (y compáralo una vez con GUBROLE_MOD_ACCESS_IND) y nunca confundas una columna _USER_ID (el último editor) con el usuario que tiene el permiso."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "A building with four ways in: the staff entrance, a personal key, a department badge, and a visitor pass issued to a whole team."
    scene: >-
      An old brick office building seen from a small courtyard in soft morning
      light. Four entrances are visible: a main staff door with a badge reader, a
      side door with a single brass key in its lock, a door with a department
      plaque (abstract marks, not readable), and a service gate with a small
      clipboard hanging beside it. A coral lanyard hangs on the badge reader; an
      amber tag hangs from the key. No people, no readable text, no logos.
      Painterly, warm cream tones, deep navy shadows, one coral accent, one
      amber accent.
  - id: paths
    kind: svg
    beat: "what it really is"
    builder: l8_paths
    caption: "Four paths from a person to a form, the tables each one crosses, and the view that resolves them all."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

"Who can open this Banner form?" sounds like one join. It is four. Banner gives a person access to an object through a security class, through a direct grant, through a security group that carries a class, or through a group that carries the object directly. Homemade access reports usually read the first two, and the people who reach a form through a group simply do not appear.

And the tables hide a second trap. Three of them carry two user columns that look alike: one names the person who holds the grant, the other names the person who last edited the row. Join on the wrong one and the security administrator who typed the change becomes the owner of everybody's access.

## The everyday analogy

An office building has four ways in. Staff badge in at the main door: that is the job you were hired into. A few people carry a personal key to a side door. Some departments get a badge that opens their wing, and whoever joins the department gets it too. And now and then a whole team receives visitor passes for one room.

{{figure:hero}}

A list of "who can enter the archive room" built from the staff badges alone misses everyone with a personal key, a department badge or a pass. The building's security office does not make that mistake: it keeps one register that already resolves all four.

## What it really is

**The four paths.** Each ends at an object (a form, a job, a process) with a role that decides what the person may do there:

| Path | How it is stored | `GUVUACC_TYPE` |
|---|---|---|
| Class | the person is in a class (`GURUCLS`); the class holds objects (in `GURUOBJ`, keyed by the class code) | `Class` |
| Direct | the person holds the object directly (`GURUOBJ`, keyed by the person) | `Direct` |
| Group class | the person is in a security group (`GURUGRP`); the group carries classes (`GURCGRP`) | `Group Class` |
| Group direct | the person is in a group; the group carries objects directly (`GUROGRP`) | `Group Direct` |

**One view resolves them all.** `GUVUACC` returns one row per person, object and path: `GUVUACC_USER`, `GUVUACC_OBJECT`, `GUVUACC_ROLE`, `GUVUACC_TYPE`, and `GUVUACC_CLASS` and `GUVUACC_GROUP` when the path went through them. In the instance we measured, classes carried about nine rows in ten, groups with classes about one in twelve, and direct grants under one in a hundred rows, although those few direct rows were held by a large share of the people with any access. A report that reads only classes looks almost complete, and misses exactly the exceptions an auditor asks about.

{{figure:paths}}

**Read or write is in the role.** Roles follow a naming habit: `_M` for maintenance (can change data), `_Q` for query (view only). In the areas we reviewed, every role followed it. `GUBROLE` lists the roles, and Ellucian documents `GUBROLE_MOD_ACCESS_IND` as the role's write flag (`Y` means it can write). Compare the habit and the flag once on your own instance; a role where they disagree, or one with no suffix, deserves a look by hand.

**Names a director can read.** `GTVSGRP_DESC` describes each security group. In the instance we measured, groups were named after the job ("Records office supervisor", say), which makes a group-level review readable without naming a single person. `GTVCLAS` has no description column, only `GTVCLAS_COMMENTS`, which is often empty; class codes are usually self-describing instead.

## See it: the diagram

From the person on the left to the object on the right there are four roads: one through a class, one straight, one through a group and its classes, one through a group straight to the object. Every road ends at the same place, an object with a role, and `GUVUACC` is the one register that walks all four for you.

## Show me the code

Everything one person can reach, by any path, with the role's level read both ways:

```sql
SELECT v.guvuacc_user                 AS banner_user,
       v.guvuacc_object               AS banner_object,
       v.guvuacc_type                 AS granted_via,
       v.guvuacc_class                AS through_class,
       v.guvuacc_group                AS through_group,
       g.gtvsgrp_desc                 AS group_description,
       v.guvuacc_role                 AS role,
       CASE WHEN v.guvuacc_role LIKE '%\_M' ESCAPE '\' THEN 'can change data'
            WHEN v.guvuacc_role LIKE '%\_Q' ESCAPE '\' THEN 'view only'
            ELSE 'other role' END AS access_level,
       r.gubrole_mod_access_ind        AS write_flag      -- documented write flag: compare with access_level
FROM   bansecr.guvuacc v
LEFT JOIN bansecr.gubrole r ON r.gubrole_role = v.guvuacc_role
LEFT JOIN bansecr.gtvsgrp g ON g.gtvsgrp_code = v.guvuacc_group
WHERE  v.guvuacc_user = :banner_user
ORDER  BY v.guvuacc_type, v.guvuacc_object;
```

And the shape of your own instance, before you design any review: how many people and objects each path carries.

```sql
SELECT guvuacc_type, COUNT(*) AS grant_rows,
       COUNT(DISTINCT guvuacc_user) AS people, COUNT(DISTINCT guvuacc_object) AS objects
FROM   bansecr.guvuacc
GROUP  BY guvuacc_type
ORDER  BY grant_rows DESC;
```

Oracle has no `GROUP BY 1`: name the column, or the second query fails with ORA-00979.

## Where intuition fails

**"`_USER_ID` is the user."** In these tables it is the person who last created or updated the row. The member is elsewhere: `GURUCLS_USERID` (not `GURUCLS_USER_ID`), `GURUOBJ_USERID` (not `GURUOBJ_USER_ID`), `GURUGRP_USER` (not `GURUGRP_USER_ID`). The editor column holds a handful of security administrators; join on it and they appear to own everyone's access, while the real holders vanish.

**"Classes and direct grants cover it."** They cover the two paths without groups. A person who reaches a form only through a security group appears in neither `GURUCLS` nor `GURUOBJ`. `GUVUACC` exists so nobody has to rebuild the group paths by hand.

**"The role suffix tells me read or write."** It is a habit, not a rule the database enforces. It held in every role we reviewed; check it against `GUBROLE_MOD_ACCESS_IND` before you build a review on it.

**"A class code is a person."** `GURUOBJ` keys both: a class's own object list sits under the class code in the same column as people's direct grants. Exclude codes that appear in `GTVCLAS`, or every class is counted as a person. And do not exclude by name with `LIKE 'BAN_%'` ([[L4_like_ban_trap]]).

**"Current membership is in the audit table."** It is in `GURUCLS`; `GURACLS` is its history ([[L2_guracls_is_history]]). And a switched-off login keeps every path above ([[L3_inb_active_to_switch]]).

**How we know.** Documented by Ellucian: the tables and columns above, including the `_USER_ID` columns described as the user who created or last updated the record, and `GUBROLE_MOD_ACCESS_IND` as the write indicator. Measured on one live Banner instance (read-only account, counts only, 2026): the four types in `GUVUACC`, their shares, group descriptions named after jobs, the empty class comments, and the ORA-00979 on a positional `GROUP BY`. To check on your own instance: run the second query; if `Group Class` or `Group Direct` returns rows, every access report that reads only `GURUCLS` and `GURUOBJ` is short.

## The one-sentence takeaway

Banner grants access four ways and `GUVUACC` already resolves all of them with the path in `GUVUACC_TYPE`, so read access there, read change or view from the role (and check it once against `GUBROLE_MOD_ACCESS_IND`), and never mistake a `_USER_ID` column (the last editor) for the user who holds the grant.

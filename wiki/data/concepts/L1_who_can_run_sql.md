---
slug: L1_who_can_run_sql
track: L
track_name: "Argos security, measured"
title: "Who Can Run What: Argos Security in One SQL Query"
title_es: "Quién puede correr qué: la seguridad de Argos en una sola consulta SQL"
difficulty: 3
tags: [argos, security, maps, data-warehouse, sql, sqlite, permissions, audit]
related: [K6_access_algorithm, K5_what_travels, K1_argosexport_opened, D4_shared_datablocks]
hook_en: "Ask an Argos administrator who can run a given report and they will open the security screen of one folder, then the next, then the DataBlock, adding up groups in their head. The MAPS Data Warehouse already holds every grant and every membership. One query, run where Argos itself can run it, answers the question for every person and every DataBlock at once, and we checked it against a month of real runs."
hook_es: "Pregúntale a un administrador de Argos quién puede correr un reporte y abrirá la pantalla de seguridad de una carpeta, luego la siguiente, luego el DataBlock, sumando grupos de memoria. El MAPS Data Warehouse ya guarda cada permiso y cada membresía. Una consulta, que corre donde el propio Argos puede correrla, responde para todas las personas y todos los DataBlocks a la vez, y la comprobamos contra un mes de corridas reales."
takeaway_en: "The MAPS Data Warehouse holds every grant and every membership, so one recursive query that walks each DataBlock up to the root, lets a grant on the person come first and any group Allow beat any group Deny, and keeps the deepest level that speaks, tells you who can run what for everyone at once."
takeaway_es: "El MAPS Data Warehouse guarda cada permiso y cada membresía: una consulta recursiva que sube de cada DataBlock a la raíz, deja que el permiso de la persona vaya primero y que cualquier Allow de grupo le gane a cualquier Deny de grupo, y se queda con el nivel más profundo que dice algo, te dice quién puede correr qué para todos a la vez."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The key office ledger answers who can open a door without walking the building."
    scene: >-
      A small key office in an old building, soft morning light through a high
      window. On the wooden counter lies a large open ledger with ruled columns
      (entries are abstract marks, not readable words) and a coral ribbon
      bookmark. Behind the counter, a wall board holds rows of hanging brass keys
      on numbered hooks (numbers drawn as abstract marks), a few hooks empty. A
      ring of keys and an amber tag rest beside the ledger. Through an open door
      at the back, a long corridor of closed doors recedes into soft shadow.
      No people, no readable text, no logos. Painterly, warm cream tones, deep
      navy shadows, one coral accent, one amber accent.
  - id: tables
    kind: svg
    beat: "what it really is"
    builder: l1_tables
    caption: "The tables the query reads: objects on the left, the grants in the middle, people and groups on the right."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

"Who can run this report?" is the question every Argos administrator gets, from auditors, from deans, from the person who just left the college and whose access should have gone with them. The screens answer it one object at a time: open the security of the top folder, then the next one down, then the DataBlock, then add up which of the person's groups appear where, in your head.

Argos already keeps all of that in one place. The MAPS Data Warehouse holds every folder, every DataBlock, every grant and every group membership. With the rules of [[K6_access_algorithm]], one query turns those tables into the full answer, for every person and every DataBlock at once. It runs where Argos itself can run it, in a DataBlock on the MAPS Data Warehouse connection. We compared it, pair by pair, with the engine we validated against a month of real runs: half a million answers, all identical.

## The everyday analogy

An old building has a key office. To know who can open room 301, you could walk the building with every employee and try each door. Or you could open the ledger: who holds which key, which keys open which corridor, which badge was told "not this one".

{{figure:hero}}

The MAPS Data Warehouse is that ledger. It does not open any door; it records who holds what. The query is the clerk who knows the house rules: a corridor key gets you to every room on that corridor unless a room says otherwise, a note addressed to you personally outranks the department's list, and one department saying yes is enough even if another says no.

## What it really is

The MAPS Data Warehouse is a SQLite file, `MAPSDataWarehouse.sqlite`, that MAPS fills from its own databases, nightly or by hand. Evisions documents it in the guide *Reporting Against MAPS and Argos Databases*, and recommends it whenever you do not need real-time data; the query reads twelve of its tables. Everything below was checked on a copy from one installation, Argos 6.13.

{{figure:tables}}

**The objects.** `Folder` (`Id`, `Folder_Id` = its parent, `Name`, `Path`), `DataBlock` (`Id`, `Folder_Id`, `Name`, `Path`) and `Report` (`Id`, `DataBlock_Id`, ...). The root folder is the one whose `Folder_Id` is empty; in the copy we measured it is named `__ROOT__`. `Path` is the dotted path you see in the screens.

**The people.** `SysUser` (`Id`, `Logon`, `Name`, `LastLogonDate`, ...), `SysGroup` (`Id`, `Name`) and `User_Group` (`Group_Id`, `User_Id`), one row per membership. The `Everyone` group is an ordinary row in `User_Group`, one per person.

**The grants.** One table per kind of object: `FolderSecurity`, `DataBlockSecurity` and `ReportSecurity`. Each row carries the privileges as columns: `FullPriv`, `ReadPriv` (View / List Children), `ExecutePriv`, `ModifyPriv`, `WritePriv` (Create / Modify Children), `ChangePermissionPriv`, and an older `ContentsPriv`. Each value is Allow (`A`), Deny (`D`) or empty, which the guide calls "no change". The guide also says what each one allows on each kind of object: `ReadPriv` is the ability to see a folder and its contents, a DataBlock and its reports, or a report and its schedules; `WritePriv` creates objects in a folder, reports for a DataBlock, or schedules for a report; `ContentsPriv` is obsolete, replaced by `ReadPriv`. On a report, an empty value "defaults to the settings of the report's parent DataBlock". Whom a row is for sits in two small link tables beside it: `FolderSecurity_Group` (`FolderSecurity_Id`, `Group_Id`) and `FolderSecurity_User` (`FolderSecurity_Id`, `User_Id`), and the same pair for DataBlocks and reports.

**The rules,** from [[K6_access_algorithm]]: walk from the DataBlock up to the root; at each level keep only the grants that name the person or one of their groups; a privilege uses its own value, or `Full` when its own is empty (and, for Execute, an Allow on `Modify`, which Evisions documents as also allowing execution); a grant on the person comes first, and a Deny by name always wins; among groups, any Allow beats any Deny; the deepest level that says anything decides. Administrators are not bound by grants at all.

That last rule of walking turns into one simple fact the query relies on: because every level that speaks replaces what came from above, the answer is simply the verdict of the deepest level that has anything to say about the person.

## See it: the diagram

The figure above is the map of joins. Objects on the left chain upward through `Folder_Id`. Grants in the middle point at an object on one side and, through a link table, at a group or a person on the other. People on the right reach their groups through `User_Group`. The query walks all three: up the objects, across to the grants, and back to the person.

## Show me the code

The whole answer, in SQLite as the MAPS Data Warehouse speaks it, with no window functions so that older builds run it too. Put it in a DataBlock on the MAPS Data Warehouse connection, or run it on a copy.

```sql
WITH RECURSIVE
up(datablock_id, folder_id, rank) AS (                        -- rank 1 = the DataBlock's own folder
  SELECT Id, Folder_Id, 1 FROM DataBlock
  UNION ALL
  SELECT up.datablock_id, f.Folder_Id, up.rank + 1
  FROM up JOIN Folder f ON f.Id = up.folder_id
  WHERE f.Folder_Id IS NOT NULL
),
levels(datablock_id, kind, object_id, rank) AS (
  SELECT Id, 'D', Id, 0 FROM DataBlock                         -- rank 0 = the DataBlock itself
  UNION ALL
  SELECT datablock_id, 'F', folder_id, rank FROM up
),
grants(kind, object_id, who, principal_id, execute) AS (
  SELECT 'F', s.Folder_Id, 'G', x.Group_Id, COALESCE(NULLIF(s.ExecutePriv, ''), NULLIF(s.FullPriv, ''), CASE WHEN s.ModifyPriv = 'A' THEN 'A' END)
    FROM FolderSecurity s JOIN FolderSecurity_Group x ON x.FolderSecurity_Id = s.Id
  UNION ALL
  SELECT 'F', s.Folder_Id, 'U', x.User_Id, COALESCE(NULLIF(s.ExecutePriv, ''), NULLIF(s.FullPriv, ''), CASE WHEN s.ModifyPriv = 'A' THEN 'A' END)
    FROM FolderSecurity s JOIN FolderSecurity_User x ON x.FolderSecurity_Id = s.Id
  UNION ALL
  SELECT 'D', s.DataBlock_Id, 'G', x.Group_Id, COALESCE(NULLIF(s.ExecutePriv, ''), NULLIF(s.FullPriv, ''), CASE WHEN s.ModifyPriv = 'A' THEN 'A' END)
    FROM DataBlockSecurity s JOIN DataBlockSecurity_Group x ON x.DataBlockSecurity_Id = s.Id
  UNION ALL
  SELECT 'D', s.DataBlock_Id, 'U', x.User_Id, COALESCE(NULLIF(s.ExecutePriv, ''), NULLIF(s.FullPriv, ''), CASE WHEN s.ModifyPriv = 'A' THEN 'A' END)
    FROM DataBlockSecurity s JOIN DataBlockSecurity_User x ON x.DataBlockSecurity_Id = s.Id
),
person(user_id, who, principal_id) AS (                      -- the person by name, plus every group they are in
  SELECT Id, 'U', Id FROM SysUser
  UNION ALL
  SELECT User_Id, 'G', Group_Id FROM User_Group
),
per_level(user_id, datablock_id, rank, verdict) AS (
  SELECT p.user_id, l.datablock_id, l.rank,
         CASE WHEN MAX(p.who = 'U' AND g.execute = 'D') = 1 THEN 'D'
              WHEN MAX(p.who = 'U' AND g.execute = 'A') = 1 THEN 'A'
              WHEN MAX(p.who = 'G' AND g.execute = 'A') = 1 THEN 'A'
              ELSE 'D' END
  FROM levels l
  JOIN grants g ON g.kind = l.kind AND g.object_id = l.object_id AND g.execute IN ('A', 'D')
  JOIN person p ON p.who = g.who AND p.principal_id = g.principal_id
  GROUP BY p.user_id, l.datablock_id, l.rank
),
deciding(user_id, datablock_id, rank) AS (
  SELECT user_id, datablock_id, MIN(rank) FROM per_level GROUP BY user_id, datablock_id
),
admins(user_id) AS (
  SELECT ug.User_Id FROM User_Group ug JOIN SysGroup g ON g.Id = ug.Group_Id
  WHERE g.Name IN ('Evisions_admin', 'Evisions_sysadmin')
)
SELECT COALESCE(NULLIF(u.Logon, ''), u.Name) AS logon, u.Name, d.Path AS datablock, 'by grants' AS how
FROM deciding x
JOIN per_level v ON v.user_id = x.user_id AND v.datablock_id = x.datablock_id AND v.rank = x.rank
JOIN SysUser u ON u.Id = x.user_id
JOIN DataBlock d ON d.Id = x.datablock_id
WHERE v.verdict = 'A' AND x.user_id NOT IN (SELECT user_id FROM admins)
UNION ALL
SELECT COALESCE(NULLIF(u.Logon, ''), u.Name), u.Name, '(every DataBlock)', 'administrator'
FROM SysUser u WHERE u.Id IN (SELECT user_id FROM admins)
ORDER BY 1, 3
```

Run on the small invented installation of [[K6_access_algorithm]] (same tables, invented names), it prints:

```text
alee  | Alex Lee    | Live.Finance.Budget Summary                    | by grants
alee  | Alex Lee    | Live.Finance.Payroll.Payroll Register          | by grants
bkim  | Blair Kim   | Live.Student.Registrar.Course Roster           | by grants
cruiz | Casey Ruiz  | Live.Student.Registrar.Course Roster           | by grants
gwong | Gray Wong   | Live.Finance.Budget Summary                    | by grants
gwong | Gray Wong   | Live.Finance.Payroll.Payroll Register          | by grants
jdiaz | Jordan Diaz | Live.Student.Registrar.Course Roster           | by grants
jdiaz | Jordan Diaz | Live.Student.Registrar.Restricted.Grade Changes | by grants
```

Every line matches a case of [[K6_access_algorithm]], including the one nobody intended: `gwong` can run Payroll Register because Execute was granted on the `Finance` folder to reach Budget Summary. On the real copy the same query returns about 53,000 rows in about two seconds.

## Where intuition fails

**"A list of grants answers the question."** It answers a different one. A script that lists every row of the security tables, with group and user names, is a good inventory, but it is not access: it does not know who is in which group, which level wins, that an Allow from one group beats a Deny from another, or that a Deny by name beats them all. Access is the list run through the rules.

**"Logon identifies a person."** Not always. In the copy we measured, local MAPS accounts (not from the directory) have an empty `Logon`, and one logon appears on two `SysUser` rows. A tool that keys people by logon silently merges every account without one into a single empty key, and their access with them; that is exactly the difference we had to chase when we first compared this query with our engine. Key on `SysUser.Id`, and show `COALESCE(NULLIF(Logon, ''), Name)`, which is also how the audit names a local account.

**"An empty privilege is NULL."** In the copy we measured, an unset privilege is an empty string. `COALESCE(ExecutePriv, FullPriv)` then returns the empty string and never falls through to `Full`. Wrap each column in `NULLIF(..., '')` first.

**"No grant, no access."** Administrators appear in no grant and run everything; members of the administrator groups are not bound by security at all. Any access review that only reads grants shows them with nothing. The query lists them apart. The group names here are the ones in the copy we measured; check yours.

**"The answer is live."** It is as fresh as the Data Warehouse, which MAPS refreshes by hand or on a schedule and which Evisions itself describes as the source for when you do not need real-time data. A grant made this morning may not be in it yet. For a decision about one person, check the live screen too.

**"Execute is the whole story."** It decides who can run. Whether the person can find the DataBlock in the tree is View (`ReadPriv`) on every folder of the path, resolved the same way; a person can run a DataBlock through a shortcut without seeing its folder. Add a second verdict for `ReadPriv` when the question is "who can see it". And for a per-report answer, add the `ReportSecurity` level below the DataBlock with rank -1.

**How we know.** Documented by Evisions: the tables, their columns and the values A, D and empty (*Reporting Against MAPS and Argos Databases*), and the precedence rules (*MAPS Security Overview for Argos*). Measured on one installation, Argos 6.13: on a copy of its Data Warehouse, this query and our engine gave the same answer for every one of about 290 people against every one of about 1,800 DataBlocks, half a million pairs; the engine itself explains 99.7% of the runs people made in a month ([[K6_access_algorithm]]). Observed on that copy: the empty-string privileges, local accounts with no logon, the `__ROOT__` folder, and `Everyone` as ordinary memberships. To check on your own installation: run the query, pick three people whose access you know well, and compare; then pick one DataBlock and compare its list of people with what its security screens show.

## The one-sentence takeaway

The MAPS Data Warehouse holds every grant and every membership, so one recursive query that walks each DataBlock up to the root, lets a grant on the person come first and any group Allow beat any group Deny, and keeps the deepest level that speaks, tells you who can run what for everyone at once.

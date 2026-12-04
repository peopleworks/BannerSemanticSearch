---
slug: K6_access_algorithm
track: K
track_name: "Argos inside and out"
title: "The Algorithm Behind Argos Access: What Wins When Grants Disagree"
title_es: "El algoritmo detrás del acceso en Argos: qué gana cuando los permisos no coinciden"
difficulty: 3
tags: [argos, security, permissions, maps, groups, allow, deny, execute, audit]
related: [K1_argosexport_opened, K5_what_travels, A6_argos_xrayed]
hook_en: "Someone is in two groups. One group is allowed to run a report, the other is denied, on the same folder. Can they run it? Most administrators answer from habit: a Deny always wins. We replayed a month of real report runs against that habit, and in Argos it is the other way around."
hook_es: "Alguien está en dos grupos. Uno tiene permiso para correr un reporte y el otro tiene Deny, en la misma carpeta. ¿Puede correrlo? La mayoría de los administradores responde por costumbre: el Deny siempre gana. Repetimos un mes de corridas reales contra esa costumbre, y en Argos es al revés."
takeaway_en: "Argos walks from the root folder to the report and, at every level, lets any group Allow beat any group Deny while a deeper grant overrides the one above and a grant on the person comes before the groups, so a group Deny is never a blocklist and a Deny by name is the one that holds."
takeaway_es: "Argos camina desde la carpeta raíz hasta el reporte y, en cada nivel, deja que cualquier Allow de grupo le gane a cualquier Deny de grupo, mientras un permiso más profundo manda sobre el de arriba y un permiso puesto a la persona va antes que los grupos: un Deny de grupo nunca es una lista negra, y el Deny que sí se cumple es el puesto por nombre."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A row of doors, one attendant per door, and a visitor wearing several badges: at each door, one note that says yes is enough."
    scene: >-
      A long, softly lit museum corridor seen from one end, with a series of
      nested doorways receding into the distance, each doorway a little
      smaller than the one before. Beside every doorway stands a small wooden
      podium with a clipboard on it; pinned to each clipboard are several
      small paper notes in different colors, some coral, some amber, some
      plain, none with readable writing. In the foreground, seen from behind,
      a visitor walks toward the doorways wearing a lanyard with three
      colored badges. At the far end of the corridor, in the last and
      smallest room, a single framed document sits on a pedestal under a warm
      spotlight. Calm, clean, editorial illustration style, warm cream and
      navy palette with coral and amber accents, soft shadows. No readable
      text anywhere. Conveys: a walk through nested doors, each one checking
      every note about the visitor.
  - id: walk
    kind: svg
    beat: "see it: the diagram"
    builder: k6_walk
    caption: "One person's walk from the root folder to a report, as the engine prints it: twice a same-level Deny loses to an Allow, and Execute=A at the end allows the run."
  - id: trap
    kind: svg
    beat: "where intuition fails"
    builder: k6_trap
    caption: "Execute granted on a folder reaches every DataBlock below it. View on the path and Execute on the object gives the same result for the target and nothing else."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

Someone is in two groups. One group is allowed to run a report; the other group is denied, on the same folder. Can that person run it?

Most administrators answer from habit, because most permission systems they know work this way: a Deny always wins. We tested that habit against a month of real report runs in a production Argos, and the habit is wrong. In Argos, between groups at the same level, an Allow wins. Evisions documents it, in its own words, as permissions that accumulate; the runs confirm it. This article lays out the whole algorithm as we measured it, shows it running on a small invented example, and ends with a five-minute test you can run in your own Argos to see it for yourself.

## The everyday analogy

Picture a museum where the exhibit you want sits in the last of a series of rooms, each room inside the one before. At every door stands an attendant with a clipboard. Pinned to the clipboard are notes from different departments: "members of the Finance club may enter", "members of the Payroll list may not". You wear one badge for every club you belong to, plus a badge with your own name.

{{figure:hero}}

At each door, the attendant reads every note that mentions any of your badges. One note that says yes is enough to let you through, even if another note says no. A note addressed to you by name outranks the club notes. If no note mentions you at all, the attendant simply honors whatever the previous door decided. Walking through a room is one permission (you may look around); touching the exhibit is another (you may use it). And if a friend hands you the exhibit directly, you can use it even though the attendant at some door in between would have stopped you from walking there.

That is Argos access. The rooms are folders, the exhibit is a DataBlock and its reports, the badges are your groups and your own name, "look around" is View, and "use it" is Execute.

## What it really is

A grant in Argos sits on a folder, a DataBlock or a report, and names a group or a single person. It sets any of six privileges to Allow, Deny or leaves them to inherit: `Full`, `Read` (shown as View / List Children), `Execute`, `Modify`, `Write` (Create / Modify Children) and `ChangePermission`. These are the same attributes you see on each `<Security>` element in an export ([[K1_argosexport_opened]]).

Here is the resolution model, measured on Argos with MAPS 6.13:

1. **Walk the chain.** Start at the root folder and go down, folder by folder, to the DataBlock, then to the report.
2. **At each level, collect what mentions you.** Take every grant on that level that names you or any group you belong to.
3. **Resolve each privilege on its own.** A grant's value for a privilege is its own setting, or `Full` when its own is not set. If any of the collected grants says Allow, the privilege is Allow at this level. Otherwise, if any says Deny, it is Deny. Otherwise, the privilege keeps whatever the level above gave it.
4. **The deeper level speaks last.** Because each level can replace what came from above, an explicit grant on a deeper folder, the DataBlock or the report overrides the levels above it, in either direction.
5. **A grant to you by name comes first.** Evisions documents that a permission set directly on a user, Allow or Deny, takes precedence over group permissions, and that a direct Deny always does. We confirmed the Allow half live: a by-name Allow beat a group Deny on the same folder. The copy we measured held only two by-name Denies and neither met a group Allow, so the Deny half is documented, not measured.
6. **A run needs Execute = Allow at the end of the walk.** View on the folders only decides whether the path is browsable, that is, whether you can see the folders in the tree. It does not decide whether you can run.
7. **Administrators are not bound.** Members of an administrator group run regardless of grants.

Rule 3 is the one that surprises people: an Allow from any one of your groups beats a Deny from any other at the same level. Rule 5 is the one to use when you mean it: a grant on the person decides before the groups do.

## See it: the diagram

The diagram is the walk for one person, Jordan (logon `jdiaz`), in a small invented model: folders `Live > Student > Registrar > Restricted`, a DataBlock `Grade Changes` in `Restricted`, and its report. Jordan belongs to two groups, `Everyone` and `Registrar-Staff`, and holds one grant by name. Every value in it is printed by the engine, not drawn by hand.

{{figure:walk}}

Read it top to bottom. At `Live`, the group `Everyone` gives View and denies Execute: Jordan can see the tree but run nothing yet. `Student` says nothing about Jordan, so the state carries down. At `Registrar`, two of Jordan's groups disagree on View: `Everyone` says Deny, `Registrar-Staff` says Allow, and the Allow wins; `Registrar-Staff` also allows Execute. At `Restricted`, the group `Registrar-Staff` denies Execute, which would stop every member of the group, but Jordan's own by-name Allow sits on the same folder and wins. Nothing below changes it, so the run is allowed.

## Show me the code

The rules fit in one loop. This is the core of the engine we wrote for the Argos Access Helper, trimmed and with comments added; the engine runs the same way in a browser and under Node.

```javascript
for (const [kind, oid] of levels) {                    // root folder ... DataBlock ... report
  const mine = (M.ace.get(`${kind}:${oid}`) || []).filter((x) => who.has(x.p));
  for (const p of PRIVS) {
    let allow = false, deny = false, ownAllow = false, ownDeny = false;
    for (const x of mine) {
      let v = x.privs[p] || x.privs.Full;               // its own value, or Full when not set
      if (!v && p === "Execute" && x.privs.Modify === "A") v = "A";   // documented: Modify also allows execute
      const own = x.p.startsWith("U:");                 // a grant on the person, not on a group
      if (v === "A") own ? (ownAllow = true) : (allow = true);
      else if (v === "D") own ? (ownDeny = true) : (deny = true);
    }
    if (ownDeny) state[p] = "D";                        // a Deny by name always wins (documented)
    else if (ownAllow) state[p] = "A";                  // a grant by name comes before the groups
    else if (allow) state[p] = "A";                     // among groups, any Allow wins at this level
    else if (deny) state[p] = "D";                      // else any Deny
  }                                                     // else keep what came from above
  if (kind === "F" && M.folders.get(oid).parent !== null && state.Read !== "A") browsable = false;
}
```

`who` is the set of principals for the person: their own name plus every group they belong to. `levels` is the chain from the root to the object. Run against the invented model, the engine answers six questions, one per rule worth testing:

| Case | Person and target | What the grants say | Engine answer |
|---|---|---|---|
| A | `alee` on Payroll Register | at `Payroll`, `Finance-Staff` allows Execute, `Payroll-Restricted` has `Full=D` | runs |
| B | `bkim` on Course Roster | `Everyone` denies Execute at `Live`; `Registrar-Staff` allows it at `Registrar` | runs |
| B2 | `bkim` on Grade Changes | allowed at `Registrar`, then `Registrar-Staff` denies Execute at `Restricted` | does not run |
| C | `efox` on Payroll Register | only `Payroll-Restricted` speaks at `Payroll`: `Full=D` | does not run, cannot browse |
| D | `cruiz` on Course Roster | `Everyone` denies View at `Registrar`; Execute by name on the DataBlock | runs, cannot browse |
| E | `jdiaz` on Grade Changes | `Registrar-Staff` denies Execute at `Restricted`; Execute by name there too | runs |

Case C shows what `Full=D` means: at the `Payroll` level the engine resolves every privilege to Deny, `{"Read":"D","Execute":"D","Modify":"D","Write":"D","ChangePermission":"D"}`. Case D is the shortcut: Casey can run Course Roster but cannot see the `Registrar` folder in the tree. And this is the walk of case E as the engine prints it (paths shortened; the root and report lines, where nothing mentions Jordan, left out):

```text
E. A by-name Allow beats a group Deny at the same level
  jdiaz in groups: Everyone, Registrar-Staff
  F Live                  group Everyone Read=A Execute=D                               -> Read=A Execute=D
  F ...Student            no grant for this person                                      -> Read=A Execute=D
  F ...Registrar          group Everyone Read=D; group Registrar-Staff Read=A Execute=A -> Read=A Execute=A
  F ...Restricted         group Registrar-Staff Execute=D; user jdiaz (by name) Execute=A -> Read=A Execute=A
  D ...Grade Changes      no grant for this person                                      -> Read=A Execute=A
  canRun: true | browsable: true
```

## Where intuition fails

**"A Deny always wins."** It does in the file-system permissions most administrators learned first, where an explicit deny takes precedence over an allow. In Argos, at the same level, it does not. In case A, Alex is in `Finance-Staff`, which may run payroll reports, and in `Payroll-Restricted`, which has `Full=D` on the same folder. Alex runs. Under "Deny wins", Alex could not. If you add a person to a "deny" group expecting it to override everything else they have, it will not. The Deny that does hold is one set on the person by name (rule 5).

**"A Deny group is a blocklist."** A group Deny only blocks members who get no Allow at that level from any other group or by name. To stop one person for certain, put the Deny on that person by name, which Evisions documents as always taking precedence, or remove the Allow they hold, or put the Deny on a deeper level than every Allow they get. Case B2 is the deeper-level version: `Registrar-Staff` is allowed at `Registrar` and denied at `Restricted`, and the deeper Deny wins.

**"No View, no access."** View controls what you can see in the tree, not what you can run. In case D, Casey cannot browse to the `Registrar` folder and still runs Course Roster, because Execute was granted by name on the DataBlock. In the production audit we replayed, some real runs came from people who could not list a folder on the path. Removing View hides a report; it does not take it away.

**"Execute on the folder is the easy way to give one report."** It gives every DataBlock below that folder, including subfolders and anything added there later. In case F, the group `Budget-Viewers` received View and Execute on `Finance` to run Budget Summary; the engine says they can also run Payroll Register, one folder deeper, because nothing at `Payroll` mentions them.

{{figure:trap}}

The least-privilege shape is View on the folders of the path and Execute on the DataBlock itself. It gives exactly the target.

**"Grants stay where I put them."** Grants written on the DataBlock and its reports live with the object, and an import that replaces the DataBlock keeps only the grants in the file. A grant someone added on the live object, Allow or Deny, disappears with the replacement and the folder grants take over. [[K5_what_travels]] works through it. A lost Deny is the dangerous case: it gives access.

**Check it yourself in five minutes.** In a test folder in Development, create two groups and one test account that belongs to both. On the folder, give the first group View and Execute Allow, and the second group Execute Deny. Run a report in that folder as the test account (not an administrator: administrators are not bound by grants, so a test with an administrator account proves nothing): it runs. Then move the second group's Execute Deny from the folder onto the DataBlock itself: the same account can no longer run it. The first test shows rule 3, the second shows rule 4.

**How we know.** Documented by Evisions in its *MAPS Security Overview for Argos* (product version 6.12.1): objects inherit their parents' permissions; object permissions are the accumulated positive permissions of the user's groups; a permission set directly on the user takes precedence over group permissions, and a direct Deny always does. Measured on Argos with MAPS 6.13, one installation: we copied the MAPS data warehouse (folders, DataBlocks, reports, groups, memberships, grants and the audit of report runs) and scored candidate rule sets against real runs, since every run is evidence that the person had Execute. The model above explained 99.7% of the runs (about 2,100) that people who are not administrators made in one month (the audit holds about twice as many rows, because a run from the web writes two); the rest were runs made before their DataBlock was replaced, when its grants were different. Runs by local service accounts, all on reports with API access enabled, are a door of their own and are counted apart ([[L7_manual_vs_runs]]). The variant most people expect, a Deny that always wins, explained none of the runs that cross a same-level conflict, and a variant where `Full=D` does not deny everything grants access no one would design. Those conflicts are not rare: in the same month, nearly 400 runs, by 29 people who are not administrators, were decided at a level where one of their groups allowed Execute and another denied it, on 18 folders and DataBlocks, and every one of them ran. Confirmed live in the same installation: a by-name Allow beats a group Deny on the same folder. Inferred from the model and not tested separately: DataBlocks added later under a folder with Execute inherit it, and `Modify`, `Write` and `ChangePermission` follow the same rules (the audit only records runs). The six cases above come from an invented model run through the engine.

## The one-sentence takeaway

Argos walks from the root folder to the report and, at every level, lets any group Allow beat any group Deny while a deeper grant overrides the one above and a grant on the person comes before the groups, so a group Deny is never a blocklist and a Deny by name is the one that holds.

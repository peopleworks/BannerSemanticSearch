---
slug: L4_like_ban_trap
track: L
track_name: "Argos security, measured"
title: "Two Traps in One LIKE: 'BAN_%' and the Module by Its First Letter"
title_es: "Dos trampas en un LIKE: 'BAN_%' y el módulo por su primera letra"
difficulty: 2
tags: [banner, security, guruobj, gurucls, guraobj, gtvsysi, like, wildcard, access-review]
related: [L2_guracls_is_history, L3_inb_active_to_switch, L1_who_can_run_sql, A2_table_names]
hook_en: "Two shortcuts appear in nearly every homemade Banner access report. One decides who is a class with LIKE 'BAN_%'; the other decides which module a form belongs to by its first letter. The first quietly drops the most powerful accounts in the database from the list of direct grants. The second leaves out forms that belong to the module under review."
hook_es: "Dos atajos aparecen en casi todo reporte casero de accesos de Banner. Uno decide quién es una clase con LIKE 'BAN_%'; el otro decide a qué módulo pertenece un formulario por su primera letra. El primero saca en silencio de la lista de permisos directos a las cuentas más poderosas de la base de datos. El segundo deja fuera formularios que sí pertenecen al módulo que se revisa."
takeaway_en: "In SQL LIKE the underscore is a wildcard, so escape it ('BAN\\_%' ESCAPE '\\') or better ask GUVUACC how a grant was earned, and scope by GURAOBJ_SYSI_CODE instead of the first letter, because both shortcuts fail silently and in the worst places."
takeaway_es: "En un LIKE de SQL el guion bajo es comodín: escápalo ('BAN\\_%' ESCAPE '\\') o, mejor, pregúntale a GUVUACC cómo se ganó el permiso, y delimita por GURAOBJ_SYSI_CODE en vez de la primera letra, porque los dos atajos fallan en silencio y en los peores lugares."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "A sorting rule written for one kind of envelope quietly catches another."
    scene: >-
      A mailroom table in soft morning light. A row of pigeonhole slots on the
      wall behind it. On the table, a neat stack of plain envelopes being sorted
      into two trays; one tray holds envelopes with a small coral stamp, and,
      mixed among them, two heavier envelopes sealed with dark navy wax that
      clearly do not belong there. An amber sticky note marks the tray. Labels
      and addresses are abstract marks, not readable words. No people, no
      logos. Painterly, warm cream tones, deep navy shadows, one coral accent,
      one amber accent.
  - id: like
    kind: svg
    beat: "what it really is"
    builder: l4_like
    caption: "What 'BAN_%' really matches, with and without the escape, and where a module's forms really come from."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Banner access reports are often built from two shortcuts that everybody copies. The first separates classes from people: Banner's delivered class codes start with `BAN_`, so `WHERE userid LIKE 'BAN_%'` must mean "this grantee is a class". The second decides scope: Financial Aid forms start with `R`, Student forms with `S`, so the first letter of the object tells you the module.

Both shortcuts work on the examples people test them with. Both fail on a live instance, silently, and the first one fails in the worst possible place.

## The everyday analogy

A mailroom sorts envelopes with a simple rule: anything that starts with "Payroll" goes to the payroll tray. One day the rule meets "Payroll-Bank-Transfers", a sealed envelope from the bank, and drops it in the same tray as the pay stubs.

{{figure:hero}}

The rule was not wrong for the envelopes it was written for. It was just broader than the people who wrote it thought, and nobody looks inside a tray that seems to be working.

## What it really is

**The underscore is a wildcard.** In SQL `LIKE`, `%` means "any number of characters" and `_` means "exactly one character, any character". So `LIKE 'BAN_%'` does not mean "starts with `BAN_`". It means "starts with `BAN`, then any one character, then anything". Every delivered class code matches it. So do the Oracle schema accounts whose names start with `BAN` and a letter: `BANINST1`, `BANJOBS`, `BANSECR` and their neighbors, which on a live instance are some of the most privileged principals in the database.

The usual report pattern then splits grants in two:

```sql
-- class branch: grants held by classes
... WHERE guruobj_userid LIKE 'BAN_%'
UNION ALL
-- direct branch: grants held by people
... WHERE guruobj_userid NOT LIKE 'BAN_%'
```

The schema accounts match the first condition, so they never appear among direct grants. No error is raised; the list of people with direct access simply comes back short, and short exactly where an auditor would look first. In the instance we measured, a handful of the accounts that matched `'BAN_%'` were these schema accounts, not classes.

{{figure:like}}

**The first letter is a guess.** Banner already records which system each object belongs to: `GURAOBJ_SYSI_CODE`, named in `GTVSYSI`. A typical instance has `S` Student, `R` Financial Aid, `F` Finance, `H` Human Resources, `N` Position Control, `T` Accounts Receivable, `G` General, and others. Two kinds of objects defeat the letter rule. `M`, the Micro-Faids interface, is a Financial Aid packaging tool whose forms start with `M`. And many institutions add a local system code for their own custom forms, some of them student-facing, whose names start with whatever the institution chose. A Financial Aid review scoped to `R%` misses the first; a Student review scoped to `S%` misses the second.

## See it: the diagram

On the left, the names `'BAN_%'` matches: the delivered classes you meant and the schema accounts you did not. With the underscore escaped, only the classes remain. On the right, where a module's forms really come from: the system code on each object, including the codes the first-letter rule never sees.

## Show me the code

Both fixes, in one query: ask `GUVUACC` how each grant was earned instead of guessing from the name, and scope by the system code. Here, a Financial Aid review:

```sql
SELECT v.guvuacc_user              AS banner_user,
       v.guvuacc_object            AS banner_object,
       v.guvuacc_type              AS granted_via,     -- Class, Direct, Group Class, Group Direct
       v.guvuacc_class             AS through_class,
       v.guvuacc_group             AS through_group,
       o.guraobj_sysi_code         AS system_code,
       s.gtvsysi_desc              AS system_name
FROM   bansecr.guvuacc v
JOIN   bansecr.guraobj o ON o.guraobj_object = v.guvuacc_object
JOIN   general.gtvsysi s ON s.gtvsysi_code   = o.guraobj_sysi_code
WHERE  o.guraobj_sysi_code IN ('R', 'M')            -- Financial Aid, and its packaging interface
ORDER  BY 1, 2;
```

If you must keep a name test somewhere, escape the underscore: `LIKE 'BAN\_%' ESCAPE '\'`. And before scoping a review, list the system codes your instance actually uses with `SELECT guraobj_sysi_code, COUNT(*) FROM bansecr.guraobj GROUP BY guraobj_sysi_code`, then ask the requester which ones the review should cover.

## Where intuition fails

**"`BAN_` means classes."** In `LIKE`, it means `BAN` plus one more character. Any name that starts with `BAN` and has at least four characters matches. The accounts that match by accident are not random: they are the schemas that own Banner.

**"A short list of direct grants is good news."** It can be a list with the most powerful accounts filtered out of it. Count the direct grants with and without the escape at least once; if the numbers differ, the difference is the list you were missing.

**"Every Financial Aid form starts with R."** The packaging interface does not, and a local system code can hold forms of any module. The system code is in the data; the letter is a habit.

**"The view is slower, the tables are enough."** `GUVUACC` is what makes the group paths visible ([[L2_guracls_is_history]]). A report built on `GURUOBJ` and `GURUCLS` alone misses every grant that arrives through a security group.

**How we know.** Measured on one live Banner instance (read-only account, 2026): the schema accounts matched by `'BAN_%'`, the system codes in `GURAOBJ` including the packaging interface and a local code, and the four grant types in `GUVUACC`. SQL standard: `_` and `%` as `LIKE` wildcards. The correction in our own tools: the security reports in Banner Semantic Search now escape the underscore and scope by system code. To check on your own instance: run `SELECT DISTINCT guruobj_userid FROM bansecr.guruobj WHERE guruobj_userid LIKE 'BAN_%' MINUS SELECT DISTINCT guruobj_userid FROM bansecr.guruobj WHERE guruobj_userid LIKE 'BAN\_%' ESCAPE '\'`. Every row it returns is an account your old report treated as a class.

## The one-sentence takeaway

In SQL `LIKE` the underscore is a wildcard, so escape it (`'BAN\_%' ESCAPE '\'`) or better ask `GUVUACC` how a grant was earned, and scope by `GURAOBJ_SYSI_CODE` instead of the first letter, because both shortcuts fail silently and in the worst places.

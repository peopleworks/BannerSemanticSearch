---
slug: L5_least_privilege
track: L
track_name: "Argos security, measured"
title: "Least Privilege in Argos, in Practice: One Group per Target, and the Peer Norm"
title_es: "Mínimo privilegio en Argos, en la práctica: un grupo por objetivo y la norma de los pares"
difficulty: 3
tags: [argos, security, permissions, least-privilege, groups, maps, access-request, peer-norm]
related: [K6_access_algorithm, L1_who_can_run_sql, K5_what_travels, L7_manual_vs_runs]
hook_en: "A dean asks for two scheduling reports. The tidy answer is the one existing group that gives both and the fewest other things. Our access tool found that group, and it was the right group for the wrong person: a small group made for the office's administrative specialists, with a class roster attached. The answer we gave was two groups, one per report, each the way the dean's peers already get it."
hook_es: "Quien dirige un decanato pide dos reportes de programación de clases. La respuesta prolija es el único grupo existente que da los dos y la menor cantidad de cosas extra. Nuestra herramienta de acceso encontró ese grupo, y era el grupo correcto para la persona equivocada: un grupo pequeño hecho para los especialistas administrativos de la oficina, con una lista de clase incluida. La respuesta que dimos fue dos grupos, uno por reporte, cada uno el camino por el que ya los reciben sus pares."
takeaway_en: "Least privilege in Argos is decided one DataBlock at a time: the group that nearly everyone who already runs it belongs to, else the group with the fewest extras, and a grant by name only when every group brings data the person should not see; judge the extras by their kind, not their count, and write View on the folders and Execute on the DataBlock."
takeaway_es: "En Argos, el mínimo privilegio se decide un DataBlock a la vez: el grupo al que pertenecen casi todos los que ya lo corren, si no el grupo con menos extras, y un permiso por nombre solo cuando todos los grupos traen datos que la persona no debe ver; los extras se juzgan por su tipo, no por su número, y se escribe View en las carpetas y Execute en el DataBlock."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The front desk of an office floor: the badge nearly everyone wears, one set out for the newcomer, and the assistants' key ring that opens every door."
    scene: >-
      The front desk at the entrance of an office floor, seen at a slight
      angle in soft morning light. On the wooden counter, a shallow tray holds
      a neat row of identical navy lanyards with blank cards, the badge nearly
      everyone on the floor wears. One of them has been lifted out and laid on
      the counter in front of the tray, with a small coral tag clipped to it,
      ready for a newcomer. At the far end of the counter lies a heavy ring
      crowded with keys of every size, tied with an amber tag. Behind the
      desk, a corridor of closed office doors recedes into soft navy shadow;
      one door near the end stands ajar with warm light. No people, no
      readable text, no numbers, no logos. Painterly, warm cream tones, deep
      navy shadows, one coral accent, one amber accent.
  - id: plan
    kind: svg
    beat: "see it: the diagram"
    builder: l5_plan
    caption: "The same request answered two ways by the engine: the group with the fewest extras of the three that give both DataBlocks, and one group per DataBlock. Fewer extras on the left, the wrong kind of extras."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

A dean asks for two scheduling reports. Which group should the dean join?

The tidy answer is the existing group that gives both reports and the fewest other things. It is easy to state and easy to compute, and it is what the first version of our Argos Access Helper looked for. On that request it found a small group made for the office's administrative specialists: both reports, a few more DataBlocks, one of them a class roster. By the count, it was the narrowest grant on the table. For a dean, it was the wrong kind of answer: it would have put the dean in a group that exists for someone else's job, with student rosters nobody had asked for.

What settled it was a different question, asked once per report: how do the people who already run this report get it? Nearly all the people who could run one of the reports belonged to one broad group, and the dean was one of a handful of active users outside it. The other came through a small group that brought nothing else. Two groups, one per report, each the normal way in. This article turns that into a rule you can apply to any access request, runs it on a small invented installation, and marks what is measured, what we observed once, and what is our own choice.

## The everyday analogy

A new head of department arrives on an office floor and needs two doors: the shared workroom and the exam office. The front desk could hand over the office assistants' key ring. It opens both doors, so it looks like the efficient answer. It also opens the supply cage and the cabinet where the student files are kept.

{{figure:hero}}

A better desk asks a different question, door by door: how do the people who already use this door get in? For the workroom, nearly everyone on the floor wears the standard floor badge, and the newcomer is one of the few without one. For the exam office, the three people who plan exams carry a small key that opens that door and nothing else. The newcomer gets the badge and the small key: each one the ordinary way in, and nothing the job does not need. And if every key to some door also opened the files cabinet, the desk would program that one door onto the newcomer's own badge and write it down, because it is an exception.

The doors are DataBlocks. The key ring, the badge and the small key are groups. "How do the people who already use this door get in" is the peer norm. A door programmed onto one badge is a grant by name.

## What it really is

**Least privilege** is an old rule of security design: every user should work with the smallest set of privileges the job needs. Saltzer and Schroeder named it in 1975, and NIST SP 800-53 lists it as control AC-6. The rule says what to aim for. It does not say how to choose among the groups an Argos installation already has. The rest of this section is how we choose.

In Argos, what a person can run is the sum of their groups and of any grant made to them by name, resolved folder by folder with the rules of [[K6_access_algorithm]]. To give someone a DataBlock there are three moves:

1. **Add the person to an existing group.** No folder or DataBlock changes, so nobody else gains anything. The person gets everything the group gets, today and later.
2. **Grant the DataBlock to a group the person is already in.** Everyone in that group gains it too.
3. **Grant it to the person by name.** Nobody else gains, but it is one more exception: it lives on the object, a review of groups does not show it, and replacing the DataBlock from an export made before the grant removes it ([[K5_what_travels]]).

Move 1 is usually the right one, and the question is which group. For every group the person is not in, the engine computes, with the K6 rules: whether joining it would let the person run the target; the **extras**, every other DataBlock the person would gain; and the **holders**, how many of the active, non-administrator people who can run the target today are members of that group. Holders divided by everyone who can run it is the **peer norm**: the share of the people who already run the DataBlock who belong to this group.

Then the rule, **one group per target**:

- If one group's members are at least 90% of the people who can run the target, and there are at least 10 of those people, that group is **the standard** way in. Take it, even when another group brings fewer extras.
- Otherwise take the group with the **fewest extras**. Ties go to the group more of the runners belong to, then to the smaller group, then to the name.
- When no group gives the target, there is nothing to choose: grant by name, or create a group if more people will need the same thing.

Then check the plan as a whole: every target covered, the path browsable, every report of each target runnable (a report can carry its own Deny), and every extra listed by name, with the ones that look sensitive flagged. If the extras include data the person should not see, move 3 is the answer. And when a grant has to be written at all, write View on the folders of the path and Execute on the DataBlock itself, never Execute on a folder: Execute on a folder reaches every DataBlock below it, and by the same rules the ones added there later ([[K6_access_algorithm]]).

The 90% and the 10 are our choices, not measurements. Below 90%, a group is a common way in, not the way in. Below 10 people, "everyone who runs it is in this group" is often chance: two people who share a group say little about the group.

## See it: the diagram

The diagram replays the dean's request on a small invented installation: an `Academics` folder with `Scheduling` and `Grades` below it, a `Finance` folder with `Payroll`, fifteen DataBlocks, ten groups and twenty-four invented people. The person, `rpike`, is in `Everyone` and `Deans` and asks for `Section Seats by Term` and `Exam Schedule by Term`. Every number in it is printed by the engine.

{{figure:plan}}

On the left is the group with the fewest extras of the three that give both: `Scheduling-Office`, three members, three extras, one of them `Course Roster`. On the right is one group per target: `Academic-Staff` for `Section Seats by Term`, because 18 of the 19 people who can run it are members, and `Exam-Planners` for `Exam Schedule by Term`, where no group is the norm and `Exam-Planners` brings nothing else. The plan brings four extras against three. They are the four DataBlocks every member of `Academic-Staff` already runs, and none of them is a roster.

## Show me the code

The choice is one small function in the engine of the Argos Access Helper, the same file that runs in the browser and under Node. Trimmed, with comments added:

```javascript
const BASELINE_SHARE = 0.9;  // a group holding this share of the people who can run it is the standard way in
const MIN_RUNNERS = 10;      // below this, "most of them are in group X" is chance, not a standard

function pick(cands) {       // cands: every group the person is not in that would give the target
  const base = cands.filter((c) => c.runners >= MIN_RUNNERS && c.holders / c.runners >= BASELINE_SHARE);
  if (base.length) {         // the standard group: the most holders, then the fewest extras
    let best = base[0];
    for (const c of base) if (cmp([c.holders, -c.extra.size], [best.holders, -best.extra.size]) > 0) best = c;
    return [best, "standard"];
  }
  const key = (c) => [c.extra.size, -c.holders, c.members, c.name];  // fewest extras, then more holders,
  let best = cands[0];                                               // then fewer members, then the name
  for (const c of cands) if (cmp(key(c), key(best)) < 0) best = c;
  return [best, "fewest extras"];
}
```

`plan` calls it once per target. The runner for this article prints the plan, then the alternatives for comparison: one existing group that gives every target, the one with the fewest extras first (option 1), a grant to one of the person's own groups (option 2), and a simulated grant by name (option 3, `planByName`: View and Execute on the DataBlock, View on each folder that still hides the path, and nothing kept). Here is the dean's request, trimmed:

```text
=== 1. Two scheduling DataBlocks for a dean
rpike in groups: Everyone, Deans; runs today: Program Completers

PLAN - one group per target (standard = holds >= 90% of the >= 10 active people who can run it; else fewest extras):
  Exam Schedule by Term  (11 active people can run it today)
    -> Exam-Planners: fewest extras; members=3, holds 3 of 11 (27%), other DataBlocks=0
       Scheduling-Office        members=3  holds 3  other DataBlocks=4  [Section Seats by Term, Cross-Listed Sections, Course Roster, Room Use by Term]
  Section Seats by Term  (19 active people can run it today)
    -> Academic-Staff: standard; members=18, holds 18 of 19 (95%), other DataBlocks=4
       Scheduling-Office        members=3  holds 3  other DataBlocks=4  [Exam Schedule by Term, Cross-Listed Sections, Course Roster, Room Use by Term]
  plan: add to Exam-Planners + Academic-Staff; covers every target: true; path browsable: true; other DataBlocks gained: 4

OPTION 1 - one existing group for every target (fewest extras; for comparison):
  Scheduling-Office        members=3  extra DataBlocks=3  path browsable=true
      + Course Roster  <- sensitive
      + Cross-Listed Sections
      + Room Use by Term
  (3 groups would work)

OPTION 2 - grant to one of the person's own groups (everyone in it gains):
  Deans                    members=3  others who would gain=2
  Everyone                 members=24  others who would gain=12
```

Two details are worth reading slowly. Per target, `Scheduling-Office` shows four extras, because the other requested DataBlock counts as an extra there; the single-group comparison counts three, because both targets are wanted. And for `Section Seats by Term` both rules land on `Academic-Staff`: it is the standard, and it would also win the tie at four extras, because more of the runners belong to it. The standard rule would pick it even against a group with fewer extras; only the standard groups are compared.

The second request is one DataBlock for an administrative specialist (lists of extras cut to `[...]`):

```text
=== 2. One grade DataBlock for an administrative specialist
jkeller in groups: Everyone, Academic-Staff; runs today: Course Catalog Summary, Term Calendar, Enrollment by Program, Section Seats by Term, Room Use by Term
  Grade Distribution  (9 active people can run it today)
    -> Grade-Review: fewest extras; members=4, holds 4 of 9 (44%), other DataBlocks=1
       Registrar-Staff          members=3  holds 3  other DataBlocks=5  [...]
       Institutional-Research   members=2  holds 2  other DataBlocks=7  [...]
  plan: add to Grade-Review; covers every target: true; path browsable: true; other DataBlocks gained: 1
      + Grade Distribution by Instructor  <- sensitive
```

This is the shape of the first real request the helper answered: an administrative specialist needed one grade-analysis report. Only a few existing groups would give it. One was a small group built around that folder, bringing the report's sibling DataBlocks and one more; the other two brought well over a hundred DataBlocks each. The helper picked the small group. The administrator handling the request had already found a group by hand and asked for an independent answer without saying which one: it was the same group.

The third request shows when no group is the answer:

```text
=== 3. One payroll DataBlock for a budget analyst
pwells in groups: Everyone, Finance-Staff; runs today: Budget Summary, Ledger Detail
  Pay Deductions  (2 active people can run it today)
    -> Payroll-Office: fewest extras; members=2, holds 2 of 2 (100%), other DataBlocks=1
  plan: add to Payroll-Office; covers every target: true; path browsable: true; other DataBlocks gained: 1
      + Payroll Register  <- sensitive

OPTION 3 - by name (engine.planByName, simulated, nothing kept):
  Pay Deductions: View + Execute on the DataBlock; View only on folders: Live.Finance.Payroll; runs: true; browsable: true; other DataBlocks gained: 0
```

The only group that gives `Pay Deductions` also gives `Payroll Register`, a list of salaries. By name, it is View on the `Payroll` folder and View and Execute on the one DataBlock, with nothing else gained. The folder View works even though `Everyone` holds `Full=D` on `Payroll`, because a grant on the person comes before the groups at the same level ([[K6_access_algorithm]]).

## Where intuition fails

**"The fewest extras is the least privilege."** Count is not kind. In the dean's request the single group brought three extras, one of them a class roster; the plan brought four, all of them what the dean's peers already ran. In the real case the gap was much wider: the broad group brought a large standard package that almost every active user already had, and the small group brought fewer DataBlocks, student rosters among them. Least privilege is about what the person can see that the job does not need, not about how many lines the list has.

**"The smallest group is the safest."** Joining a group means joining its future: whatever is granted to that group next year, the person gets too. A small group made for one office grows with that office's work; a group nearly everyone is in grows with what nearly everyone already has.

**"Everyone who runs it is in that group, so that group is the standard."** In the third request, `Payroll-Office` holds 100% of the people who can run `Pay Deductions`, and the engine still does not call it standard: there are two of them. A share of a handful of people is an accident as often as it is a rule.

**"The sensitive flag will catch the risky extras."** The flag is a match on names (roster, grade, salary, payroll and the like). A DataBlock whose name says nothing about addresses can return them. Before recommending a group, read the SQL of every extra it adds, not only the flagged ones.

**"By name is the narrowest, so always grant by name."** It is the narrowest today and the most fragile later. A review of groups does not show it. When someone later asks for "the same access as this colleague" and the colleague's groups are copied, it is left behind. And replacing the DataBlock from an export made before the grant removes it ([[K5_what_travels]]). Use it when every group brings what the person should not see, and record why.

**"View and Execute on the folder is the same thing, faster."** It is not: Execute on a folder reaches every DataBlock below it ([[K6_access_algorithm]]). Write View on the folders of the path and Execute on the DataBlock. After applying, compare the full list of what the person can run before and after, not only "target reachable": a folder grant written with Execute shows up in that comparison as DataBlocks nobody asked for.

**"The tool decides."** It ranks groups by numbers. It cannot tell a dean from an assistant, or say whether the person's job matches the other members of the group. Confirm that before you apply anything.

**Check it yourself.** Run the query of [[L1_who_can_run_sql]] on your MAPS Data Warehouse with `u.Id` added to its output, and keep the rows of one DataBlock that people often ask for. Join those rows to `User_Group` on that id, and `User_Group` to `SysGroup`, and count, per group, how many of those people belong to it. If one group holds nearly all of them, that group is the standard way in, and the next request for that DataBlock already has its answer. If the people who can run it are spread across many small groups, there is no standard yet, and the next request is a good moment to decide one.

**How we know.** Documented: least privilege as a design principle (Saltzer and Schroeder, *The Protection of Information in Computer Systems*, 1975; NIST SP 800-53, control AC-6); the precedence of a grant on the person over group grants (Evisions, *MAPS Security Overview for Argos*, cited in [[K6_access_algorithm]]). Measured on one installation, Argos 6.13, on a copy of its MAPS Data Warehouse: the resolution model the helper uses explains 99.7% of the runs people made in a month ([[K6_access_algorithm]]); in the dean's case, nearly all the active, non-administrator people who could run one of the two reports belonged to one broad group. Observed, one case each: the blind match on the grade-analysis request; and the dean's request, where the single-group answer was the wrong kind and the one-group-per-target answer, applied and checked on the next copy, gave the dean both reports. Both cases are now tests the helper must keep passing: the first request must still pick the same group under the new rule, and it does. Inferred, not measured: that one group per target is the better default in general (it rests on these cases and on the reasoning above), and that joining a group means joining its future (it follows from the K6 model). Status of the method rules: the sensitive flag is a name match because that is how the helper is built; a grant by name lost when its DataBlock is replaced is observed ([[K5_what_travels]]); a grant by name left behind when a colleague's groups are copied follows from the model; a report carrying its own Deny is documented (Evisions describes report-level security that falls back to the DataBlock's when empty); Execute on a folder reaching the DataBlocks below it is measured, and reaching the ones added later is inferred ([[K6_access_algorithm]]). Our choices: the 90% share, the minimum of 10 people, and the order of the tie-breaks. Every engine answer quoted above comes from an invented model run through the engine; no person, group or DataBlock in it is real.

## The one-sentence takeaway

Least privilege in Argos is decided one DataBlock at a time: the group that nearly everyone who already runs it belongs to, else the group with the fewest extras, and a grant by name only when every group brings data the person should not see; judge the extras by their kind, not their count, and write View on the folders and Execute on the DataBlock.

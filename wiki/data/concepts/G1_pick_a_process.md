---
slug: G1_pick_a_process
track: G
track_name: "Building a college warehouse"
type: guide
order: 1
title: "Pick a Process — Why Position-Budget Is the First Star"
title_es: "Elige un proceso — por qué Position-Budget es la primera estrella"
difficulty: 1
tags: [warehouse, kimball, first-star, position-budget, prioritization]
related: [F0_what_a_college_reports, G2_declare_the_grain, F2_facts_dimensions, F3_star_schema]
hook_en: "The first star is the choice that decides whether the warehouse gets adopted or shelved. For our college, the evidence picks it for you."
hook_es: "La primera estrella es la decisión que define si el warehouse se adopta o se archiva. Para nuestra institución, la evidencia la elige por ti."
takeaway_en: "The first star is a choice grounded in evidence, not ambition; for our college that evidence picks Position-Budget."
takeaway_es: "La primera estrella se elige con evidencia, no con ambición; para nuestra institución esa evidencia escoge Position-Budget."
figures:
  - id: criteria
    kind: svg
    beat: "build it"
    builder: g1_criteria
    caption: "Kimball's four criteria for the first star, scored against three candidates from our college's reality."
  - id: scope
    kind: svg
    beat: "build it"
    builder: g1_scope
    caption: "The Position-Budget star's boundary — what is IN scope for the first delivery, what is explicitly OUT."
status: drafted
author: "Pedro Hernández"
created: 2026-05-24
---

## Goal

By the end of this step you will have a **one-page brief** that names:

- the **business process** the first star will model,
- the **audience** that will use the reports it powers, and
- the **list of existing Argos reports** it would replace on day one.

You will not have written a line of SQL. You will not have drawn a star
diagram. You will have picked the *thing*, and you will be able to defend
the pick.

For our college, the answer this guide arrives at is **Position-Budget** —
the monthly snapshot of every position, its assignment(s), and its
budgeted-versus-actual cost by organization and fund. If you skip ahead to
G2 already convinced, that is fine. If you do not yet see why
Position-Budget beats Registration here, read on — the call is contrarian
and the evidence is what carries it.

## Before you start

You should have:

- **Read [[F0_what_a_college_reports]].** That article is the
  evidence base for everything this step decides. The bar chart there is
  the punch list this step turns into a priority.
- **Skimmed Kimball's "Four-Step Dimensional Design Process"** (Kimball &
  Ross, *The Data Warehouse Toolkit*, 2nd ed., ch. 2). The four steps are:
  pick a process, declare the grain, pick the dimensions, pick the facts.
  This guide is step 1; the next four steps of Track G are step 2 through
  step 4.
- **Two clean afternoons.** This is a brief, not a build. Resist the urge
  to open SQL Developer.

You do *not* need to know the warehouse tools you will eventually use
(Windmill, the load target, the BI layer). All of that lives downstream of
the choice you make in this step.

## Build it

Kimball gives four criteria for choosing the first process. Apply them to
the three obvious candidates for our college:

1. **Most pain.** Which process is currently served by the largest pile of
   brittle, repetitive Argos reports? Whichever it is, replacing it
   produces the most visible win.
2. **Most data.** Which process has the richest underlying data — many
   dimensions, many measures, real history — so the star is non-trivial
   and the audience cannot get the same answer from a single source table?
3. **Clearest grain.** Which process has a single, indisputable atomic
   row? A muddy grain in star #1 poisons everything downstream.
4. **Highest political will.** Which process has an executive sponsor who
   will defend the warehouse when the first quarterly close gets messy?

{{figure:criteria}}

F0 already showed that no domain has overwhelming raw frequency at
our college — the catalog is spread across five buckets, none dominant. So
"most pain" alone does not pick the first star. The decision has to weigh
all four criteria together, and lean hardest on the two that gate first
delivery: grain and political will. Apply them to the three obvious
candidates:

- **Registration** is Kimball's textbook first star and almost every
  university BI deck starts there. At our college it has real Argos load —
  `SFRSTCR` is the third-most-touched table in the catalog (74 reports) —
  and the grain is famously clean (one student × one section × one term).
  But it scores lower than Position-Budget on **political will**: the CFO
  is pushing for budget visibility; no comparable champion is pushing for
  a registration warehouse first. Star #2 or #3, not star #1.
- **HR / Payroll detail** scores **highest on pain** (146 reports — the
  largest single named domain in the catalog) but the *grain* is muddy. A
  single payroll run produces earnings, deductions, taxes, benefits,
  leave, retro adjustments — each at a different grain. Modeled correctly
  it is two or three stars. Modeled hastily it is a swamp. Save it for
  after Position-Budget proves the engine.
- **Position-Budget** scores well on **three of the four**, including the
  two that gate a successful first delivery: grain and political will.
  Pain: smaller than HR or Registration in raw count (44 reports directly
  today), but recurring — every department head re-asks "what does this
  cost?" monthly, and that question is currently answered by stitching
  together five Argos reports. Data: positions, jobs, organizations,
  funds, accounts, calendar — five clean dimensions and one obvious
  additive measure (dollars). Grain: a position-month-fund row,
  unambiguous and atomic. Political will: the CFO and the budget office
  want this *yesterday*, with ongoing pressure from the board to produce
  it. And the institution's **strategic plan** formally
  commits to data-informed decision-making — a written sponsor for any
  data initiative that delivers, and a defensible argument for a CFO
  who needs to justify the spend internally.

The choice is **Position-Budget** — not because it dominates the
catalog, but because it is the most *deliverable* first star: clean
grain, defined scope, and a sponsor who will defend the bet.

{{figure:scope}}

The brief, then, has three lines:

- **Process:** the monthly snapshot of every active position, its current
  assignment(s), and its budgeted-versus-actual cost — by organization, by
  fund, by account.
- **Audience:** Budget Office, CFO, deans, department chairs, HR Business
  Partners.
- **Replaces (day one):** the Argos reports built on `NBBPOSN`,
  `NBRJOBS`, `FTVORGN`, `GOVSDAV`, plus their PWVEMPL/PEBEMPL joins. The
  exact list comes out of `argos_catalog.json` — open it, filter
  `table_frequency` to those tables, take the union of report names. That
  list is your day-one win-condition.

```text
# from src/argos_ingest.py output - the day-one replace-list query
import json
cat = json.load(open("data/argos_catalog.json"))
seeds = {"nbbposn", "nbrjobs", "ftvorgn", "govsdav"}
hits = set()
for row in cat["table_frequency"]:
    if row["table"] in seeds:
        hits.update(row["reports"])
print(len(hits), "Argos reports this star would replace")
```

Save that list in the brief. It is the only number that matters when the
warehouse gets to its first quarterly review.

## Verify against Banner

There is nothing to verify *technically* in this step — you have written
no code. The verification here is **sociological**: walk the one-page
brief past the people whose reports it claims to replace.

Concretely:

1. **The Budget Office.** Show them the replace-list. Ask: "Is there a
   report on this list whose loss would hurt? Is there a report *missing*
   that should be on it?" Their answers tighten the scope.
2. **The CFO sponsor.** Confirm the executive sponsor with one sentence:
   "We are starting the warehouse with a Position-Budget star. The first
   reports it produces will land at the end of fiscal Q3. Are you good
   with that?" Get the nod (or the redirect) before G2.
3. **HR.** Position is *not* Person. Tell HR you are not building their
   payroll detail in star #1 — that comes later. Avoid the assumption
   that "data warehouse = my report next week."

If any of the three blocks, **stop and redo this step**. A first star
without a defended audience is a wasted star.

## Watch out

Three traps:

1. **"More tables = bigger star."** No. The first star is the *smallest*
   sufficient slice that can stand on its own. Resist scope creep. If a
   table is not in `{NBBPOSN, NBRJOBS, FTVORGN, GOVSDAV, PWVEMPL,
   PEBEMPL, FUND/ACCT lookup, calendar}`, it does *not* belong in star
   #1. It can join in star #2 or star #3.
2. **Position is not Job is not Employee.** Banner is precise here: a
   `NBBPOSN` row is a slot ("Director of IT, position 100123"), a
   `NBRJOBS` row is an assignment ("Pedro is in position 100123 from
   2024-01-15"), and a `PWVEMPL` row is the person who fills it. The
   star you build needs all three, but they are *three* dimensions or
   roles, not one. Confusing them is the most common mistake on this
   path; the [[A1_pidm]] and [[B3_effective_max]] articles will sort it
   out when you get to G4.
3. **"While we're at it, let's also..."** The voice that wants to add
   one more thing to the brief is the same voice that ships nothing.
   Write the brief, get the three sign-offs, declare step 1 done. The
   urge to add belongs in a backlog of future stars (see
   [[G8_second_star]] for where).

## The one-sentence takeaway

The first star is a choice grounded in evidence, not ambition; for
our college that evidence picks Position-Budget.

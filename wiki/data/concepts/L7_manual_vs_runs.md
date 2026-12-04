---
slug: L7_manual_vs_runs
track: L
track_name: "Argos security, measured"
title: "What the Manual Says, and What a Month of Runs Shows"
title_es: "Lo que dice el manual, y lo que muestra un mes de corridas"
difficulty: 3
tags: [argos, security, maps, documentation, audit, evidence, api]
related: [K6_access_algorithm, L1_who_can_run_sql, L6_audit_as_evidence, K7_running_from_outside, K5_what_travels]
hook_en: "Evisions documents how Argos permissions work in a few careful paragraphs. A month of real report runs is a second witness. Put them side by side and they agree on the big rules, the runs fill in what the manual leaves unsaid, the manual covers what the runs never tested, and one finding belongs to neither: a third of the runs were made under one stored service identity, all on reports opened to the API, and nearly a third of those ran with no grant to that identity, not even on the report itself."
hook_es: "Evisions documenta cómo funcionan los permisos de Argos en unos pocos párrafos cuidadosos. Un mes de corridas reales es un segundo testigo. Puestos lado a lado coinciden en las reglas grandes, las corridas completan lo que el manual no dice, el manual cubre lo que las corridas nunca probaron, y un hallazgo no es de ninguno: un tercio de las corridas se hizo bajo una sola identidad de servicio guardada, todas en reportes abiertos a la API, y casi un tercio de esas corrió sin ningún permiso para esa identidad, ni siquiera en el propio reporte."
takeaway_en: "Read the manual and the audit together: where they agree you can rely on the rule, where only the runs speak you have measured behaviour the manual leaves unsaid, where only the manual speaks you have a rule your data never tested, and API-enabled reports need a review of their own."
takeaway_es: "Lee el manual y la auditoría juntos: donde coinciden puedes confiar en la regla, donde solo hablan las corridas tienes un comportamiento medido que el manual no dice, donde solo habla el manual tienes una regla que tus datos nunca probaron, y los reportes con API habilitada necesitan su propia revisión."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The printed timetable and the station log: two witnesses to the same trains."
    scene: >-
      A small railway station office in warm morning light. On the desk, a
      printed train timetable pinned open and, beside it, a thick logbook with
      handwritten rows (both drawn as abstract marks, no readable words). A coral
      pencil lies across the logbook, marking a row. Through the window, a
      platform and a train waiting. On the wall, a clock and a small amber
      lamp. No people, no readable text, no logos. Painterly, warm cream tones,
      deep navy shadows, one coral accent, one amber accent.
  - id: matrix
    kind: svg
    beat: "what it really is"
    builder: l7_matrix
    caption: "Documented or not, measured or not: what each square holds, and how much you can rely on it."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Evisions documents how Argos permissions work, briefly and carefully, in its *MAPS Security Overview for Argos* and in the table guide *Reporting Against MAPS and Argos Databases*. We had built our own model from the other direction: we replayed a month of real report runs against the grants in the MAPS Data Warehouse and kept the rules that explained them ([[K6_access_algorithm]]).

So there are two witnesses to the same behaviour, and they were made independently. This article puts them side by side, rule by rule. They agree on the big rules. The runs fill in what the manual leaves unsaid. The manual covers what a month of runs at one college never tested. And one finding belongs to neither: about a third of the month's runs were made under one stored service identity, all on reports opened to the API, and nearly a third of those ran with no grant to that identity, not even on the report itself. Object security does not describe that door.

## The everyday analogy

A railway station has a printed timetable and a station log. The timetable says which trains run, when, and from which platform. The log records which trains actually left, and when.

{{figure:hero}}

When both say the 8:15 left from platform 2, you can rely on it. When the log shows a train the timetable never mentions, you have learned something the timetable leaves out. When the timetable lists a Sunday train and the log covers only weekdays, the log can neither confirm nor deny it. And when the log is full of a service train that never appears in the timetable at all, you have found a second schedule running beside the first.

## What it really is

The manual is the timetable; the audit is the log. Rule by rule:

| Rule | What Evisions documents | What the runs show | Status |
|---|---|---|---|
| Groups accumulate | "accumulated positive permissions": any one group's permission is enough | Nearly 400 runs, by 29 people, went through a level where one group allowed Execute and another denied it; every one of them ran | Documented and measured |
| Objects inherit from the parent | Objects "inherit the permissions of their parent" | A deeper grant replaces what came from above, in either direction: an Allow on a DataBlock overrides a Deny on its folder, and the other way round | Documented; the "either direction" part is measured only |
| A grant on the person comes first | A permission set directly on a user takes precedence over group permissions; a direct Deny always does | A by-name Allow beat a group Deny, confirmed live; the copy held no by-name Deny that met a group Allow | Documented; Allow half measured |
| Full Control | Grants all lower-level permissions; inherited, so it may have "unintended consequences" | `Full` set to Deny denies every privilege at that level; a model where it did not would grant access nobody designed | Documented and measured |
| Execute on a folder | Objects in the folder inherit it | It reaches every DataBlock below, subfolders included | Documented and measured |
| View / List Children | Lets a user see the object's children; the manual advises making sure the user can see the object before granting Execute | People ran DataBlocks whose folder they could not list, through shortcuts: View decides what you see, not what you can run | Documented; the limit is measured |
| Modify | Also allows the user to execute the object | No grant in the copy set Modify without Execute or Full, so the runs cannot test it | Documented only |
| Change Permissions | Functionally the same as Full Control, since the holder can grant themselves the rest | Not testable from runs | Documented only |
| A report left empty | An empty report setting defaults to the parent DataBlock's | Consistent with the model: the report is one more level that says nothing | Documented; consistent |
| Administrators | Administrator roles carry product-level privileges | Administrators' runs need no grant; we leave them out of every replay | Documented; observed |

{{figure:matrix}}

**The square neither witness covers.** The runs held a second population: local MAPS accounts, which have no directory logon and appear in the audit under their name. In the month we measured, one such service identity made about one run in three, every one of them on a report with API access enabled. Its grants explain about two thirds of those runs, counting the grants on the reports themselves. The rest, nearly a third, ran with no grant to that identity at any level, and most of those reports ran that way in the last two days of the window, when the grants were already the ones in the copy: this is not drift. For people the picture is different: the grants explain 99.7% of their runs, and most of the rest ran before a DataBlock was replaced ([[K5_what_travels]]).

The guide documents why an API run is different: an API-enabled report stores the user it runs as, with its own credentials, and a schedule stores the user it executes as. What it does not say, and what we did not measure, is how those runs are authorized. The runs only show that object security does not describe who can trigger them.

## See it: the diagram

Two questions, four squares. Documented and measured: rely on it. Measured but not documented: rely on it at the version you measured, and re-measure after an upgrade. Documented but not measurable in your data: follow the manual, and know that nothing in your own estate has confirmed it. Neither: write it down as an open question, which is where API-enabled reports sit today.

## Show me the code

The replay, in a few lines over a copy of the MAPS Data Warehouse and the query from [[L1_who_can_run_sql]]. It counts people and local service identities apart, because they are different populations:

```python
import sqlite3
import sys

# Replay a month of runs against the model: every audited run is someone who had Execute at that moment, or a door
# the grants do not describe. People and local service identities are counted apart.
db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)        # a copy of the MAPS Data Warehouse
who_can_run = open(sys.argv[2], encoding="utf-8").read()           # the query from "Who can run what"

answers = db.execute(who_can_run).fetchall()                        # (logon, name, datablock path, how)
can = {(logon, path) for logon, _, path, how in answers if how == "by grants"}
admins = {logon for logon, _, _, how in answers if how == "administrator"}
people = {logon for (logon,) in db.execute("SELECT Logon FROM SysUser WHERE Logon <> ''")}

rows = db.execute("""
    SELECT a.ActivityDate, a.Application, a.UserName, a.Text, d.Path, COALESCE(r.UniqueId, '') <> ''
    FROM Audit a
    JOIN Report r    ON r.Path = a.Text
    JOIN DataBlock d ON d.Id = r.DataBlock_Id
    WHERE a.Action = 'Report.Execute'
    ORDER BY a.UserName, a.Text, a.ActivityDate
""").fetchall()

tally, prev = {}, None
for row in rows:
    when, app, user, report, path, api = row
    # a run from the web writes two rows: ArgosWeb, then ArgosRepRun a second or two later; count it once
    twin = (prev and prev[2] == user and prev[3] == report and prev[1] == "ArgosWeb" and app == "ArgosRepRun"
            and (when - prev[0]) * 86400 <= 5)
    prev = row
    if twin or user in admins:
        continue
    who = "people" if user in people else "local accounts"
    t = tally.setdefault(who, [0, 0, 0])
    t[0] += 1
    t[1] += (user, path) in can
    t[2] += api
for who, (n, ok, api) in tally.items():
    print(f"{who:15} {n:6} runs, the grants explain {ok / n:6.1%}, on API-enabled reports {api / n:6.1%}")
```

On the copy we measured it prints two lines: people, 99.7% explained, 12% of their runs on API-enabled reports; local accounts, 66% explained, every run on an API-enabled report. The query reads folders and DataBlocks only; reading the reports' own grants too, as our engine does, moves the local-account line to 69% and leaves the people line where it is.

## Where intuition fails

**"The manual is the specification."** It is the vendor's description, and it is right on every rule we could test. But it is short: it does not say that a deeper grant overrides in both directions, or that View has nothing to do with running. Those come from measurement.

**"The audit proves everything."** It proves what happened in the window it keeps, at your installation, for the grants you have. A rule nobody exercised, like a Deny by name meeting a group Allow, leaves no trace in it. For those, the manual is all you have.

**"Advice is enforcement."** "Make sure the user can see the object" is advice for usability. Argos does not refuse a run because a folder above is hidden.

**"Object security tells you who can run a report."** For people, almost exactly. For an API-enabled report, it does not tell you who can trigger it: the report runs under its stored identity, and nearly a third of those runs in our month were not allowed by any grant to that identity, not even on the report. Review API-enabled reports as a door of their own: who holds the URL, which identity it runs as, and what that identity could read.

**"One row is one run."** Not for a run started in the web viewer: it writes two rows, one from the web application and one from the report runner a second or two later. Count rows and the people's runs come out twice as many as they were, while API runs, which write one row, look like a fifth of the activity instead of a third. Merge the pair (same user, same report, a few seconds apart) before you count, as the replay does.

**"The audit names people."** It names whoever ran the report. Local accounts appear under their name, not a logon, so a join on logon alone drops them: in our month, one run in three. Join with `COALESCE(Logon, Name)`, and count service identities apart before calling a report used ([[L6_audit_as_evidence]]).

**How we know.** Documented by Evisions: *MAPS Security Overview for Argos* (product version 6.12.1, object permissions page) and *Reporting Against MAPS and Argos Databases* (security tables, ReportApi, Schedule). Measured on one installation, Argos 6.13, with a copy of its MAPS Data Warehouse and one month of audit: the table above, the people versus local-account split, the API share. Observed there: a web run writes two audit rows. Confirmed live: a by-name Allow beating a group Deny. Not measured: by-name Deny against a group Allow, Modify without Execute, Change Permissions, and how API runs are authorized. To check on your own installation: run the replay; if your people line is far below 99%, the difference is a rule worth finding, and if your local-account line is not 100% explained, you have API doors to review.

## The one-sentence takeaway

Read the manual and the audit together: where they agree you can rely on the rule, where only the runs speak you have measured behaviour the manual leaves unsaid, where only the manual speaks you have a rule your data never tested, and API-enabled reports need a review of their own.

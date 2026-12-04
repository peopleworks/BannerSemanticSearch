---
slug: L6_audit_as_evidence
track: L
track_name: "Argos security, measured"
title: "The Audit Is Evidence: What a Month of Argos Runs Proves About Permissions"
title_es: "La auditoría es evidencia: lo que un mes de corridas de Argos prueba sobre los permisos"
difficulty: 3
tags: [argos, security, maps, audit, data-warehouse, sql, sqlite, api, usage, permissions]
related: [K6_access_algorithm, L1_who_can_run_sql, L7_manual_vs_runs, K5_what_travels, K7_running_from_outside]
hook_en: "Grants say who should be able to run a report. The MAPS audit says who did. Every run by a person is a small piece of evidence that they had Execute at that moment, and a month of them is enough to test a whole permission model. The same month also shows where the model stops: one service identity behind one run in three, reports that run with no grant at all, and runs today's grants no longer explain."
hook_es: "Los permisos dicen quién debería poder correr un reporte. La auditoría de MAPS dice quién lo corrió. Cada corrida de una persona es una pequeña prueba de que tenía Execute en ese momento, y un mes de corridas basta para poner a prueba todo un modelo de permisos. El mismo mes muestra también dónde termina el modelo: una identidad de servicio detrás de una de cada tres corridas, reportes que corren sin ningún permiso y corridas que los permisos de hoy ya no explican."
takeaway_en: "A person's Report.Execute row proves they could run that report at that moment, so replay a month of them against your grants, keep service identities and API-enabled reports apart as a door of their own, count runs rather than rows, join on the report's path and on the name the audit really uses, and save a copy before the short window closes."
takeaway_es: "La fila Report.Execute de una persona prueba que podía correr ese reporte en ese momento: repite un mes de corridas contra tus permisos, separa las identidades de servicio y los reportes con API como una puerta aparte, cuenta corridas y no filas, une por la ruta del reporte y por el nombre que la auditoría usa de verdad, y guarda una copia antes de que se cierre la ventana corta."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "The badge reader prints a line for every entry. Each line proves a badge opened the door; a badge that never swiped proves nothing either way."
    scene: >-
      A quiet security desk in an office corridor at dawn, soft light from a
      high window. Beside a closed wooden door, a small badge reader on the
      wall feeds a long paper roll that curls across the desk and down into a
      wicker basket; the roll is covered in neat rows of abstract marks, not
      readable words. A pair of scissors with an amber handle rests where the
      roll has been cut, and an older cut length lies coiled in the basket. On
      the desk lies a coral lanyard with a blank badge. Further down the
      corridor, a small side door stands ajar beside a delivery cart holding
      one parcel. No people, no readable text, no logos. Painterly, warm cream
      tones, deep navy shadows, one coral accent, one amber accent.
  - id: sorted
    kind: svg
    beat: "see it: the diagram"
    builder: l6_sorted
    caption: "One month of Report.Execute rows from one installation, split by who ran them. People's rows test the permission model; the service identity's rows show a second door; administrators' rows prove nothing."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Most access reviews read the grants: which group holds Execute on which folder, who is in that group. That tells you who *should* be able to run a report. MAPS also keeps a record of who *did*. Every time someone runs a report, a row lands in the audit: who, when, which report.

A row by a person is a small piece of evidence. Argos let that person run that report at that moment, so at that moment they had Execute. One row proves little. A month of rows, a few thousand of them, is enough to test a whole permission model, and that is how the model in [[K6_access_algorithm]] was measured. This article shows how to read the audit as evidence, the SQL to do it, and the places where a row means less than it seems: rows that are not people, reports that run with no grant at all, and runs that today's grants no longer explain.

## The everyday analogy

Picture a badge reader at an office door. Every time a badge opens the door, the reader prints a line on a paper roll: which badge, what time. The roll hangs over the security desk.

{{figure:hero}}

Each line proves that a badge opened that door at that time. If a badge's line is there, the door accepted it; there is no arguing with the roll. A badge with no line proves nothing: maybe it would have opened the door, maybe not, its owner simply did not come. Some lines are not people at all: the courier's card opens the side door every morning on behalf of whoever sent the parcel, and the roll prints the courier, not the sender. The inner turnstile prints its own line for the same entry, so one visit can leave two lines. And the roll is cut once a month; whatever was not copied before the cut is gone.

The MAPS audit is that roll. The door is Execute, the badges are accounts, the courier is a service identity, and the scissors are the warehouse's retention setting.

## What it really is

**The table.** The MAPS Data Warehouse (the SQLite copy of the MAPS and Argos databases that [[L1_who_can_run_sql]] reads) has a table `Audit` with six columns: `Id`, `ActivityDate`, `Application`, `UserName`, `Action` and `Text`. In the vendor's words, `UserName` is "the user that initiated the action", `Action` a "short description of the action" and `Text` a "long description of the action". The rows that matter here have `Action = 'Report.Execute'`, one per report run. For those rows, in the copy we measured, `Text` holds the report's dotted path, the same string as `Report.Path` (the DataBlock's path, a dot, the report's name). A `Dashboard.Execute` row names a DataBlock path instead.

**The dates.** `ActivityDate`, like every date in the warehouse, is a Julian day number stored as a real number: `2460676.5` is 2025-01-01 at midnight. Evisions' setup guide says to tick "Julian Day Conv." on the ODBC data source, otherwise dates do not display. In SQL you do not need any conversion function of your own: SQLite's `date()` and `datetime()` accept Julian day numbers directly, so `datetime(ActivityDate)` prints a readable timestamp. In the copy we measured the clock is the server's local time, not UTC.

**The applications.** `Application` says which part of the product wrote the row. In the copy we measured (Argos 6.13) we saw `ArgosWeb` for the web viewer, `ArgosRepRun` for the report engine, `Argos` for the desktop client, and `MAPSWEB` for calls through the MAPS web API; logons appear under `MAPSWeb`, with different capitals, so compare these names without regard to case.

**The window.** The warehouse keeps audit rows for a number of days set in MAPS Config (Auditing, Data Warehouse); Evisions documents the setting as "the maximum number of days to store audit information in the Data Warehouse". In the installation we measured it kept 30 days in every copy we took over five months. Thirty days is that installation's setting, not an Argos constant. Either way, if you want history, you have to keep it: save a copy more often than the window and accumulate the rows by `Audit.Id`.

**Who the row names.** Evisions documents `SysUser.Logon` as the user's LDAP username "if this is an LDAP user", and for those accounts `Audit.UserName` equals `Logon`. Local MAPS accounts, the ones with no directory behind them (`Ldap_Name` empty), had no `Logon` at all in the copy we measured, and the audit names them by `SysUser.Name` (observed). Join the audit to people on `COALESCE(NULLIF(Logon, ''), Name)`, never on `Logon` alone.

**Stored identities.** Two things in Argos run with an identity stored in advance, and Evisions documents both. An API-enabled report keeps its own settings (the `ReportApi` table in the live database; in the warehouse they are the `Enabled`, `UniqueId` and `UserName` columns of `Report`), where `UserName` is "the username that the report will run as when called via the API", next to an encrypted password. A schedule has `Schedule.UserName`, "the user who the schedule will be executed as". So a row in the audit can name a service identity instead of the person who wanted the report, and anything that calls Argos from a script makes reports or DataBlocks look used ([[K7_running_from_outside]]).

**The other half of the picture.** `SysUser.LastLogonDate` is documented as the date and time the user last logged in successfully. Where the audit shows activity, this column shows its absence: an account that has not logged on in months still holds every grant it ever had.

## See it: the diagram

One month of `Report.Execute` rows from one production installation, split by who wrote them.

{{figure:sorted}}

About four rows in five belong to people. Replayed against today's grants with the rules of [[K6_access_algorithm]], almost all of them are explained; about 1% point at a report path that no longer exists (renamed, moved or deleted since), so there is nothing to check them against; and a few are not explained. Those few are the interesting ones: most ran before their DataBlock was replaced by an import, when its grants were different. A run the model cannot explain is either a flaw in the model or a change in the grants since the run, and here it was the change. That makes the audit a drift detector as well as a test: [[K5_what_travels]] explains how a replacement drops grants.

About one row in five belongs to a single local service identity, and every one of its runs was of a report with API access enabled. About two thirds of those runs are allowed by the identity's grants, counting the reports' own security. The rest, nearly a third, ran although no grant allows that identity to run them at any level, and most of those reports kept running that way up to the last days of the window, when the grants were the ones in the copy.

Administrators wrote under 1% of the rows. They are not bound by grants, so their runs prove nothing about grants.

## Show me the code

The first query answers the everyday question: for each report that ran in the window, who ran it and when. It is SQLite as the MAPS Data Warehouse speaks it, with no window functions. It counts distinct people rather than rows (see the next section for why), and it keeps local and unknown accounts in a column of their own.

```sql
WITH
ids(who, kind) AS (                    -- the name the audit uses for each account
  SELECT COALESCE(NULLIF(Logon, ''), Name),
         MAX(CASE WHEN COALESCE(Ldap_Name, '') = '' THEN 'local' ELSE 'person' END)
  FROM SysUser
  GROUP BY 1
),
runs(path, who, kind, at) AS (         -- every Report.Execute row the warehouse still keeps
  SELECT a.Text, a.UserName, COALESCE(i.kind, 'unknown'), a.ActivityDate
  FROM Audit a LEFT JOIN ids i ON i.who = a.UserName
  WHERE a.Action = 'Report.Execute'
)
SELECT r.path                                                              AS report,
       CASE WHEN MAX(p.Id) IS NULL THEN 'not found now'
            WHEN MAX(p.UniqueId) <> '' THEN 'API-enabled' ELSE '' END    AS note,
       COUNT(DISTINCT CASE WHEN r.kind = 'person' THEN r.who END)         AS people,
       GROUP_CONCAT(DISTINCT CASE WHEN r.kind = 'person' THEN r.who END)  AS who,
       GROUP_CONCAT(DISTINCT CASE WHEN r.kind <> 'person' THEN r.who END) AS other_ids,
       datetime(MAX(CASE WHEN r.kind = 'person' THEN r.at END))           AS last_by_person,
       datetime(MAX(r.at))                                                 AS last_run
FROM runs r
LEFT JOIN Report p ON p.Path = r.path AND p.Type IS NOT NULL   -- report rows only
GROUP BY r.path
ORDER BY last_run DESC;
```

The filter `p.Type IS NOT NULL` is there because, in the copy we measured, `Report` also holds one row with an empty `Type` for each DataBlock. The `kind` column assumes your people come from a directory: on an installation where every account is local, everyone lands in `other_ids`, and you need your own list of service identities instead. Run on a small invented warehouse (the folders, groups and grants of [[K6_access_algorithm]], plus a month of invented audit rows), it prints:

```text
Live.Student.Registrar.Restricted.Grade Changes.Grade Changes - CSV | API-enabled   | 2 | padmin,jdiaz | feed-runner | 2026-11-10 10:05:09 | 2026-11-13 06:05:01
Live.Student.Registrar.Course Roster.Course Roster - CSV            | API-enabled   | 2 | cruiz,bkim   | feed-runner | 2026-11-12 08:41:31 | 2026-11-13 06:00:02
Live.Finance.Budget Summary.Budget Summary - CSV                    |               | 1 | alee         |             | 2026-11-03 14:30:40 | 2026-11-03 14:30:40
Live.Finance.Payroll.Payroll Register.Payroll Register - CSV        |               | 2 | efox,alee    |             | 2026-10-20 09:12:06 | 2026-10-20 09:12:06
Live.Student.Registrar.Course Roster.Roster by Term                 | not found now | 1 | bkim         |             | 2026-10-16 10:20:06 | 2026-10-16 10:20:06
```

Two reports were last run by `feed-runner`, a local account, and the column `last_by_person` shows when a person last needed them. The last line is a report that has been renamed since: its runs keep the old path. On the real copy, a few hundred rows come back in well under a second: about one report in ten ran in the month, more than half of those were run by exactly one person, and about one in ten were run by the service identity alone, with no person at all.

The second query is the replay itself, reduced to its core: the people's runs that today's grants do not explain. It needs the answer of [[L1_who_can_run_sql]] saved as a table `can_run`.

```sql
-- can_run: the result of the query in L1, saved as a table
SELECT a.UserName, datetime(a.ActivityDate) AS ran, a.Application, a.Text
FROM Audit a
JOIN Report r    ON r.Path = a.Text AND r.Type IS NOT NULL
JOIN DataBlock d ON d.Id = r.DataBlock_Id
WHERE a.Action = 'Report.Execute'
  AND a.UserName IN (SELECT Logon FROM SysUser WHERE COALESCE(Ldap_Name, '') <> '')     -- people only
  AND a.UserName NOT IN (SELECT logon FROM can_run WHERE how = 'administrator')
  AND NOT EXISTS (SELECT 1 FROM can_run c WHERE c.logon = a.UserName AND c.datablock = d.Path)
ORDER BY a.ActivityDate;
```

```text
efox | 2026-10-15 09:03:12 | ArgosWeb    | Live.Finance.Payroll.Payroll Register.Payroll Register - CSV
efox | 2026-10-15 09:03:13 | ArgosRepRun | Live.Finance.Payroll.Payroll Register.Payroll Register - CSV
```

In the invented installation, Payroll Register was imported over itself on 10-17, and the import dropped a by-name Execute that `efox` held on the DataBlock. The run on 10-15 is real, and today's grants deny it: that is drift, found by the audit. Note also the two rows for one run, a second apart. On the real copy this query returns about a dozen rows by a handful of people. Change the people filter to local accounts and the demo lists the runs of Grade Changes by `feed-runner`, which no grant allows: the API door.

The third query is the other half: accounts that have not logged on in 90 days, and how many DataBlocks each can still run.

```sql
SELECT COALESCE(NULLIF(u.Logon, ''), u.Name) AS who,
       CASE WHEN u.LastLogonDate <= 2415018.5 THEN 'never'                -- 1899-12-30: the empty date
            ELSE date(u.LastLogonDate) END   AS last_logon,
       (SELECT COUNT(*) FROM can_run c
         WHERE c.logon = COALESCE(NULLIF(u.Logon, ''), u.Name)) AS datablocks_it_can_run
FROM SysUser u
WHERE u.LastLogonDate < (SELECT MAX(ActivityDate) FROM Audit) - 90       -- no logon in the last 90 days
ORDER BY u.LastLogonDate;
```

```text
rmoss | never      | 1
tlane | 2025-06-02 | 2
gwong | 2026-07-01 | 2
```

"Now" is the newest audit row, because the warehouse is a snapshot and the clock on your desk is not. Run it on your own copy before an auditor asks: dormant accounts keep every grant they were given.

## Where intuition fails

**"A row is a run."** In the copy we measured, a run from the web viewer writes two `Report.Execute` rows: one under the web viewer, one under the report engine, same person, same report, usually within two seconds and nearly always within a minute (about 98% of the web viewer's rows had that twin). A run from the desktop client writes one. Count distinct people, distinct days, or the last date, as the queries above do; never `COUNT(*)`.

**"UserName is the person who asked."** One local service identity wrote about one `Report.Execute` row in five in the month we measured, about one run in three once the twins are merged, and some reports were run by nothing else. Before you call a report used, separate service identities from people. And do not assume the audit names the identity stored in the report's API settings: in every warehouse copy we took over two months, the stored `UserName` was blank on all but one of the API-enabled reports, yet the service identity's runs covered about thirty of them, all under that one name. Why is not measured; a likely reading (inferred) is that the audit records the account that made the call.

**"Object security says who can run a report."** For people, it does: the model explains 99.7% of their runs whose report still exists. For the service identity it explains only about two thirds. Nearly a third ran on reports no grant to it allows, not even on the report itself (observed, cause not measured). The likely reading (inferred) is that an API-enabled report's own settings (enabled flag, unique id, stored user and password) authorize the run, so object security does not describe who can trigger it. Treat API-enabled reports as a door of their own when you review access: list them (`UniqueId <> ''` in `Report`) and ask who holds the means to call each one.

**"Join the audit to SysUser on Logon."** Local accounts have no `Logon`. In the month we measured, joining on `Logon` alone dropped about a fifth of all `Report.Execute` rows, all of them the service identity's, from any report built on it.

**"The model explained 99.7%, so it explains everything."** It explains people. The measurement in [[K6_access_algorithm]] counts the runs of people who are not administrators; the service identity's runs are not in it, because they have no logon to join on. That is the right split: for the service identity the figure is about two thirds. Replay the two separately ([[L7_manual_vs_runs]]).

**"No run means no access."** The evidence only points one way. A run proves the door opened; no run proves nothing. The accounts in the third query hold their grants whether or not anyone uses them, and `Deactivated`, documented as the flag for an unusable account, is only as good as the habit of setting it. Note also how "never" looks: not `NULL` but 1899-12-30, the zero of the date type (observed; the reason is inferred).

**"Usage history belongs to the object."** Anything keyed on the MAPS id restarts after an import: a DataBlock imported over Production came back with a new id at the same path, and `LastRunDate` lives on the new row ([[K5_what_travels]]). The audit itself stores a path, so join usage on path and name, never on id. The reverse trap is a rename or a move: the old rows keep the old path, about 1% of the month's rows in the copy we measured.

**"A test run is invisible."** A run through the Datablock.Run API is recorded as a `Dashboard.Execute` on the DataBlock's path, under the MAPS web application, in the name of whoever called ([[K7_running_from_outside]]). In the month we measured, a few hundred such rows came from one login. They do not show in a per-report query like the one above, but they make DataBlocks look used and the caller look busy. Filter on `Application` before you measure use.

**"The audit is history."** It is a month, or whatever your setting says. Copy it before you need it.

**How we know.** Documented by Evisions (*Reporting Against MAPS and Argos Databases*): the `Audit` columns and their descriptions, the Data Warehouse retention setting and its daily refresh, the "Julian Day Conv." option, `SysUser.Logon` as the LDAP username, `LastLogonDate` and `Deactivated`, the API settings of a report (`ReportApi`, and the `Enabled`, `UniqueId` and `UserName` columns of `Report` in the warehouse) and `Schedule.UserName` as the identities those runs use. Measured on one installation, Argos 6.13, on a copy of its Data Warehouse holding one month of audit: the shares in the figure, the replay (99.7% of people's runs whose report still exists; about two thirds of the service identity's), the fifth of rows lost to a join on `Logon`, the web viewer's twin rows. Observed in the same installation: `Text` equal to `Report.Path`, the application names, local accounts named by `Name`, the 30-day window in every copy over five months, the blank stored `UserName` on most API-enabled reports, the 1899-12-30 "never", the new MAPS ids after an import (five DataBlocks), and every schedule inactive, so the schedule identity is documented here, not measured. Inferred, not measured: why API-enabled reports run without a grant, and which account the audit records for an API call. Every output in the code section comes from the invented warehouse; real-copy results are given as shares only. To check on your own installation: run the first query, pick three reports you know well, and confirm the people and the dates; then run the replay and, for each row it returns, look for a replacement or a group change between the run date and today.

## The one-sentence takeaway

A person's Report.Execute row proves they could run that report at that moment, so replay a month of them against your grants, keep service identities and API-enabled reports apart as a door of their own, count runs rather than rows, join on the report's path and on the name the audit really uses, and save a copy before the short window closes.

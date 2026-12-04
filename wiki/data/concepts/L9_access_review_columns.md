---
slug: L9_access_review_columns
track: L
track_name: "Argos security, measured"
title: "The Banner Access Review, Column by Column"
title_es: "La revisión de accesos de Banner, columna por columna"
difficulty: 2
tags: [banner, security, access-review, audit, guvuacc, gobeacc, pebempl, gurlogn, dba_users]
related: [L8_banner_access_paths, L2_guracls_is_history, L3_inb_active_to_switch, L4_like_ban_trap]
hook_en: "An auditor asks for 'everyone who can change financial aid data, and whether they still work here'. That fits on one sheet with twelve columns. Each column has one right source and at least one wrong one, and the last column hides two doors where most queries look at one."
hook_es: "Un auditor pide 'todos los que pueden cambiar datos de ayuda financiera, y si todavía trabajan aquí'. Eso cabe en una hoja de doce columnas. Cada columna tiene una fuente correcta y al menos una equivocada, y la última columna esconde dos puertas donde la mayoría de las consultas mira una."
takeaway_en: "Build the access review from GUVUACC scoped by system code, link each login through GOBEACC to SPRIDEN and PEBEMPL, read both doors (Banner's switch and the Oracle account) before saying anyone can sign in, and take every column from its one right source."
takeaway_es: "Arma la revisión de accesos desde GUVUACC delimitada por código de sistema, enlaza cada acceso por GOBEACC con SPRIDEN y PEBEMPL, lee las dos puertas (el interruptor de Banner y la cuenta de Oracle) antes de decir que alguien puede entrar, y toma cada columna de su única fuente correcta."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "An inventory sheet where every column is filled from a different ledger."
    scene: >-
      An auditor's desk in soft morning light. In the center, a wide ruled
      inventory sheet with twelve narrow columns (entries are abstract marks, not
      readable words). Around it, five smaller ledgers lie open, each with a thin
      coral ribbon, and a ruler laid across the sheet. A magnifying glass rests
      on one column; an amber sticky note marks another. No people, no readable
      text, no logos. Painterly, warm cream tones, deep navy shadows, one coral
      accent, one amber accent.
  - id: columns
    kind: svg
    beat: "what it really is"
    builder: l9_columns
    caption: "Twelve columns, five sources: where each one comes from, and what never belongs on the sheet."
status: written
author: "Pedro Hernández"
created: 2026-11-17
---

## The hook

Sooner or later someone asks for the Banner access review: everyone who can see or change the data of one area, how they got that access, and whether they still work at the institution. It fits on one sheet. In our case the reviewer sent a twelve-column layout, and it was the right one: each column answers one question an auditor actually asks.

Each column also has one right source and at least one wrong one. Most of the wrong ones are the traps in this track: the audit table read as current state, a switch read as a window, a wildcard read as a prefix, an editor read as a user. And the last column, "can this person sign in?", has two doors where most queries check one.

## The everyday analogy

A stock-take of a warehouse fills one sheet: item, location, quantity, who signed it out, when it was last counted. No single ledger holds all of that. The item list comes from the catalogue, the location from the shelf plan, the sign-outs from the gate book.

{{figure:hero}}

A good stock-take knows which ledger each column comes from and never copies a column from the wrong one. And when the question is "can this person still get in?", it checks both the badge list and the lock on the door, because either one can keep them out.

## What it really is

The twelve columns, one sheet per Banner area:

| Column | Question | Source | Trap to avoid |
|---|---|---|---|
| `BANNER_ID` | Who is it? | `SPRIDEN_ID` (current row) | old IDs: keep `SPRIDEN_CHANGE_IND IS NULL` |
| `LAST_NAME`, `FIRST_NAME` | | `SPRIDEN` | same |
| `BANNER_USER` | Which login? | `GUVUACC_USER` | not a `_USER_ID` column ([[L8_banner_access_paths]]) |
| `BANNER_AREA` | Which part of Banner? | `GURAOBJ_SYSI_CODE`, named in `GTVSYSI` | not the first letter of the form ([[L4_like_ban_trap]]) |
| `SCREEN_OR_JOB` | Which object? | `GUVUACC_OBJECT` | |
| `ACCESS_LEVEL` | View or change? | the role: `_M` change, `_Q` view | a role that fits neither: show it, do not guess |
| `GRANTED_VIA` | How? | `GUVUACC_TYPE` | all four paths, groups included |
| `THROUGH_CLASS_OR_GROUP` | Through what? | `GUVUACC_CLASS`, `GUVUACC_GROUP` | |
| `EMPLOYMENT_STATUS` | Still here? | `PEBEMPL_TERM_DATE`, and whether a `PEBEMPL` row exists | not every login is an employee |
| `TERM_DATE` | Since when gone? | `PEBEMPL_TERM_DATE` | |
| `ACCOUNT_STATUS` | Can the login be used? | `GURLOGN_INB_ACTIVE_TO` and the Oracle account | one door is not the answer; never a filter ([[L3_inb_active_to_switch]]) |

The link from a Banner login to a person is `GOBEACC`: `GOBEACC_USERNAME` to `GOBEACC_PIDM`, and the PIDM opens `SPRIDEN` and `PEBEMPL`. A login with no `GOBEACC` row is not a person in Banner's eyes: a schema account, a service login, a test account. Decide on purpose whether the sheet shows them. Our first delivered sheet joined people with inner joins and left them off without anyone deciding it; the query below keeps them, so the reviewer sees them, including any that can still sign in and change data.

{{figure:columns}}

**Two doors.** To sign in to Banner a person needs two things: Banner's own login switch open (`GURLOGN_INB_ACTIVE_TO` not in the past), and the Oracle account behind it usable (`DBA_USERS.ACCOUNT_STATUS`). We first read only Banner's door, and reported people as able to sign in who were locked out at the Oracle level. Inside that trap sits a second one: `LOCKED` is a wall, `EXPIRED` is not. An expired password makes Oracle ask for a new one at sign-in; it does not turn the sign-in away, and on the instance we measured, accounts marked `EXPIRED` had signed in to Banner that day. So the test is `LIKE '%LOCKED%'`, never `<> 'OPEN'`.

`DBA_USERS` is not readable by every account. `ALL_USERS` is, but it only proves the account exists, not whether it is locked. If your query falls back to it, say so on the sheet, or the column quietly answers "not locked" for everyone.

**Verdict and facts.** `ACCOUNT_STATUS` is a verdict: one word built from two doors. Keep each door as its own column too. We once tried to count "how many did the Oracle check remove" from the verdict alone and got a number that was far off, because a row that says `LOCKED` no longer remembers whether Banner's door was open. The verdict is for the reader; the facts are for the arithmetic.

## See it: the diagram

Five sources feed twelve columns. `GUVUACC` gives the login, the object, the role, the path and the class or group. `GURAOBJ` and `GTVSYSI` give the area. `GOBEACC` and `SPRIDEN` turn the login into a person. `PEBEMPL` says whether that person still works at the institution. `GURLOGN` and the Oracle account are the two doors. Nothing on the sheet comes from `GURACLS`, from a `_USER_ID` column, or from a filter on `INB_ACTIVE_TO`.

## Show me the code

The whole sheet for one area. Run it per area and save one tab per area.

```sql
SELECT p.spriden_id                                   AS banner_id,
       p.spriden_last_name                            AS last_name,
       p.spriden_first_name                           AS first_name,
       v.guvuacc_user                                 AS banner_user,
       s.gtvsysi_desc                                 AS banner_area,
       v.guvuacc_object                               AS screen_or_job,
       CASE WHEN v.guvuacc_role LIKE '%\_M' ESCAPE '\' THEN 'CAN CHANGE DATA'
            WHEN v.guvuacc_role LIKE '%\_Q' ESCAPE '\' THEN 'view only'
            ELSE 'other role: ' || v.guvuacc_role END  AS access_level,
       v.guvuacc_type                                 AS granted_via,
       COALESCE(v.guvuacc_class, v.guvuacc_group)     AS through_class_or_group,
       CASE WHEN a.gobeacc_pidm IS NULL               THEN 'not a person in Banner'
            WHEN e.pebempl_pidm IS NULL               THEN 'not an employee'
            WHEN e.pebempl_term_date < SYSDATE        THEN 'TERMINATED'
            ELSE 'active' END                         AS employment_status,
       e.pebempl_term_date                            AS term_date,
       -- two doors: the Oracle account first, then Banner's own switch
       CASE WHEN u.account_status LIKE '%LOCKED%'     THEN 'LOCKED (Oracle)'
            WHEN u.username IS NULL                   THEN 'NO ORACLE ACCOUNT'
            WHEN l.gurlogn_inb_active_to < SYSDATE    THEN 'DISABLED (Banner)'
            ELSE 'login enabled' END                  AS account_status
FROM   bansecr.guvuacc v
JOIN   bansecr.guraobj o   ON o.guraobj_object  = v.guvuacc_object
LEFT JOIN general.gtvsysi s ON s.gtvsysi_code   = o.guraobj_sysi_code
LEFT JOIN general.gobeacc a ON a.gobeacc_username = v.guvuacc_user
LEFT JOIN saturn.spriden p  ON p.spriden_pidm   = a.gobeacc_pidm AND p.spriden_change_ind IS NULL
LEFT JOIN payroll.pebempl e ON e.pebempl_pidm   = a.gobeacc_pidm
LEFT JOIN bansecr.gurlogn l ON l.gurlogn_user   = v.guvuacc_user
LEFT JOIN dba_users u       ON u.username       = v.guvuacc_user
WHERE  o.guraobj_sysi_code IN ('R', 'M')               -- the area under review: Financial Aid and its packaging interface
AND    v.guvuacc_role NOT IN ('BAN_DEFAULT_NO_ACCESS', 'BAN_DEFAULT_CONNECT')
ORDER  BY employment_status, last_name, first_name, screen_or_job;
```

The joins after `GURAOBJ` are `LEFT JOIN`s on purpose: a login without a person, a person without an employee record, a login without a `GURLOGN` row must still appear. The last line drops two delivered roles that connect a login without giving it any data. Schema owners can differ between installations; check yours.

## Where intuition fails

**"Only active accounts matter."** The former employees with grants still attached are the reason the review exists. Show everyone and let the status columns speak; filter in the spreadsheet, not in the SQL.

**"One door is enough."** Banner's switch open and the Oracle account locked means the person cannot sign in; the reverse is just as closed. Report both, and remember that an `EXPIRED` password is not a closed door.

**"Every login belongs to an employee."** Students, contractors, service logins and schema accounts hold grants too. A review that inner-joins `PEBEMPL` silently drops them. Say "not an employee" instead.

**"The role suffix and the role table always agree."** In the areas we reviewed, every role ended in `_M` or `_Q`. Ellucian also documents a write flag on the role itself, `GUBROLE_MOD_ACCESS_IND`. Compare the two on your instance once; a role where they disagree, or one with no suffix, is a row to look at by hand.

**"One sheet for everything."** One sheet per area is what a reviewer can sign: the Financial Aid director reviews the Financial Aid tab. Mixing areas makes everybody responsible for nothing.

**"Names on the sheet are fine everywhere."** The sheet is a list of people with access to sensitive data. Keep it inside the institution; when you share the method, share the SQL, never the rows.

**How we know.** Built and delivered at one institution in 2026: the twelve columns came from the reviewer's own layout. The query above is the delivered one adapted for publication (outer joins so that logins without a person stay, and no local filters), and it was run as published on that instance on 2026-11-17, counts only: all four paths appeared, every role in the area ended in `_M` or `_Q`, `DBA_USERS` was readable, and the outer joins brought back logins that are not a person in Banner, some of them open and able to change data, which the delivered sheet had left off. Measured there with a read-only account: the four paths in `GUVUACC`, the system codes, the two doors (logins open in Banner but locked in Oracle, and `EXPIRED` accounts that signed in), the readable and unreadable user views, and the role suffixes in the areas reviewed. Documented by Ellucian: the tables and columns used, `GUBROLE_MOD_ACCESS_IND` as the write flag. Documented by Oracle: `ACCOUNT_STATUS` values in `DBA_USERS`. To check on your own instance: run the query for one area and count the rows where `GRANTED_VIA` is a group path, `EMPLOYMENT_STATUS` is not 'active', or the two doors disagree; each of those is a row a simpler query would have lost or misread.

## The one-sentence takeaway

Build the access review from `GUVUACC` scoped by system code, link each login through `GOBEACC` to `SPRIDEN` and `PEBEMPL`, read both doors (Banner's switch and the Oracle account) before saying anyone can sign in, and take every column from its one right source.

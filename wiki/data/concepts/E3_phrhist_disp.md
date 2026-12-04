---
slug: E3_phrhist_disp
track: E
track_name: "Where intuition fails"
title: "PHRHIST Without DISP: Counting a Payroll Before It Is Final"
title_es: "PHRHIST sin DISP: contar una nómina antes de que sea final"
difficulty: 1
tags: [banner, phrhist, phrearn, disposition, payroll, gotcha]
related: [E1_phantom_inner_join, A1_pidm, E7_positive_filter_trap]
hook_en: "You sum PHRHIST_GROSS for the fiscal year on a Wednesday and send the number. On Friday someone runs the same query and gets a different total. Nobody keyed anything by hand. The payroll that was still being processed on Wednesday was already in the table, and your query counted it."
hook_es: "Sumas PHRHIST_GROSS del año fiscal un miércoles y envías el número. El viernes alguien corre la misma consulta y obtiene otro total. Nadie tecleó nada a mano. La nómina que todavía se estaba procesando el miércoles ya estaba en la tabla, y tu consulta la contó."
takeaway_en: "PHRHIST has one row per pay event, and PHRHIST_DISP moves that row through the pay cycle. Filter to the final stages before you sum (Banner Schema Search uses PHRHIST_DISP >= '60'), and take earnings from PHREARN joined on the full pay-event key."
takeaway_es: "PHRHIST tiene una fila por evento de pago, y PHRHIST_DISP mueve esa fila por el ciclo de pago. Filtra a las etapas finales antes de sumar (Banner Schema Search usa PHRHIST_DISP >= '60'), y toma los ingresos de PHREARN unido por la llave completa del evento de pago."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A bank app with some charges still pending and others posted. A pending charge is real but not final, and a balance that counts it is not the balance the bank will settle."
    scene: >-
      A smartphone resting on a coffee-shop table at morning light, the
      screen displaying a bank app's recent transactions list. Some
      transactions have a faint amber "PENDING" badge; others have a clean
      coral "POSTED" badge. The amounts are ordinary ($12.40 coffee, $58.20
      grocery, $14.99 subscription). At the top of the screen, the running
      "Available Balance". A steaming coffee cup and a small notebook sit
      beside the phone. Deep navy morning shadows, amber cafe light pooling on
      the table, coral accents on the POSTED badges. No people. Painterly,
      modern-banking aesthetic. Conveys: a pending line is visible but not
      final yet.
  - id: disp_stack
    kind: svg
    beat: "what it really is"
    builder: e3_disp_stack
    caption: "One employee's pay events this year, one row each. Three are final; the newest payroll is still moving through the pay cycle, so its disposition is low. The filter PHRHIST_DISP >= '60' keeps the final rows and leaves the in-progress payroll out until it finishes."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You sum `PHRHIST_GROSS` for the fiscal year on a Wednesday and send the number. On Friday someone runs the same query and gets a different total. Nobody keyed anything by hand. The payroll that was still being processed on Wednesday was already in the table, and your query counted it.

## The everyday analogy

You pay $12.40 for lunch with your debit card and open your bank app on the way back. The charge is already there: same amount, same restaurant, today's date. It looks like any other line.

It is not final yet. The bank shows it as **pending**. Tomorrow the same line will say **posted**, after the merchant settles. It is not a second charge; it is the same line, further along.

{{figure:hero}}

`PHRHIST` works the same way. A pay event is written to the table while payroll is still being processed, and the same row moves forward as each step of the pay cycle finishes. A query that does not ask how far along the row is will count a payroll that is not final yet.

## What it really is

`PHRHIST` is Banner's **Pay History Repeating Table**: one row per pay event, keyed by `PHRHIST_PIDM`, `PHRHIST_YEAR`, `PHRHIST_PICT_CODE`, `PHRHIST_PAYNO` and `PHRHIST_SEQ_NO`. It holds the event's gross and net. The earnings lines are in `PHREARN` (**Pay History Earnings Repeating Table**), and the deductions in `PHRDEDN`, both with the same five-column key.

`PHRHIST_DISP` is, in Banner's own words, the status of the pay event through the pay cycle. The codes are two-digit stages. As each payroll process finishes, the same row's disposition moves up: low stages mean the payroll is still being entered, calculated or proofed; the high stages mean it is final and part of history.

**Where to draw the line.** Banner's payroll documentation lists every stage. Banner Schema Search's payroll rule uses `PHRHIST_DISP >= '60'` for posted, completed pay events; some reports pick one specific final stage instead. Run the distribution query below on your own site before you choose: most pay events sit at the highest stages, and the low stages hold only the payroll in progress.

{{figure:disp_stack}}

**Adjustments are pay events too.** A pay event that corrects another one is its own row. `PHRHIST_ADJS_DATE` and `PHRHIST_ADJS_SEQ_NO` point to the event it adjusts, and `PHRHIST_ADJ_BY_DATE` and `PHRHIST_ADJ_BY_SEQ_NO` to the event that adjusted it. Decide how your report treats them before you sum.

The Banner Schema Search SQL Explainer flags a `PHRHIST` query with no disposition filter and offers `AND PHRHIST_DISP >= '60'` as the fix.

## See it — the diagram

Four rows, one per pay event, for one employee this year. Payrolls 21, 22 and 23 are final: their disposition reached the end of the pay cycle. Payroll 24 is this week's, still in progress, so its disposition is low; by next week the same row will be final too. The filter `PHRHIST_DISP >= '60'` keeps the three final rows and leaves payroll 24 out until it finishes. Without the filter, the year-to-date total includes payroll 24 on some days and not others.

## Show me the code

**The bug: no disposition filter.**

```sql
-- WRONG: counts the payroll that is still in the pay cycle.
SELECT SUM(h.phrhist_gross) AS ytd_gross
  FROM phrhist h
 WHERE h.phrhist_year = 2026;
```

**The fix: final pay events only.**

```sql
-- RIGHT: only pay events at the final stages of the pay cycle.
-- Banner Schema Search rule BC008: dispositions below 60 are still in progress.
SELECT SUM(h.phrhist_gross) AS ytd_gross
  FROM phrhist h
 WHERE h.phrhist_year = 2026
   AND h.phrhist_disp >= '60';
```

**Earnings by code: PHREARN, filtered through PHRHIST.**

```sql
-- PHREARN has no disposition of its own: join it to PHRHIST on the full
-- five-column pay-event key and filter there.
SELECT e.phrearn_earn_code,
       SUM(e.phrearn_amt) AS amount,
       SUM(e.phrearn_hrs) AS hours
  FROM phrhist h
  JOIN phrearn e
    ON e.phrearn_pidm      = h.phrhist_pidm
   AND e.phrearn_year      = h.phrhist_year
   AND e.phrearn_pict_code = h.phrhist_pict_code
   AND e.phrearn_payno     = h.phrhist_payno
   AND e.phrearn_seq_no    = h.phrhist_seq_no
 WHERE h.phrhist_year = 2026
   AND h.phrhist_disp >= '60'
 GROUP BY e.phrearn_earn_code
 ORDER BY e.phrearn_earn_code;
```

**Your site: which stages exist, and how many pay events sit in each.**

```sql
SELECT h.phrhist_disp,
       COUNT(*)                 AS pay_events,
       MAX(h.phrhist_event_date) AS latest_event
  FROM phrhist h
 WHERE h.phrhist_year = 2026
 GROUP BY h.phrhist_disp
 ORDER BY h.phrhist_disp;
```

## Where intuition fails

1. **The number changes between Wednesday and Friday.** Run the unfiltered query right after a payroll finishes and it looks correct, because every row is final. Run it while the next payroll is in progress and the total moves. Reports that are right one day and wrong another are often missing this filter.

2. **There is no extra row to find.** The in-progress pay event is the same row it will be once final; only its disposition is different. Looking for duplicate rows will not find this problem.

3. **The disposition lives in PHRHIST, not in PHREARN or PHRDEDN.** Earnings and deduction lines carry no disposition. Join them to `PHRHIST` on all five key columns and filter there. Joining on fewer columns multiplies the lines.

4. **The year is broad; the pay period is year, pay ID and pay number.** For "what was paid in period X", filter `phrhist_year`, `phrhist_pict_code` and `phrhist_payno` together, plus the disposition.

5. **The disposition filter belongs in the WHERE when PHRHIST is the anchor.** If `PHRHIST` sits on the right side of a LEFT JOIN in a larger query, put the filter in the ON clause; see [[E1_phantom_inner_join]].

## The one-sentence takeaway

`PHRHIST` has one row per pay event, and `PHRHIST_DISP` moves that row through the pay cycle. Filter to the final stages before you sum (Banner Schema Search uses `PHRHIST_DISP >= '60'`), and take earnings from `PHREARN` joined on the full pay-event key.

---
slug: E3_phrhist_disp
track: E
track_name: "Where intuition fails"
title: "PHRHIST Without DISP — In-Progress vs Posted Payroll"
title_es: "PHRHIST sin DISP — nómina en proceso vs publicada"
difficulty: 1
tags: [banner, phrhist, disposition, payroll, gotcha, ptvpdis]
related: [E1_phantom_inner_join, E2_spriden_change_ind, A1_pidm]
hook_en: "You sum `PHRHIST_GROSS` for the fiscal year and the number looks right. It matches what you remember from the last payroll run. It is wrong. You have included rows from the payroll that is still being calculated — rows that look identical to posted rows in every column except one. The bank calls them 'pending.' Banner calls the column `PHRHIST_DISP`."
hook_es: "Sumas `PHRHIST_GROSS` para el año fiscal y el número se ve bien. Coincide con lo que recuerdas del último pago de nómina. Está mal. Incluiste filas de la nómina que todavía se está calculando — filas que se ven idénticas a las publicadas en cada columna excepto una. El banco las llama 'pendientes.' Banner llama a esa columna `PHRHIST_DISP`."
takeaway_en: "Every PHRHIST query needs `AND PHRHIST_DISP = 'P'`. In-progress payroll rows look identical to posted rows but represent amounts not yet paid. Verify the local posted code against PTVPDIS before shipping any payroll report."
takeaway_es: "Cada consulta a PHRHIST necesita `AND PHRHIST_DISP = 'P'`. Las filas de nómina en proceso se ven idénticas a las publicadas pero representan montos que aún no se han pagado. Verifica el código local de 'posted' contra PTVPDIS antes de entregar cualquier reporte de nómina."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A bank app screenshot showing a list of recent transactions, half tagged 'PENDING' in amber, half tagged 'POSTED' in coral; a confused user squinting at the running balance at the top."
    scene: >-
      A smartphone resting on a coffee-shop table at morning light, the
      screen displaying a bank app's recent transactions list. Visible rows
      show two distinct visual states: some transactions have a faint amber
      "PENDING" badge beside them; others have a clean coral "POSTED" badge.
      The amounts are similar ($12.40 coffee, $58.20 grocery, $14.99
      subscription) — and one charge appears twice, once as pending and once
      as posted, the same single charge recorded in both states. At the top
      of the screen, the running "Available Balance" looks plausibly correct
      but is subtly inflated because of the double-counting. A steaming
      coffee cup and a small notebook sit beside the phone. Deep navy morning
      shadows, amber café light pooling on the table, coral accents on the
      POSTED badges. No people. Painterly, modern-banking aesthetic. Conveys:
      the pending list is visible but not final; mixing pending and posted
      double-counts the same charge.
  - id: disp_stack
    kind: svg
    beat: "what it really is"
    builder: e3_disp_stack
    caption: "One employee's PHRHIST rows over a pay period: loaded → calculated → approved → posted. Each row has the same gross amount; only the posted row is the real ledgered payment. The filter `WHERE phrhist_disp = 'P'` selects exactly the posted row."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You sum `PHRHIST_GROSS` for the fiscal year and the number looks right. It matches what you remember from the last payroll run. It is wrong. You have included rows from the payroll that is still being calculated — rows that look identical to posted rows in every column except one. The bank calls them "pending." Banner calls the column `PHRHIST_DISP`.

## The everyday analogy

You swipe your debit card at lunch for $12.40 and check your bank app on the walk back to the office. The transaction is already showing in your account — $12.40, today, the restaurant name. It looks like a real charge.

It is and it isn't. The merchant authorized the hold; the bank shows it to you so you know your card worked. But the money has not actually left your account yet. The merchant has not batched the day's charges to the processor; the processor has not settled with your bank; the bank has not posted the line to your ledger. The transaction is in **"pending"** state — visible, plausible, but not final.

Open the bank app the next morning. The $12.40 is still there but now it is in **"posted"** state. The hold became a real debit. The ledger updated. The pending list got shorter by one.

If you sum your account balance treating pending and posted transactions the same way, you double-count: the hold and the eventual posting each show as $12.40 even though they represent the same single charge. Most bank apps let you toggle "show pending" precisely because mixing the two confuses people.

{{figure:hero}}

PHRHIST is the same. Each row has a `PHRHIST_DISP` column that encodes whether the row is **posted** (final, real, in the GL) or some intermediate state (loaded, calculated, approved, but not yet posted). A naive `SELECT SUM(phrhist_gross) FROM phrhist WHERE phrhist_year = 2026` sums posted and in-progress rows together — your "year-to-date gross" includes payroll events that have not actually paid anyone. The number looks right. It is wrong by exactly the in-progress total. The fix is one line: `AND PHRHIST_DISP = 'P'`. The bank's "show posted only" toggle, expressed as SQL.

## What it really is

`PHRHIST` is the payroll history table — one row per (employee, pay event, earnings code). It is the foundation for HR and payroll reporting. Each row progresses through a **disposition lifecycle**: loaded → calculated → approved → posted. Each step advances the `PHRHIST_DISP` value. Posted (`'P'` at most installations) is the only state where the row represents a real, ledgered payment.

**`PTVPDIS`** is the validation table that defines the disposition codes. One row per code with `PTVPDIS_CODE` and `PTVPDIS_DESC`. Query it on your installation to see the local vocabulary. The codes are not universal — some Banner installations use single letters (`'L'`, `'C'`, `'A'`, `'P'`), others use numeric stages. Always confirm before hardcoding a filter value.

Without a disposition filter, payroll totals inflate during the active payroll window — preliminary calculations for the next pay period are visible alongside posted history. After posting, the total settles back to correct — but during the window (often 2–3 days per pay period), the numbers silently shift. Run the report Monday and get one number. Run it Thursday and get a different number. The data didn't change; the disposition of some rows did.

{{figure:disp_stack}}

The BSS SQL Explainer flags `PHRHIST` queries that lack a disposition filter — the rule message names the trap and suggests `AND PHRHIST_DISP = 'P'` as the fix.

## See it — the diagram

The stack diagram shows one employee's PHRHIST rows across a single pay period, stacked vertically in lifecycle order. Four rows, same employee, same gross amount, four different disposition codes: Loaded, Calculated, Approved, Posted. Only the bottom row — the posted row — is the real payment. The three rows above it are the payroll run in progress. The filter `WHERE phrhist_disp = 'P'` selects exactly the bottom row. Without it, all four rows pass through, and every downstream aggregate multiplies the same pay event by four.

## Show me the code

**The bug — no disposition filter:**

```sql
-- WRONG: includes preliminary payroll runs that have not posted.
-- During the calc window before posting, this double-counts.
SELECT SUM(p.phrhist_gross) AS ytd_gross
FROM   phrhist p
WHERE  p.phrhist_year = 2026;
```

**The fix — filter to posted only:**

```sql
-- RIGHT: only posted rows. Verify 'P' matches PTVPDIS at your
-- installation — some installations use different codes.
SELECT SUM(p.phrhist_gross) AS ytd_gross
FROM   phrhist p
WHERE  p.phrhist_year = 2026
  AND  p.phrhist_disp = 'P';
```

**Verify the local vocabulary before shipping:**

```sql
-- Pull the disposition codes for YOUR installation.
SELECT ptvpdis_code, ptvpdis_desc
FROM   ptvpdis
ORDER BY ptvpdis_code;
```

## Where intuition fails

1. **The disposition codes are installation-specific.** `'P'` for posted is common but not universal. Always confirm against `PTVPDIS` before hardcoding the filter value. Document the chosen value in a SQL comment so the next maintainer knows where to look.

2. **The bug is intermittent — it appears during calc windows.** Run the unfiltered query right after a payroll posts and the numbers look correct because everything is in `'P'`. Run it the day before the next payroll posts and the preliminary rows inflate the total. Reports that look right Monday but wrong Thursday are usually missing this filter.

3. **`PHRHIST_PICT_CODE` and `PHRHIST_PAYNO` identify the pay period.** Filtering by year is broad; filtering by `(phrhist_year, phrhist_pict_code, phrhist_payno)` gives a specific pay period. Combine disposition with these for any "what was paid in period X" report.

4. **The disposition filter belongs in the WHERE, not the ON.** Unlike `SPRIDEN_CHANGE_IND` from [[E2_spriden_change_ind]], PHRHIST is usually the FROM anchor of the query — not joined as a lookup — so the disposition predicate is a top-level WHERE condition. If PHRHIST is in a LEFT JOIN tail of a larger query, see [[E1_phantom_inner_join]] for the join-vs-where trap.

## The one-sentence takeaway

Every PHRHIST query needs `AND PHRHIST_DISP = 'P'`. In-progress payroll rows look identical to posted rows but represent amounts not yet paid. Verify the local posted code against `PTVPDIS` before shipping any payroll report.

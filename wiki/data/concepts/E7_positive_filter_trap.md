---
slug: E7_positive_filter_trap
track: E
track_name: "Where intuition fails"
title: "The `> 0` Trap — The Filter That Drops Reversals"
title_es: "La trampa de `> 0` — el filtro que elimina las reversas"
difficulty: 1
tags: [banner, phrhist, tbraccd, reversal, gotcha, filter-trap]
related: [E1_phantom_inner_join, E3_phrhist_disp, E5_soft_deletes, A1_pidm]
hook_en: "You add `AND phrhist_gross > 0` to your payroll report. The intent is defensive: exclude zero rows, count only real amounts. The effect is the opposite of defensive. You have silently dropped every payroll reversal — every void, every adjustment, every back-out. Your 'total gross earnings' now includes money that was keyed by mistake and reversed the next day. The filter that was supposed to protect the report broke it."
hook_es: "Agregas `AND phrhist_gross > 0` a tu reporte de nómina. La intención es defensiva: excluir filas en cero, contar solo montos reales. El efecto es lo opuesto a defensivo. Has eliminado silenciosamente cada reversa de nómina — cada anulación, cada ajuste, cada cancelación. Tu 'total de ingresos brutos' ahora incluye dinero que fue capturado por error y revertido al día siguiente. El filtro que debía proteger el reporte lo rompió."
takeaway_en: "Banner stores reversals as negative-amount rows. `WHERE amount > 0` silently drops every reversal while keeping the original — inflating totals by exactly the amount that was reversed. Let positives and negatives net in the SUM. Use `<> 0` only if you specifically need to exclude amount-of-zero rows."
takeaway_es: "Banner almacena las reversas como filas con monto negativo. `WHERE amount > 0` elimina silenciosamente cada reversa pero conserva la original — inflando los totales exactamente por el monto que fue revertido. Deja que positivos y negativos se neteen en el SUM. Usa `<> 0` solo si específicamente necesitas excluir filas con monto cero."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A waiter's end-of-shift tip jar full of cash beside a notebook showing positive entries (tips in, coral) and negative entries (tip-outs, amber); a confused calculation between gross and net at the bottom."
    scene: >-
      A restaurant's back-of-house counter at late-evening light, a glass
      tip jar full of crumpled bills front and center, a waiter's pocket
      notebook open beside it. The notebook page shows two columns of
      handwritten entries in different inks: a coral column labeled "Tips In"
      with positive amounts ($24, $18, $52, $36, $87, ...) summing at the
      bottom to "$487"; an amber column labeled "Tip-Outs" with negative
      entries ("-$95 to busser," "-$60 to bartender," "-$40 to food runner")
      summing to "-$195." At the very bottom of the page, a coral handwritten
      net total circled twice: "$292 — what I actually take home." A small
      calculator showing "487" on its LCD and a stub-pencil rest beside the
      notebook. Deep navy restaurant shadows behind the counter, warm amber
      kitchen light spilling across the notebook, coral accent on the circled
      net total. No people. Painterly, end-of-shift aesthetic. Conveys: the
      jar shows the gross; the net is what's left after the negative entries
      are paid out; filtering to "amount > 0" would report $487 as the
      take-home — wrong by exactly the $195 in tip-outs.
  - id: reversal_pair
    kind: svg
    beat: "what it really is"
    builder: e7_reversal_pair
    caption: "Two PHRHIST rows for the same employee and pay event: the original `+2,150.00` (coral) and the reversal `-2,150.00` (amber). Below, SUM with and without the `> 0` filter: filtered = $2,150 (wrong); unfiltered = $0 (right)."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You add `AND phrhist_gross > 0` to your payroll report. The intent is defensive: exclude zero rows, count only real amounts. The effect is the opposite of defensive. You have silently dropped every payroll reversal — every void, every adjustment, every back-out. Your "total gross earnings" now includes money that was keyed by mistake and reversed the next day. The filter that was supposed to protect the report broke it.

## The everyday analogy

A waiter ends a long evening shift and counts the tip jar. $487 in cash. They go home happy.

But that is not what they actually netted. The restaurant has a tip-out policy: at end of shift, the waiter shares a percentage with the busser, the bartender, and the food runner. The tip-outs are recorded in the same accounting system as the tips coming in — but as **negative entries**. Tips in: $487. Tip-outs: -$95 to busser, -$60 to bartender, -$40 to food runner. Net to the waiter: $292.

Now imagine the waiter's manager runs a report at end of month titled "Total tips collected." The report writer, trying to be safe, adds `WHERE amount > 0` to the SQL — "to exclude any zero entries." The report sums every positive tip and ignores every tip-out. The total reads $487 × the number of shifts. The waiters look like they're making more than they actually take home. Payroll reconciliation drifts. The bookkeeper cannot tie back to the bank deposit.

{{figure:hero}}

The `> 0` filter felt protective. It was deletion in disguise. Removing it lets the positives and negatives net correctly, and the total matches reality.

Banner has the same shape across every transactional table. `PHRHIST_GROSS` includes negative rows for payroll reversals. `TBRACCD_AMOUNT` includes negative rows for AR adjustments and refunds. Filtering `> 0` keeps the gross and silently drops the reversals. Your "Total Gross Earnings" or "Total Tuition Charged" report inflates by exactly the amount that was reversed — and the bug is invisible because every reversal happened to a real charge that is still in the report.

## What it really is

Banner stores **reversals as negative-amount rows**. A payroll line entered for $2,150 and then voided the next day produces TWO rows in `PHRHIST`: the original `+2,150.00` and the reversal `-2,150.00`. Both rows are real, both posted, both ledgered. The sum of the two is $0 — exactly the net effect of the reverse-and-rebill cycle. This is not a bug in Banner. It is the standard double-entry shape: every debit has a credit, every charge has a reversal, every adjustment nets to zero in the pair.

The `WHERE amount > 0` filter looks defensive — "only count positive amounts, exclude zeroes" — but it silently **drops** the reversal row while **keeping** the original. Result: every voided transaction appears in the total as if it were real.

{{figure:reversal_pair}}

The fix is simpler than the filter: remove it. `SUM(phrhist_gross)` already nets positive against negative. The total that comes out is the actual cash that moved. If you specifically need to exclude amount-of-zero rows (rows that represent non-events with no financial impact), use `<> 0` — which keeps negatives and drops only true zeroes.

The BSS SQL Explainer flags `PHRHIST_GROSS > 0` and similar patterns. The rule message: this filter drops reversals; use `<> 0` or omit the filter entirely.

The pattern generalizes beyond payroll. `TBRACCD_AMOUNT` (AR transactions) stores refunds as negatives. `RPRAWRD` (financial aid award activity) stores award decreases as negatives. Anywhere Banner records financial events that can be voided or adjusted, the `> 0` filter silently drops the reversals.

## See it — the diagram

Two PHRHIST rows side by side for the same employee, same pay event, same earnings code. The original row — coral, `+2,150.00` — the payroll line as keyed. The reversal row — amber, `-2,150.00` — the void posted the next day. Below them, two SUM results in large type: "SUM with `> 0` filter = $2,150.00" in amber (wrong — the gross survives, the reversal is gone), and "SUM without filter = $0.00" in coral (right — the pair nets to zero as it should). The visual makes the arithmetic obvious: dropping one row of a zero-sum pair inflates the total by exactly the dropped row's magnitude.

## Show me the code

**Bug — `> 0` filter drops reversals:**

```sql
-- WRONG: drops every payroll reversal silently.
-- Total gross is inflated by every voided payroll line.
SELECT SUM(p.phrhist_gross) AS ytd_gross
FROM   phrhist p
WHERE  p.phrhist_year = 2026
  AND  p.phrhist_disp >= '60'      -- final pay events only (good, see E3)
  AND  p.phrhist_gross > 0;        -- BUG: drops reversals
```

**Fix — let positives and negatives net:**

```sql
-- RIGHT: SUM nets positive payroll entries with their reversals.
-- The total matches the actual cash that left the bank.
SELECT SUM(p.phrhist_gross) AS ytd_gross
FROM   phrhist p
WHERE  p.phrhist_year = 2026
  AND  p.phrhist_disp >= '60';
```

**If you specifically want to exclude exact-zero rows:**

```sql
-- The defensive intent of "exclude zeros" without dropping reversals.
SELECT SUM(p.phrhist_gross) AS ytd_gross
FROM   phrhist p
WHERE  p.phrhist_year = 2026
  AND  p.phrhist_disp >= '60'
  AND  p.phrhist_gross <> 0;       -- excludes zero, keeps negatives
```

## Where intuition fails

1. **The bug looks safe because every reported amount is real.** No phantom rows appear; the inflation is from rows that actually existed and were validly reversed. The report isn't lying about what it shows — it is hiding what it is NOT showing. Reviewers see plausible numbers and approve. The reconciliation breakage surfaces weeks later when the Bursar or Payroll office cannot tie back to the bank.

2. **The same pattern affects `TBRACCD` (AR transactions), `RPRAWRD` (financial aid award activity), and any table where amounts can be reversed.** Filter `> 0` on AR-related reports silently drops every refund, every waiver, every adjustment. The Bursar's reconciliation breaks for the same reason payroll's did.

3. **`<> 0` is sometimes the right intent.** If you really do want to exclude amount-of-zero rows (because they represent non-events with no financial impact), `<> 0` does that without dropping reversals. Use it when the business rule explicitly cares about "non-zero amounts only" — but understand you are keeping negatives and the SUM will net them.

4. **The opposite trap — `< 0`-only reports — is equally wrong.** A "show only reversals" report that filters `phrhist_gross < 0` shows only the negative side of pairs, making refunds look like the entire transaction. If the business needs "reversed transactions," join the table to itself on the matching pair criteria (PIDM + pay event + earnings code) and show both sides together.

## The one-sentence takeaway

Banner stores reversals as negative-amount rows. `WHERE amount > 0` silently drops every reversal while keeping the original — inflating totals by exactly the amount that was reversed. Let positives and negatives net in the SUM. Use `<> 0` only if you need to exclude amount-of-zero rows specifically.

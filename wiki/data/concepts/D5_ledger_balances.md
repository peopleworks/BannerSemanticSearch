---
slug: D5_ledger_balances
track: D
track_name: "The craft of Argos"
title: "Ledger Balances You Can Prove: Three Finance Tables, One Sign, Every Total Tied"
title_es: "Saldos del ledger que se pueden probar: tres tablas de Finanzas, un signo y cada total cuadrado"
difficulty: 2
tags: [banner, finance, fgbgenl, fgbopal, fgbtrnd, normal-balance, reconciliation, argos, kpi, banded, gasb]
related: [K4_reports_inside, K3_form_as_data, K8_round_trip, D1_argos_parameters, E7_positive_filter_trap, G7_validate]
hook_en: "A college asked on the Evisions community forum for a GASB reporting DataBlock. We built one from three Banner Finance tables every site has, and proved every number before calling it done. One sign nearly got through. Read the operating ledger's detail with the general ledger's rule and about one key in five stops adding up, with no error anywhere."
hook_es: "Una universidad pidió en el foro de la comunidad de Evisions un DataBlock para los reportes GASB. Construimos uno con tres tablas de Banner Finance que tiene cualquier institución, y probamos cada número antes de darlo por terminado. Un signo casi se nos escapa. Si se lee el detalle del ledger operativo con la regla del ledger general, más o menos una clave de cada cinco deja de cuadrar, sin ningún error."
takeaway_en: "Banner Finance keeps the same money three ways, FGBGENL by period, FGBOPAL year to date and FGBTRND one posting at a time, so make the three agree before you trust any of them, and read FGBTRND's operating amounts as stored, because their sign is already in the number."
takeaway_es: "Banner Finance guarda el mismo dinero de tres maneras, FGBGENL por periodo, FGBOPAL acumulado del año y FGBTRND movimiento por movimiento: haz que las tres cuadren antes de confiar en cualquiera, y lee los montos operativos de FGBTRND tal como están guardados, porque el signo ya viene en el número."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "1:1"
    text_in_image: none
    caption: "One account, three records: the monthly statement, the running year-to-date sheet, and the register where one hand already wrote the minus sign."
    scene: >-
      A kitchen table in soft morning light, seen from slightly above. Three
      paper records of one household bank account lie side by side: on the
      left a printed monthly bank statement with a column of rows; in the
      middle a ruled sheet with a row of monthly columns, each column a
      running total; on the right an open checkbook register notebook with
      handwritten lines. In the register, two different handwritings: one
      writes plain numbers with a small mark in a side column, the other
      writes some numbers with a small coral minus sign in front of them.
      A small amber sticky note is stuck on the register's page edge. A
      pencil and a simple calculator rest beside the register. All writing
      is abstract marks, never legible letters or digits. No people, no
      logos. Painterly, warm cream tones, deep navy shadows, one coral
      accent, one amber accent.
  - id: three_ledgers
    kind: svg
    beat: "see it, the diagram"
    builder: d5_three_ledgers
    caption: "The same money three ways. FGBTRND's postings, summed, must equal FGBGENL period by period and FGBOPAL year to date."
  - id: sign_two_ways
    kind: svg
    beat: "where intuition fails"
    builder: d5_sign_two_ways
    caption: "Two FGBTRND rows. The general ledger stores the amount positive and the indicator gives the side; the operating ledger has already applied the sign, so applying it again turns the row around."
  - id: proof_chain
    kind: svg
    beat: "show me the code"
    builder: d5_proof_chain
    caption: "Five checks, each one against something Banner, or another of our outputs, computed on its own. Every one of them came back zero differences before we called the DataBlocks done."
status: written
author: "Pedro Hernández"
created: 2026-12-04
---

## The hook

In November a college asked on the Evisions community forum for a GASB reporting DataBlock: balances by fund and account, the raw material of the annual statements. We built two for an invented school, Harmony Falls Community College, from tables every Banner Finance site has. *Ledger Balances* gives the beginning balance, the activity and the ending balance of every fund and account through a period. *Ledger Transactions* gives every posting behind those numbers. Both have summary cards, a monthly chart and CSV reports, and Ledger Balances has a printable Banded report as well.

The SQL was the easy part. Proving it was most of the work. Banner keeps the same money in three tables, and they only agree when each is read by its own rules. One of those rules is a sign. Get it wrong and nothing fails. About one operating key in five stops adding up, and the gap grows with every month that closes.

## The everyday analogy

Think of one bank account and three records a careful household keeps of it.

The monthly statement lists, for each month, what came in and what went out, and it opens with the balance carried from last year. The year-to-date sheet on the fridge has one column per month, and each column holds the total so far, not just that month. The register is the notebook where every check and every deposit gets its own line.

{{figure:hero}}

Two people write in the register. One writes every amount as a plain number and marks a side column "in" or "out". The other writes withdrawals with a minus sign in front, and still marks the side column, out of habit. Read the second person's lines with the first person's rule and every withdrawal gets its minus applied twice and turns into a deposit. No line looks wrong. Only the total gives it away, and only if you compare it with the statement.

Banner Finance keeps the same three records of every fund, and one of them is that second register.

## What it really is

The table and column names below are Banner's; the behavior was measured on one Banner installation, read only, over fiscal years 2025 and 2026.

**FGBGENL, the general ledger, is the monthly statement.** One row per chart, fiscal year, fund, account and period, holding the debits (`FGBGENL_SUM_PERIODIC_DR`) and credits (`FGBGENL_SUM_PERIODIC_CR`) posted in that period. Period 00 is the beginning balance. Assets, liabilities, control accounts and fund balance live here.

**FGBOPAL, the operating ledger, is the year-to-date sheet.** One row per fund, organization, account and program, with fifteen columns, `FGBOPAL_00_YTD_ACTV` through `FGBOPAL_14_YTD_ACTV`. Each column is the total so far, so the ending balance through period 06 is the 06 column, and the activity is that column minus the 00 column. Revenues, labor, expenses and transfers live here.

**FGBTRND, the transaction detail, is the register.** One row per posting. `FGBTRND_LEDGER_IND` names the ledger, G for general and O for operating; in the operating ledger, field code '03' (`FGBTRND_FIELD_CODE`) is the actual activity, while budget and encumbrances post elsewhere. `FGBTRND_TRANS_AMT` is the amount and `FGBTRND_DR_CR_IND` the side.

Two lookups turn these rows into a report a person can read:

- **Normal balance.** Every account has one: `FTVACCT_NORMAL_BAL`, or its account type's `FTVATYP_NORMAL_BAL` when the account leaves it blank. Debit-normal accounts (assets, expenses) grow with debits; credit-normal ones (liabilities, fund balance, revenues) grow with credits. Ledger Balances shows general ledger amounts as debit minus credit, turned over for credit-normal accounts, so a liability that holds its usual balance reads positive. Operating amounts are shown as FGBOPAL stores them. Measured on one installation over two fiscal years: revenue, labor and expense rows read positive in 94 to 98 percent of cases, so FGBOPAL keeps those in their normal direction. Credit-normal transfer accounts, the transfers in, read negative in every row; our reading is that for transfers FGBOPAL keeps debits positive.
- **Sections.** Each account type points to one of Banner's internal account types (`FTVATYP_INTERNAL_ATYP_CODE`). The DataBlock names them: 10 Assets, 20 Liabilities, 30 Control accounts, 40 Fund balance, 50 Revenues, 60 Labor, 70 Expenses, 80 Transfers, 90 Fund additions, 95 Fund deductions.

Titles come from the validation tables in force today ([[A5_effective_dating]]) through LEFT JOINs, so a ledger row is never dropped because a title ended.

## See it, the diagram

The three tables are one set of facts at three grains. FGBTRND is the finest: summed by fund, account and period, the general ledger postings must give FGBGENL's debits and credits; summed by fund, organization, account and program, the operating postings must give FGBOPAL's year-to-date column. If either sum is off, one of the reports built on these tables is wrong, and the diagram does not tell you which. The check does.

{{figure:three_ledgers}}

## Show me the code

The sign lives in one expression in Ledger Transactions. This is the column as the DataBlock computes it, with `a.normal_bal` from the account lookup:

```sql
-- AMOUNT per FGBTRND posting; general ledger rows on the account's normal side
CASE WHEN d.fgbtrnd_ledger_ind = 'G'
     -- general ledger: stored positive, the indicator gives the side
     THEN CASE WHEN d.fgbtrnd_dr_cr_ind = 'C' THEN -1 ELSE 1 END
        * CASE WHEN a.normal_bal = 'C' THEN -1 ELSE 1 END
        * d.fgbtrnd_trans_amt
     -- operating ledger: the sign is already in the amount
     ELSE d.fgbtrnd_trans_amt END AS amount
```

Do not take that on trust. This is the check that settled it, as we ran it; put your fiscal year in `:fy`. It sums the operating postings per key and compares them with FGBOPAL's last year-to-date column:

```sql
-- Operating ledger: does the detail add up to FGBOPAL, key by key?
WITH t AS (SELECT fgbtrnd_fund_code fund, fgbtrnd_orgn_code orgn,
                  fgbtrnd_acct_code acct, fgbtrnd_prog_code prog,
                  SUM (fgbtrnd_trans_amt) amt                  -- as stored
             FROM fgbtrnd
            WHERE fgbtrnd_fsyr_code = :fy
              AND fgbtrnd_ledger_ind = 'O'
              AND fgbtrnd_field_code = '03'
            GROUP BY fgbtrnd_fund_code, fgbtrnd_orgn_code,
                     fgbtrnd_acct_code, fgbtrnd_prog_code),
     o AS (SELECT fgbopal_fund_code fund, fgbopal_orgn_code orgn,
                  fgbopal_acct_code acct, fgbopal_prog_code prog,
                  SUM (fgbopal_14_ytd_actv) amt
             FROM fgbopal
            WHERE fgbopal_fsyr_code = :fy
            GROUP BY fgbopal_fund_code, fgbopal_orgn_code,
                     fgbopal_acct_code, fgbopal_prog_code)
SELECT COUNT(*) AS keys,
       SUM (CASE WHEN ABS (NVL (t.amt, 0) - NVL (o.amt, 0)) >= 0.005
                 THEN 1 ELSE 0 END) AS keys_that_differ
  FROM t FULL OUTER JOIN o
    ON t.fund = o.fund AND t.orgn = o.orgn
   AND t.acct = o.acct AND t.prog = o.prog;
```

With the amount as stored, no key differed in either fiscal year. Swap `SUM (fgbtrnd_trans_amt)` for `SUM (CASE fgbtrnd_dr_cr_ind WHEN '-' THEN -fgbtrnd_trans_amt ELSE fgbtrnd_trans_amt END)`, the rule that looks right, and about one key in five differed in fiscal 2026. The query has no chart filter because our ledgers carry one chart; add one if yours carry several.

The general ledger has an older and simpler proof: debits equal credits. Within every fund, all periods together, debit minus credit must come to zero. With your chart in `:chart`:

```sql
-- General ledger: the books balance within every fund
SELECT COUNT(*) AS funds,
       SUM (CASE WHEN ABS (s) >= 0.005 THEN 1 ELSE 0 END) AS funds_not_balanced
  FROM (SELECT fgbgenl_fund_code,
               SUM (fgbgenl_sum_periodic_dr - fgbgenl_sum_periodic_cr) s
          FROM fgbgenl
         WHERE fgbgenl_coas_code = :chart AND fgbgenl_fsyr_code = :fy
         GROUP BY fgbgenl_fund_code);
```

No fund was out of balance in three fiscal years. Those two queries, and three more, form the chain every number in the DataBlocks hangs from. Each link compares our SQL with something Banner, or another of our outputs, computed on its own:

{{figure:proof_chain}}

1. **General ledger detail = FGBGENL**, debits and credits by fund, account and period: every key, two fiscal years.
2. **Operating detail = FGBOPAL**, by fund, organization, account and program: every key, two fiscal years.
3. **Debits = credits within each fund**: every fund, three fiscal years.
4. **Ledger Transactions summed over periods 01 to N = Ledger Balances' activity**, for every key in both ledgers, in five year-and-period cases, including periods not posted yet.
5. **The printed report = the cards and the exports.** Measured with the Banded report's own query and grouping: the Assets, Liabilities and Revenues section totals equal their summary cards, Labor plus Expenses equals the Expenses card, and the grand total equals the two CSV reports added together, in five cases.

On the form side, the fund filter is one line, repeated for each ledger:

```sql
-- the All funds box, checked when the form opens;
-- otherwise, the funds picked in the list
AND (NVL (:main_CB_all_funds, '0') = '1'
     OR g.fgbgenl_fund_code = :main_MC_fund)
```

Argos turns `= :main_MC_fund` into an IN list when the list allows several picks ([[D1_argos_parameters]]). Why the box and not "nothing picked means all" is the second trap below.

## Where intuition fails

{{figure:sign_two_ways}}

1. **The sign is in the number, sometimes.** In FGBTRND's general ledger rows the amount is stored positive and `D` or `C` gives the side. In its operating rows the amount already carries its sign: a `-` row is stored negative, and the indicator only repeats what the number says. Apply the indicator again, the habit the general ledger teaches, and those rows turn around. It is the same lesson as [[E7_positive_filter_trap]] from the other side: negative rows in Banner are real money, and every rule you apply to them must be checked against a total Banner keeps on its own.
2. **An empty list blanks the cards.** Our SQL said, at first, that no fund picked means every fund. Argos did not get that far: the KPI cards and the chart, whose datasets read the fund list, stayed blank while nothing was picked, and went blank again when every pick was cleared. An "All funds" check box, checked, did not help until one fund was picked. We saw it on our Argos server and have not found why. What worked was keeping the box and setting the list's Auto Select property, which the Argos help documents as selecting the first item, so the cards have a value to run with and the box makes that pick irrelevant. The lists that set the scope (chart, fiscal year, period) open with nothing picked on purpose: the form loads fast and the person decides.
3. **A copied band copies its print rules.** The Banded report started from an existing layout, emptied and refilled by a script ([[K4_reports_inside]], [[K8_round_trip]]). That layout's group footers had "At bottom of page" and "Force new page (after)" turned on, to start each group on a new page. Copied onto three group footers, they broke the page after every fund, section and ledger, and left pages blank. When you reuse a band, set every one of its print flags yourself.
4. **A grand total is a control total.** Assets plus liabilities plus revenues plus expenses, added as the report prints them, has no accounting meaning. It is still useful at the end of the report, because it equals the two CSV reports added together and so proves the printout and the exports hold the same rows. The report says so in a note under it, so nobody reads it as a financial figure.
5. **What we could not test: the GASB attributes.** Our chart has no GASB attribute values assigned, and the tables of Banner's GASB extract process (FGPGEXT) are empty here, so these DataBlocks stop at balances by fund and account. If your site runs that process, the delivered views FGVGDET, FGVGSRY and FGVGSBM read its output. In our copy FGVGSBM joins the fund attribute with inner joins, so a fund without one drops out of it but not out of FGVGSRY. Count both before you trust either ([[E1_phantom_inner_join]]).

## The one-sentence takeaway

Banner Finance keeps the same money three ways, FGBGENL by period, FGBOPAL year to date and FGBTRND one posting at a time, so make the three agree before you trust any of them, and read FGBTRND's operating amounts as stored, because their sign is already in the number.

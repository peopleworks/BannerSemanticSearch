---
slug: C4_legacy_joins
track: C
track_name: "From generic SQL to Banner"
title: "From (+) to ANSI — Retiring Oracle's Old Outer Join"
title_es: "De (+) a ANSI — retirando el outer join antiguo de Oracle"
difficulty: 2
tags: [oracle, ansi-join, legacy, plus-syntax, outer-join, banner-saas]
related: [C1_oracle_idioms, C3_oracle_to_postgres, E1_phantom_inner_join, B1_join_by_pidm]
hook_en: "You open an older Banner SR report and see `WHERE a.x = b.x(+)`. It looks like a typo. It is not. It is Oracle's pre-ANSI outer join syntax — the stick-shift of the SQL world. It still runs, but PostgreSQL won't accept it, and the modern world has moved on. Here is the translation."
hook_es: "Abres un reporte SR antiguo de Banner y ves `WHERE a.x = b.x(+)`. Parece un error tipográfico. No lo es. Es la sintaxis de outer join pre-ANSI de Oracle — la transmisión manual del mundo SQL. Todavía corre, pero PostgreSQL no la aceptará, y el mundo moderno ha seguido adelante. Aquí está la traducción."
takeaway_en: "Oracle's `(+)` in WHERE marks the optional side of an outer join. `a.x = b.x(+)` → `a LEFT JOIN b ON b.x = a.x`. `a.x(+) = b.x` → `a RIGHT JOIN b ON a.x = b.x`. `a.x(+) = b.x(+)` → `FULL OUTER JOIN`. WHERE conditions on the outer side must move INTO the ON clause during translation, or the rewrite silently converts the outer join back to an inner. PostgreSQL does NOT support `(+)` — every legacy Banner query using it must be rewritten before SaaS migration."
takeaway_es: "El `(+)` de Oracle en WHERE marca el lado opcional de un outer join. `a.x = b.x(+)` → `a LEFT JOIN b ON b.x = a.x`. `a.x(+) = b.x` → `a RIGHT JOIN b ON a.x = b.x`. `a.x(+) = b.x(+)` → `FULL OUTER JOIN`. Las condiciones WHERE en el lado externo deben moverse DENTRO de la cláusula ON durante la traducción, o la reescritura convierte silenciosamente el outer join de vuelta a inner. PostgreSQL NO soporta `(+)` — cada consulta legacy de Banner que lo use debe reescribirse antes de la migración SaaS."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A vintage stick-shift gear lever in worn leather on the left of the frame, a modern automatic shifter on the right; both attached to the same dashboard suggesting two cars side by side; a small instructor's card between them reading 'same destination, different effort.'"
    scene: >-
      A vintage car interior photographed from the driver's seat at golden hour,
      the camera angle wide enough to show two visible gear levers side by side:
      on the LEFT, a classic stick-shift with worn black leather knob and
      visible gear-pattern diagram showing 1-2-3-4-5-R, the clutch pedal visible
      on the floor below; on the RIGHT, a modern automatic shifter (P-R-N-D-3-2-1)
      in smooth chrome, no clutch pedal beside it. The dashboard between them
      holds a small handwritten instructor's card reading "same destination,
      different effort" in coral hand-lettering. Both shift patterns are clearly
      readable. Deep navy upholstery shadows, warm amber sunset through the
      windshield. No people. Painterly, vintage-car-interior aesthetic.
  - id: join_translation
    kind: svg
    beat: "what it really is"
    builder: c4_join_translation
    caption: "Three-row comparison: each row shows a legacy `(+)` form on the left, an arrow, and the ANSI JOIN equivalent on the right; rows for LEFT (a.x = b.x(+)), RIGHT (a.x(+) = b.x), and FULL OUTER (a.x(+) = b.x(+))."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You open an older Banner SR report and see `WHERE a.x = b.x(+)`. It looks like a typo. It is not. It is Oracle's pre-ANSI outer join syntax — the stick-shift of the SQL world. It still runs, but PostgreSQL won't accept it, and the modern world has moved on. Here is the translation.

## The everyday analogy

An older driver learned to drive on a manual transmission: clutch in, shift to first, ease off the clutch while feathering the gas, shift to second at 15 mph, third at 25, fourth at 35. Every drive is an exercise in coordination — left foot, right foot, right hand on the gear lever, eyes on the tachometer, ears tuned for engine strain. The driver who masters this can squeeze every advantage out of the engine. But it takes years to internalize.

A younger driver learns on automatic. They never touch the clutch. The car decides when to shift. The driver focuses on steering and brake and throttle and traffic — the same outputs, far less mental overhead. The automatic transmission handles the gear math. It is the modern default. Driver's ed classes barely teach manual anymore.

{{figure:hero}}

Oracle's `(+)` outer-join syntax is the stick-shift of the SQL world. Before the ANSI JOIN standard, Oracle had its own way to express outer joins: a trailing `(+)` on the optional side of an equality predicate in the WHERE clause. It worked, it was Oracle-specific, and a generation of Banner SQL writers learned it as the default. The ANSI JOIN syntax (`LEFT JOIN ... ON ...`) is the automatic transmission — same output, less mental overhead, easier to read, easier to modify, supported by every modern database.

Most modern Banner SQL today uses ANSI JOIN. But the legacy code base — older SR reports, older DataBlocks — is full of `(+)`. Reading them requires the stick-shift mental model. Maintaining them is fine. Porting them to PostgreSQL (the SaaS migration target) requires translating every `(+)` to ANSI JOIN — because PostgreSQL does not support the stick-shift at all.

## What it really is

The `(+)` syntax marks the OPTIONAL side of an equality predicate. `WHERE a.x = b.x(+)` means "keep all rows of `a`, with matching `b` rows where they exist; otherwise `b`'s columns are NULL." Functionally a LEFT JOIN.

**The translation table:**
- `WHERE a.x = b.x(+)` → `a LEFT JOIN b ON b.x = a.x`
- `WHERE a.x(+) = b.x` → `a RIGHT JOIN b ON a.x = b.x` (or refactor to LEFT for readability)
- `WHERE a.x(+) = b.x(+)` → `a FULL OUTER JOIN b ON a.x = b.x` (rare; technically not supported in older Oracle)

**WHERE conditions on the OUTER side must move INTO the ON clause when rewriting.** This is the same trap as [[E1_phantom_inner_join]]: `WHERE a.x = b.x(+) AND b.y(+) = 'X'` — the `(+)` on `b.y` is required to preserve outer-join semantics. The ANSI rewrite must move that filter inside ON: `a LEFT JOIN b ON b.x = a.x AND b.y = 'X'`. If you leave it in WHERE, the rewrite silently converts the LEFT JOIN back to an INNER.

{{figure:join_translation}}

**Limitations of `(+)`:**
- Cannot express FULL OUTER JOIN cleanly.
- Cannot be combined with ANSI JOIN syntax in the same query.
- Cannot use complex conditions — `(+)` must be on a column reference, not an expression.
- Not supported by PostgreSQL — see [[C3_oracle_to_postgres]].

## See it — the diagram

Three rows, each a translation pair. Row 1: `WHERE a.x = b.x(+)` → `a LEFT JOIN b ON b.x = a.x`. Row 2: `WHERE a.x(+) = b.x` → `a RIGHT JOIN b ON a.x = b.x` (with a small note: "prefer refactor to LEFT"). Row 3: `WHERE a.x(+) = b.x(+)` → `a FULL OUTER JOIN b ON a.x = b.x`. The visual is the gear-shift pattern diagram — three legacy positions mapped to their modern equivalents — rendered as a SQL reference card.

## Show me the code

**Case 1: simple LEFT JOIN:**
```sql
-- Legacy Oracle (+):
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g, stvmajr m
WHERE  g.sgbstdn_majr_code_1 = m.stvmajr_code(+);

-- ANSI JOIN rewrite:
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g
LEFT JOIN stvmajr m ON m.stvmajr_code = g.sgbstdn_majr_code_1;
```

**Case 2: filter on the outer side — must move INTO ON:**
```sql
-- Legacy Oracle (+) with filter on outer side:
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g, stvmajr m
WHERE  g.sgbstdn_majr_code_1 = m.stvmajr_code(+)
  AND  m.stvmajr_valid_major_ind(+) = 'Y';     -- (+) preserves outer-join

-- ANSI rewrite: filter belongs INSIDE the ON clause
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g
LEFT JOIN stvmajr m
       ON  m.stvmajr_code         = g.sgbstdn_majr_code_1
       AND m.stvmajr_valid_major_ind  = 'Y';     -- filter in ON
```

**Case 3: the WHERE-vs-ON bug — same trap as E1:**
```sql
-- BUG (legacy): filter without (+) on outer side
-- silently converts the outer join to an inner.
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g, stvmajr m
WHERE  g.sgbstdn_majr_code_1 = m.stvmajr_code(+)
  AND  m.stvmajr_valid_major_ind = 'Y';     -- NO (+) — kills outer join

-- ANSI rewrite of the BUG (still wrong):
SELECT s.spriden_id, m.stvmajr_desc
FROM   sgbstdn g
LEFT JOIN stvmajr m ON m.stvmajr_code = g.sgbstdn_majr_code_1
WHERE  m.stvmajr_valid_major_ind = 'Y';     -- WHERE rejects NULL rows
```

The bug exists in BOTH dialects — see [[E1_phantom_inner_join]] for the full discussion. The fix in both: move the filter to ON.

## Where intuition fails

1. **You cannot mix `(+)` and ANSI JOIN in the same query.** Oracle rejects it. When refactoring an older query, you must rewrite ALL the `(+)` in one pass. Cannot incrementally migrate.

2. **`(+)` on both sides of a predicate is unusual.** Some Oracle versions accept `a.x(+) = b.x(+)` as syntactic sugar for FULL OUTER JOIN; others reject it. Avoid this pattern. Use `FULL OUTER JOIN` directly.

3. **`(+)` does not support complex predicates.** The marker must be on a column reference, not on an expression or function call. `WHERE a.x = NVL(b.x(+), 0)` does not work. ANSI JOIN has no such limitation.

4. **PostgreSQL does NOT support `(+)`.** Every legacy Banner query using `(+)` must be rewritten to ANSI JOIN before the SaaS migration to PostgreSQL. Audit your DataBlocks early — search for `(+)` across every report; it is a well-defined, unblockable task.

## The one-sentence takeaway

Oracle's `(+)` in WHERE marks the optional side of an outer join. `a.x = b.x(+)` → `a LEFT JOIN b ON b.x = a.x`. `a.x(+) = b.x` → `a RIGHT JOIN b ON a.x = b.x`. WHERE conditions on the outer side must move INTO the ON clause during translation, or the rewrite silently converts the outer join back to an inner. PostgreSQL does NOT support `(+)` — every legacy Banner query using it must be rewritten before SaaS migration.

---
slug: E4_listagg_overflow
track: E
track_name: "Where intuition fails"
title: "LISTAGG Overflow — The List That Silently Truncates"
title_es: "Overflow de LISTAGG — la lista que se trunca en silencio"
difficulty: 2
tags: [banner, listagg, oracle, varchar2, overflow, ora-01489, gotcha]
related: [E1_phantom_inner_join, E2_spriden_change_ind, A1_pidm]
hook_en: "You run a security report listing every role per user. The output looks fine — every user has a role list, every list looks plausible. But the user with 80 roles has only 47 in your output. The rest were truncated. No error fired. No warning appeared. You have shipped a report with missing data, and the only way to discover it is to count the commas by hand."
hook_es: "Ejecutas un reporte de seguridad listando cada rol por usuario. El resultado se ve bien — cada usuario tiene su lista de roles, cada lista parece plausible. Pero el usuario con 80 roles solo muestra 47 en tu salida. El resto fue truncado. No hubo error. No apareció advertencia. Has entregado un reporte con datos faltantes, y la única forma de descubrirlo es contar las comas a mano."
takeaway_en: "LISTAGG silently truncates when the concatenated string exceeds 4000 bytes. Use `LISTAGG(...) ON OVERFLOW TRUNCATE WITH COUNT` on every LISTAGG that could grow. The `(N more)` indicator is the difference between a known incomplete list and an invisible one."
takeaway_es: "LISTAGG trunca silenciosamente cuando el string concatenado excede 4000 bytes. Usa `LISTAGG(...) ON OVERFLOW TRUNCATE WITH COUNT` en cada LISTAGG que pueda crecer. El indicador `(N más)` es la diferencia entre una lista incompleta conocida y una invisible."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "A yellow school bus pulling away from a curb, full to capacity; a handful of children left standing at the curb watching the bus leave. A sign on the bus reads 'CAPACITY 60'; the kids on the curb count to 15."
    scene: >-
      A small-town curb in front of an elementary school at afternoon light,
      a long yellow school bus pulling away from the curb mid-frame, dust
      rising in its wake. The bus windows are full of seated children — every
      seat taken. On the curb, fifteen children stand alone, backpacks on,
      watching the bus leave — a few with raised hands as if to flag it down.
      A coral chalkboard-style sign on the back of the bus reads "CAPACITY
      60." A small handwritten cardboard sign propped on the sidewalk reads
      "+12 left behind" in amber pencil. Deep navy shadows under the school's
      corrugated awning, amber afternoon sun raking down the street between
      trees. The children are silhouettes or seen from behind — no clearly
      visible faces. Painterly, small-town-American aesthetic. Conveys: the
      bus took everyone it could fit; the rest were left behind silently with
      no announcement — exactly what LISTAGG does pre-12.2.
  - id: overflow_anatomy
    kind: svg
    beat: "what it really is"
    builder: e4_overflow_anatomy
    caption: "A horizontal bar at 4000 bytes; below it, 75 small chips (roles) being concatenated left-to-right; the chips that fit are coral, the chips that overflow are amber and gray, with a small '(15 more)' tail appended where the ON OVERFLOW TRUNCATE WITH COUNT clause would emit."
status: written
author: "Pedro Hernández"
created: 2026-05-26
---

## The hook

You run a security report listing every role per user. The output looks fine — every user has a role list, every list looks plausible. But the user with 80 roles has only 47 in your output. The rest were truncated. No error fired. No warning appeared. You have shipped a report with missing data, and the only way to discover it is to count the commas by hand.

## The everyday analogy

The yellow school bus pulls up at the elementary school at 3 PM. The bus has 60 seats. There are 60 kids waiting at the curb — perfect. Everyone gets on, the driver pulls away, every parent picks up their kid at the next stop.

Now picture the same bus on the first day of the new school year. Enrollment was higher than the district planned. There are 75 kids at the curb. The driver does not have time to call dispatch. He waves the kids on. Sixty climb aboard. The driver closes the door and pulls away. **The remaining 15 kids stand at the curb watching the bus leave.** The driver does not announce "I left 15 kids behind." The bus goes about its route. The parents at the next stop see their kids and go home satisfied — until a phone call from the abandoned 15 at the original school's office an hour later.

{{figure:hero}}

`LISTAGG` is the bus. The 4000-byte `VARCHAR2` limit is the 60 seats. The rows being concatenated are the kids. On a small dataset everyone fits — no problem visible. On a big dataset, some rows silently fall off the back of the result. Pre-12.2 Oracle is the driver who waves people on and pulls away without counting. Post-12.2 Oracle is the dispatcher who calls the driver and says "stop, there's a problem" — louder, but the bus stops moving until you fix it.

The fix is the same the bus district would adopt: a sign saying "12 students could not board." That is `LISTAGG(...) ON OVERFLOW TRUNCATE WITH COUNT` — the truncated output ends with `(12 more)` so at least you know data was dropped.

## What it really is

`LISTAGG(expr, separator) WITHIN GROUP (ORDER BY ...)` is Oracle's aggregate that concatenates rows into a delimited string. It is used like `SUM` or `COUNT` but produces a string — a comma-separated list of courses per student, roles per user, fund codes per position, advisors per term. Security reports (`GURACLS`-based role listings) hit this limit constantly because a single user can belong to dozens of classes.

**The 4000-byte limit** comes from `VARCHAR2`'s SQL-context maximum length. PL/SQL allows 32K, but SQL contexts — including Argos DataBlock SQL and most reporting tools — cap at 4000 bytes. A concatenated list that exceeds this triggers the overflow.

**Pre-12.2 behavior:** silent truncation. The result string is whatever fit in 4000 bytes. No warning. No error. The report looks correct because every row has a value; the reader has no signal that the value is incomplete. The only way to detect the truncation is to count the items yourself.

**Post-12.2 default behavior:** Oracle raises `ORA-01489: result of string concatenation is too long` and the query fails. Loud failure beats silent failure — but neither is acceptable in production.

**The fix:** `ON OVERFLOW TRUNCATE [WITH COUNT | WITHOUT COUNT]`. Gracefully truncates at the byte limit. `WITH COUNT` appends a `(N)` indicator showing how many rows were dropped. `TRUNCATE` is the keyword every report writer should use on any LISTAGG that could grow beyond a handful of rows.

{{figure:overflow_anatomy}}

Real Banner places where LISTAGG hits the limit: security reports listing roles per user, advisor lists per student over multiple terms, course lists per student (`SHRGRDE` aggregated), fund lists per position (`NBRPLBD`), historical name lists per PIDM (`SPRIDEN` without `change_ind` — see [[E2_spriden_change_ind]]).

## See it — the diagram

The 4000-byte bar is the hard ceiling. Seventy-five chips — each a role code — are being concatenated left-to-right, comma-separated. The first ~55 chips fit inside the bar, coral-colored, visible in the output. The chips beyond the bar are amber and gray — concatenated, but dropped. With the `ON OVERFLOW TRUNCATE WITH COUNT` clause, a small `(15 more)` tail is appended at the truncation point. Without it, the string just stops. The diagram is the same for both Oracle versions; only whether the truncation is silent or accompanied by the `(N)` indicator changes.

## Show me the code

**The bug — naive LISTAGG, no overflow handling:**

```sql
-- WRONG: silently truncates if the role list exceeds 4000 bytes.
-- (Pre-12.2 Oracle.) Post-12.2 Oracle errors with ORA-01489.
-- Either way, the report breaks invisibly or loudly.
SELECT g.guracls_userid,
       LISTAGG(g.guracls_class_code, ', ')
         WITHIN GROUP (ORDER BY g.guracls_class_code) AS role_list
FROM   guracls g
GROUP BY g.guracls_userid;
```

**The fix — ON OVERFLOW TRUNCATE WITH COUNT:**

```sql
-- RIGHT: truncates gracefully, appends '(N more)' so the reader
-- knows data was dropped. Available in Oracle 12.2 and later.
SELECT g.guracls_userid,
       LISTAGG(g.guracls_class_code, ', '
               ON OVERFLOW TRUNCATE '...' WITH COUNT)
         WITHIN GROUP (ORDER BY g.guracls_class_code) AS role_list
FROM   guracls g
GROUP BY g.guracls_userid;
```

**Check your Oracle version before assuming `ON OVERFLOW` works:**

```sql
SELECT version, version_full FROM product_component_version
WHERE  product LIKE 'Oracle%';
```

## Where intuition fails

1. **The truncation is silent pre-12.2.** Reports built before a database upgrade hide the bug. Post-upgrade, those same reports start raising `ORA-01489` and operations teams scramble. Audit every LISTAGG in your codebase before the upgrade — add `ON OVERFLOW TRUNCATE` defensively.

2. **`WITH COUNT` vs `WITHOUT COUNT` matters for reconciliation.** `WITH COUNT` ends the truncated list with `... (12)` — a visible signal that data was dropped. `WITHOUT COUNT` just stops, no indicator. Use `WITH COUNT` unless the consumer report's display logic cannot handle the trailing indicator.

3. **The 4000-byte limit is bytes, not characters.** Multi-byte characters (UTF-8 accented characters in Spanish names) count for more than one byte. A list of 600 names in plain ASCII might fit; the same 600 names with accents may overflow. Test with your actual data character set.

4. **Sorting affects which rows survive truncation.** `WITHIN GROUP (ORDER BY x)` controls the concatenation order. The truncated output keeps the FIRST rows by that ordering and drops the LAST. If the business cares about specific items appearing (e.g. "always show the primary advisor"), sort to put those first — or filter to the most-important subset before aggregating.

## The one-sentence takeaway

`LISTAGG` silently truncates when the concatenated string exceeds 4000 bytes. Use `LISTAGG(...) ON OVERFLOW TRUNCATE WITH COUNT` on every LISTAGG that could grow. The `(N more)` indicator is the difference between a known incomplete list and an invisible one.

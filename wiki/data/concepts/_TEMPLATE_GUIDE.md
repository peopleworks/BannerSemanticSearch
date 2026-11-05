---
slug: G0_short_slug
track: G
track_name: "Building a college warehouse"
type: guide              # this is what turns on Step N of M + prev/next
order: 0                 # the position within the playbook (1, 2, 3, ...)
title: "Step Title — the imperative verb form"
title_es: "Título del paso — en forma imperativa"
difficulty: 2
tags: [warehouse, kimball, windmill]
related: [F1_why_a_warehouse, F2_facts_dimensions]
hook_en: "One line that says what this step accomplishes."
hook_es: "Una línea que dice qué logra este paso."
takeaway_en: "The one sentence to remember when you've finished this step."
takeaway_es: "La única frase para recordar al terminar este paso."
# Guide articles use the same figures system. 2–4 figures is typical:
# one diagram of the structure being built, one of how it slots into the bus.
figures:
  - id: structure
    kind: svg
    beat: "build it"
    builder: g0_structure
    caption: "The piece you build in this step."
status: planned          # planned | drafted | written
author: "Pedro Hernández"
created: 2026-05-24
---

## Goal

What you will have built when this step is done. One paragraph. Concrete:
a named table, a Windmill flow, a verified row count.

## Before you start

What must already exist — previous steps, source tables, credentials. Link
the prereqs with `[[xref]]`. If a Banner concept is needed (PIDM, effective
dating), point at the Track A article that teaches it.

## Build it

The step-by-step build. SQL, Windmill flow YAML, screenshots if needed. Keep
it small and runnable — a reader should be able to execute this on a copy of
Banner and end with the artifact named in Goal.

{{figure:structure}}

```sql
-- The smallest real example, in real Banner objects.
SELECT ...
FROM   ...;
```

## Verify against Banner

How you confirm the warehouse agrees with Banner. A reconciliation query, a
count comparison, a sample audit. Reconciliation is what makes the warehouse
trustable — every step gets one.

```sql
-- The check that proves it.
SELECT COUNT(*) FROM warehouse.dim_position
MINUS
SELECT COUNT(*) FROM banner.nbbposn WHERE ...;
```

## Watch out

The gotchas specific to this step. Soft deletes, effective dates, NULL keys,
late-arriving dimensions, the Argos report you might be tempted to copy that
will mislead you. Concrete, numbered, short.

## The one-sentence takeaway

One line. The same as `takeaway_en` in the frontmatter.

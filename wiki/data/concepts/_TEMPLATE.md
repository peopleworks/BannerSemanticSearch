---
slug: X0_short_slug
track: X
track_name: "Track name from _README.md"
title: "Article Title — the memorable subtitle"
title_es: "Título del artículo — el subtítulo memorable"
difficulty: 1            # 1 = first day, 2 = comfortable, 3 = advanced
tags: [tag-one, tag-two]
related: [E1_phantom_inner_join]   # other slugs to cross-link
hook_en: "One provocative line that makes the reader want the answer."
hook_es: "Una línea provocadora que da ganas de saber la respuesta."
takeaway_en: "The one sentence to remember."
takeaway_es: "La única frase para recordar."
# Figures: 3-5 per article, placed inline at the beat they serve.
# raster -> made outside the repo (gpt-image-2 / Gemini) from house style + scene.
# svg    -> made by src/figures.py, function named <slug-prefix>_<id>.
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"               # 16:9 hero | 1:1 panel
    text_in_image: none          # none | "up to 3 words"
    caption: "One line shown under the image."
    scene: >-
      Describe the single scene in plain English. One idea, one image. Use the
      metaphor from beat 2 of the body.
  - id: anatomy
    kind: svg
    beat: "what it really is"
    builder: x0_anatomy          # function in src/figures.py
    caption: "One line shown under the diagram."
status: planned          # planned | drafted | written
author: "Pedro Hernández"
created: 2026-05-21
---

## The hook

One short paragraph. End it pointing at what the article will give them.

## The everyday analogy

The physical, familiar thing. Spend real words here — the analogy carries the
whole article.

{{figure:hero}}

## What it really is

The Banner/Argos mechanism, in plain words. Map each part back to the analogy.

{{figure:anatomy}}

## See it — the diagram

A short paragraph that the diagram pays off.

## Show me the code

The smallest real example, in actual Banner objects (`spriden`, `sfrstcr`,
`gobeacc`, …). Annotate it with comments.

## Where intuition fails

The gotcha. Number them if there are several. This is the beat readers
remember — make it concrete.

## The one-sentence takeaway

One line. The same as `takeaway_en` in the frontmatter.

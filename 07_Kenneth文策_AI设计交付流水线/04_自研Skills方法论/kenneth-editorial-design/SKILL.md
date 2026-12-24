---
name: kenneth-editorial-design
description: High-aesthetic, template-free graphic, presentation, and brand layout system for Kenneth Studio. Use whenever designing high-end PPT decks, editorial slides, brand proposals, posters, Xiaohongshu showcase spreads, or visual layouts that require 12-column asymmetric grids, Gestalt proximity without bordered boxes, strict typographic hierarchy, and master design movement styling (starting with Contemporary Oriental Whitespace).
---
# kenneth-editorial-design

High-aesthetic editorial layout and visual system built to eliminate template clutter across presentations, brand proposals, posters, and showcase spreads.

## Summary

This skill enforces structural discipline (12-column asymmetric grids, Gestalt proximity, controlled page pacing) paired with modular style references so every deliverable looks like an intentional publication rather than a decorated template.

## When to Use

- Designing high-end PPT decks, commercial BPs, brand proposals, or design-school critiques
- Creating editorial posters, lookbooks, or Xiaohongshu visual showcase spreads
- Refactoring cluttered, box-heavy slides into breathable, gallery-grade layouts
- Applying a specific master design movement (load the matching file in `references/`)

## Core Structural & Layout Rules

Apply these four structural laws across all styles unless a specific movement reference overrides them:

1. **12-Column Asymmetric Grid (Josef Muller-Brockmann)**
   - Divide every canvas into a 12-column grid with consistent outer margins, gutters, and horizontal flowlines.
   - Never default to repetitive 50/50 left-right splits across consecutive pages. Use asymmetric spans (`4+8`, `3+9`, `5+7`, `3+6+3`, or full-width 12-column horizontal bands).
   - Start and end all elements inside column fields, never inside gutters.

2. **Controlled Variation & Pacing (Editorial Rhythm)**
   - Consistency does not mean repeating the same slide skeleton. Across an 8-page deck, alternate at least 5 distinct structural skeletons (full-bleed hero, single-KPI manifesto, asymmetric split, full-width horizontal band, borderless matrix or quadrant).
   - Use deliberate grid-breaking (full-bleed photography or oversized display type crossing columns) sparingly, at most 1-2 times per deck for focal tension.

3. **Gestalt Proximity & Zero-Box Hierarchy**
   - Group information using spacing ratios instead of containers: keep intra-group spacing at least 2.5x smaller than inter-group spacing, and lock elements to shared invisible alignment axes.
   - Use `0.5px` hairlines or subtle tonal bands to separate sections. Avoid rounded-corner bordered cards, pill navigation bars, and heavy drop shadows.

4. **Strict 4-Tier Typographic Scale**
   - Limit each page to 4 clear roles: Display Title, Section Heading, Body Copy, and Micro-Caption/Metadata.
   - Allow only one primary visual anchor per page. Never enlarge multiple competing stats to the same oversized scale on one slide.

## Anti-Template Guardrails

- **No cheap 3D or glow effects**: Never use 3D metallic bevel text, neon outer glows, lens flares, or particle arcs. Typography gains tension from scale contrast, weight, tracking, and alignment.
- **No decorative clipart**: Use restrained, natural-light editorial photography or crisp single-color vector geometry.
- **No crammed canvases**: Preserve 35%-55% open negative space so the reader's eye has a clear entry point and scanning path.

## Style Modules (`references/`)

Load the relevant style file before designing:

- `references/01_modern_zen.md` - Contemporary Oriental Aesthetics (3 branches: Warm Xuan Paper / Obsidian Lacquer / Celadon Mist) (active)
- `references/02_minimalist_tech.md` - Minimalist Tech & Functional Industrial Design (3 branches: Braun Matte Aluminum / Vercel Titanium Dark / Industrial Spec Sheet) (active)
- `references/03_swiss_international.md` - Swiss International Typographic Style (3 branches: Zurich Classic Red / Cobalt Blueprint / Basel High-Contrast) (active)
- Planned expansions: Editorial Magazine (`04`), Neo-Brutalism (`05`)

## Visual QA Checklist

Before finalizing any deliverable, inspect rendered outputs page by page:

- Verify zero text overlaps with photography subjects or margins.
- Verify no repetitive consecutive skeletons (e.g., three identical 2-column slides in a row).
- Verify margins, flowlines, and hairline rules align across pages.

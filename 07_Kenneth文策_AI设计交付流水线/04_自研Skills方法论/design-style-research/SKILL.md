---
name: design-style-research
description: Autonomous meta-learning workflow for researching, distilling, and codifying new visual design movements, layout systems, or creative disciplines. Use whenever the user asks to learn a new design style (such as Swiss International, Editorial Magazine, Minimalist Tech, or Neo-Brutalism), study top masters, benchmark high-demand creative topics, or expand a design skill library.
---
# design-style-research

A structured 5-step research and distillation workflow for mastering new design movements from primary sources and converting abstract aesthetics into repeatable, production-ready rules.

## Summary

This skill prevents superficial trend-copying by pairing real-world market demand research with primary-source study of master designers, then translating qualitative taste into measurable grid, color, typography, and QA parameters.

## When to Use

- Learning a new visual design style or historical movement before building deliverables
- Studying layout architecture, grid systems, or visual psychology principles
- Benchmarking high-demand topics for presentations, branding, or social showcase series
- Expanding `kenneth-editorial-design` with a new verified style module

## 5-Step Autonomous Learning Loop

1. **Market & Scenario Calibration**
   - Search current industry reports, design competitions, and commercial trends to identify high-demand, high-value topics where the target style creates immediate differentiation.
   - Verify who the dual audience is (e.g., high-aesthetic students vs. commercial brand/BP clients) and what pain points existing templates fail to solve.

2. **Primary-Source Master Tracing**
   - Identify 2-4 foundational masters, studios, or seminal books for the movement (avoid generic tutorial blogs).
   - Search and read full articles, interviews, museum exhibition notes, or design theory texts to extract core philosophical principles and structural rules.

3. **Translate Taste into Quantifiable Parameters**
   - Convert abstract adjectives ("clean", "airy", "high-end") into concrete engineering constraints:
     - **Grid & Proportions**: Column count (e.g., 12-column), asymmetric span ratios, whitespace target percentage, intra- vs. inter-group spacing ratios.
     - **Color System**: Exact hex roles (canvas, tonal band, primary ink, muted ink, accent, micro-highlight percentage cap).
     - **Typography**: Font pairing, weight limits, tracking ranges, strict hierarchy tiers.
     - **Imagery & Charts**: Lighting/color-grading rules and chart ink-density limits.

4. **Define an Explicit Anti-Pattern Guardrail**
   - List the exact visual clichés that make beginners' attempts look cheap or templated in this style (e.g., fake ink splatters in Zen design, unaligned boxes in Swiss design) so execution stays disciplined.

5. **Prototype, Pixel-Audit & Codify**
   - Build a complete multi-page reference project testing varied page skeletons.
   - Inspect every rendered page visually for overlap, clipping, repetitive structure, or weak hierarchy, then refine until clean.
   - Save the distilled rules as a new modular reference file (e.g., inside `kenneth-editorial-design/references/`) and update the skill registry.

## Gotchas

- Do not stop at surface aesthetics (colors and fonts) while ignoring structural grid and pacing rules.
- Do not rely on short search snippets when primary articles or exhibition texts are available; browse full sources before codifying rules.
- Keep distilled reference files concise and actionable so downstream agents can load them without context bloat.

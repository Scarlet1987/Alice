---
name: "Alice — Enchanted Forest Roleplay"
description: "Dark forest-green and muted-gold editorial UI for Alice, a mobile-first local-server roleplay PWA with literary serif headings and tactile card panels."
---

## Overview

Alice is a personal, local-server roleplay PWA designed with an enchanted woodland editorial aesthetic. Deep forest-green surfaces (`#071911` and `#0e291d`) create a calm, immersive stage for storytelling, while muted antique gold (`#c9a24d`) highlights active selections, quest badges, and model readiness gauges.

The interface prioritizes **mobile-first single-column clarity** at 390px width—stacking all panels vertically with full-width readable text, wrapped category tabs that never clip off-screen, and generous tap targets—while its modular panel structure expands cleanly into multi-column grids on tablets and desktops.

## Colors

The palette preserves the signature dark forest-green ground (`#071911`), elevated panel surface (`#0e291d`), and muted gold accent (`#c9a24d`), paired with crisp sage-tinted off-white text (`#E0F6E8`) and muted moss labels (`#9BB0A3`) for effortless reading in low-light environments.

- **Ground & Surfaces:** `#071911` (`forest-ground`) anchors the viewport; `#0e291d` (`forest-panel`) defines primary cards and panels; `#1B3629` (`forest-elevated`) marks interactive controls and nested cards.
- **Accent:** `#c9a24d` (`muted-gold`) is reserved for active borders, quest tags, ATB readiness bars, and selected dropdowns.
- **Interactive Primary:** `#145A38` (`forest-active`) highlights active category tabs and primary creation actions (`+ New`).

```yaml
colors:
  forest-ground: "#071911"
  on-forest-ground: "#E0F6E8"
  forest-panel: "#0e291d"
  on-forest-panel: "#E0F6E8"
  forest-elevated: "#1B3629"
  on-forest-elevated: "#E0F6E8"
  forest-active: "#145A38"
  on-forest-active: "#FFFFFF"
  muted-gold: "#c9a24d"
  on-muted-gold: "#071911"
  forest-border: "#22342B"
  forest-border-strong: "#324C3F"
  text-muted: "#9BB0A3"
  text-subtle: "#7A9787"
  gold-soft: "#CDA650"
  gold-tint: "#402D00"
  error: "#BA1A1A"
  on-error: "#FFFFFF"
```

## Typography

Literary **EB Garamond** brings storybook warmth to panel titles, character names, and stage headings, paired with **Varela Round** for clean, legible body copy, category tabs, and action buttons on mobile screens. **Spline Sans Mono** handles tabular counters (`0 / 100`, `3 ITEMS`, `x1`) so gauges and inventory quantities align cleanly.

```yaml
typography:
  display-lg:
    fontFamily: "EB Garamond"
    fontSize: 36px
    fontWeight: 600
    lineHeight: 42px
    letterSpacing: -0.25px
  display-lg-mobile:
    fontFamily: "EB Garamond"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "EB Garamond"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: 0px
  headline-md:
    fontFamily: "EB Garamond"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Varela Round"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Varela Round"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Varela Round"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Varela Round"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Varela Round"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.6px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

A **mobile-first single-column vertical stack** at `390px` ensures every panel—Stage, Adventure, Party, Pocket in Space Time, and Quest Log—renders at full width (`w-full`) with zero horizontal text compression or narrow word ribbons.

- **Wrapping Navigation:** Category and sub-tabs use `flex-wrap` with balanced `8px` gaps so every tab wraps cleanly onto rows without clipping off the right edge.
- **Responsive Expansion:** On `md` (`768px`) and `lg` (`1024px+`) breakpoints, the same modular panels expand into a 2- or 3-column grid backed by the single local server.
- **Touch Targets:** Action buttons and status rows maintain at least `44px` minimum tap height with `8px`–`12px` spacing between adjacent controls.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 20px
  page-margin: 16px
```

## Elevation & Depth

Hierarchy is established through **tonal layering** and **hairline borders** rather than heavy drop shadows. Panels sit at `#0e291d` (`forest-panel`) against the `#071911` (`forest-ground`) canvas, framed by crisp `1px` `#22342B` (`forest-border`) outlines. Active cards and selected controls receive a `1px` `#c9a24d` (`muted-gold`) border.

## Shapes

Softly rounded corners (`12px` for panels and cards, `8px` for buttons and tabs, `6px` for inline badges) balance the formal serif typography with a tactile, approachable PWA feel.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are quiet and immediate. Button presses, tab switches, and card selections respond in `120ms` using `ease-out`, while panel expansions or drawer transitions settle over `220ms`. Nothing loops or pulses unless representing an active model warm-up state.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

Copy is atmospheric, concise, and second-person—inviting the player into their own world without technical jargon. Headings use sentence case or literary title case; action buttons use clear verb phrases (`Begin Adventure`, `Clear the stage`, `Finalize Party`, `Set as Main`, `Equip`). Empty states explain what happens next in one calm sentence.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`

---

# The human guide — how to use this system

Expanded 2026-12-15 on the author's direction: "expand as much as you can while
making it human friendly." The tokens above are the law; this guide is how a
person applies them without guessing. If guide and tokens ever disagree, the
tokens win and the guide gets fixed.

## The one-sentence version

Alice is a story told in a dark forest at night: deep green ground, panels
like clearings, antique gold only where the eye must land — what is selected,
what is ready, what matters now.

## Colour, in plain words

- **Forest ground `#071911`** — the night itself. Page background, always.
  Never white, never light. If a screen feels bright, it is wrong.
- **Forest panel `#0e291d`** — a clearing in the trees. Every card and panel
  sits on this, one step lighter than the ground so the eye finds edges
  without shadows.
- **Forest elevated `#1B3629`** — things you can touch inside a panel:
  buttons at rest, nested cards, input fields.
- **Forest active `#145A38`** — the green of "this is on": active tab,
  primary creation button (`+ New`, `Begin Adventure`).
- **Muted gold `#c9a24d`** — candlelight. Reserved, never decoration. Gold
  means exactly three things: *selected*, *ready*, *quest*. If everything is
  gold, nothing is. One gold thing per panel is the aim; two is the limit.
- **Sage text `#E0F6E8`** — moonlight on leaves. Main reading text.
- **Moss labels `#9BB0A3`** — quieter text: labels, hints, explanations.
  If the player must read it to proceed, it is sage, not moss.
- **Error `#BA1A1A`** — the only red in the forest. Errors only, never
  decoration, never a delete button's resting colour.

Rule of thumb: green is the world, gold is the signal, sage is the words.

## Type, in plain words

Three voices, each with one job:

- **EB Garamond** — the storyteller. Screen titles, character names, stage
  names. If it names something in the world, Garamond says it.
- **Varela Round** — the guide. Buttons, labels, explanations, body text.
  If it tells the player what to do, Varela says it.
- **Spline Sans Mono** — the counter. `0 / 100`, `3 ITEMS`, gauges. Numbers
  that change live here so they never jitter.

Sizes: phone title 28px, panel title 20–24px, body 14px, small print 13px,
tiny labels 11px in spaced capitals. Nothing a player must read goes below
13px. Line height is always generous — cramped text reads as a bug.

## Layout, in plain words

- **Phone first, 390px.** One column, panels full width, stacked in the
  order the player thinks: Stage, Adventure, Party, Pocket, Quest Log.
- **Tabs wrap, never clip.** If tabs don't fit one row, they take two rows.
  A tab cut off at the screen edge is a broken promise.
- **Tap targets 44px minimum,** 8–12px apart. A thumb is the mouse.
- **Desktop is its own face** (2026-12-14): the desktop face she
  built stays desktop; this system dresses both, layout is never shared.
  Same colours, same type, same words — different arrangement.
- **Space is hierarchy.** 16px page margin, 20px between sections, 12px
  inside panels. Things that belong together sit close; things that don't,
  don't. When unsure, add space, not lines.

## Depth without shadows

Panels lift by tone, not shadow: ground → panel → elevated, each one step
lighter, framed by a 1px border `#22342B`. Selected things get the gold
border instead. Heavy drop shadows belong to other apps; in the forest,
light comes from the gold.

## Corners

12px panels and cards, 8px buttons and tabs, 6px badges, full round only
for pills and dots. Soft, never sharp, never bubbly.

## Motion

Quiet and immediate: 120ms for taps and tab switches, 220ms for panels
opening. Nothing loops, pulses, or bounces — except the ATB gauge while the
model warms, because that motion *is* information: ready means ready.

## Words on screen

- Second person, calm, atmospheric: "Your party is empty — tap + New to
  build your first character."
- Buttons are verb phrases a person would say: `Begin Adventure`,
  `Clear the stage`, `Finalize Party`, `Set as Main`, `Equip`.
- Plain words or it does not ship. No jargon: not "instantiate," not
  "configure entity" — forge, build, choose, begin.
- Every empty state says what happens next, in one calm sentence.
  "They will show here once you forge them."
- Errors say what happened and what to do, never blame the player, never
  show a code.

## The five states — every screen, every time

A screen is five screens. Before any face change reaches preview, check:

1. **Empty** — nothing here yet. Does it say what to do first?
2. **Working** — loading, generating, warming. Does it show honest progress
   (ATB gauge), never a frozen lie?
3. **Error** — bridge down, model missing, wrong password. Plain words,
   next step named, no dead end.
4. **Partial** — some data, some missing. What shows, what waits, is the
   difference honest?
5. **Full** — everything present. Does gold still mean one thing?

Forgotten states are the usual failure. Pretty is not done.

## Component recipes

- **Button, primary:** forest-active fill, white text, 8px corners, 44px
  tall. One per panel at most — the main thing to do.
- **Button, quiet:** elevated fill, sage text, hairline border. Everything
  else.
- **Card:** panel fill, 12px corners, hairline border; gold border when
  selected. Title in Garamond, body in Varela, counters in mono.
- **Tabs:** quiet at rest, forest-active when on, wrap to two rows before
  clipping. Gold underline only if the tab is also a quest/ready signal.
- **Badge:** gold fill with dark text for quest/ready counts; elevated fill
  with moss text for plain counts.
- **Gauge (ATB):** elevated track, gold fill, READY in gold capitals when
  full. The gauge is the model warming to the character — say so in a hint.
- **Input field:** elevated fill, sage text, moss label above in spaced
  capitals, gold border on focus. Hint text under, in moss, one sentence.
- **Slider:** elevated track, sage thumb, value in mono at the right
  (`80 / 100`). Label left, never above the thumb's travel.

## Accessibility, human version

- Sage on forest passes contrast for body text; moss is for hints only,
  never for instructions.
- Gold on forest is a signal, not body text — never set paragraphs in gold.
- Every colour signal also has a word: READY beside the full gauge,
  selected tab also filled, error also explained. Colour alone never
  carries the meaning.
- Tap targets 44px; spacing between them 8px minimum.
- Respect reduced-motion: transitions become instant, nothing is lost.

## Do / don't

- Do: one gold signal per panel. Don't: gold headings, gold body text,
  gold everywhere.
- Do: wrap tabs. Don't: shrink text to fit one row.
- Do: empty states that invite. Don't: blank panels, "No data."
- Do: honest working states. Don't: spinners with no meaning, fake progress.
- Do: build both faces to this spec. Don't: copy desktop layout to phone
  or phone layout to desktop.
- Do: check the five states. Don't: ship the full state and hope.

## The pre-preview checklist

Before sees any face change:

1. Colours from the tokens only — no new hex values invented on the spot.
2. Gold means selected, ready, or quest — and appears once per panel.
3. Garamond names, Varela guides, mono counts.
4. Nothing readable below 13px; tap targets 44px.
5. Tabs wrap; nothing clips at 390px.
6. All five states present and honest.
7. Words plain, second person, buttons are verb phrases.
8. Motion 120/220ms, nothing loops except ATB warming.
9. Desktop and phone each in their own layout, same spec.
10. If it disagrees with this file, the file wins — or the file gets
    changed first, on direction.

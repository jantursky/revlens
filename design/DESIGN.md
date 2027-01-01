# Design

Warm near-black on off-white, pill buttons, hairline rings instead of shadows, one colour of ink.

## Palette

| Token | Light | Dark (derived) | Use |
| --- | --- | --- | --- |
| canvas | `#f7f7f5` | `#141110` | page |
| surface | `#ffffff` | `#1d1917` | cards, ghost buttons |
| raised | `#edece7` | `#27221f` | nested panels |
| field | `#eeeeee` | `#2a2523` | inputs |
| ink | `#1b0624` | `#f4f1ee` | headings and main text |
| body | `#444444` | `#cfc9c5` | running text |
| muted | `#6b6570` | `#a49da7` | secondary text |
| line | `#dddbd6` | `#3a3431` | dividers, card rings |
| action | `#160f0c` | `#f4f1ee` | the only filled button colour |
| on-action | `#ffffff` | `#160f0c` | text on action |

`muted` is darker than the source style's grey so that small text keeps a 4.5:1 contrast.

The source style has no status colours. Findings need them, so these are derived and muted. A status
always has an icon and a word; colour never carries it alone.

| Status | Light | Dark |
| --- | --- | --- |
| conflict | `#a3261b` | `#f0a199` |
| undetermined | `#7a5200` | `#e5bd6a` |
| outdated | `#5c4d7d` | `#bfb0e0` |
| answered | `#1f6140` | `#8fd0ac` |

## Type

Inter (`@fontsource-variable/inter`, OFL), weights 400 and 500 only. The source font is commercial.
Scale in px (line height, tracking): 12 (1.2), 14 (1.5), 16 (1.6), 20 (1.4, -0.01em),
24 (1.3, -0.02em), 32 (1.2, -0.03em), 44 (1.1, -0.05em). Negative tracking only from 20 px up.
Numbers in tables use tabular figures.

## Shape and space

Spacing on a 4 px base. Content width 1200 px. Cards: radius 16 px, padding 24 px, 1 px inset ring,
no drop shadow. Buttons and tags: radius 999 px. Inputs: radius 8 px. Nothing sharper than 8 px.
Thin-stroke line icons (lucide, stroke 1.5).

## Do and don't

- One filled button colour. Secondary buttons are outlined.
- No blue or green accent; status colours appear only on statuses and changed values.
- No drop shadows, no gradients.
- Focus is always visible: 2 px outline in `ink`.

## Logo

Two overlapping pages, the lower one with a cut corner, and a ring over the overlap: the one place in
the layers that is in focus. Blues of its own, used only by the mark: `#3457ad`, `#4e83c7`,
`#5487c7`, `#87bae3`, ring `#fafbfe`. On dark backgrounds the front page is `#4268c4`.

Files: `apps/web/public/favicon.svg`, `apps/docs/public/{logo,icon,icon-dark}.svg`.

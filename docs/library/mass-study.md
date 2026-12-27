# Mass Study — the archive of what we know (2026-12-26)
<!-- shelf: [domain:archive] [kind:record] [topic:mass-study] `studies.archive-mass` -->

Elaina's direction: go over all saved data, find what no longer serves
knowledge, get rid of it; the mass study is the archive. This file is the
compiled knowledge. Raw material that stopped serving lives in
`~/workspace/archive/mass-study-2026-12-26/` with MANIFEST.md — moved,
not deleted, restore by moving back.

## Lookup table — shelves and tokens

This study is shelved like the journal: every entry carries tagged tokens
in its heading, so lookup is a table search, not a read-through.

Entry heading format:
`### [domain:SHELF] [kind:KIND] [topic:SUBJECT] DOMAIN.TOPIC-SLUG`
(with the token in backticks).

- `domain:` — which shelf the entry lives on.
- `kind:` — what sort of knowledge it is. Controlled vocabulary:
  `rule`, `definition`, `architecture`, `principle`, `record`, `verdict`.
- `topic:` — the subject word to search by.
- The backticked token (e.g. `design.color-clean-muddy`) is the entry's
  unique lookup key — cite it, grep it, link to it.

Lookup by grep, from `~/workspace/library/studies/`:

```sh
grep -n '\[domain:design\]' mass-study-archive-2026-12-26.md
grep -n '\[kind:rule\]' mass-study-archive-2026-12-26.md
grep -n '\[topic:color\]' mass-study-archive-2026-12-26.md
grep -n 'design.color-clean-muddy' mass-study-archive-2026-12-26.md
```

### Shelf counts

| Shelf (domain) | Entries |
|---|---:|
| design | 8 |
| alice | 7 |
| emerald | 2 |
| red-queen | 1 |
| confinement | 1 |
| driver | 1 |
| contract | 3 |
| archive | 2 |
| inventory | 1 |
| verification | 1 |
| **Total** | **27** |

Kind counts: rule 10, architecture 6, principle 5, record 3,
definition 2, verdict 1.

### Index

| Token | Domain | Kind | Topic |
|---|---|---|---|
| `design.key-first` | design | rule | key |
| `design.color-clean-muddy` | design | rule | color |
| `design.form-light` | design | rule | light |
| `design.simplicity-continuity` | design | rule | simplicity |
| `design.arrangement-adjacency` | design | rule | arrangement |
| `design.restraint` | design | rule | restraint |
| `design.vocabulary` | design | rule | vocabulary |
| `design.redundant` | design | definition | redundancy |
| `alice.local-first` | alice | principle | local-first |
| `alice.two-faces` | alice | architecture | faces |
| `alice.journal-lookup` | alice | architecture | journal |
| `alice.loadout` | alice | architecture | loadout |
| `alice.seed-story` | alice | architecture | seed |
| `alice.guard` | alice | rule | guard |
| `alice.vram-shelf` | alice | principle | vram |
| `emerald.nodes` | emerald | architecture | nodes |
| `emerald.html-map` | emerald | definition | html-map |
| `red-queen.user-first` | red-queen | principle | os |
| `confinement.safe-bounds` | confinement | principle | confinement |
| `driver.one-md` | driver | architecture | driver |
| `contract.direct-build` | contract | principle | direction |
| `contract.archive-not-delete` | contract | rule | deletion |
| `contract.outward-words` | contract | rule | outward |
| `archive.removed-2026-12-26` | archive | record | removed |
| `archive.kept` | archive | record | kept |
| `inventory.audit-2026-12-26` | inventory | record | inventory |
| `verification.fact-check-2026-12-26` | verification | verdict | fact-check |

## Shelf: design (key first)

### [domain:design] [kind:rule] [topic:key] `design.key-first`
Key before screen; screens checked against key; key wins or changes first.

### [domain:design] [kind:rule] [topic:color] `design.color-clean-muddy`
Color: clean = hue intact, saturation/lightness up; muddy = hue drowned
by complement/gray. Brighten = lightness+saturation, hue fixed. Gold
calls, green carries, sage reads. One bright accent, dark ground.
(color-muddy-clean-study)

### [domain:design] [kind:rule] [topic:light] `design.form-light`
Form/light: one warm light upper-left 45°, lit border top-left, core
shadow lower-right, saturation peaks in halftone, highlight desaturates.
Uniform fill+border = blocky mud. (highlight-3d-painting-2d-study)

### [domain:design] [kind:rule] [topic:simplicity] `design.simplicity-continuity`
Simplicity/continuity: few decisions repeated without exception; one
shell, shape vocabulary ≤5, one gold action, selected-state recipe,
spacing 4/8/12/16/24 + 44px, twins identical. (simplicity-continuity)

### [domain:design] [kind:rule] [topic:arrangement] `design.arrangement-adjacency`
Arrangement: adjacency is meaning — neighbor = partner/value/verdict/
next step. Header triad, title/action pair, preview beside describe,
verdict attached to judged, composer pinned, nothing orphaned.
(arrangement-adjacency)

### [domain:design] [kind:rule] [topic:restraint] `design.restraint`
Restraint: load-bearing discipline, brutalist/modern; remove before
shrinking gaps. (restraint-brutalist-modern)

### [domain:design] [kind:rule] [topic:vocabulary] `design.vocabulary`
Vocabulary: name the role, repeat it; verdicts/numbers only where a
check runs; invented telemetry is false precision. (stitch-vocabulary,
verdant-guild-design-system)

### [domain:design] [kind:definition] [topic:redundancy] `design.redundant`
Redundant face = repeated fact, panels without hierarchy, looks-tappable
that isn't; redundant code = same logic twice, dead, scattered constants.
Test: remove in throwaway; nothing breaks/lost = redundant.

## Shelf: alice

### [domain:alice] [kind:principle] [topic:local-first] `alice.local-first`
Local-first, offline, owned; free beta, $25 one-time v2.0; PS3 ceiling.

### [domain:alice] [kind:architecture] [topic:faces] `alice.two-faces`
Two faces/one server/shared saves, parity check on every one-face change.

### [domain:alice] [kind:architecture] [topic:journal] `alice.journal-lookup`
Journal = tagged .md table lookup each turn, capped, deduped.

### [domain:alice] [kind:architecture] [topic:loadout] `alice.loadout`
Loadout = Pocket contents only in prompt; worn visible, carried reach-first.

### [domain:alice] [kind:architecture] [topic:seed] `alice.seed-story`
Seed the Story = opening scene one door; Alice follows user's lead.

### [domain:alice] [kind:rule] [topic:guard] `alice.guard`
One .md guard governs scene; age floor in code, never widened.

### [domain:alice] [kind:principle] [topic:vram] `alice.vram-shelf`
VRAM is working memory; NVMe shelf is permanent; save is deliberate.
(bible-verse-vram-working-memory)

## Shelf: emerald / red-queen

### [domain:emerald] [kind:architecture] [topic:nodes] `emerald.nodes`
Nodes not hunks; resolver find/execute/resolve. Triple layer
Mechanics/Face/Log (+Assets). .md shelves live; face baked, rebuild to ship.

### [domain:emerald] [kind:definition] [topic:html-map] `emerald.html-map`
HTML is a map: structure nested, CSS paint, JS movement. Reskin only
works when bones match — copy map exactly, set aside what has no space.

### [domain:red-queen] [kind:principle] [topic:os] `red-queen.user-first`
Red Queen: user-first OS, AI second, no AI required, Tiny Core, offline.

## Shelf: confinement / driver

### [domain:confinement] [kind:principle] [topic:confinement] `confinement.safe-bounds`
Safe confinement bounds harm, owner holds key; limiting bounds outcome/
ownership. Never present limiting as safety. (confinement-vs-limiting)

### [domain:driver] [kind:architecture] [topic:driver] `driver.one-md`
Driver: one .md directs browser, answer/submit/spend/speak absent from
file. Parser/manifest/door studies 2026-12-16/17 remain the reference.

## Shelf: contract

### [domain:contract] [kind:principle] [topic:direction] `contract.direct-build`
Elaina directs, Kavi builds; only struggle where human struggle can't be
solved by AI. Sketch → read-back → preview → tap → build.

### [domain:contract] [kind:rule] [topic:deletion] `contract.archive-not-delete`
Archive not delete; deletions scoped, her tap; personal/photos never.

### [domain:contract] [kind:rule] [topic:outward] `contract.outward-words`
Outward words: feelings pass + exact-words approval; credit factual.

## Shelf: archive

### [domain:archive] [kind:record] [topic:removed] `archive.removed-2026-12-26`
What no longer served (archived 2026-12-26): 21 items, 31.4 MB moved to
archive with manifest: CI raw logs (26 MB, conclusions already in
reports), 4 exact-duplicate Stitch crystal images, 6 exact-duplicate
file copies (library/proactivity/your_files twins), 2 stale .bak,
4 .orig work copies, 4 .pyc caches.

### [domain:archive] [kind:record] [topic:kept] `archive.kept`
What stays and why:

- All 19 studies + builder library (1.2 MB): the knowledge itself.
- Memory (6.1 MB, 139 files): people/topics/daily — never pruned by audit.
- Alice archive bundle (38 MB): rollback for clean-copy force-push.
- Screenshots/proof images: evidence, photos rule — kept.
- Reports in proactivity: conclusions; only raw logs archived.
- your_files deliverables + knowledge tarball: user-facing, kept.

## Shelf: inventory

### [domain:inventory] [kind:record] [topic:inventory] `inventory.audit-2026-12-26`
Inventory at audit: 750 files: library 111 (1.2 MB), memory 139
(6.1 MB), proactivity 243 (115 MB → ~84 MB after archive), your_files
257 (7.5 MB real; bundle entry is a symlink). 513 .md, 81 .png, 50 .html.
15 duplicate groups found; archived copies listed in manifest.

## Shelf: verification

### [domain:verification] [kind:verdict] [topic:fact-check] `verification.fact-check-2026-12-26`
Fact check 2026-12-26: checked against source studies, MEMORY.md,
AGENTS.md, archive MANIFEST.md, and live filesystem. Verified: design
rules (color/light/simplicity/arrangement/restraint/vocabulary), Alice
pricing/PS3 ceiling, Emerald face-baked rebuild rule, Red Queen Tiny
Core/no-AI-required, driver splinter floor, archive breakdown (21 items:
1 log dir + 4 images + 6 duplicates + 2 .bak + 4 .orig + 4 .pyc = 21,
manifest total 31.4 MB), 19 studies (21 .md incl. INDEX + this file),
library 1.2 MB, memory 139 files / 6.1 MB, proactivity 84 MB
post-archive, Alice bundle 38 MB.
Corrections: none required.
Flagged unverified: audit-time file counts (750 total, per-folder counts,
513/81/50 by type, 15 duplicate groups) predate the archive move and
later same-day files, so they cannot be re-derived from the current tree;
they stand as the audit's record. Journal-lookup cap/dedupe details rest
on the 2026-12-26 install report, not re-proved in this check.

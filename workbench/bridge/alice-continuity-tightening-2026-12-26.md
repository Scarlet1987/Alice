# Alice Continuity Tightening — Install Manually

Elaina, 2026-12-26. From the bible verse audit: `~/workspace/library/builder/bible-verse-vram-working-memory-2026-12-26.md` Audit sheet: `~/workspace/proactivity/alice-verse-audit-2026-12-26/alice-verse-audit.md`

Alice lives the verse. Every gap sits at the put-down moment. Four tightenings, in order of felt difference. Install manually, one at a time, prove each before the next. Crunch without dropping.

## 1. Journal reach

Problem: journal.md is written but never read into the prompt. Continuity past the history window has no path back into the hands.

Install:

- Bridge reads journal.md each turn (same pattern as party.md).

- Inject one capped JOURNAL block above history: latest entries, hard cap ~1,200 chars, oldest trimmed first.

- Empty journal injects nothing. Journal edits land next turn.

- Never duplicate journal text already in history window.

Proof: write a unique fact in journal, start fresh chat, ask about it. Model answers from journal. Remove fact, answer goes away.

## 2. Visible put-down (collapse, don't drop)

Problem: desktop drops turns past 20 silently; mobile sends history unsliced into silent context truncation. Silent eviction is the named frustration: "I have to explain again."

Install:

- One history rule both faces: last 20 turns ride in prompt.

- Turns leaving the window collapse into one journal summary line (date, place, who, what changed) appended to journal.md.

- Collapse is visible: small note in chat, "Earlier turns collapsed to journal." User sees the put-down happen.

- Character identity, seed, loadout never evict. Oldest scene detail evicts first.

Proof: 25-turn throwaway scene. Turn 21 triggers collapse note, journal gains summary line, model still knows turn-3 fact via journal reach. Real saves untouched.

## 3. Backup cap (scratchpad rule)

Problem: 313 backup files, growing every save, never pruned. It rescued the seed once; unbounded it buries the blueprint.

Install:

- Keep latest 20 world backups + latest 1 per day for 7 days.

- Older backups tossed on save. Toss is logged one line.

- Save button stays deliberate; autosave backups are scratchpad.

Proof: force 25 saves on throwaway world, count stays capped, latest restore still exact.

## 4. Paragraph guard

Problem: Gentle pacing (300 tokens / 1,550 chars) mostly holds three paragraphs; verbose turns can drift long.

Install:

- Machinery ceiling: reply trimmed/regenerated past 3 paragraphs in Gentle, scaled per pacing mode (Concise 2, Balanced 5, Literary uncapped paragraphs, token cap still holds).

- Guard counts blank-line-separated blocks, dialogue lines inside a paragraph don't split it.

- Trim never cuts mid-sentence; regenerate once, then accept.

Proof: adversarial long-reply prompt in Gentle returns ≤3 paragraphs, voice intact, no truncation scar.

## Floors that do not move

- Caps enforced in code, overflow fails loud.

- Shelf is truth, VRAM is cache. Every tightening rebuildable from disk after crash/restart/model swap.

- Backups before each install, md5-verified, rollback named.


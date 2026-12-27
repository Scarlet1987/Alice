# Light-Duty Tagged Retrieval: Shelves, Lookup Tables, and Token Savings Without a Vector Database

**Author:** Elaina, Rabbit Hole
**Date:** 2026-12-26
**Status:** Published 2026-12-26, approved by Elaina.
**Library:** [mass study — the tokenized reference library this paper describes](library/mass-study.md) · [Alice repository](https://github.com/Scarlet1987/Alice)

---

## Abstract

Large language models pay for context by the token. The usual answer to
"the model needs to know things" is to load more text: bigger context
windows, retrieval-augmented generation (RAG) over embeddings, or fine-tuning.
This paper describes a plainer mechanism that we built and measured in
production use: **tagged shelves with a lookup table**. Knowledge is stored
as plain Markdown entries, each carrying a small set of structured tags.
A one-row-per-entry index acts as the lookup table. Retrieval is a text
search for one anchored token, followed by reading only the matched entry —
or only the matched section of it.

Measured on our own library, locating an entry costs **30–40 tokens**
(one index row) instead of reading both indexes, a **99.4% saving**;
reading the row plus one average entry instead of the whole shelf saves
**~96%** of tokens, with a measured example at **98.7%**. The same tag
system runs inside a shipping local-first application (Alice) as its
character journal, where relevance-scored lookup injects at most
1,200 characters per turn. No embeddings, no vector database, no training,
no cloud dependency. The library is the power; it is cheaper than training
and cheaper than tokens.

## 1. The problem: context is rent

Every token loaded into a model is paid for — in money on a metered API,
in latency, in VRAM on local hardware, and in attention dilution inside
the window itself. Loading a whole knowledge base "just in case" is rent
paid on rooms nobody entered.

Three common answers each carry a cost we wanted to avoid:

- **Bigger windows** load everything and let attention sort it out.
  Cost scales with everything you own, every turn.
- **Embedding RAG** requires an embedding model, a vector store, chunking
  policy, and similarity thresholds. Retrieval is fuzzy by design; you
  cannot always say *why* a chunk arrived, and near-misses arrive silently.
- **Fine-tuning** bakes knowledge into weights. It is expensive, hard to
  audit, hard to correct, and the knowledge cannot be edited in a text
  editor by its owner.

Our constraint set was different: local-first, offline-capable, owned by
the user, editable in plain words, auditable, and cheap on an 8 GB GPU
and on a metered cloud quota alike.

## 2. The mechanism: shelves and tags

### 2.1 Entries

Knowledge lives as plain Markdown entries. Each entry carries a heading in
a fixed tag format:

```md
### [domain:design] [kind:rule] [topic:color] design.color-clean-muddy
```

- `domain` — which shelf the entry sits on (design, alice, emerald,
  contract, …).
- `kind` — a small controlled vocabulary (rule, architecture, principle,
  record, definition, verdict).
- `topic` — the subject within the shelf.
- A unique dotted token (`design.color-clean-muddy`) names the entry
  exactly, the way a call number names a book.

The body under the heading is ordinary prose, written and edited by a
human in any text editor. Nothing about the format requires tooling to
read; the tags are legible to the owner, not just to the machine.

### 2.2 The lookup table

Each shelf index opens with a lookup table: one row per entry, carrying
the token, its tags, the file path, and the measured size in bytes.

| token | domain | kind | topic | path | bytes |
|---|---|---|---|---|---|
| studies.design-color | design | rule | color | studies/color-muddy-clean-study-2026-12-26.md | 2,696 |

Retrieval is two steps:

1. **Grep one anchored token row.** Searching the index for the exact
   token returns exactly one row. Tag searches (`[domain:design]`,
   `[kind:rule]`) return exactly the matching rows — the shelf, or the
   rules on it.
2. **Read only that entry** — or, using its `##` section headings, only
   the one section the current decision needs.

Every entry file also carries its shelf tag as a comment under its title,
so the lookup works from either direction: index → entry, or entry →
its shelf.

### 2.3 Why flat rows, not a grid or matrix

We considered whether a grid or 3D matrix layout would reduce token cost
further. It would not. Retrieval cost is the length of the row you must
read to locate an entry; coordinates, axes, and cell padding are overhead
added to every row. A matrix helps a human *visualize* shelves. Tokens
prefer flat tagged rows. The shape of the store should serve the reader
who pays for it — and here the reader pays by the token.

## 3. Measured results

All figures below were measured on the live library on 2026-12-26, not
estimated from a model of it. Token counts use the standard approximation
of ~4 bytes per token; byte counts are exact.

### 3.1 The library shelf

- **38 unique tokens** across two indexes: 20 study entries
  (shelves: design 8, confinement 2, driver 4, parser 2, browser-av 3,
  archive 1) and 18 builder entries (contract 1, code 2, design 8,
  alice 6, emerald 1).
- Combined local shelf: **202,458 bytes ≈ 50,614 tokens** if read whole
  (studies 155,288 B; builder 47,170 B).
- Both indexes together: 21,814 bytes.
- **One lookup row: 120–158 bytes ≈ 30–40 tokens.**
  Locating an entry by row instead of reading both indexes saves **99.4%**.
- **Row + one average entry** (~7,500 B ≈ 1,900 tokens) instead of the
  whole shelf saves **~96%**.
- Measured example: row + the color study (2,696 B) = **98.7% saved**.
- Section-level pull cuts further: the color study's five `##` sections
  are individually addressable by line search, so a decision that needs
  one rule reads one section, not one file.

Verification: anchored token search returns exactly one row per token;
domain pulls return exactly the shelf's rows (design = 8, alice = 6);
removing every inserted tag and table restores each original file
byte-for-byte — the retrieval layer costs the content nothing.

### 3.2 The mass study: one reference, tokenized

The same system was applied to a compiled "mass study" — a single
reference document consolidating the project's knowledge by domain.
It now holds **27 tokenized entries** (design 8, alice 7, emerald 2,
contract 3, and others), each with a unique token, a shelf-count table,
and a full 27-row index verified to match the headings exactly.

Pulling one entry costs roughly 200–400 tokens instead of reading the
whole document (~8,000+ tokens) — about a **95% saving per lookup**,
with near-instant retrieval, because the lookup is a text search, not a
model call.

### 3.3 The same shelves inside a shipping application

The tag system was not invented for the library; it runs in production
inside **Alice**, a local-first character-chat and role-play application
(free in beta, offline, 8 GB GPU). Alice's character journal is a plain
Markdown file the user edits; its stored section uses the same format:

```md
## Entries
### [2026-12-26] [place:Ilida] [who:Sati] [kind:fact]
The fact, in plain text.
```

Each turn, the bridge parses the entries into a table
(date / place / who / kind / text), scores relevance against the current
turn — who is in the party, which place is named, kind cues, text
overlap — and injects **one** journal block above the conversation
history, hard-capped at **1,200 characters**, deduplicated against
history. An empty journal injects nothing. Untagged legacy text still
reads as an entry; saving regenerates summaries while preserving the
entries verbatim.

Proof from install testing: with 21 entries stored, the one relevant
fact was selected alone, 19 irrelevant entries were excluded, dedupe
held, and an unsaved editor edit did not leak into the model. The model
answered from lookup, not from a dumped journal.

The pattern generalizes: **the loadout is a shelf too.** Alice's
character gear lives on a shelf on disk; only what is equipped (visible,
ready) or carried in the Pocket enters the prompt, with its limits
attached — never the whole inventory of everything that exists. Journal,
loadout, and library are one idea at three scales: *store everything,
load only what the moment needs, by name.*

## 4. Why this works

1. **Tags are decisions made once, at write time, by the owner.**
   Embedding RAG defers the relevance decision to similarity math at
   read time. A tag is the owner saying "this is a design rule about
   color" — once, in plain words, correctable in a text editor.
2. **Retrieval is exact and explainable.** A token either matches or it
   does not. When an entry is loaded, you can point to the tag that
   brought it. There are no silent near-misses and no threshold tuning.
3. **Cost is proportional to the decision, not the library.**
   The library can grow without raising the per-turn price. Only rules
   governing the exact decision are loaded — that is the whole design.
4. **The store is owned and offline.** Plain Markdown files on the
   user's disk. No service, no subscription, no export problem. The
   lookup is `grep`.
5. **It composes with small models.** A local 8B-class model with a
   10K context cannot afford a dumped knowledge base; it can afford
   one 300-token entry chosen by name. Light-duty retrieval is what
   makes small, owned models practical.

## 5. Limits, stated plainly

- Tags require discipline at write time. An untagged entry is an
  unfindable entry; our mitigation is that untagged text still reads
  as a legacy entry rather than vanishing.
- Exact-match retrieval cannot find what the owner did not think to
  tag. Fuzzy recall is embedding RAG's genuine strength; where
  discovery matters more than audit, the two can be combined — tags
  for the known shelves, similarity for the uncharted pile.
- Token figures use the ~4 bytes/token approximation; byte counts and
  percentage savings are exact, absolute token counts are approximate.
- Relevance scoring in the journal is heuristic (party, place, kind,
  overlap). It is capped and deduplicated so a scoring miss costs
  little, but it is not semantic understanding.

## 6. Conclusion

A shelf, a tag, and a one-row lookup table recover 96–99% of the token
cost of loading a knowledge base, with exact, auditable retrieval and
zero infrastructure. The knowledge stays in plain words, on the owner's
disk, editable by the owner. We did not need a bigger window, a vector
database, or new weights. We needed to stop paying rent on rooms nobody
entered.

*Library is power, cheaper than training — and cheaper than tokens.*

---

**Provenance:** Built and measured 2026-12-26 at Rabbit Hole. Library
shelves: 38 tokens, 202,458 bytes. Mass study: 27 entries. Alice journal
lookup: installed and proved live the same day. Figures are from the
working system, not a benchmark suite.

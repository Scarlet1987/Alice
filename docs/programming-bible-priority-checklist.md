# Programming Bible — Priority Checklist (for code work)

Source: `programming-bible-master-cheat-sheet.md` in this folder.
Rule: run this list before shipping any code change — mine or a subagent's.
The loop under everything: **define → select course → test → implement only if it passes, cycle back if it doesn't.** A fix that hasn't passed its test doesn't ship.
Why it lessens token burn: every broken ship costs a full second cycle — diagnosis, fix, re-push, re-run. The checklist is what makes the first cycle count.

## 0. The loop (every item below)

- [ ] Defined: what exactly is wrong / being changed, in one sentence.
- [ ] Course selected: the smallest fix that addresses the definition.
- [ ] Tested: the fix was run (compile / parse / test / preview) — not just reasoned about.
- [ ] Pass → implement. Fail → cycle back. Do not ship anyway.

## 1. V — Version drift (TOP PRIORITY, always)

- [ ] Grepped the markers for the screen/area: any previous-version markers left? (`showAllFields`, `AlicePeekButton`, `Peek`, `show-all` gating, old titles, old board pages with no callers)
- [ ] Checked the callers: is every changed file reachable from the shell, the rail, or Home? A file with no callers is dead code — note it, don't chase it. A file with callers that still gates or titles the old way is a survivor.
- [ ] Checked the preview against the notes: every field in the approved notes appears, header always visible. A field that only appears after Show-all is previous code.
- [ ] One job, one look: no second look for the same job (different chevrons, padding, or borders for the same component = drift).
- [ ] Collapsible is current, hidden is previous: headers always visible with an arrow; nothing hidden behind a gate (Verse 4).
- [ ] Every survivor is migrated, deleted, or marked with an explicit dated deferral. Never leave a survivor unmarked.
- [ ] After the fix: grep markers again → zero previous markers; `flutter analyze` clean; preview shows one look; no data loss (storage keys and model enums unchanged unless a migration was explicitly approved).

## 2. COS G (always, in order)

**C — Crash risks**
- [ ] Named what can fault, panic, or terminate (null deref, bad index, failed open, uncaught exception).
- [ ] The fix handles it or wraps it — not just the happy path.

**O — Orphans**
- [ ] Dead code, unreferenced strings, abandoned paths, zombie processes: named, and removal verified not to break dependents.
- [ ] No dangling references left to anything deleted (grep the deleted symbol across the repo).
- [ ] **Stale-path check (Elaina, 2026-12-31):** every absolute path stored in config, state, launchers, and app settings is tested for existence, not assumed. State files count — the COSMIC greeter wallpaper broke from stale monitor entries in `~/.local/state/cosmic/com.system76.CosmicBackground/v1/wallpapers`, invisible to config greps. After any deletion, grep config/state/settings for the deleted path and repoint or remove every reference.
- [ ] **Live-path sweep (Elaina, 2026-12-31):** system-wide, verify stored paths are live, owned, and not orphaned or dead — launchers resolve, config/state pointers exist, bookmarks and recents point at real files, shims point at real stores. Dead pointers are repointed to a certain living target or removed; never left dangling. Rescan after cleanup and report zero actionable stale paths, with history-only references named as history.
- [ ] **Clear confirmed dead (Elaina, 2026-12-31):** once an item is verified dead — target missing, no living replacement, no dependent — clear it off the system on her tap: dead launchers, broken symlinks, dead shims, dangling config/state pointers, dead bookmarks and recents. Repoint instead when a certain living target exists. Verify each target missing immediately before removal, keep backups of edited config, never delete data/photos/personal files under this rule, and rescan to zero.

**S — Syntax**
- [ ] Exact file / line / char of every error; fix applied; compiled or parsed to verify.
- [ ] **Dart: import removals cover `part` files.** Part-of files take their symbols from the parent file's imports — grep the parent AND every `part` file AND every test importing the file before removing an import. (2026-11-17: dropped `dart:io` from chat_page.dart, `File` still used 7× in part files, broke both branches.)
- [ ] No lib/ Dart file over 500 lines (god-file ratchet); split, don't add baselines.

**G — Ghosts**
- [ ] No rogue background tasks, leaking daemons, or parasitic listeners left running; vectors secured.

## 3. MDI T & LRR (always)

**M — Missing deps / imports**
- [ ] Every referenced package, module, and file exists in the environment path; import paths spelled right; local assets present.

**D — Linker**
- [ ] Every declared function has its implementation; build scripts link the libraries (headers without bodies = fail).

**I — Init & types**
- [ ] No unassigned pointers / objects at boot; types match what startup routines expect; null checks / defaults where needed.

**T — Config & environment**
- [ ] Required keys / env vars present and well-formed; JSON / YAML configs parse (validate before shipping).

**L — Logic**
- [ ] Bounds, precedence, and state tracking checked (off-by-one, `<` vs `<=`, stale state).

**R — Runtime**
- [ ] Illegal operations guarded (div by zero, index out of bounds, null deref) with defensive handling or validation.

**R — Resources & interfaces**
- [ ] Streams / files closed, memory freed, queries sanitized, timeouts handled.

## 4. SCNP, HNSI, DCSR (when the work touches them)

- [ ] **SCNP:** security (sanitize inputs, no leaked secrets, access controls), concurrency (races / deadlocks), network (retries, heartbeats, schemas), performance (profile, indexes, caching).
- [ ] **HNSI** (hardware work): bus faults, link failures, signal corruption, protocol mismatches checked.
- [ ] **DCSR:** data integrity (transactions, validation, backups), concurrency conflicts (file locks, single-writer), security gaps (debug ports localhost-only, request validation), regression (tests pass, deps pinned).

## 5. TOKENS (when the work touches context, recaps, or summaries)

- [ ] Budget counted before the turn runs (recap 0–700 cap); only the context the job needs is loaded; entities kept, history summarised; eviction by summarising with an audit trail, never silent deletion; one source of truth per fact; cost labelled before load.

## 6. DOOR — agent/model confinement (added 2026-12-16, Relias door)

- [ ] Prompt is not a wall: anything illegal (quiz answers, Submit, NEXT past a gate) is absent from the model's choices in code, not discouraged in words.
- [ ] Model picks ONE mapped action from an enum with STOP/ASK_HUMAN escapes; code re-validates, bounded retry, deterministic fallback. No free selectors/coordinates/plans.
- [ ] Pacing is code: wait for track/process end, queue held actions (never drop), one thing at a time. Gates are content — required buttons in order.
- [ ] Page/label text is untrusted input: sanitize one-line/capped before any prompt; a label must not forge an instruction or action line.
- [ ] Identity checked: duplicate ids and ids colliding with escapes rejected; types validated with real exceptions — assert vanishes under optimization, never guard a boundary with it.
- [ ] Verify-after-act in code (state must change), loop detection → human, every action logged. stdout is protocol where a pipe speaks — logs to stderr/file.
- [ ] Bad message ≠ dead host: reply ASK_HUMAN and live when resync is possible; bad framing stops clean. Sim proof ≠ live proof — say which kind.
- [ ] Doc counts are version drift too: re-grep line/sim/version counts in README/study at ship time.
- [ ] Packaging is confinement: never buy the bridge with a wider hole than the door — a sandbox punched through with arbitrary-exec (Flatpak `flatpak-spawn --host`) is not confinement; choose the chassis where the narrow door is the designed path (native/tarball + native messaging, host manifest pinning one add-on ID). Verify actual binary/profile/host paths on the machine before installing — packaging paths move.
- [ ] Safe confinement vs limiting — harm-vs-ownership test: does the bound stop harm to the user (keep, in code) or stop the user owning the work (refuse/route around)? Mixed bound: split it. When packaging limits the owner (Flatpak blocking own native host), move confinement into your code and pick the chassis where the narrow path is designed (tarball/native) — leverage, not compromise. Owner holds the key: inspectable, logged, switch-off-able, or it is limiting. Study: `~/workspace/library/studies/confinement-vs-limiting-study-2026-12-16.md`.

- [ ] Browser is not a clock: audio/video run separate lanes (Firefox cubeb→pipewire-pulse quantum vs Chrome smaller buffers; VAAPI codec ceiling on Polaris — H.264/HEVC yes, VP9/AV1 no; dmabuf presentation vs compositor vsync). Pace automation on media state (track ended, gate text), never wall-clock timers. Autoplay permission is page-wide once activated — one-track-only must be enforced in code, double audio lives in the page/frames, not the driver. Measure lane state (about:support audio backend/VAAPI, `pw-top` quantum) before blaming drivers or tuning buffers. Study: `~/workspace/library/studies/firefox-zen-av-sync-study-2026-12-17.md`.

- [ ] GPU A/V lanes are parallel, never mono: decode (UVD/VCN/NVDEC), display pipes (per-output vsync clocks), and HDA audio endpoints are separate IP blocks/clocks merging only via timestamps and HDMI/DP clock regeneration (N/CTS, Maud/Naud). Name sink/display/codec before diagnosing sync — analog sink means GPU audio lane absent; spec-sheet codec lists lie, `vainfo` profiles are truth (Polaris/Vega discrete: no VP9 HW). Pace on media state; new hardware does not retire sync discipline. Study: `~/workspace/library/studies/rx580-av-lanes-study-2026-12-17.md`.

- [ ] Zero friction ≠ confinement: audit the driver lane before trusting it — browser sandbox confines websites, not the agent; `debugger`-class extension + cloud model + vendor profile is person-on-pipe even when operation is smooth (Chrome 159 audit 2026-12-17: native Wayland, correct render node, same analog sink as Zen). Fast lane for work today, confined door for ownership; measure chrome://gpu VAAPI + pw-top during playback before tuning. Study: `~/workspace/library/studies/chrome-setup-vs-lessons-study-2026-12-17.md`.

- [ ] Driver is a section, not a browser: the AI drives the owner's system browser through the extension + native door (one enum action, verify-after-act, off by default, no `debugger` permission, no built-in browser to maintain). Timing is response time between video lane, audio lane, and driver — measure snapshot→decision→click→per-lane play response with a simple test action before tuning; pace on media state. Study: `~/workspace/library/studies/general-driver-section-study-2026-12-17.md`.

- [ ] Parse powerful but tiny, research funnel broad→exact (Elaina 2026-12-17: "deep research broad scope is rough-out, narrow as research goes"): rough-out wide (HTML/screenshot/a11y/markdown), narrow by constraints (no debugger, local model, enum verbs), land exact decision — labeled action map + landmarks + heading outline as compact lines under a counted char budget (~600 est tokens), duplicates counted not repeated, priority pruning, diff/unchanged = zero brain tokens, prompt rebuilt from validated actions never page text verbatim. Study: `~/workspace/library/studies/tiny-parser-study-2026-12-17.md`.

- [ ] Manifest before search (Elaina 2026-12-17: "we keep the parser refining the manifest through conversation and when the user is ready it hits search then the browser searches headless first"): conversation narrows a rough manifest (diff + specificity shown; "build a car" broad vs "2.5L V6 blower forged internals" exact), search absent in code until owner-ready and reset if manifest changes after ready, queries generated from the manifest, headless first, closest matches parsed against slots under counted budget, system-browser driver opens a match enum-only (OPEN_MATCH/STOP/ASK_HUMAN — no buy/checkout exists). Model may propose slots, code validates. Headless while building = owner-enabled AI-only background lane (capped/cached/stale-flagged; cannot set ready, mutate slots, present matches, or emit driver ids; user sees only manifest diff/specificity/final setup) — background never satisfies the final ready gate, and invisible-to-user must stay logged-to-owner. Study: `~/workspace/library/studies/manifest-refining-parser-study-2026-12-17.md`.

- [ ] P0 face is product, not explainer (2026-12-17): real chat input with slot correction/removal + diff/generation shown, final matches scored with contradiction penalties in plain words and OPEN_MATCH only, owner action log face (bounded, refusals logged before raise, background counts logged evidence hidden), 300px popup key-designed gold once on Driver, course/research modes separated in face as in skeleton; skeleton slots/specificity are the one source of numbers, stale is a real state. Sim: manifest 76/76, extension v1.5.0 sims ALL PASS, hands byte-identical. Preview: `~/workspace/your_files/manifest-driver-preview.html`.

- [ ] Live-proof ladder, three locks (2026-12-17 lane 1): confinement = enum grammar (shape only, code re-validates — grammar narrows, code decides) + native-messaging door (pinned add-on ID, designed stdio path, probe actual binary/profile/host paths on metal before install) + verify-after-act assertion (model proposes, assertion disposes; no model-declared completion). Proof climbs sim → host probe → enum probe on exact model/hardware → gate run owner can see → course run; no rung substitutes for the next and claim language follows the rung (sim-proven ≠ probe-proven ≠ live-proven). Study: `~/workspace/library/studies/live-proof-confinement-lane1-study-2026-12-17.md`.

---

One line: one job, one look, everywhere — and a fix that hasn't passed its test doesn't ship.

## Redundant code and face structure (Elaina, 2026-12-26)

**Redundant code:** same logic written twice or more, so a fix lands in one copy and the other keeps the bug. Dead code nothing calls. Constants scattered across places. Wiring with two paths to one job. File-level doubles: stale backups/exports/logs in the live tree.

**Redundant face structure:** elements repeating one fact (bar + number + badge). Panels inside panels with no hierarchy job. Buttons that look tappable and aren't. Labels competing with prose. Anything whose removal changes nothing the user can do or know.

**Test:** remove it in a throwaway. If nothing breaks and nothing is lost, it was redundant. Archive, don't delete; manifest the move; latest backup stays.

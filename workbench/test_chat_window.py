"""Chat window only (2026-12-27): organized prose, honest context,
tags chips/pill, pace, tokens, Send pairing user+model, Clear
tombstone, both faces. Loadout button functions same; nothing else.
Run: python3 test_chat_window.py"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "bridge"))
import alice_bridge as bridge  # noqa: E402


def read(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as f:
        return f.read()


def paired(text):
    return (text.count("*") % 2 == 0 and text.count('"') % 2 == 0
            and text.count("((") == text.count("))"))


def test_model_reply_pairing():
    # Stray turn-end markers + unclosed/crossed model prose pair up.
    for raw in ('She smiled. "Careful."*"', '*waves "hi* there"',
                '((rain ticks', '*a* "b" ((c))'):
        out = bridge.normalize_tags(raw)
        assert paired(out), (raw, out)
    # Old unpaired assistant history re-enters paired.
    role, tagged = bridge.tag_turn(
        {"role": "assistant", "author": "Sati",
         "content": '*waves "hi* there" ((rain'})
    assert role == "assistant" and paired(tagged), tagged
    # Mixed user turn keeps segments, labelled Mixed.
    role, tagged = bridge.tag_turn(
        {"role": "user", "author": "You", "mode": "Mixed",
         "content": '*waves* "hi" ((rain))'}, player_name="Elaina")
    assert "Mixed turn" in tagged and '*waves* "hi" ((rain))' in tagged


def test_clear_tombstone_bridge():
    old = [{"author": "You", "text": "old", "at": 100},
           {"author": "Sati", "text": "older"}]
    new = [{"author": "You", "text": "after clear", "at": 300}]
    existing = {"alice_story_messages": json.dumps(old)}
    clean = {"alice-story-cleared-at-v1": "200",
             "alice_story_messages": json.dumps(old + new),
             "alice-checkpoint-v1": json.dumps(
                 {"history": [{"content": "old", "at": 100},
                              {"content": "new", "at": 300}]})}
    out = bridge._reconcile_stale_push(dict(clean), dict(existing))
    turns = json.loads(out["alice_story_messages"])
    assert [t["text"] for t in turns] == ["after clear"], turns
    cp = json.loads(out["alice-checkpoint-v1"])
    assert [h["content"] for h in cp["history"]] == ["new"], cp
    assert out["alice-story-cleared-at-v1"] == "200"
    # Stale face without the tombstone cannot resurrect cleared turns.
    stale = {"alice_story_messages": json.dumps(old)}
    out2 = bridge._reconcile_stale_push(
        dict(stale), {"alice-story-cleared-at-v1": "200",
                      "alice_story_messages": "[]"})
    assert json.loads(out2["alice_story_messages"]) == []


def test_faces_parity_and_loadout():
    desktop = read("face-desktop", "chat.html")
    mobile = read("face-mobile", "Alice.html")
    sync = read("face-desktop", "alice-save-sync.js")
    bridge_src = read("bridge", "alice_bridge.py")
    for face in (desktop, mobile):
        # tags chips/pill, tokens, pace, pairing, clear tombstone,
        # honest context from sent assembly
        for marker in ('"Speak"', "*Act*", "((Narrate))",
                       'data-token="{{char}}"', 'data-token="{{user}}"',
                       "Gentle 300", "normalizeTags",
                       "alice-story-cleared-at-v1",
                       "contextLineTokens", "counted from what was sent",
                       "history + draft; full count after Send"):
            assert marker in face, marker
    assert "tagPill" in desktop and "tag-pill" in mobile
    assert "renderProse" in desktop and "renderProse" in mobile
    assert "chatNames()" in mobile  # {{char}}/{{user}} render as names
    assert "alice-story-cleared-at-v1" in sync
    for marker in ("context_tokens_est", "history_dropped",
                   "left out to fit context", '"Mixed"'):
        assert marker in bridge_src, marker
    assert "collapsed to journal" not in bridge_src
    # Loadout button functions same: both doors + handler + render.
    assert mobile.count('data-nav-view="loadout"') >= 2
    assert 'href="#loadout"' in mobile
    assert "querySelectorAll('[data-nav-view=\"loadout\"]')" in mobile
    assert "starterRender" in mobile
    assert "Open Loadout and Pocket" in mobile


def test_js_context_and_merge():
    script = r"""
global.window = global;
global.document = { getElementById: () => null,
  createElement: () => ({ style: {}, setAttribute() {} }),
  body: { appendChild() {} }, addEventListener() {} };
global.localStorage = { _d: {}, length: 0,
  getItem(k) { return this._d[k] || null; },
  setItem(k, v) { this._d[k] = v; }, removeItem(k) { delete this._d[k]; },
  key() { return null; } };
global.sessionStorage = { getItem: () => "1", setItem() {} };
global.fetch = () => Promise.reject(new Error("offline"));
require(process.argv[1]);  // alice-tags.js
const line = ALICE_TAGS.contextLineTokens(9000, 10240, 3,
  "counted from what was sent");
if (!line.includes("9,000 / 10,240") || !line.includes("3 oldest turns"))
  throw new Error(line);
require(process.argv[2]);  // alice-save-sync.js
const merge = window.__aliceSaveSync.merge;
const local = { "alice-story-cleared-at-v1": "200",
  "alice_story_messages": JSON.stringify(
    [{ text: "old", at: 100 }, { text: "new", at: 300 }]) };
const server = { "alice_story_messages": JSON.stringify(
  [{ text: "old", at: 100 }, { text: "legacy" }]) };
const out = merge(local, server);
const turns = JSON.parse(out["alice_story_messages"]);
if (turns.length !== 1 || turns[0].text !== "new")
  throw new Error(JSON.stringify(turns));
console.log("js ok");
"""
    out = subprocess.run(
        ["node", "-e", script,
         os.path.join(HERE, "face-desktop", "alice-tags.js"),
         os.path.join(HERE, "face-desktop", "alice-save-sync.js")],
        capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "js ok" in out.stdout


def test_inline_scripts_parse():
    # Every inline <script> in both chat faces parses.
    import re
    for name, html in (("desktop", read("face-desktop", "chat.html")),
                       ("mobile", read("face-mobile", "Alice.html"))):
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert scripts, name
        for i, src in enumerate(scripts):
            out = subprocess.run(
                ["node", "-e",
                 "new (require('vm').Script)(require('fs')"
                 ".readFileSync(0, 'utf8'))"],
                input=src, capture_output=True, text=True)
            assert out.returncode == 0, (name, i, out.stderr[:500])


if __name__ == "__main__":
    test_model_reply_pairing()
    test_clear_tombstone_bridge()
    test_faces_parity_and_loadout()
    test_js_context_and_merge()
    test_inline_scripts_parse()
    print("chat window tests ok")

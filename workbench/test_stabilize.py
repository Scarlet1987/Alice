"""Stabilize without overhaul (2026-12-27): tags paired, plain picker,
maker checklist, context budget. Run: python3 -m pytest test_stabilize.py
or plain python3 test_stabilize.py."""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "bridge"))
import alice_bridge as bridge  # noqa: E402

CASES = {
    '*sets cup.* "You came." ((Rain.))': '*sets cup.* "You came." ((Rain.))',
    '*"a* b"': '*"a"* b',
    '**': '', '""': '', '(())': '',
    '*unclosed': '*unclosed*',
    'orphan )) here': 'orphan  here',
    'She whispered. "Careful."*"': 'She whispered. "Careful."',
    '*{{char}} waves.* "Hi, {{user}}."':
        '*{{char}} waves.* "Hi, {{user}}."',
}


def paired(text):
    return (text.count("*") % 2 == 0 and text.count('"') % 2 == 0
            and text.count("((") == text.count("))"))


def test_bridge_normalize():
    for raw, want in CASES.items():
        got = bridge.normalize_tags(raw)
        assert got == want, (raw, got, want)
        assert paired(got)
        assert bridge.normalize_tags(got) == got  # idempotent


def test_bridge_wrap():
    # Tagged mixed turn passes through, never re-wrapped.
    assert bridge.wrap_mode_marker("Speak", '*waves* "hi"') == '*waves* "hi"'
    # Plain turn keeps old single-mode wrap.
    assert bridge.wrap_mode_marker("Act", "waves") == "*waves*"
    assert bridge.wrap_mode_marker("Speak", "hi") == '"hi"'
    role, tagged = bridge.tag_turn(
        {"role": "user", "author": "You", "mode": "Speak",
         "content": '*waves* "hi" ((rain))'}, player_name="Elaina")
    assert role == "user" and "Mixed turn" in tagged


def test_js_twin_and_wiring():
    script = r"""
global.window = global;
require(process.argv[1]);
// normalize twin agrees + fuzz pairing/idempotent
const cases = JSON.parse(process.argv[2]);
for (const [raw, want] of Object.entries(cases)) {
  const got = ALICE_TAGS.normalizeTags(raw);
  if (got !== want) throw new Error(raw + " -> " + got + " != " + want);
}
let seed = 42;
const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const pieces = ["*", '"', "((", "))", "a", " ", "{{char}}", "."];
for (let n = 0; n < 5000; n++) {
  let t = "";
  for (let k = 0; k < 12; k++) t += pieces[Math.floor(rnd() * pieces.length)];
  const out = ALICE_TAGS.normalizeTags(t);
  if (out.split("*").length % 2 === 0) throw new Error("unpaired * " + out);
  if (out.split('"').length % 2 === 0) throw new Error('unpaired " ' + out);
  if ((out.match(/\(\(/g) || []).length !== (out.match(/\)\)/g) || []).length)
    throw new Error("unpaired (( " + out);
  if (ALICE_TAGS.normalizeTags(out) !== out) throw new Error("not idempotent " + out);
}
// chip wiring fake DOM: tap Act, type, tap again, Speak segment
function fakeInput() {
  return { value: "", selectionStart: 0, selectionEnd: 0,
    focus() {}, setSelectionRange(a, b) { this.selectionStart = a; this.selectionEnd = b; },
    addEventListener() {} };
}
function fakeChip(mode) {
  return { mode, attrs: {}, listeners: {},
    getAttribute(k) { return k === "data-mode" ? this.mode : this.attrs[k]; },
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener(ev, fn) { this.listeners[ev] = fn; },
    click() { this.listeners.click(); } };
}
const input = fakeInput();
const chips = ["Speak", "Act", "Narrate"].map(fakeChip);
const pill = { textContent: "", hidden: true };
ALICE_TAGS.wireComposer({ input, pill, chips, tokenChips: [] });
chips[1].click();                       // *|*
if (input.value !== "**" || pill.hidden) throw new Error("act open " + input.value);
input.value = "*waves*"; input.selectionStart = 6; input.selectionEnd = 6;
chips[1].click();                       // finish past closer
if (input.value !== "*waves*" || input.selectionStart !== 7)
  throw new Error("act finish " + input.value + " @" + input.selectionStart);
chips[0].click();
input.value = '*waves* "hi"'; input.selectionStart = 11; input.selectionEnd = 11;
chips[0].click();
if (ALICE_TAGS.normalizeTags(input.value) !== '*waves* "hi"')
  throw new Error("mixed " + input.value);
// plain picker + context budget
if (!ALICE_TAGS.modelLine("hf.co/FadedRedStar/Anubis-Mini-8B-v1-heretic-GGUF:Q4_K_M").includes("Default")) throw new Error("default");
if (!ALICE_TAGS.modelLine("rocinante-x-heresy:latest").includes("2.3 GB spill"))
  throw new Error("spill");
if (!ALICE_TAGS.contextLine(24576).includes("6,144")) throw new Error("context");
console.log("js ok");
"""
    import json
    out = subprocess.run(
        ["node", "-e", script,
         os.path.join(HERE, "face-desktop", "alice-tags.js"),
         json.dumps(CASES)],
        capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "js ok" in out.stdout


def test_faces_wired():
    def read(*parts):
        with open(os.path.join(HERE, *parts), encoding="utf-8") as f:
            return f.read()
    desktop = read("face-desktop", "chat.html")
    mobile = read("face-mobile", "Alice.html")
    for face in (desktop, mobile):
        assert "alice-tags.js" in face
        assert 'data-token="{{char}}"' in face
        assert "normalizeTags" in face and "contextLine" in face
        assert '"Speak"' in face and "*Act*" in face
    index = read("face-desktop", "index.html")
    assert "modelApply" in index and "Preview only" in index
    maker = read("face-desktop", "character-maker.html")
    assert "makerChecklist" in maker and "required left" in maker
    assert "card only, not counted" in maker


if __name__ == "__main__":
    test_bridge_normalize(); test_bridge_wrap()
    test_js_twin_and_wiring(); test_faces_wired()
    print("stabilize tests ok")

#!/usr/bin/env python3
"""Gender pill lock + Forge Character -> Gear Forge (2026-12-27).

Static wiring proof for both faces plus a node run of the shared
constants. Live browser clicks remain Elaina's eye-check.
"""
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="ignore")


class GenderGearFlowTest(unittest.TestCase):
    def test_constants_normalize_and_pronouns(self):
        script = """
global.window = {};
require(process.argv[1]);
const C = window.ALICE_CONSTANTS;
const assert = require('assert');
assert.strictEqual(C.normalizeGender(' Female '), 'female');
assert.strictEqual(C.normalizeGender('nope'), '');
assert.strictEqual(C.pronounsFor('female'), 'she/her');
assert.strictEqual(C.pronounsFor('male'), 'he/him');
assert.strictEqual(C.pronounsFor('custom'), 'they/them');
assert.strictEqual(C.genderOf({appearance: {sex: 'Female'}}), 'female');
assert.strictEqual(C.genderOf({figure: {sex: 'CUSTOM'}}), 'custom');
assert.strictEqual(C.genderOf(null), '');
console.log('constants ok');
"""
        out = subprocess.run(
            ["node", "-e", script, str(ROOT / "face-desktop/alice-constants.js")],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("constants ok", out.stdout)

    def test_desktop_pill_locks_and_forge_hands_off(self):
        maker = read("face-desktop/character-maker.html")
        self.assertNotIn("sex.value = (sex.value === v) ? '' : v", maker)
        self.assertIn("genderOf(edit)", maker)
        self.assertIn("Pick Male, Female, or Custom first", maker)
        self.assertIn("pronounsFor(forgeAppearance.sex)", maker)
        self.assertIn("alice-gear-forge-open-v1", maker)
        self.assertIn("window.location.href = '/desktop/#gear-forge'", maker)

    def test_desktop_home_preserves_gender_and_opens_gear_forge(self):
        home = read("face-desktop/index.html")
        self.assertIn("c.sex = window.ALICE_CONSTANTS.genderOf(rec)", home)
        self.assertIn("sex: _sex, pronouns: window.ALICE_CONSTANTS.pronounsFor(_sex)", home)
        self.assertIn("window.__aliceOpenGearForge = function (characterId)", home)
        self.assertIn('localStorage.getItem("alice-gear-forge-open-v1")', home)

    def test_mobile_no_default_gender_and_forge_lands_in_gear_forge(self):
        mobile = read("face-mobile/Alice.html")
        male = re.search(r'data-preset="male"[^>]*class="([^"]*)"', mobile)
        self.assertIsNotNone(male)
        self.assertNotIn("bg-forest-active", male.group(1))
        self.assertIn("function lockedGender()", mobile)
        self.assertIn("paintGenderPills(window.ALICE_CONSTANTS.genderOf(rec))", mobile)
        self.assertIn("Pick Male, Female, or Custom first", mobile)
        self.assertIn("pronouns: window.ALICE_CONSTANTS.pronounsFor(lockedGender())", mobile)
        self.assertIn('window.aliceShowView("loadout")', mobile)
        self.assertIn("window.__aliceOpenGearForge(rec.id)", mobile)
        self.assertIn("pronounsFor(window.ALICE_CONSTANTS.genderOf(x))", mobile)

    def test_bridge_locked_gender_wins_pronouns(self):
        bridge = read("bridge/alice_bridge.py")
        self.assertIn("Locked gender wins", bridge)
        self.assertIn(
            '_pr=str({"female":"she/her","male":"he/him","custom":"they/them"}.get(_sx)',
            bridge,
        )


if __name__ == "__main__":
    unittest.main()

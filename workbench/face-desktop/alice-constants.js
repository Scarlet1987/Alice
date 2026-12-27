/* Alice constants — ONE home, both faces (doubles consolidation
   2026-12-26). Bridge twins in bridge/alice_bridge.py: PACE_BUDGET,
   _LOADOUT_CATS, _GEAR_CATS — change both files together. */
window.ALICE_CONSTANTS = {
  // Pacing ladder: name -> token budget. Bridge enforces; faces label.
  PACING: { Concise: 130, Gentle: 300, Balanced: 450, Literary: 700 },
  PACING_NAMES: ["Concise", "Gentle", "Balanced", "Literary"],
  PACING_DEFAULT: "Gentle",
  // Pocket loadout categories (armor included).
  LOADOUT_CATS: ["clothing", "weapons", "armor", "accessories", "tech"],
  // Gear Forge categories (armor excluded — intentional, no Armor pill yet).
  GF_CATS: [["weapons", "Weapons"], ["accessories", "Accessories"],
            ["clothing", "Clothing"], ["tech", "Tech/tools"]],
  // Kardashev canonical spelling: arabic "Type 1" (Ilida). Stage
  // cards display roman; normalizeKardashev maps any spelling here.
  KARDASHEV: ["Type 0", "Type 1", "Type 2", "Type 3"],
  KARDASHEV_DEFAULT: "Type 1",
  normalizeKardashev: function (v) {
    var roman = { "Type I": "Type 1", "Type II": "Type 2",
                  "Type III": "Type 3", "Type IV": "Type 3" };
    if (roman[v]) return roman[v];
    return this.KARDASHEV.indexOf(v) >= 0 ? v : this.KARDASHEV_DEFAULT;
  }
};

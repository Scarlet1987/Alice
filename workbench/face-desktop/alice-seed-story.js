/* Alice Seed the Story — ONE shared implementation, both faces (doubles consolidation 2026-12-26). */
/* Seed the Story — opening scene, one door (Elaina, 2026-12-25).
   The seed IS the opening scene: New Story asks once, prefilled from
   the Main character seed; creating writes the same seed back to
   Character Detail. Skip starts blank; Cancel creates nothing. */
(function () {
  if (window.aliceOpeningDoor) return;
  var style = document.createElement('style');
  style.textContent = [
    '#alice-opening-door{position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;background:rgba(7,25,17,.88);padding:16px;box-sizing:border-box}',
    '#alice-opening-door.open{display:flex}',
    '#alice-opening-card{background:#0e291d;color:#E0F6E8;border:1px solid #22342B;border-radius:14px;max-width:520px;width:100%;padding:22px;box-sizing:border-box;box-shadow:0 18px 50px rgba(0,0,0,.5)}',
    '#alice-opening-card h2{margin:0 0 8px;font-size:24px;color:#E0F6E8}',
    '#alice-opening-card p{margin:0 0 14px;color:#9BB0A3;line-height:1.45}',
    '#alice-opening-kinds{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}',
    '#alice-opening-kinds button{min-height:44px;padding:10px 18px;border-radius:999px;border:1px solid #22342B;background:#1B3629;color:#E0F6E8;font-size:15px;cursor:pointer}',
    '#alice-opening-kinds button[aria-pressed="true"]{background:#145A38;border-color:#c9a24d;color:#fff}',
    '#alice-opening-text{width:100%;min-height:130px;box-sizing:border-box;background:#071911;color:#E0F6E8;border:1px solid #c9a24d;border-radius:10px;padding:12px;font-size:16px;line-height:1.5;resize:vertical}',
    '#alice-opening-conflict{display:none;margin:0 0 12px;color:#c9a24d;line-height:1.45}',
    '#alice-opening-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}',
    '#alice-opening-actions button{min-height:44px;padding:10px 18px;border-radius:10px;border:1px solid #22342B;background:#1B3629;color:#E0F6E8;font-size:15px;cursor:pointer}',
    '#alice-opening-create{background:#145A38;border-color:#c9a24d;color:#fff;font-weight:700}'
  ].join('');
  document.head.appendChild(style);
  var wrap = document.createElement('div');
  wrap.id = 'alice-opening-door';
  wrap.setAttribute('role', 'dialog');
  wrap.setAttribute('aria-modal', 'true');
  wrap.setAttribute('aria-labelledby', 'alice-opening-title');
  wrap.innerHTML = '<div id="alice-opening-card">' +
    '<h2 id="alice-opening-title">Seed the Story — your opening scene</h2>' +
    '<p>One rough paragraph: where it starts, in your words. Alice begins there and builds up — never echoes it back, never drops you elsewhere. The character boxes give it precision. Skip to start blank.</p>' +
    '<p id="alice-opening-conflict"></p>' +
    '<div id="alice-opening-kinds" role="group" aria-label="Seed kind">' +
    '<button type="button" data-door-kind="home" aria-pressed="false">Home</button>' +
    '<button type="button" data-door-kind="work" aria-pressed="false">Work</button>' +
    '<button type="button" data-door-kind="school" aria-pressed="false">School</button>' +
    '</div>' +
    '<textarea id="alice-opening-text" aria-label="Seed the Story — your opening scene" placeholder="It starts in bed, before the kettle..."></textarea>' +
    '<div id="alice-opening-actions">' +
    '<button type="button" id="alice-opening-create">Create story</button>' +
    '<button type="button" id="alice-opening-skip">Skip seed</button>' +
    '<button type="button" id="alice-opening-cancel">Cancel</button>' +
    '</div></div>';
  document.body.appendChild(wrap);
  var onCreate = null, kind = '';
  var STARTERS = {home:'It starts at home, where ',work:'It starts at work, where ',school:'It starts at school, where '};
  function paint() {
    wrap.querySelectorAll('[data-door-kind]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-door-kind') === kind ? 'true' : 'false');
    });
  }
  wrap.querySelectorAll('[data-door-kind]').forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.getAttribute('data-door-kind');
      kind = (kind === k ? '' : k);
      var box = wrap.querySelector('#alice-opening-text');
      if (kind && !box.value.trim()) box.value = STARTERS[kind];
      paint();
    });
  });
  function mainSeed() {
    try {
      var roster = JSON.parse(localStorage.getItem('alice-roster-v1') || '[]');
      var mainId = localStorage.getItem('alice-main-character-id') || '';
      var main = null;
      (Array.isArray(roster) ? roster : []).forEach(function (c) {
        if (c && c.characterRole === 'main' && (!mainId || c.id === mainId)) main = c;
      });
      if (!main) (Array.isArray(roster) ? roster : []).forEach(function (c) {
        if (c && c.characterRole === 'main') main = c;
      });
      var s = (main && main.storySeed && typeof main.storySeed === 'object') ? main.storySeed : {};
      return { kind: (['home','work','school'].indexOf(s.kind) >= 0 ? s.kind : ''),
               text: typeof s.text === 'string' ? s.text : '', main: main };
    } catch (e) { return { kind: '', text: '', main: null }; }
  }
  function writeMainSeed(seed) {
    try {
      var roster = JSON.parse(localStorage.getItem('alice-roster-v1') || '[]');
      var mainId = localStorage.getItem('alice-main-character-id') || '';
      var changed = false;
      (Array.isArray(roster) ? roster : []).forEach(function (c) {
        if (c && c.characterRole === 'main' && (!mainId || c.id === mainId)) {
          c.storySeed = { kind: seed.kind, text: seed.text }; c.seedJourneyAt = Date.now(); changed = true;
        }
      });
      if (changed) localStorage.setItem('alice-roster-v1', JSON.stringify(roster));
      var active = JSON.parse(localStorage.getItem('alice_active_character') || 'null');
      if (active && active.characterRole === 'main' && (!mainId || active.id === mainId)) {
        active.storySeed = { kind: seed.kind, text: seed.text }; active.seedJourneyAt = Date.now();
        localStorage.setItem('alice_active_character', JSON.stringify(active));
      }
    } catch (e) {}
  }
  function conflictNote(seedText) {
    try {
      var stories = JSON.parse(localStorage.getItem('alice-stories-v1') || '[]');
      var hub = JSON.parse(localStorage.getItem('alice_hub_ui') || '{}');
      var adv = JSON.parse(localStorage.getItem('alice_adventure') || '{}');
      var idx = (typeof hub.storyIdx === 'number') ? hub.storyIdx : adv.storyIdx;
      var story = (Array.isArray(stories) && typeof idx === 'number') ? stories[idx] : null;
      var opening = story && typeof story.openingParagraph === 'string' ? story.openingParagraph.trim() : '';
      if (opening && seedText && opening !== seedText) {
        return 'Two saved starts differ. Character Detail seed is in the box; the current story opening is: "' + opening + '" Creating with the box text chooses it for the new story — neither is dropped.';
      }
    } catch (e) {}
    return '';
  }
  function close() { wrap.classList.remove('open'); onCreate = null; }
  function finish(seed) {
    var cb = onCreate; close();
    if (!seed.skipped) writeMainSeed(seed);
    if (cb) cb(seed);
  }
  wrap.querySelector('#alice-opening-create').addEventListener('click', function () {
    finish({ kind: kind, skipped: false,
      text: wrap.querySelector('#alice-opening-text').value.replace(/\s+/g, ' ').trim().slice(0, 2000) });
  });
  wrap.querySelector('#alice-opening-skip').addEventListener('click', function () {
    finish({ kind: '', text: '', skipped: true });
  });
  wrap.querySelector('#alice-opening-cancel').addEventListener('click', close);
  wrap.addEventListener('click', function (e) { if (e.target === wrap) close(); });
  window.aliceSeedOpening = { mainSeed: mainSeed, writeMainSeed: writeMainSeed };
  window.aliceOpeningDoor = function (cb) {
    onCreate = cb;
    var seed = mainSeed();
    kind = seed.kind;
    wrap.querySelector('#alice-opening-text').value = seed.text;
    var note = conflictNote(seed.text);
    var el = wrap.querySelector('#alice-opening-conflict');
    el.textContent = note; el.style.display = note ? 'block' : 'none';
    paint();
    wrap.classList.add('open');
    setTimeout(function () { wrap.querySelector('#alice-opening-text').focus(); }, 30);
  };
})();

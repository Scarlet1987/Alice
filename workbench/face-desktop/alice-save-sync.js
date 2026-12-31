/* Alice save sync — ONE shared implementation, both faces
   (doubles consolidation 2026-12-26; was desktop file + mobile
   inline copy, already diverged). localStorage is the pile, bridge
   stashes to saves/ shelves. One world every face.
   Bridge twin: bridge/alice_bridge.py _reconcile_stale_push et al.
   is the authority against stale pushes — rule changes land in
   BOTH files. Face label: window.__aliceFace set before load. */
(function () {
  'use strict';
  var FACE = window.__aliceFace || 'desktop';
  var META = 'alice-save-sync-meta', timer = null, pushing = false, dirty = false, gearRemoved = [];
  var ready = false, readyWaiters = []; // no push before initial pull settles (seat-stamp wipe race)
  var statusEl = document.getElementById('save-sync-status');
  if (!statusEl && FACE !== 'mobile') {
    statusEl = document.createElement('div');
    statusEl.id = 'save-sync-status';
    statusEl.setAttribute('role', 'status');
    statusEl.style.cssText = 'position:fixed;left:10px;bottom:10px;z-index:9998;background:#0e291d;color:#9BB0A3;border:1px solid #22342B;border-radius:8px;padding:6px 10px;font:13px "Varela Round",system-ui,sans-serif;max-width:70vw';
    statusEl.textContent = 'Save shelves…';
    document.body.appendChild(statusEl);
  }
  function status(t) { if (statusEl) statusEl.textContent = t; }
  function collect() {
    var o = {};
    try { for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i);
      if (k && k.indexOf('alice') === 0 && k !== META) o[k] = localStorage.getItem(k); } } catch (e) {}
    return o;
  }
  function hash(o) { var s = JSON.stringify(o), h = 0;
    for (var i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    return String(h) + ':' + s.length; }
  function meta() { try { return JSON.parse(localStorage.getItem(META) || '{}'); } catch (e) { return {}; } }
  function setMeta(m) { try { localStorage.setItem(META, JSON.stringify(m)); } catch (e) {} }
  function parse(v, d) { try { return JSON.parse(v); } catch (e) { return d; } }
  // Gear Take-out tombstones (2026-12-26): a forged entry removed
  // from a Pocket stays out — merges re-add a missing entry only
  // with no tombstone, or when its addedAt is newer (added back).
  function gearRemovedUnion(local, server) {
    var seen = {}, out = [];
    [parse(server['alice-gear-removed-v1'], []),
     parse(local['alice-gear-removed-v1'], [])].forEach(function (list) {
      (Array.isArray(list) ? list : []).forEach(function (t) {
        if (!t || !t.gearId) return;
        var k = (t.charId || '') + '|' + t.gearId;
        if (k in seen) { if ((+t.at || 0) > (+out[seen[k]].at || 0)) out[seen[k]] = t; }
        else { seen[k] = out.length; out.push(t); } }); });
    return out;
  }
  function gearTombstoneAt(rec, gearId) {
    var at = 0;
    gearRemoved.forEach(function (t) {
      if (t && t.gearId === gearId && rec &&
          (t.charId === rec.id || t.charId === rec.name))
        at = Math.max(at, +t.at || 0); });
    return at;
  }
  function mergeRec(serverRec, localRec) {
    var out = {}, k;
    for (k in serverRec) out[k] = serverRec[k];
    for (k in localRec) { var v = localRec[k];
      if (v !== '' && v !== null && v !== undefined && !(Array.isArray(v) && !v.length)) out[k] = v; }
    // Seed/journey merge field by field (fixed 2026-12-26): filled
    // beats empty; an explicit clear only wins when its save stamp
    // (seedJourneyAt/seedAt, set on a real Save/Forge/door tap) is
    // newer than the filled copy. A stale empty copy never wipes.
    var _atS = Math.max(+((serverRec||{}).seedJourneyAt)||0, +((serverRec||{}).seedAt)||0);
    var _atL = Math.max(+((localRec||{}).seedJourneyAt)||0, +((localRec||{}).seedAt)||0);
    ['storySeed', 'journey'].forEach(function (f) {
      var sv = (serverRec && typeof serverRec[f] === 'object' && serverRec[f]) ? serverRec[f] : {};
      var lv = (localRec && typeof localRec[f] === 'object' && localRec[f]) ? localRec[f] : {};
      var m = {}, kk;
      for (kk in sv) m[kk] = sv[kk];
      for (kk in lv) { if (lv[kk] || !m[kk] || _atL > _atS) m[kk] = lv[kk]; }
      if (_atS > _atL) for (kk in sv) { if (sv[kk]) m[kk] = sv[kk]; }
      out[f] = m;
    });
    if (_atS || _atL) { out.seedJourneyAt = Math.max(_atS, _atL); out.seedAt = Math.max(_atS, _atL); }
    var _legacy = {'Panties':1,'Bra':1,'Socks':1,'Shirt':1,'Pants':1,'Jacket':1,'Hat':1,'Brass key, oversized':1,"The Duchess's fan":1,'Map with no roads drawn':1,'Golden Key':1,'Brass Pocket Watch':1};
    function _custom(r){var ps=r&&r.pocketStarter;if(!ps||typeof ps!=='object')return false;if(ps.md||ps.openSpots)return true;var lo=ps.loadout||{},found=false,custom=false;Object.keys(lo).forEach(function(c){var cat=lo[c]||{};Object.keys(cat).forEach(function(s){(cat[s]||[]).forEach(function(e){var n=e&&e.name?e.name:String(e);found=true;if(!_legacy[n])custom=true;});});});return found&&custom;}
    if (_custom(serverRec) && !_custom(localRec)) { out.pocketStarter = serverRec.pocketStarter; if (serverRec.pocket) out.pocket = serverRec.pocket; }
    (function () { var src = (serverRec && serverRec.pocketStarter && serverRec.pocketStarter.loadout) || {};
      var dst = out.pocketStarter && out.pocketStarter.loadout; if (!dst) return;
      // Taken out on purpose (tombstone newer than addedAt): a
      // stale copy still holding the entry does not keep it.
      var stripped = 0; Object.keys(dst).forEach(function (c) { ['worn', 'carried'].forEach(function (s) {
        if (!dst[c] || !Array.isArray(dst[c][s])) return;
        var before = dst[c][s].length;
        dst[c][s] = dst[c][s].filter(function (e) {
          if (!e || !e.forged || !e.gearId) return true;
          var at = gearTombstoneAt(out, e.gearId);
          return !at || (+e.addedAt || 0) > at; });
        stripped += before - dst[c][s].length; }); });
      if (stripped && typeof out.pocketStarter.openSpots === 'number')
        out.pocketStarter.openSpots = Math.min(99, out.pocketStarter.openSpots + stripped);
      var have = {}; Object.keys(dst).forEach(function (c) { ['worn', 'carried'].forEach(function (s) {
        ((dst[c] || {})[s] || []).forEach(function (e) { if (e && e.gearId) have[e.gearId] = 1; }); }); });
      var added = 0; Object.keys(src).forEach(function (c) { ['worn', 'carried'].forEach(function (s) {
        ((src[c] || {})[s] || []).forEach(function (e) { if (e && e.forged && e.gearId && !have[e.gearId] && dst[c] &&
            (!gearTombstoneAt(out, e.gearId) || (+e.addedAt || 0) > gearTombstoneAt(out, e.gearId))) {
          dst[c][s] = dst[c][s] || []; dst[c][s].push(e); have[e.gearId] = 1; added++; } }); }); });
      if (added && typeof out.pocketStarter.openSpots === 'number')
        out.pocketStarter.openSpots = Math.max(0, out.pocketStarter.openSpots - added); })();
    if (localRec && localRec.openingParagraph !== undefined &&
        (localRec.openingParagraph || !(serverRec && serverRec.openingParagraph) || _atL > _atS)) {
      out.openingParagraph = localRec.openingParagraph;
      if (localRec.openingSeedSent !== undefined) out.openingSeedSent = localRec.openingSeedSent;
      if (localRec.openingSeedSentText !== undefined) out.openingSeedSentText = localRec.openingSeedSentText;
      if (localRec.seedSkipped !== undefined) out.seedSkipped = localRec.seedSkipped;
    }
    return out;
  }
  // mergeRecs only for roster/stories: field-merge is record logic;
  // turns/quests/tombstones union plain (mobile semantics, unified).
  function unionArr(local, server, mergeRecs) {
    var seen = {}, out = [];
    [[server], [local]].forEach(function (pair) {
      (Array.isArray(pair[0]) ? pair[0] : []).forEach(function (x) {
        var key = (x && x.id) ? 'id:' + x.id : ((x && x.name) ? 'name:' + x.name : JSON.stringify(x));
        if (!(key in seen)) { seen[key] = out.length; out.push(x); }
        else if (mergeRecs && x && typeof x === 'object') out[seen[key]] = mergeRec(out[seen[key]], x);
      });
    });
    return out;
  }
  function merge(local, server) {
    var out = {}, k;
    for (k in server) out[k] = server[k];
    for (k in local) out[k] = local[k];
    gearRemoved = gearRemovedUnion(local, server);
    if (gearRemoved.length) out['alice-gear-removed-v1'] = JSON.stringify(gearRemoved);
    var lr = parse(local['alice-roster-v1'], []), sr = parse(server['alice-roster-v1'], []);
    var roster = unionArr(lr, sr, true);
    // Coverflow fix: identical roster copies (legacy index ids)
    // collapse to one; distinct same-name characters keep both.
    (function () { var seen = {}, keep = [];
      var _mainId = local['alice-main-character-id'] || server['alice-main-character-id'] || '';
      roster.forEach(function (c) { if (!c || typeof c !== 'object') return;
        var d = {}; Object.keys(c).sort().forEach(function (k) {
          if (k === 'id' || k === 'seedJourneyAt' || k === 'seedAt') return;
          var v = c[k];
          if ((k === 'journey' || k === 'storySeed') && v && typeof v === 'object' &&
              !Object.keys(v).some(function (kk) { return v[kk]; })) return;
          d[k] = v; });
        var g = JSON.stringify(d);
        if (g in seen) { if (_mainId && c.id === _mainId) keep[seen[g]] = c; return; }
        seen[g] = keep.length; keep.push(c); });
      roster = keep; })();
    if (roster.length) out['alice-roster-v1'] = JSON.stringify(roster);
    function remap(idxs, from) { return (Array.isArray(idxs) ? idxs : []).map(function (i) {
      var rec = from[i]; if (!rec) return -1;
      for (var j = 0; j < roster.length; j++)
        if (roster[j] === rec || (rec.id && roster[j].id === rec.id)) return j;
      for (var j2 = 0; j2 < roster.length; j2++)
        if (!rec.id && rec.name && roster[j2].name === rec.name) return j2;
      return -1; }).filter(function (i) { return i >= 0; }); }
    var party = remap(parse(local['alice-party-v1'], []), lr)
      .concat(remap(parse(server['alice-party-v1'], []), sr));
    // Coverflow fix: party-removal tombstones win over union.
    var _rmP = unionArr(parse(local['alice-party-removed-v1'], []),
                        parse(server['alice-party-removed-v1'], []));
    if (_rmP.length) out['alice-party-removed-v1'] = JSON.stringify(_rmP);
    var _rmIds = {}; _rmP.forEach(function (t) { if (t && t.id) _rmIds[t.id] = 1; });
    party = party.filter(function (v, i) { return party.indexOf(v) === i &&
      !(roster[v] && roster[v].id && _rmIds[roster[v].id]); }).slice(0, 10);
    out['alice-party-v1'] = JSON.stringify(party);
    (function () { // Stage-delete fix: tombstones win, identical copies collapse.
      function sig(s) { var d = {}; if (s && typeof s === 'object')
        Object.keys(s).sort().forEach(function (k) {
          if (k === 'id' || k === 'seedJourneyAt' || k === 'seedAt') return;
          var v = s[k];
          if ((k === 'journey' || k === 'storySeed') && v && typeof v === 'object' &&
              !Object.keys(v).some(function (kk) { return v[kk]; })) return;
          d[k] = v; });
        return JSON.stringify(d); }
      var dead = unionArr(parse(local['alice-deleted-stages-v1'], []),
                          parse(server['alice-deleted-stages-v1'], []));
      if (dead.length) out['alice-deleted-stages-v1'] = JSON.stringify(dead);
      var seen = {}, stages = unionArr(parse(local['alice-stages-v1'], []),
                                       parse(server['alice-stages-v1'], []))
        .filter(function (s) { if (!s || typeof s !== 'object') return false;
          var g = sig(s);
          if (dead.some(function (d) { return (d.id && s.id && d.id === s.id) || (d.sig && d.sig === g); })) return false;
          if (seen[g]) return false; seen[g] = 1; return true; });
      out['alice-stages-v1'] = JSON.stringify(stages);
      // Coverflow fix: story tombstones win, identical copies collapse.
      var deadSt = unionArr(parse(local['alice-deleted-stories-v1'], []),
                            parse(server['alice-deleted-stories-v1'], []));
      if (deadSt.length) out['alice-deleted-stories-v1'] = JSON.stringify(deadSt);
      var seenSt = {}, u = unionArr(parse(local['alice-stories-v1'], []),
                                     parse(server['alice-stories-v1'], []), true)
        .filter(function (s) { if (!s || typeof s !== 'object') return false;
          var g = sig(s);
          if (deadSt.some(function (d) { return (d.id && s.id && d.id === s.id) || (d.sig && d.sig === g); })) return false;
          if (seenSt[g]) return false; seenSt[g] = 1; return true; });
      out['alice-stories-v1'] = JSON.stringify(u); })();
    var _gfL = parse(local['alice-gear-forge-v1'], {}), _gfS = parse(server['alice-gear-forge-v1'], {});
    var _gfSeen = {}, _gfItems = [];
    [(_gfS.items || []), (_gfL.items || [])].forEach(function (list) { (Array.isArray(list) ? list : []).forEach(function (x) {
      if (!x || !x.id) return; if (_gfSeen[x.id]) { _gfItems[_gfSeen[x.id] - 1] = x; } else { _gfSeen[x.id] = _gfItems.length + 1; _gfItems.push(x); } }); });
    if (_gfItems.length) out['alice-gear-forge-v1'] = JSON.stringify({ version: 1, items: _gfItems });
    // Clear tombstone: cleared turns never resurrect from a stale
    // face; turns stamped after the clear survive.
    var clearedAt = Math.max(
      parseInt(local['alice-story-cleared-at-v1'] || '0', 10) || 0,
      parseInt(server['alice-story-cleared-at-v1'] || '0', 10) || 0);
    if (clearedAt) out['alice-story-cleared-at-v1'] = String(clearedAt);
    var turns = unionArr(parse(local['alice_story_messages'], []), parse(server['alice_story_messages'], []));
    if (clearedAt) turns = turns.filter(function (t) {
      return t && (+t.at || 0) > clearedAt; });
    if (turns.length || clearedAt) out['alice_story_messages'] = JSON.stringify(turns);
    if (clearedAt && out['alice-checkpoint-v1']) {
      var cp = parse(out['alice-checkpoint-v1'], null);
      if (cp && Array.isArray(cp.history)) {
        cp.history = cp.history.filter(function (h) {
          return h && (+h.at || 0) > clearedAt; });
        out['alice-checkpoint-v1'] = JSON.stringify(cp);
      }
    }
    var lq = parse(local['alice-quests-v1'], []), sq = parse(server['alice-quests-v1'], []);
    var quests = unionArr(Array.isArray(lq) ? lq : (lq.quests || []),
                          Array.isArray(sq) ? sq : (sq.quests || []));
    if (quests.length) out['alice-quests-v1'] = JSON.stringify({ version: 2, quests: quests });
    if (server['alice_active_model'] && (parseInt(server['alice_active_model_at']||'0',10) > parseInt(local['alice_active_model_at']||'0',10) || !local['alice_active_model_at'])) { out['alice_active_model'] = server['alice_active_model']; if (server['alice_active_model_at']) out['alice_active_model_at'] = server['alice_active_model_at']; }
    ['alice_active_character', 'alice-character-edit', 'alice-character-save'].forEach(function (key) {
      var so = parse(server[key], null), lo = parse(local[key], null);
      if (so && lo && typeof so === 'object' && typeof lo === 'object')
        out[key] = JSON.stringify(mergeRec(so, lo)); });
    var hub = Object.assign({}, parse(server['alice_hub_ui'], {}), parse(local['alice_hub_ui'], {}));
    if (parse(server['alice_hub_ui'], {}).partyFinalized) hub.partyFinalized = true;
    if (Object.keys(hub).length) out['alice_hub_ui'] = JSON.stringify(hub);
    return out;
  }
  function apply(keys) { Object.keys(keys).forEach(function (k) {
    try { localStorage.setItem(k, keys[k]); } catch (e) {} }); }
  function becomeReady() {
    if (ready) return; ready = true;
    var waiters = readyWaiters; readyWaiters = [];
    if (waiters.length) {
      // Flush after the pull handler's merge/apply completes, so the
      // queued push carries the merged pile, never the stale one.
      setTimeout(function () {
        var done = function () { waiters.forEach(function (w) { w.res(); }); };
        push(waiters[waiters.length - 1].source).then(done, done);
      }, 0);
    } else if (dirty) { dirty = false; schedule(); }
  }
  function push(source) {
    if (!ready) return new Promise(function (res) {
      readyWaiters.push({ source: source, res: res }); });
    var keys = collect();
    if (!Object.keys(keys).length && !meta().resetPending) { status('Nothing to stash yet — server shelves kept.'); return Promise.resolve(); }
    if (pushing) { dirty = true; return Promise.resolve(); }
    pushing = true; status('Stashing save to metal shelves…');
    return fetch('/api/save', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ keys: keys, source: source || FACE }), keepalive: true })
      .then(function (r) { return r.json(); }).then(function (d) {
        if (d && d.ok) { setMeta({ lastHash: hash(keys), lastServerUpdated: d.updated });
          status('Saved to metal shelves · ' + new Date(d.updated).toLocaleTimeString()); }
        else status('Save stash failed — browser copy kept.'); })
      .catch(function () { status('Metal unreachable — browser copy kept, will retry.'); })
      .then(function () { pushing = false; if (dirty) { dirty = false; schedule(); } });
  }
  function schedule() { clearTimeout(timer); timer = setTimeout(function () { push(FACE); }, 800); }
  var _set = localStorage.setItem.bind(localStorage), _rm = localStorage.removeItem.bind(localStorage);
  localStorage.setItem = function (k, v) { _set(k, v); if (k && k.indexOf('alice') === 0 && k !== META) schedule(); };
  localStorage.removeItem = function (k) { _rm(k); if (k && k.indexOf('alice') === 0 && k !== META) schedule(); };
  document.addEventListener('visibilitychange', function () { if (document.hidden) push(FACE); });
  /* Reset honors server too (previous world backed up on metal). */
  var resetBtn = document.getElementById('reset-world-btn');
  if (resetBtn) resetBtn.addEventListener('click', function () {
    var lbl = document.getElementById('reset-world-label');
    if (lbl && /confirm/i.test(lbl.textContent)) setMeta(Object.assign(meta(), { resetPending: true }));
  }, true);
  var exp = document.getElementById('export-save-btn'), imp = document.getElementById('import-save-btn'),
      file = document.getElementById('import-save-file');
  if (exp) exp.addEventListener('click', function () {
    var blob = new Blob([JSON.stringify({ aliceSaveExport: 1, exported: new Date().toISOString(), keys: collect() }, null, 1)],
      { type: 'application/json' });
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = 'alice-save.json'; a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    status('Save exported as alice-save.json.'); });
  if (imp && file) { imp.addEventListener('click', function () { file.click(); });
    file.addEventListener('change', function () { var f = file.files[0]; if (!f) return;
      f.text().then(function (t) { var d = JSON.parse(t), keys = d.keys || d;
        apply(merge(collect(), keys)); status('Import merged — nothing overwritten. Reloading…');
        push('import').then(function () { location.reload(); });
      }).catch(function () { status('Import failed — that file is not an Alice save.'); }); }); }
  fetch('/api/save').then(function (r) { return r.json(); }).then(function (srv) {
    becomeReady();
    var local = collect(), m = meta();
    if (m.resetPending && !Object.keys(local).length) {
      push('reset').then(function () { setMeta({});
        status('World reset — previous world backed up on metal.'); }); return; }
    if (!srv || !srv.exists || !srv.keys || !Object.keys(srv.keys).length) {
      if (Object.keys(local).length) push(FACE + '-migrate'); else status('Save shelves ready on metal.');
      return; }
    if (hash(local) === hash(srv.keys)) {
      setMeta({ lastHash: hash(local), lastServerUpdated: srv.updated });
      status('Save shelves in sync with metal.'); return; }
    if (!Object.keys(local).length || m.lastHash === hash(local)) {
      apply(srv.keys); setMeta({ lastHash: hash(srv.keys), lastServerUpdated: srv.updated });
      if (!sessionStorage.getItem('alice-save-pulled')) {
        sessionStorage.setItem('alice-save-pulled', '1');
        status('World pulled from metal shelves — reloading…'); location.reload(); }
      return; }
    apply(merge(local, srv.keys));
    push(FACE + '-merge').then(function () {
      if (!sessionStorage.getItem('alice-save-pulled')) {
        sessionStorage.setItem('alice-save-pulled', '1'); location.reload(); } });
  }).catch(function () { becomeReady(); status('Metal shelves unreachable — playing from browser copy.'); });
  /* Behind-the-scenes close (Elaina 2026-12-28): tell the bridge
     this face is open; when the last face closes, the bridge
     unloads the GPU and stops itself. No Close icon, no click.
     Navigation/reload re-registers inside the bridge grace. */
  var presenceId = '';
  try { presenceId = sessionStorage.getItem('alice-presence-id') || ''; } catch (e) {}
  if (!presenceId) {
    presenceId = FACE + '-' + Date.now().toString(36) + '-' +
      Math.random().toString(36).slice(2, 10);
    try { sessionStorage.setItem('alice-presence-id', presenceId); } catch (e) {}
  }
  function presence(state) {
    var body = JSON.stringify({ session: presenceId, state: state });
    try {
      if (state === 'gone' && navigator.sendBeacon &&
          navigator.sendBeacon('/api/presence',
            new Blob([body], { type: 'application/json' }))) return;
    } catch (e) {}
    try { fetch('/api/presence', { method: 'POST',
      headers: { 'Content-Type': 'application/json' }, body: body,
      keepalive: true }).catch(function () {}); } catch (e) {}
  }
  if (window.addEventListener) {  // real face, not a test harness
    presence('alive');
    setInterval(function () { presence('alive'); }, 4000);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) presence('alive'); });
    window.addEventListener('pagehide', function () { presence('gone'); });
    /* Shell WebKit may skip pagehide on window close; beforeunload is
       a second chance. If both are missed, the bridge prunes this
       session when its heartbeat goes stale and frees the port. */
    window.addEventListener('beforeunload', function () { presence('gone'); });
  }
  window.__aliceSaveSync = { collect: collect, merge: merge, push: push };
})();

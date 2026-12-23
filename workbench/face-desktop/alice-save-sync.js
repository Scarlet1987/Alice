/* Alice save sync — desktop parity (2026-12-18).
   Same pile -> index -> library shelves as mobile: localStorage is the
   pile, bridge stashes to saves/party.md etc. One world every face. */
(function () {
  'use strict';
  var META = 'alice-save-sync-meta', timer = null, pushing = false, dirty = false;
  var statusEl = document.getElementById('save-sync-status');
  if (!statusEl) {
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
  function mergeRec(serverRec, localRec) {
    var out = {}, k;
    for (k in serverRec) out[k] = serverRec[k];
    for (k in localRec) { var v = localRec[k];
      if (v !== '' && v !== null && v !== undefined && !(Array.isArray(v) && !v.length)) out[k] = v; }
    return out;
  }
  function unionArr(local, server) {
    var seen = {}, out = [];
    (Array.isArray(server) ? server : []).forEach(function (x) {
      var key = (x && x.id) ? 'id:' + x.id : ((x && x.name) ? 'name:' + x.name : JSON.stringify(x));
      seen[key] = out.length; out.push(x);
    });
    (Array.isArray(local) ? local : []).forEach(function (x) {
      var key = (x && x.id) ? 'id:' + x.id : ((x && x.name) ? 'name:' + x.name : JSON.stringify(x));
      if (key in seen) { if (x && typeof x === 'object') out[seen[key]] = mergeRec(out[seen[key]], x); }
      else { seen[key] = out.length; out.push(x); }
    });
    return out;
  }
  function merge(local, server) {
    var out = {}, k;
    for (k in server) out[k] = server[k];
    for (k in local) out[k] = local[k];
    var lr = parse(local['alice-roster-v1'], []), sr = parse(server['alice-roster-v1'], []);
    var roster = unionArr(lr, sr);
    if (roster.length) out['alice-roster-v1'] = JSON.stringify(roster);
    function remap(idxs, from) { return (Array.isArray(idxs) ? idxs : []).map(function (i) {
      var rec = from[i]; if (!rec) return -1;
      for (var j = 0; j < roster.length; j++)
        if (rec.id && roster[j].id === rec.id) return j;
      for (var j2 = 0; j2 < roster.length; j2++)
        if (!rec.id && rec.name && roster[j2].name === rec.name) return j2;
      return -1; }).filter(function (i) { return i >= 0; }); }
    var party = remap(parse(local['alice-party-v1'], []), lr)
      .concat(remap(parse(server['alice-party-v1'], []), sr));
    party = party.filter(function (v, i) { return party.indexOf(v) === i; }).slice(0, 10);
    if (party.length) out['alice-party-v1'] = JSON.stringify(party);
    ['alice-stages-v1', 'alice-stories-v1'].forEach(function (key) {
      var u = unionArr(parse(local[key], []), parse(server[key], []));
      if (u.length) out[key] = JSON.stringify(u); });
    var turns = unionArr(parse(local['alice_story_messages'], []), parse(server['alice_story_messages'], []));
    if (turns.length) out['alice_story_messages'] = JSON.stringify(turns);
    var lq = parse(local['alice-quests-v1'], []), sq = parse(server['alice-quests-v1'], []);
    var quests = unionArr(Array.isArray(lq) ? lq : (lq.quests || []),
                          Array.isArray(sq) ? sq : (sq.quests || []));
    if (quests.length) out['alice-quests-v1'] = JSON.stringify({ version: 2, quests: quests });
    var hub = Object.assign({}, parse(server['alice_hub_ui'], {}), parse(local['alice_hub_ui'], {}));
    if (parse(server['alice_hub_ui'], {}).partyFinalized) hub.partyFinalized = true;
    if (Object.keys(hub).length) out['alice_hub_ui'] = JSON.stringify(hub);
    return out;
  }
  function apply(keys) { Object.keys(keys).forEach(function (k) {
    try { localStorage.setItem(k, keys[k]); } catch (e) {} }); }
  function push(source) {
    var keys = collect();
    if (!Object.keys(keys).length) { status('Nothing to stash yet — server shelves kept.'); return Promise.resolve(); }
    if (pushing) { dirty = true; return Promise.resolve(); }
    pushing = true; status('Stashing save to metal shelves…');
    return fetch('/api/save', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ keys: keys, source: source || 'desktop' }), keepalive: true })
      .then(function (r) { return r.json(); }).then(function (d) {
        if (d && d.ok) { setMeta({ lastHash: hash(keys), lastServerUpdated: d.updated });
          status('Saved to metal shelves · ' + new Date(d.updated).toLocaleTimeString()); }
        else status('Save stash failed — browser copy kept.'); })
      .catch(function () { status('Metal unreachable — browser copy kept, will retry.'); })
      .then(function () { pushing = false; if (dirty) { dirty = false; schedule(); } });
  }
  function schedule() { clearTimeout(timer); timer = setTimeout(function () { push('desktop'); }, 800); }
  var _set = localStorage.setItem.bind(localStorage), _rm = localStorage.removeItem.bind(localStorage);
  localStorage.setItem = function (k, v) { _set(k, v); if (k && k.indexOf('alice') === 0 && k !== META) schedule(); };
  localStorage.removeItem = function (k) { _rm(k); if (k && k.indexOf('alice') === 0 && k !== META) schedule(); };
  document.addEventListener('visibilitychange', function () { if (document.hidden) push('desktop'); });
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
    var local = collect(), m = meta();
    if (!srv || !srv.exists || !srv.keys || !Object.keys(srv.keys).length) {
      if (Object.keys(local).length) push('desktop-migrate'); else status('Save shelves ready on metal.');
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
    push('desktop-merge').then(function () {
      if (!sessionStorage.getItem('alice-save-pulled')) {
        sessionStorage.setItem('alice-save-pulled', '1'); location.reload(); } });
  }).catch(function () { status('Metal shelves unreachable — playing from browser copy.'); });
  window.__aliceSaveSync = { collect: collect, merge: merge, push: push };
})();

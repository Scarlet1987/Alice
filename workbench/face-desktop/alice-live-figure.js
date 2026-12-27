/* Alice live figure — ONE shared implementation, both faces (doubles consolidation 2026-12-26). */
/* LIVE FIGURE (2026-12-18): the generic full-body figure
   follows the Tailor Filter sliders as they move — height, build
   (fat/muscle), bust, waist, hips, shoulders, sleeve, neck, inseam
   and thigh morph the silhouette. Attributes stay roll-only; this
   script never touches them. */
(function () {
  var host = document.getElementById('pvSwatch') || document.getElementById('char-preview-icon');
  if (!host) return;
  var img = document.getElementById('pvImg') || document.getElementById('char-preview-img');
  var status = document.getElementById('pvGenStatus') || document.getElementById('char-preview-status');
  var hint = document.getElementById('pvEmptyHint') || document.getElementById('char-preview-text');
  function el(ids) { for (var i = 0; i < ids.length; i++) { var e = document.getElementById(ids[i]); if (e) return e; } return null; }
  function val(ids, dflt) { var e = el(ids); var v = e ? parseFloat(e.value) : NaN; return isFinite(v) ? v : dflt; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function norm(v, lo, hi) { return clamp((v - lo) / (hi - lo), 0, 1); }
  function n(v) { return Math.round(v * 10) / 10; }

  function render() {
    var heightIn = clamp(val(['heightFeet', 'height-ft'], 5) * 12 + val(['heightInches', 'height-in'], 7), 48, 84);
    var bust = val(['bustSize', 'm-bust'], 36);
    var bustH = norm(val(['bustHeight'], 50), 0, 100);
    var shoulder = val(['shoulderWidth', 'm-shoulder'], 17);
    var sleeve = val(['sleeveLength', 'm-sleeve'], 32);
    var neck = val(['neck'], 15);
    var waist = val(['bodyWaist', 'm-waist'], 28);
    var hips = val(['bodyHips', 'm-hips'], 38);
    var inseam = val(['legLength'], heightIn * 0.46);
    var thigh = val(['thigh'], 22);
    var fatN = norm(val(['bodyFat', 'm-fat'], 20), 5, 50);
    var musN = norm(val(['bodyMuscle', 'm-muscle'], 30), 10, 60);
    var soft = fatN * 7, mus = musN * 5;

    var cx = 100, feet = 406;
    var H = 272 + norm(heightIn, 48, 84) * 118;           /* 272..390 tall in frame */
    var top = feet - H;
    var headR = clamp(H / 14.5, 17, 25);
    var headCy = top + headR;
    var neckY = headCy + headR * 0.92;
    var shoulderY = top + H * 0.175;
    var bustY = shoulderY + H * (0.105 - bustH * 0.045);  /* bust height slider lifts it */
    var legLen = H * clamp(inseam / heightIn, 0.36, 0.56);
    var crotchY = feet - legLen;
    var hipY = crotchY - H * 0.055;
    var waistY = hipY - H * 0.105;
    var kneeY = crotchY + legLen * 0.52;
    var ankleY = feet - 7;

    var neckHalf = 4.5 + norm(neck, 12, 20) * 5 + mus * 0.35 + soft * 0.25;
    var shoulderHalf = 23 + norm(shoulder, 12, 24) * 25 + mus * 0.9 + soft * 0.55;
    var bustHalf = clamp(9 + bust * 0.5 + soft * 0.8 + mus * 0.35, 18, 56);
    var waistHalf = clamp(7 + waist * 0.43 + soft * 1.05 + mus * 0.25, 14, 54);
    var hipHalf = clamp(9 + hips * 0.46 + soft * 0.85 + mus * 0.3, 18, 58);
    var thighHalf = clamp(6 + thigh * 0.42 + soft * 0.55 + mus * 0.65, 9, 27);
    var calfHalf = thighHalf * (0.52 + fatN * 0.14);
    var ankleHalf = 4.5 + fatN * 2.5 + musN * 1.2;
    var legCx = Math.max(hipHalf * 0.52, thighHalf + 2.5);
    var armW = 9 + fatN * 7 + musN * 8;
    var wristY = shoulderY + H * (0.27 + norm(sleeve, 20, 40) * 0.21);
    var elbowY = shoulderY + (wristY - shoulderY) * 0.52;
    var elbowX = shoulderHalf + 9 + fatN * 4 + musN * 3;
    var wristX = shoulderHalf + 13 + fatN * 5;

    /* ---- Finished figure (2026-12-18): a finished-drawing
       adult mannequin — refined anatomy, painterly shading derived
       from the picked skin/hair colours, cross-hatching, detailed
       face, hair, hands and feet. Every coordinate still derives
       from the Tailor sliders above, so proportions morph live.
       Muscle definition follows the muscle slider, softness follows
       the fat slider. Anatomical reference, smooth mannequin. ---- */
    function pickedBg(rowId, group) {
      var e = null;
      var row = document.getElementById(rowId);
      if (row) e = row.querySelector('.is-picked');
      if (!e) {
        var all = document.querySelectorAll('[data-swatch-group="' + group + '"]');
        for (var i = 0; i < all.length; i++) {
          if (/border-muted-gold/.test(all[i].className) && !/border-forest/.test(all[i].className)) { e = all[i]; break; }
        }
      }
      if (!e) return '';
      return e.style.backgroundColor || e.style.background || '';
    }
    function hairLenText() {
      var row = document.getElementById('hairLenRow');
      var e = row ? row.querySelector('.is-picked') : null;
      if (!e) e = document.querySelector('.hair-pill.bg-forest-active');
      return e ? (e.textContent || '').trim() : 'Shoulder length';
    }
    /* colour helpers: shading is mixed from the picked colours */
    function parseC(c, dflt) {
      if (!c) return dflt;
      c = String(c).trim();
      var m = c.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
      if (m) {
        var h = m[1];
        if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
        return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
      }
      m = c.match(/rgba?\(([^)]+)\)/);
      if (m) { var p = m[1].split(','); return [+p[0], +p[1], +p[2]]; }
      return dflt;
    }
    function rgb(a) { return 'rgb(' + Math.round(a[0]) + ',' + Math.round(a[1]) + ',' + Math.round(a[2]) + ')'; }
    function mix(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
    function rgba(a, al) { return 'rgba(' + Math.round(a[0]) + ',' + Math.round(a[1]) + ',' + Math.round(a[2]) + ',' + al + ')'; }

    var skinA = parseC(pickedBg('skinColorRow', 'skin'), [232, 185, 138]);
    var hairA = parseC(pickedBg('hairColorRow', 'hair'), [74, 44, 26]);
    var eyeA = parseC(pickedBg('eyeColorRow', 'eye'), [93, 64, 55]);
    var hairLen = hairLenText();
    var skin = rgb(skinA);
    var skinLight = rgb(mix(skinA, [255, 240, 218], 0.42));
    var skinHi = rgb(mix(skinA, [255, 248, 232], 0.68));
    var skinDark = rgb(mix(skinA, [96, 52, 30], 0.38));
    var skinDeep = rgb(mix(skinA, [64, 34, 20], 0.58));
    var inkA = mix(skinA, [42, 26, 18], 0.78);
    var ink = rgba(inkA, 0.72), inkSoft = rgba(inkA, 0.42), inkFaint = rgba(inkA, 0.24);
    var shade = rgba(mix(skinA, [96, 52, 30], 0.55), 0.30);
    var shadeDeep = rgba(mix(skinA, [70, 38, 22], 0.65), 0.42);
    var hi = rgba(mix(skinA, [255, 248, 232], 0.8), 0.5);
    var blush = rgba(mix(skinA, [205, 105, 95], 0.55), 0.34);
    var lipA = mix(skinA, [168, 74, 74], 0.62);
    var hairC = rgb(hairA);
    var hairDark = rgb(mix(hairA, [18, 12, 10], 0.45));
    var hairLight = rgb(mix(hairA, [255, 232, 195], 0.34));
    var hairHi = rgba(mix(hairA, [255, 240, 210], 0.62), 0.55);
    var eyeC = rgb(eyeA);

    var headRx = headR * 0.82, chinY = headCy + headR * 1.12;
    var hairBottom = { 'Buzz cut': headCy - headR * 0.1, 'Pixie': chinY + 4, 'Bob': shoulderY + 12,
      'Shoulder length': bustY + 8, 'Mid back': waistY + 8, 'Under butt': hipY + H * 0.09,
      'Mid thigh': kneeY - H * 0.04, 'Floor length': feet - 3 }[hairLen];
    if (hairBottom === undefined) hairBottom = bustY + 8;
    var hairHalf = headRx + 5 + fatN * 3;
    var bustN = norm(bust, 24, 54);
    var musO = 0.08 + musN * 0.5;          /* muscle line opacity */
    var softO = 0.14 + fatN * 0.5;          /* softness fold opacity */

    function path(d, fill, stroke, w, extra) {
      return '<path d="' + d + '" fill="' + (fill || 'none') + '"' +
        (stroke ? ' stroke="' + stroke + '" stroke-width="' + (w || 1) + '" stroke-linecap="round" stroke-linejoin="round"' : '') +
        (extra || '') + '/>';
    }
    /* cross-hatching along a contour segment */
    function hatch(x1, y1, x2, y2, count, len, dx, dy, op) {
      var s = '';
      for (var i = 0; i < count; i++) {
        var t = count === 1 ? 0 : i / (count - 1);
        var x = x1 + (x2 - x1) * t, y = y1 + (y2 - y1) * t;
        var l = len * (0.65 + 0.35 * Math.sin(t * Math.PI));
        s += 'M' + n(x) + ' ' + n(y) + ' l' + n(dx * l) + ' ' + n(dy * l) + ' ';
      }
      return path(s, 'none', rgba(inkA, op), 0.75);
    }

    /* ---------- arms & hands ---------- */
    function armDetailed(side) {
      var sx = cx + side * (shoulderHalf - 3), sy = shoulderY + 5;
      var ex = cx + side * elbowX, wx = cx + side * wristX;
      var uw = armW * 0.58, fw = armW * 0.44;
      var upper = 'M' + n(sx - side * uw * 0.35) + ' ' + n(sy - 7) +
        ' C' + n(sx + side * uw * 1.05) + ' ' + n(sy - 2) + ' ' + n(ex + side * uw * 0.95) + ' ' + n(elbowY - 16) + ' ' + n(ex + side * uw * 0.72) + ' ' + n(elbowY) +
        ' C' + n(ex + side * uw * 0.4) + ' ' + n(elbowY + 6) + ' ' + n(ex - side * uw * 0.55) + ' ' + n(elbowY + 6) + ' ' + n(ex - side * uw * 0.8) + ' ' + n(elbowY - 5) +
        ' C' + n(sx - side * uw * 0.95) + ' ' + n(sy + 18) + ' ' + n(sx - side * uw * 0.85) + ' ' + n(sy + 1) + ' ' + n(sx - side * uw * 0.35) + ' ' + n(sy - 7) + ' Z';
      var fore = 'M' + n(ex - side * fw * 0.95) + ' ' + n(elbowY - 3) +
        ' C' + n(ex + side * fw * 1.25) + ' ' + n(elbowY + 4) + ' ' + n(wx + side * fw * 0.95) + ' ' + n(wristY - 14) + ' ' + n(wx + side * fw * 0.72) + ' ' + n(wristY) +
        ' L' + n(wx - side * fw * 0.72) + ' ' + n(wristY) +
        ' C' + n(wx - side * fw * 0.95) + ' ' + n(wristY - 16) + ' ' + n(ex - side * fw * 1.1) + ' ' + n(elbowY + 9) + ' ' + n(ex - side * fw * 0.95) + ' ' + n(elbowY - 3) + ' Z';
      var palmY = wristY + 9, palmW = fw * 0.94;
      var s = '';
      s += path(upper, 'url(#aliceArmGrad)', ink, 1.35);
      s += path(fore, 'url(#aliceArmGrad)', ink, 1.35);
      /* deltoid cap + striations */
      s += '<ellipse cx="' + n(sx + side * uw * 0.12) + '" cy="' + n(sy + 5) + '" rx="' + n(uw * 0.92) + '" ry="' + n(uw * 1.22) + '" fill="' + skin + '" fill-opacity=".55" stroke="' + inkFaint + '" stroke-width="0.9"/>';
      for (var ds = 0; ds < 3; ds++) {
        s += path('M' + n(sx + side * uw * (0.15 + ds * 0.3)) + ' ' + n(sy - 4) +
          ' Q' + n(sx + side * uw * (0.35 + ds * 0.3)) + ' ' + n(sy + uw * 0.8) + ' ' + n(sx + side * uw * (0.2 + ds * 0.26)) + ' ' + n(sy + uw * 1.7),
          'none', rgba(inkA, musO * 0.55), 0.85);
      }
      /* bicep / tricep separation, soft under-arm shading */
      s += path('M' + n(sx + side * uw * 0.5) + ' ' + n(sy + uw * 1.5) +
        ' Q' + n((sx + ex) / 2 + side * uw * 0.62) + ' ' + n((sy + elbowY) / 2) + ' ' + n(ex + side * uw * 0.42) + ' ' + n(elbowY - 5),
        'none', shadeDeep, uw * 0.62);
      s += path('M' + n(sx - side * uw * 0.45) + ' ' + n(sy + 10) +
        ' Q' + n((sx + ex) / 2 - side * uw * 0.5) + ' ' + n((sy + elbowY) / 2) + ' ' + n(ex - side * uw * 0.4) + ' ' + n(elbowY - 6),
        'none', hi, uw * 0.42);
      s += hatch(ex + side * uw * 0.55, elbowY - 22, ex + side * uw * 0.42, elbowY - 4, 5, 5, -side * 0.8, 0.55, 0.2);
      /* elbow: joint, crease, point */
      s += '<ellipse cx="' + n(ex) + '" cy="' + n(elbowY) + '" rx="' + n(uw * 0.48) + '" ry="' + n(uw * 0.52) + '" fill="' + skin + '" fill-opacity=".5" stroke="' + inkFaint + '" stroke-width="0.9"/>';
      s += path('M' + n(ex - uw * 0.42) + ' ' + n(elbowY + 1) + ' Q' + n(ex) + ' ' + n(elbowY + uw * 0.5) + ' ' + n(ex + uw * 0.42) + ' ' + n(elbowY + 1), 'none', inkSoft, 1);
      s += path('M' + n(ex - uw * 0.3) + ' ' + n(elbowY - 3) + ' Q' + n(ex) + ' ' + n(elbowY + 1) + ' ' + n(ex + uw * 0.3) + ' ' + n(elbowY - 3), 'none', inkFaint, 0.9);
      /* forearm muscle belly + wrist tendons */
      s += path('M' + n(ex + side * fw * 0.45) + ' ' + n(elbowY + 6) +
        ' Q' + n((ex + wx) / 2 + side * fw * 0.62) + ' ' + n((elbowY + wristY) / 2) + ' ' + n(wx + side * fw * 0.4) + ' ' + n(wristY - 4),
        'none', shade, fw * 0.78);
      s += path('M' + n(ex - side * fw * 0.3) + ' ' + n(elbowY + 8) +
        ' Q' + n((ex + wx) / 2 - side * fw * 0.34) + ' ' + n((elbowY + wristY) / 2) + ' ' + n(wx - side * fw * 0.3) + ' ' + n(wristY - 3),
        'none', hi, fw * 0.4);
      for (var td = -1; td <= 1; td++) {
        s += path('M' + n(wx + td * fw * 0.34) + ' ' + n(wristY - 9) + ' L' + n(wx + td * fw * 0.3) + ' ' + n(wristY + 1), 'none', inkFaint, 0.85);
      }
      /* hand: palm, tapered fingers with nails + knuckles, thumb */
      var hand = 'M' + n(wx - palmW) + ' ' + n(wristY - 1) + ' L' + n(wx + palmW) + ' ' + n(wristY - 1) +
        ' C' + n(wx + palmW * 1.08) + ' ' + n(palmY + 3) + ' ' + n(wx + palmW * 0.82) + ' ' + n(palmY + 8) + ' ' + n(wx) + ' ' + n(palmY + 8.5) +
        ' C' + n(wx - palmW * 0.82) + ' ' + n(palmY + 8) + ' ' + n(wx - palmW * 1.08) + ' ' + n(palmY + 3) + ' ' + n(wx - palmW) + ' ' + n(wristY - 1) + ' Z';
      s += path(hand, 'url(#aliceSkinRad)', ink, 1.25);
      s += path('M' + n(wx - palmW * 0.55) + ' ' + n(palmY + 1) + ' Q' + n(wx) + ' ' + n(palmY + 4.5) + ' ' + n(wx + palmW * 0.55) + ' ' + n(palmY + 1), 'none', inkFaint, 0.9);
      s += path('M' + n(wx - side * palmW * 0.6) + ' ' + n(wristY + 3) + ' Q' + n(wx - side * palmW * 0.25) + ' ' + n(palmY + 4) + ' ' + n(wx - side * palmW * 0.1) + ' ' + n(palmY + 7.5), 'none', inkFaint, 0.9);
      var fingerLens = [8.5, 10, 9.2, 7];
      for (var f = 0; f < 4; f++) {
        var fx = wx + (f - 1.5) * palmW * 0.54;
        var fl = fingerLens[f], fw2 = palmW * 0.27;
        var tipX = fx + side * (f - 1.5) * 0.85, tipY = palmY + 7 + fl;
        s += path('M' + n(fx - fw2) + ' ' + n(palmY + 6) +
          ' C' + n(fx - fw2) + ' ' + n(palmY + 7 + fl * 0.55) + ' ' + n(tipX - fw2 * 0.85) + ' ' + n(tipY - 2.5) + ' ' + n(tipX) + ' ' + n(tipY) +
          ' C' + n(tipX + fw2 * 0.85) + ' ' + n(tipY - 2.5) + ' ' + n(fx + fw2) + ' ' + n(palmY + 7 + fl * 0.55) + ' ' + n(fx + fw2) + ' ' + n(palmY + 6) + ' Z',
          skin, inkSoft, 1);
        s += path('M' + n(fx - fw2 * 0.8) + ' ' + n(palmY + 7 + fl * 0.42) + ' Q' + n(fx + side * (f - 1.5) * 0.4) + ' ' + n(palmY + 8 + fl * 0.42) + ' ' + n(fx + fw2 * 0.8) + ' ' + n(palmY + 7 + fl * 0.42), 'none', inkFaint, 0.8);
        s += '<ellipse cx="' + n(tipX) + '" cy="' + n(tipY - 2.6) + '" rx="' + n(fw2 * 0.62) + '" ry="1.9" fill="' + rgba(mix(skinA, [255, 235, 228], 0.72), 0.9) + '" stroke="' + inkFaint + '" stroke-width="0.6"/>';
      }
      var thX = wx - side * palmW * 1.55, thY = palmY + 11;
      s += path('M' + n(wx - side * palmW * 0.82) + ' ' + n(palmY - 2) +
        ' C' + n(wx - side * palmW * 1.5) + ' ' + n(palmY + 1) + ' ' + n(thX - side * palmW * 0.2) + ' ' + n(thY - 4) + ' ' + n(thX) + ' ' + n(thY) +
        ' C' + n(thX + side * palmW * 0.34) + ' ' + n(thY - 1) + ' ' + n(wx - side * palmW * 0.95) + ' ' + n(palmY + 5) + ' ' + n(wx - side * palmW * 0.55) + ' ' + n(palmY + 3) + ' Z',
        skin, inkSoft, 1.05);
      s += '<ellipse cx="' + n(thX + side * 0.6) + '" cy="' + n(thY - 2.4) + '" rx="' + n(palmW * 0.16) + '" ry="2" fill="' + rgba(mix(skinA, [255, 235, 228], 0.72), 0.9) + '" stroke="' + inkFaint + '" stroke-width="0.6"/>';
      return s;
    }

    /* ---------- torso + legs silhouette ---------- */
    var L = -1, R = 1;
    function pt(side, half, y) { return n(cx + side * half) + ' ' + n(y); }
    var lxL = cx - legCx, lxR = cx + legCx;
    var d = 'M' + pt(L, neckHalf, neckY) +
      ' C' + pt(L, shoulderHalf * 0.7, shoulderY - 5) + ' ' + pt(L, shoulderHalf, shoulderY + 1) + ' ' + pt(L, shoulderHalf, shoulderY + H * 0.045) +
      ' C' + pt(L, Math.max(bustHalf, shoulderHalf * 0.88), bustY - H * 0.03) + ' ' + pt(L, bustHalf, bustY) + ' ' + pt(L, bustHalf * 0.95, bustY + H * 0.038) +
      ' C' + pt(L, waistHalf * 1.14, waistY - H * 0.036) + ' ' + pt(L, waistHalf, waistY) + ' ' + pt(L, waistHalf * 1.1, waistY + H * 0.04) +
      ' C' + pt(L, hipHalf, hipY - H * 0.03) + ' ' + pt(L, hipHalf, hipY + H * 0.02) + ' ' + pt(L, legCx + thighHalf, crotchY + H * 0.02) +
      ' C' + n(lxL - thighHalf) + ' ' + n(kneeY - H * 0.05) + ' ' + n(lxL - calfHalf) + ' ' + n(kneeY + H * 0.032) + ' ' + n(lxL - ankleHalf) + ' ' + n(ankleY) +
      ' C' + n(lxL - ankleHalf - 5) + ' ' + n(ankleY + 2) + ' ' + n(lxL - ankleHalf - 7.5) + ' ' + n(feet - 2.5) + ' ' + n(lxL - ankleHalf - 6.5) + ' ' + n(feet) +
      ' L' + n(lxL + ankleHalf + 3.5) + ' ' + n(feet) +
      ' C' + n(lxL + ankleHalf + 1) + ' ' + n(feet - 3) + ' ' + n(lxL + calfHalf * 0.82) + ' ' + n(kneeY + H * 0.06) + ' ' + n(lxL + thighHalf * 0.84) + ' ' + n(kneeY - H * 0.04) +
      ' C' + n(lxL + thighHalf * 0.8) + ' ' + n(crotchY + H * 0.05) + ' ' + n(lxL + thighHalf * 0.76) + ' ' + n(crotchY + H * 0.025) + ' ' + n(cx - legCx + thighHalf * 0.76) + ' ' + n(crotchY + H * 0.022) +
      ' Q' + n(cx) + ' ' + n(crotchY - H * 0.014) + ' ' + n(cx + legCx - thighHalf * 0.76) + ' ' + n(crotchY + H * 0.022) +
      ' C' + n(lxR - thighHalf * 0.76) + ' ' + n(crotchY + H * 0.025) + ' ' + n(lxR - thighHalf * 0.8) + ' ' + n(crotchY + H * 0.05) + ' ' + n(lxR - thighHalf * 0.84) + ' ' + n(kneeY - H * 0.04) +
      ' C' + n(lxR - calfHalf * 0.82) + ' ' + n(kneeY + H * 0.06) + ' ' + n(lxR - ankleHalf - 1) + ' ' + n(feet - 3) + ' ' + n(lxR - ankleHalf - 3.5) + ' ' + n(feet) +
      ' L' + n(lxR + ankleHalf + 6.5) + ' ' + n(feet) +
      ' C' + n(lxR + ankleHalf + 7.5) + ' ' + n(feet - 2.5) + ' ' + n(lxR + ankleHalf + 5) + ' ' + n(ankleY + 2) + ' ' + n(lxR + ankleHalf) + ' ' + n(ankleY) +
      ' C' + n(lxR + calfHalf) + ' ' + n(kneeY + H * 0.032) + ' ' + n(lxR + thighHalf) + ' ' + n(kneeY - H * 0.05) + ' ' + pt(R, legCx + thighHalf, crotchY + H * 0.02) +
      ' C' + pt(R, hipHalf, hipY + H * 0.02) + ' ' + pt(R, hipHalf, hipY - H * 0.03) + ' ' + pt(R, waistHalf * 1.1, waistY + H * 0.04) +
      ' C' + pt(R, waistHalf, waistY) + ' ' + pt(R, waistHalf * 1.14, waistY - H * 0.036) + ' ' + pt(R, bustHalf * 0.95, bustY + H * 0.038) +
      ' C' + pt(R, bustHalf, bustY) + ' ' + pt(R, Math.max(bustHalf, shoulderHalf * 0.88), bustY - H * 0.03) + ' ' + pt(R, shoulderHalf, shoulderY + H * 0.045) +
      ' C' + pt(R, shoulderHalf, shoulderY + 1) + ' ' + pt(R, shoulderHalf * 0.7, shoulderY - 5) + ' ' + pt(R, neckHalf, neckY) +
      ' Q' + n(cx) + ' ' + n(neckY + 7) + ' ' + pt(L, neckHalf, neckY) + ' Z';

    /* ---------- interior shading, clipped to the body ---------- */
    function bodyShading() {
      var s = '<g clip-path="url(#aliceBodyClip)">';
      /* broad soft form shadows + centre light */
      s += '<ellipse cx="' + n(cx - bustHalf * 0.92) + '" cy="' + n((bustY + hipY) / 2) + '" rx="' + n(bustHalf * 0.5) + '" ry="' + n(H * 0.17) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';
      s += '<ellipse cx="' + n(cx + bustHalf * 0.92) + '" cy="' + n((bustY + hipY) / 2) + '" rx="' + n(bustHalf * 0.5) + '" ry="' + n(H * 0.17) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';
      s += '<ellipse cx="' + cx + '" cy="' + n(bustY + H * 0.02) + '" rx="' + n(bustHalf * 0.62) + '" ry="' + n(H * 0.085) + '" fill="' + hi + '" filter="url(#aliceSoft)"/>';
      s += '<ellipse cx="' + cx + '" cy="' + n(waistY + H * 0.035) + '" rx="' + n(waistHalf * 0.58) + '" ry="' + n(H * 0.07) + '" fill="' + rgba(mix(skinA, [255, 248, 232], 0.8), 0.32) + '" filter="url(#aliceSoft)"/>';
      /* under-bust + belly softness, scaled by fat */
      s += '<ellipse cx="' + cx + '" cy="' + n(bustY + H * 0.055) + '" rx="' + n(bustHalf * 0.72) + '" ry="' + n(4 + fatN * 7) + '" fill="' + shadeDeep + '" filter="url(#aliceSoft)"/>';
      s += '<ellipse cx="' + cx + '" cy="' + n(waistY + H * 0.075) + '" rx="' + n(waistHalf * (0.55 + fatN * 0.3)) + '" ry="' + n(H * (0.03 + fatN * 0.035)) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';
      /* inner-thigh shadow */
      s += '<ellipse cx="' + cx + '" cy="' + n((crotchY + kneeY) / 2) + '" rx="' + n(Math.max(4, legCx - thighHalf * 0.55)) + '" ry="' + n((kneeY - crotchY) * 0.52) + '" fill="' + shadeDeep + '" filter="url(#aliceSoft)"/>';
      /* hatching along torso contours */
      s += hatch(cx - waistHalf * 0.98, waistY - H * 0.05, cx - hipHalf * 0.94, hipY + H * 0.03, 9, 6.5, 0.85, 0.5, 0.20);
      s += hatch(cx + waistHalf * 0.98, waistY - H * 0.05, cx + hipHalf * 0.94, hipY + H * 0.03, 9, 6.5, -0.85, 0.5, 0.20);
      s += hatch(cx - bustHalf * 0.95, bustY - H * 0.02, cx - waistHalf * 1.02, waistY - H * 0.04, 7, 6, 0.85, 0.5, 0.16);
      s += hatch(cx + bustHalf * 0.95, bustY - H * 0.02, cx + waistHalf * 1.02, waistY - H * 0.04, 7, 6, -0.85, 0.5, 0.16);
      s += '</g>';
      return s;
    }

    function sideDetail(side) {
      var s = '';
      var lx = cx + side * legCx;
      /* trapezius + collarbone (double line) + shoulder point */
      s += path('M' + n(cx + side * neckHalf * 0.72) + ' ' + n(neckY + 2) + ' Q' + n(cx + side * shoulderHalf * 0.55) + ' ' + n(shoulderY - 4) + ' ' + n(cx + side * shoulderHalf * 0.94) + ' ' + n(shoulderY + 3), 'none', inkSoft, 1.25);
      s += path('M' + n(cx + side * 3.5) + ' ' + n(shoulderY + 8) + ' Q' + n(cx + side * shoulderHalf * 0.42) + ' ' + n(shoulderY + 3.5) + ' ' + n(cx + side * shoulderHalf * 0.74) + ' ' + n(shoulderY + 9.5), 'none', inkSoft, 1.15);
      s += path('M' + n(cx + side * 4) + ' ' + n(shoulderY + 11.5) + ' Q' + n(cx + side * shoulderHalf * 0.4) + ' ' + n(shoulderY + 7.5) + ' ' + n(cx + side * shoulderHalf * 0.68) + ' ' + n(shoulderY + 12.5), 'none', inkFaint, 0.9);
      /* bust mound: radial form, under-curve, highlight, cleavage shade */
      var bw = bustHalf * 0.6, bd = 5 + bustN * 10, bcx = cx + side * bustHalf * 0.42;
      s += '<ellipse cx="' + n(bcx) + '" cy="' + n(bustY + bd * 0.3) + '" rx="' + n(bw * 0.68) + '" ry="' + n(bd * 0.88 + 4) + '" fill="' + skinLight + '" fill-opacity=".38"/>';
      s += path('M' + n(cx + side * 1.5) + ' ' + n(bustY + bd * 0.42) + ' Q' + n(bcx) + ' ' + n(bustY + bd + 5) + ' ' + n(cx + side * bw * 1.28) + ' ' + n(bustY - 2), 'none', inkSoft, 1.35);
      s += path('M' + n(bcx - side * bw * 0.34) + ' ' + n(bustY - bd * 0.34) + ' Q' + n(bcx) + ' ' + n(bustY - bd * 0.62) + ' ' + n(bcx + side * bw * 0.36) + ' ' + n(bustY - bd * 0.3), 'none', hi, 3.2);
      s += path('M' + n(cx + side * 2.2) + ' ' + n(bustY - bd * 0.5) + ' Q' + n(cx + side * 3.4) + ' ' + n(bustY + bd * 0.3) + ' ' + n(cx + side * 2) + ' ' + n(bustY + bd * 0.72), 'none', shadeDeep, 2.6);
      /* serratus + rib arcs + oblique line (muscle) */
      for (var rib = 0; rib < 3; rib++) {
        var ry = bustY + H * (0.062 + rib * 0.026);
        s += path('M' + n(cx + side * waistHalf * 0.3) + ' ' + n(ry) + ' Q' + n(cx + side * waistHalf * 0.82) + ' ' + n(ry - 3) + ' ' + n(cx + side * waistHalf * 0.99) + ' ' + n(ry + 3.5),
          'none', rgba(inkA, musO * 0.5), 0.95);
      }
      s += path('M' + n(cx + side * waistHalf * 0.72) + ' ' + n(waistY - H * 0.01) + ' Q' + n(cx + side * waistHalf * 0.86) + ' ' + n(waistY + H * 0.045) + ' ' + n(cx + side * hipHalf * 0.62) + ' ' + n(hipY + H * 0.035),
        'none', rgba(inkA, musO * 0.65), 1.15);
      /* hip crease + inguinal line */
      s += path('M' + n(cx + side * hipHalf * 0.2) + ' ' + n(crotchY - 1) + ' Q' + n(cx + side * hipHalf * 0.7) + ' ' + n(hipY + H * 0.038) + ' ' + n(cx + side * hipHalf * 0.95) + ' ' + n(hipY + H * 0.008), 'none', inkSoft, 1.2);
      s += path('M' + n(cx + side * hipHalf * 0.3) + ' ' + n(crotchY + 3) + ' Q' + n(cx + side * hipHalf * 0.68) + ' ' + n(hipY + H * 0.05) + ' ' + n(cx + side * hipHalf * 0.9) + ' ' + n(hipY + H * 0.028), 'none', inkFaint, 0.9);
      /* thigh: outer shade, quad separation, vastus teardrop, sartorius */
      s += path('M' + n(lx + side * thighHalf * 0.58) + ' ' + n(crotchY + 9) + ' Q' + n(lx + side * thighHalf * 0.66) + ' ' + n((crotchY + kneeY) / 2) + ' ' + n(lx + side * thighHalf * 0.46) + ' ' + n(kneeY - 11), 'none', shade, thighHalf * 0.58);
      s += path('M' + n(lx - side * thighHalf * 0.32) + ' ' + n(crotchY + 13) + ' Q' + n(lx - side * thighHalf * 0.26) + ' ' + n((crotchY + kneeY) / 2) + ' ' + n(lx - side * thighHalf * 0.32) + ' ' + n(kneeY - 13), 'none', hi, thighHalf * 0.42);
      s += path('M' + n(lx + side * thighHalf * 0.14) + ' ' + n(crotchY + 12) + ' Q' + n(lx + side * thighHalf * 0.2) + ' ' + n((crotchY + kneeY) / 2) + ' ' + n(lx + side * thighHalf * 0.1) + ' ' + n(kneeY - 14), 'none', rgba(inkA, musO * 0.55), 1.05);
      s += '<ellipse cx="' + n(lx - side * thighHalf * 0.4) + '" cy="' + n(kneeY - 15) + '" rx="' + n(thighHalf * 0.27) + '" ry="' + n(7 + musN * 3) + '" fill="' + skinLight + '" fill-opacity=".35" stroke="' + rgba(inkA, musO * 0.4) + '" stroke-width="0.85"/>';
      s += path('M' + n(cx + side * hipHalf * 0.78) + ' ' + n(hipY + H * 0.03) + ' Q' + n(lx + side * thighHalf * 0.1) + ' ' + n((crotchY + kneeY) / 2) + ' ' + n(lx - side * thighHalf * 0.52) + ' ' + n(kneeY - 6), 'none', rgba(inkA, musO * 0.4), 0.95);
      s += hatch(lx + side * thighHalf * 0.72, crotchY + 16, lx + side * thighHalf * 0.58, kneeY - 18, 8, 5.5, -side * 0.85, 0.5, 0.18);
      /* knee: patella, highlight, side ligaments, crease below */
      s += '<ellipse cx="' + n(lx) + '" cy="' + n(kneeY) + '" rx="' + n(thighHalf * 0.46) + '" ry="' + n(6.2 + musN * 1.6) + '" fill="' + skin + '" fill-opacity=".55" stroke="' + inkFaint + '" stroke-width="0.95"/>';
      s += '<ellipse cx="' + n(lx - thighHalf * 0.14) + '" cy="' + n(kneeY - 2.4) + '" rx="' + n(thighHalf * 0.2) + '" ry="2.6" fill="' + hi + '"/>';
      s += path('M' + n(lx - thighHalf * 0.36) + ' ' + n(kneeY + 2) + ' Q' + n(lx) + ' ' + n(kneeY + 7) + ' ' + n(lx + thighHalf * 0.36) + ' ' + n(kneeY + 2), 'none', inkSoft, 1);
      s += path('M' + n(lx - side * thighHalf * 0.62) + ' ' + n(kneeY - 5) + ' Q' + n(lx - side * thighHalf * 0.7) + ' ' + n(kneeY + 2) + ' ' + n(lx - side * thighHalf * 0.58) + ' ' + n(kneeY + 9), 'none', inkFaint, 0.95);
      s += path('M' + n(lx + side * thighHalf * 0.62) + ' ' + n(kneeY - 5) + ' Q' + n(lx + side * thighHalf * 0.7) + ' ' + n(kneeY + 2) + ' ' + n(lx + side * thighHalf * 0.58) + ' ' + n(kneeY + 9), 'none', inkFaint, 0.95);
      /* calf: two heads, centre groove, Achilles, shin crest */
      s += path('M' + n(lx + side * calfHalf * 0.52) + ' ' + n(kneeY + 10) + ' Q' + n(lx + side * calfHalf * 0.74) + ' ' + n((kneeY + ankleY) / 2) + ' ' + n(lx + side * ankleHalf * 0.58) + ' ' + n(ankleY - 4), 'none', shadeDeep, calfHalf * 0.62);
      s += path('M' + n(lx - side * calfHalf * 0.42) + ' ' + n(kneeY + 11) + ' Q' + n(lx - side * calfHalf * 0.52) + ' ' + n((kneeY + ankleY) / 2 - 6) + ' ' + n(lx - side * ankleHalf * 0.5) + ' ' + n(ankleY - 6), 'none', shade, calfHalf * 0.5);
      s += path('M' + n(lx + side * calfHalf * 0.06) + ' ' + n(kneeY + 13) + ' Q' + n(lx + side * calfHalf * 0.1) + ' ' + n((kneeY + ankleY) / 2) + ' ' + n(lx) + ' ' + n(ankleY - 7), 'none', rgba(inkA, musO * 0.55), 1.05);
      s += path('M' + n(lx - side * calfHalf * 0.12) + ' ' + n(kneeY + 12) + ' L' + n(lx - side * ankleHalf * 0.14) + ' ' + n(ankleY - 6), 'none', hi, 3);
      s += hatch(lx + side * calfHalf * 0.66, kneeY + 16, lx + side * ankleHalf * 0.8, ankleY - 12, 7, 5, -side * 0.85, 0.5, 0.17);
      /* ankle bones + tendons */
      s += '<ellipse cx="' + n(lx + side * ankleHalf * 0.82) + '" cy="' + n(ankleY - 1.5) + '" rx="2.7" ry="3.3" fill="url(#aliceSkinRad)" stroke="' + inkFaint + '" stroke-width="0.85"/>';
      s += '<ellipse cx="' + n(lx - side * ankleHalf * 0.82) + '" cy="' + n(ankleY - 3.5) + '" rx="2.4" ry="3" fill="url(#aliceSkinRad)" stroke="' + inkFaint + '" stroke-width="0.85"/>';
      for (var at = -1; at <= 1; at++) {
        s += path('M' + n(lx + at * ankleHalf * 0.42) + ' ' + n(ankleY - 5) + ' Q' + n(lx + at * ankleHalf * 0.55) + ' ' + n(feet - 4) + ' ' + n(lx + at * ankleHalf * 0.72) + ' ' + n(feet - 2.2), 'none', inkFaint, 0.85);
      }
      /* toes across the front of the foot, big toe innermost, with nails */
      var toeW = [3.4, 2.9, 2.6, 2.3, 1.9], toeL = [6.4, 5.7, 5.1, 4.5, 3.8];
      for (var t = 0; t < 5; t++) {
        var tx = lx - side * (ankleHalf + 1.2) + side * t * (ankleHalf * 0.52 + 1.55);
        s += '<ellipse cx="' + n(tx) + '" cy="' + n(feet - toeL[t] / 2 + 0.6) + '" rx="' + n(toeW[t]) + '" ry="' + n(toeL[t] / 2) + '" fill="url(#aliceSkinRad)" stroke="' + inkSoft + '" stroke-width="0.85"/>';
        s += '<ellipse cx="' + n(tx) + '" cy="' + n(feet - toeL[t] + 1.7) + '" rx="' + n(toeW[t] * 0.55) + '" ry="1.25" fill="' + rgba(mix(skinA, [255, 235, 228], 0.72), 0.9) + '" stroke="' + inkFaint + '" stroke-width="0.55"/>';
      }
      return s;
    }

    /* ---------- hair ---------- */
    function wavyBottom(x1, x2, y, amp, waves) {
      var s = '', step = (x2 - x1) / waves;
      for (var i = 0; i < waves; i++) {
        var xa = x1 + step * i, xb = xa + step;
        s += ' Q' + n((xa + xb) / 2) + ' ' + n(y + amp * (i % 2 ? 0.35 : 1)) + ' ' + n(xb) + ' ' + n(y);
      }
      return s;
    }
    var backHair = '';
    if (hairLen !== 'Buzz cut') {
      var bh = 'M' + n(cx - hairHalf) + ' ' + n(headCy - headR * 0.5) +
        ' C' + n(cx - hairHalf - 4) + ' ' + n((headCy + hairBottom) / 2) + ' ' + n(cx - hairHalf * 0.96) + ' ' + n(hairBottom - 16) + ' ' + n(cx - hairHalf * 0.82) + ' ' + n(hairBottom - 2) +
        wavyBottom(cx - hairHalf * 0.82, cx + hairHalf * 0.82, hairBottom - 2, 7, 6) +
        ' C' + n(cx + hairHalf * 0.96) + ' ' + n(hairBottom - 16) + ' ' + n(cx + hairHalf + 4) + ' ' + n((headCy + hairBottom) / 2) + ' ' + n(cx + hairHalf) + ' ' + n(headCy - headR * 0.5) +
        ' C' + n(cx + hairHalf * 0.72) + ' ' + n(top - 6) + ' ' + n(cx - hairHalf * 0.72) + ' ' + n(top - 6) + ' ' + n(cx - hairHalf) + ' ' + n(headCy - headR * 0.5) + ' Z';
      backHair = path(bh, 'url(#aliceHairGrad)', ink, 1.35);
      /* long strand flow, dark and light, following the fall */
      for (var hs = -6; hs <= 6; hs++) {
        if (!hs) continue;
        var hx = cx + hs * hairHalf * 0.14;
        var sway = Math.sin(hs * 1.7) * 3.2;
        backHair += path('M' + n(cx + hs * headRx * 0.13) + ' ' + n(top + 2) +
          ' C' + n(hx + sway) + ' ' + n(headCy + headR) + ' ' + n(hx - sway) + ' ' + n((headCy + hairBottom) / 2) + ' ' + n(cx + hs * hairHalf * 0.125) + ' ' + n(hairBottom - 5),
          'none', hs % 2 ? rgba(mix(hairA, [255, 240, 210], 0.5), 0.34) : rgba(mix(hairA, [10, 8, 8], 0.5), 0.4), hs % 2 ? 1.15 : 1.5);
      }
      backHair += path('M' + n(cx - hairHalf * 0.55) + ' ' + n(top + headR * 0.5) +
        ' Q' + n(cx - hairHalf * 0.72) + ' ' + n((headCy + hairBottom) / 2) + ' ' + n(cx - hairHalf * 0.6) + ' ' + n(hairBottom - 14),
        'none', hairHi, 4.5);
    }
    /* neck: throat shadow, SCM lines, notch */
    var neckSvg = path('M' + n(cx - neckHalf) + ' ' + n(chinY - 9) + ' L' + n(cx - neckHalf * 0.94) + ' ' + n(neckY + 9) +
      ' Q' + n(cx) + ' ' + n(neckY + 15) + ' ' + n(cx + neckHalf * 0.94) + ' ' + n(neckY + 9) + ' L' + n(cx + neckHalf) + ' ' + n(chinY - 9) +
      ' Q' + n(cx) + ' ' + n(chinY - 2) + ' ' + n(cx - neckHalf) + ' ' + n(chinY - 9) + ' Z', 'url(#aliceSkinGrad)', inkSoft, 1.15) +
      '<ellipse cx="' + cx + '" cy="' + n(chinY + 1) + '" rx="' + n(neckHalf * 0.85) + '" ry="' + n(headR * 0.3) + '" fill="' + shadeDeep + '" filter="url(#aliceSoft)"/>' +
      path('M' + n(cx - neckHalf * 0.62) + ' ' + n(chinY - 4) + ' Q' + n(cx - neckHalf * 0.3) + ' ' + n(neckY + 2) + ' ' + n(cx - 3) + ' ' + n(shoulderY + 6), 'none', inkFaint, 1.05) +
      path('M' + n(cx + neckHalf * 0.62) + ' ' + n(chinY - 4) + ' Q' + n(cx + neckHalf * 0.3) + ' ' + n(neckY + 2) + ' ' + n(cx + 3) + ' ' + n(shoulderY + 6), 'none', inkFaint, 1.05) +
      '<ellipse cx="' + cx + '" cy="' + n(shoulderY + 6.5) + '" rx="2.6" ry="1.9" fill="' + shade + '"/>';

    /* ---------- face ---------- */
    var face = '';
    [-1, 1].forEach(function (side) {
      var exx = cx + side * (headRx + 0.8);
      face += '<ellipse cx="' + n(exx) + '" cy="' + n(headCy + headR * 0.14) + '" rx="3.6" ry="5.6" fill="url(#aliceSkinRad)" stroke="' + inkSoft + '" stroke-width="1"/>';
      face += path('M' + n(exx - side * 1.2) + ' ' + n(headCy - headR * 0.02) + ' Q' + n(exx + side * 1.8) + ' ' + n(headCy + headR * 0.14) + ' ' + n(exx - side * 0.8) + ' ' + n(headCy + headR * 0.3), 'none', inkSoft, 0.95);
      face += path('M' + n(exx - side * 0.6) + ' ' + n(headCy + headR * 0.08) + ' Q' + n(exx + side * 0.9) + ' ' + n(headCy + headR * 0.16) + ' ' + n(exx - side * 0.4) + ' ' + n(headCy + headR * 0.24), 'none', inkFaint, 0.85);
    });
    face += path('M' + n(cx) + ' ' + n(top + 2) +
      ' C' + n(cx + headRx) + ' ' + n(top + 3) + ' ' + n(cx + headRx * 1.03) + ' ' + n(headCy + headR * 0.22) + ' ' + n(cx + headRx * 0.9) + ' ' + n(headCy + headR * 0.6) +
      ' C' + n(cx + headRx * 0.68) + ' ' + n(chinY - headR * 0.17) + ' ' + n(cx + headRx * 0.36) + ' ' + n(chinY) + ' ' + n(cx) + ' ' + n(chinY) +
      ' C' + n(cx - headRx * 0.36) + ' ' + n(chinY) + ' ' + n(cx - headRx * 0.68) + ' ' + n(chinY - headR * 0.17) + ' ' + n(cx - headRx * 0.9) + ' ' + n(headCy + headR * 0.6) +
      ' C' + n(cx - headRx * 1.03) + ' ' + n(headCy + headR * 0.22) + ' ' + n(cx - headRx) + ' ' + n(top + 3) + ' ' + n(cx) + ' ' + n(top + 2) + ' Z',
      'url(#aliceSkinRad)', ink, 1.45);
    /* temple + jaw shading, cheekbone light, blush */
    [-1, 1].forEach(function (side) {
      face += '<ellipse cx="' + n(cx + side * headRx * 0.78) + '" cy="' + n(headCy - headR * 0.28) + '" rx="' + n(headRx * 0.26) + '" ry="' + n(headR * 0.34) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';
      face += '<ellipse cx="' + n(cx + side * headRx * 0.56) + '" cy="' + n(headCy + headR * 0.44) + '" rx="' + n(headRx * 0.34) + '" ry="' + n(headR * 0.22) + '" fill="' + blush + '" filter="url(#aliceSoft)"/>';
      face += path('M' + n(cx + side * headRx * 0.3) + ' ' + n(headCy + headR * 0.3) + ' Q' + n(cx + side * headRx * 0.62) + ' ' + n(headCy + headR * 0.26) + ' ' + n(cx + side * headRx * 0.84) + ' ' + n(headCy + headR * 0.38), 'none', hi, 2.6);
      face += path('M' + n(cx + side * headRx * 0.82) + ' ' + n(headCy + headR * 0.52) + ' Q' + n(cx + side * headRx * 0.6) + ' ' + n(chinY - headR * 0.14) + ' ' + n(cx + side * headRx * 0.3) + ' ' + n(chinY - headR * 0.05), 'none', inkFaint, 1);
    });
    face += '<ellipse cx="' + cx + '" cy="' + n(top + headR * 0.52) + '" rx="' + n(headRx * 0.52) + '" ry="' + n(headR * 0.3) + '" fill="' + rgba(mix(skinA, [255, 248, 232], 0.8), 0.36) + '" filter="url(#aliceSoft)"/>';
    function eye(side) {
      var ex = cx + side * headRx * 0.42, ey = headCy + headR * 0.04, ew = headRx * 0.3;
      var s = '';
      /* socket shadow + lid crease */
      s += '<ellipse cx="' + n(ex) + '" cy="' + n(ey - ew * 0.28) + '" rx="' + n(ew * 1.12) + '" ry="' + n(ew * 0.72) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';
      s += path('M' + n(ex - ew * 0.92) + ' ' + n(ey - ew * 0.52) + ' Q' + n(ex) + ' ' + n(ey - ew * 1.02) + ' ' + n(ex + ew * 0.92) + ' ' + n(ey - ew * 0.52), 'none', inkSoft, 1);
      /* eye white, iris with radial detail, pupil, highlights */
      s += path('M' + n(ex - ew) + ' ' + n(ey) + ' Q' + n(ex) + ' ' + n(ey - ew * 0.78) + ' ' + n(ex + ew) + ' ' + n(ey) +
        ' Q' + n(ex) + ' ' + n(ey + ew * 0.58) + ' ' + n(ex - ew) + ' ' + n(ey) + ' Z', '#fff8ee', ink, 1.1);
      s += '<circle cx="' + n(ex) + '" cy="' + n(ey) + '" r="' + n(ew * 0.47) + '" fill="url(#aliceEyeGrad)"/>';
      for (var ir = 0; ir < 8; ir++) {
        var ang = ir * Math.PI / 4;
        s += path('M' + n(ex + Math.cos(ang) * ew * 0.2) + ' ' + n(ey + Math.sin(ang) * ew * 0.2) +
          ' L' + n(ex + Math.cos(ang) * ew * 0.44) + ' ' + n(ey + Math.sin(ang) * ew * 0.44),
          'none', rgba(mix(eyeA, [255, 240, 210], 0.55), 0.65), 0.7);
      }
      s += '<circle cx="' + n(ex) + '" cy="' + n(ey) + '" r="' + n(ew * 0.47) + '" fill="none" stroke="' + rgba(mix(eyeA, [10, 8, 8], 0.6), 0.8) + '" stroke-width="0.9"/>';
      s += '<circle cx="' + n(ex) + '" cy="' + n(ey) + '" r="' + n(ew * 0.21) + '" fill="#17100c"/>';
      s += '<circle cx="' + n(ex + ew * 0.17) + '" cy="' + n(ey - ew * 0.2) + '" r="' + n(ew * 0.12) + '" fill="#ffffff"/>';
      s += '<circle cx="' + n(ex - ew * 0.14) + '" cy="' + n(ey + ew * 0.16) + '" r="' + n(ew * 0.06) + '" fill="rgba(255,255,255,.75)"/>';
      /* upper lash line + lashes, lower lid */
      s += path('M' + n(ex - ew * 1.02) + ' ' + n(ey + ew * 0.04) + ' Q' + n(ex) + ' ' + n(ey - ew * 0.92) + ' ' + n(ex + ew * 1.06) + ' ' + n(ey - ew * 0.06), 'none', ink, 1.9);
      for (var la = 0; la < 4; la++) {
        var lx2 = ex + side * ew * (0.35 + la * 0.22);
        s += path('M' + n(lx2) + ' ' + n(ey - ew * (0.62 - la * 0.13)) + ' l' + n(side * ew * 0.16) + ' ' + n(-ew * 0.2), 'none', ink, 0.9);
      }
      s += path('M' + n(ex - ew * 0.82) + ' ' + n(ey + ew * 0.34) + ' Q' + n(ex) + ' ' + n(ey + ew * 0.66) + ' ' + n(ex + ew * 0.82) + ' ' + n(ey + ew * 0.34), 'none', inkFaint, 0.9);
      /* tapered filled brow with hair strokes */
      var by = ey - ew * 1.55;
      s += path('M' + n(ex - ew * 1.08) + ' ' + n(by + ew * 0.22) +
        ' Q' + n(ex - ew * 0.2) + ' ' + n(by - ew * 0.34) + ' ' + n(ex + ew * 1.12) + ' ' + n(by - ew * 0.02) +
        ' Q' + n(ex + ew * 0.2) + ' ' + n(by + ew * 0.3) + ' ' + n(ex - ew * 1.08) + ' ' + n(by + ew * 0.22) + ' Z', hairDark);
      for (var bs = 0; bs < 5; bs++) {
        var bx = ex - ew * 0.85 + bs * ew * 0.42;
        s += path('M' + n(bx) + ' ' + n(by + ew * 0.16) + ' l' + n(side * ew * 0.2) + ' ' + n(-ew * 0.3), 'none', rgba(mix(hairA, [255, 240, 210], 0.4), 0.5), 0.75);
      }
      return s;
    }
    var noseY = headCy + headR * 0.5, lipY = headCy + headR * 0.76;
    var noseLips =
      path('M' + n(cx - headRx * 0.1) + ' ' + n(headCy + headR * 0.12) + ' Q' + n(cx - headRx * 0.15) + ' ' + n(headCy + headR * 0.36) + ' ' + n(cx - headRx * 0.2) + ' ' + n(noseY - 1), 'none', inkFaint, 1.05) +
      path('M' + n(cx + headRx * 0.13) + ' ' + n(headCy + headR * 0.14) + ' Q' + n(cx + headRx * 0.19) + ' ' + n(headCy + headR * 0.36) + ' ' + n(cx + headRx * 0.22) + ' ' + n(noseY - 1), 'none', inkSoft, 1.15) +
      '<ellipse cx="' + n(cx + headRx * 0.03) + '" cy="' + n(noseY - headR * 0.05) + '" rx="' + n(headRx * 0.15) + '" ry="' + n(headR * 0.09) + '" fill="' + hi + '" filter="url(#aliceSoft)"/>' +
      path('M' + n(cx - headRx * 0.24) + ' ' + n(noseY) + ' Q' + n(cx - headRx * 0.12) + ' ' + n(noseY + headR * 0.09) + ' ' + n(cx) + ' ' + n(noseY + headR * 0.07) +
        ' Q' + n(cx + headRx * 0.12) + ' ' + n(noseY + headR * 0.09) + ' ' + n(cx + headRx * 0.24) + ' ' + n(noseY), 'none', inkSoft, 1.2) +
      '<ellipse cx="' + n(cx - headRx * 0.13) + '" cy="' + n(noseY + headR * 0.015) + '" rx="' + n(headRx * 0.055) + '" ry="' + n(headR * 0.032) + '" fill="' + rgba(inkA, 0.55) + '"/>' +
      '<ellipse cx="' + n(cx + headRx * 0.15) + '" cy="' + n(noseY + headR * 0.015) + '" rx="' + n(headRx * 0.055) + '" ry="' + n(headR * 0.032) + '" fill="' + rgba(inkA, 0.55) + '"/>' +
      path('M' + n(cx - headRx * 0.05) + ' ' + n(noseY + headR * 0.1) + ' L' + n(cx - headRx * 0.06) + ' ' + n(lipY - headR * 0.09), 'none', inkFaint, 0.9) +
      path('M' + n(cx + headRx * 0.06) + ' ' + n(noseY + headR * 0.1) + ' L' + n(cx + headRx * 0.07) + ' ' + n(lipY - headR * 0.09), 'none', inkFaint, 0.9) +
      /* lips: upper + lower, centre line, highlight, chin shadow */
      path('M' + n(cx - headRx * 0.32) + ' ' + n(lipY) + ' Q' + n(cx - headRx * 0.15) + ' ' + n(lipY - headR * 0.11) + ' ' + n(cx) + ' ' + n(lipY - headR * 0.045) +
        ' Q' + n(cx + headRx * 0.15) + ' ' + n(lipY - headR * 0.11) + ' ' + n(cx + headRx * 0.32) + ' ' + n(lipY) +
        ' Q' + n(cx) + ' ' + n(lipY + headR * 0.055) + ' ' + n(cx - headRx * 0.32) + ' ' + n(lipY) + ' Z', rgb(mix(lipA, [70, 30, 34], 0.18)), inkSoft, 0.8) +
      path('M' + n(cx - headRx * 0.3) + ' ' + n(lipY + headR * 0.01) + ' Q' + n(cx) + ' ' + n(lipY + headR * 0.2) + ' ' + n(cx + headRx * 0.3) + ' ' + n(lipY + headR * 0.01) +
        ' Q' + n(cx) + ' ' + n(lipY + headR * 0.07) + ' ' + n(cx - headRx * 0.3) + ' ' + n(lipY + headR * 0.01) + ' Z', 'url(#aliceLipGrad)', inkSoft, 0.8) +
      '<ellipse cx="' + n(cx - headRx * 0.06) + '" cy="' + n(lipY + headR * 0.09) + '" rx="' + n(headRx * 0.13) + '" ry="' + n(headR * 0.035) + '" fill="rgba(255,235,228,.55)"/>' +
      '<ellipse cx="' + cx + '" cy="' + n(lipY + headR * 0.24) + '" rx="' + n(headRx * 0.2) + '" ry="' + n(headR * 0.05) + '" fill="' + shade + '" filter="url(#aliceSoft)"/>';

    /* front hair: cap, hairline, side locks, strands, sheen */
    var lockBottom = Math.min(hairBottom, bustY + 16);
    var frontHair = '';
    if (hairLen === 'Buzz cut') {
      frontHair = path('M' + n(cx - headRx * 1.02) + ' ' + n(headCy - headR * 0.16) +
        ' C' + n(cx - headRx) + ' ' + n(top - 2.5) + ' ' + n(cx + headRx) + ' ' + n(top - 2.5) + ' ' + n(cx + headRx * 1.02) + ' ' + n(headCy - headR * 0.16) +
        ' C' + n(cx + headRx * 0.55) + ' ' + n(headCy - headR * 0.54) + ' ' + n(cx - headRx * 0.55) + ' ' + n(headCy - headR * 0.54) + ' ' + n(cx - headRx * 1.02) + ' ' + n(headCy - headR * 0.16) + ' Z',
        'url(#aliceHairGrad)', null, 0, ' opacity=".92"');
      for (var bz = -4; bz <= 4; bz++) {
        frontHair += path('M' + n(cx + bz * headRx * 0.2) + ' ' + n(top + headR * 0.16) + ' Q' + n(cx + bz * headRx * 0.24) + ' ' + n(top + headR * 0.4) + ' ' + n(cx + bz * headRx * 0.22) + ' ' + n(headCy - headR * 0.3),
          'none', rgba(mix(hairA, [255, 240, 210], 0.45), 0.4), 1);
      }
    } else {
      var fh = 'M' + n(cx - hairHalf) + ' ' + n(lockBottom - 2) +
        ' C' + n(cx - hairHalf - 2.5) + ' ' + n(headCy) + ' ' + n(cx - headRx * 1.08) + ' ' + n(top - 4.5) + ' ' + n(cx) + ' ' + n(top - 5.5) +
        ' C' + n(cx + headRx * 1.08) + ' ' + n(top - 4.5) + ' ' + n(cx + hairHalf + 2.5) + ' ' + n(headCy) + ' ' + n(cx + hairHalf) + ' ' + n(lockBottom - 2) +
        ' Q' + n(cx + hairHalf * 0.9) + ' ' + n(lockBottom + 4) + ' ' + n(cx + hairHalf * 0.76) + ' ' + n(lockBottom - 7) +
        ' C' + n(cx + headRx * 1.0) + ' ' + n(headCy + headR * 0.34) + ' ' + n(cx + headRx * 0.94) + ' ' + n(headCy - headR * 0.3) + ' ' + n(cx + headRx * 0.9) + ' ' + n(headCy - headR * 0.42) +
        ' C' + n(cx + headRx * 0.48) + ' ' + n(top + headR * 0.36) + ' ' + n(cx - headRx * 0.48) + ' ' + n(top + headR * 0.36) + ' ' + n(cx - headRx * 0.9) + ' ' + n(headCy - headR * 0.42) +
        ' C' + n(cx - headRx * 0.94) + ' ' + n(headCy - headR * 0.3) + ' ' + n(cx - headRx * 1.0) + ' ' + n(headCy + headR * 0.34) + ' ' + n(cx - hairHalf * 0.76) + ' ' + n(lockBottom - 7) +
        ' Q' + n(cx - hairHalf * 0.9) + ' ' + n(lockBottom + 4) + ' ' + n(cx - hairHalf) + ' ' + n(lockBottom - 2) + ' Z';
      frontHair = path(fh, 'url(#aliceHairGrad)', ink, 1.3);
      /* forehead shadow cast by the hairline */
      frontHair += '<ellipse cx="' + cx + '" cy="' + n(top + headR * 0.44) + '" rx="' + n(headRx * 0.74) + '" ry="' + n(headR * 0.12) + '" fill="' + rgba(mix(skinA, [96, 52, 30], 0.55), 0.18) + '" filter="url(#aliceSoft)"/>';
      for (var st = -5; st <= 5; st++) {
        if (!st) continue;
        var sx2 = cx + st * headRx * 0.17;
        var endY = Math.min(lockBottom - 8, top + headR * (0.58 + Math.abs(st) * 0.13));
        frontHair += path('M' + n(cx + st * headRx * 0.1) + ' ' + n(top + 0.5) +
          ' Q' + n(sx2 + Math.sin(st * 2.1) * 2.4) + ' ' + n(headCy - headR * 0.34) + ' ' + n(cx + st * headRx * 0.19) + ' ' + n(endY),
          'none', st % 2 ? rgba(mix(hairA, [255, 240, 210], 0.52), 0.3) : rgba(mix(hairA, [10, 8, 8], 0.5), 0.3), st % 2 ? 0.95 : 1.25);
      }
      /* side-lock strands + sheen band + centre part */
      [-1, 1].forEach(function (side) {
        for (var lk = 0; lk < 3; lk++) {
          frontHair += path('M' + n(cx + side * (hairHalf - 2 - lk * 3)) + ' ' + n(headCy - headR * 0.2) +
            ' Q' + n(cx + side * (hairHalf - 1 - lk * 3.4) + Math.sin(lk * 2.4) * 2) + ' ' + n((headCy + lockBottom) / 2) + ' ' + n(cx + side * (hairHalf * 0.84 - lk * 2.6)) + ' ' + n(lockBottom - 6),
            'none', lk % 2 ? hairHi : rgba(mix(hairA, [10, 8, 8], 0.45), 0.4), 1.15);
        }
      });
      frontHair += path('M' + n(cx - headRx * 0.58) + ' ' + n(top + headR * 0.2) + ' Q' + n(cx) + ' ' + n(top - headR * 0.12) + ' ' + n(cx + headRx * 0.58) + ' ' + n(top + headR * 0.2),
        'none', rgba(mix(hairA, [255, 240, 210], 0.62), 0.34), 2.6);
      frontHair += path('M' + n(cx) + ' ' + n(top - 3.5) + ' Q' + n(cx + 1.6) + ' ' + n(top + headR * 0.3) + ' ' + n(cx) + ' ' + n(top + headR * 0.44), 'none', inkSoft, 1.15);
    }

    /* torso centre detail: sternum, abs, navel, soft folds */
    var torsoDetail = path('M' + n(cx) + ' ' + n(shoulderY + 11) + ' L' + n(cx) + ' ' + n(bustY + 3), 'none', inkFaint, 1.1);
    torsoDetail += path('M' + n(cx) + ' ' + n(bustY + H * 0.068) + ' L' + n(cx) + ' ' + n(waistY + H * 0.062), 'none', rgba(inkA, musO * 0.8), 1.1);
    for (var ab = 0; ab < 3; ab++) {
      var ay = bustY + H * (0.082 + ab * 0.034);
      torsoDetail += path('M' + n(cx - waistHalf * 0.34) + ' ' + n(ay) + ' Q' + n(cx) + ' ' + n(ay + 3.4) + ' ' + n(cx + waistHalf * 0.34) + ' ' + n(ay), 'none', rgba(inkA, musO * 0.62), 1);
      torsoDetail += '<ellipse cx="' + n(cx - waistHalf * 0.18) + '" cy="' + n(ay - H * 0.013) + '" rx="' + n(waistHalf * 0.15) + '" ry="' + n(H * 0.012) + '" fill="' + rgba(mix(skinA, [255, 248, 232], 0.8), musN * 0.34) + '" filter="url(#aliceSoft)"/>';
      torsoDetail += '<ellipse cx="' + n(cx + waistHalf * 0.18) + '" cy="' + n(ay - H * 0.013) + '" rx="' + n(waistHalf * 0.15) + '" ry="' + n(H * 0.012) + '" fill="' + rgba(mix(skinA, [255, 248, 232], 0.8), musN * 0.34) + '" filter="url(#aliceSoft)"/>';
    }
    torsoDetail += '<ellipse cx="' + cx + '" cy="' + n(waistY + H * 0.03) + '" rx="1.7" ry="2.6" fill="' + shade + '" stroke="' + inkFaint + '" stroke-width="0.7"/>';
    torsoDetail += path('M' + n(cx - waistHalf * 0.52) + ' ' + n(waistY + H * 0.058) + ' Q' + n(cx) + ' ' + n(waistY + H * 0.082) + ' ' + n(cx + waistHalf * 0.52) + ' ' + n(waistY + H * 0.058),
      'none', rgba(inkA, softO * 0.55), 1.15);
    torsoDetail += path('M' + n(cx - waistHalf * 0.44) + ' ' + n(waistY + H * 0.088) + ' Q' + n(cx) + ' ' + n(waistY + H * 0.108) + ' ' + n(cx + waistHalf * 0.44) + ' ' + n(waistY + H * 0.088),
      'none', rgba(inkA, softO * 0.38), 1);

    var defs = '<defs>' +
      '<linearGradient id="aliceSkinGrad" x1="0" x2="1">' +
      '<stop offset="0" stop-color="' + skinDark + '"/><stop offset=".22" stop-color="' + skin + '"/>' +
      '<stop offset=".5" stop-color="' + skinLight + '"/><stop offset=".78" stop-color="' + skin + '"/>' +
      '<stop offset="1" stop-color="' + skinDark + '"/></linearGradient>' +
      '<radialGradient id="aliceSkinRad" cx=".42" cy=".38" r=".85">' +
      '<stop offset="0" stop-color="' + skinHi + '"/><stop offset=".45" stop-color="' + skinLight + '"/>' +
      '<stop offset=".8" stop-color="' + skin + '"/><stop offset="1" stop-color="' + skinDark + '"/></radialGradient>' +
      '<linearGradient id="aliceArmGrad" x1="0" x2="1">' +
      '<stop offset="0" stop-color="' + skinDark + '"/><stop offset=".35" stop-color="' + skinLight + '"/>' +
      '<stop offset=".65" stop-color="' + skin + '"/><stop offset="1" stop-color="' + skinDeep + '"/></linearGradient>' +
      '<linearGradient id="aliceHairGrad" x1="0" x2="1">' +
      '<stop offset="0" stop-color="' + hairDark + '"/><stop offset=".3" stop-color="' + hairC + '"/>' +
      '<stop offset=".52" stop-color="' + hairLight + '"/><stop offset=".74" stop-color="' + hairC + '"/>' +
      '<stop offset="1" stop-color="' + hairDark + '"/></linearGradient>' +
      '<radialGradient id="aliceEyeGrad" cx=".5" cy=".42" r=".62">' +
      '<stop offset="0" stop-color="' + rgb(mix(eyeA, [255, 240, 210], 0.5)) + '"/>' +
      '<stop offset=".55" stop-color="' + eyeC + '"/><stop offset="1" stop-color="' + rgb(mix(eyeA, [8, 6, 6], 0.62)) + '"/></radialGradient>' +
      '<linearGradient id="aliceLipGrad" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0" stop-color="' + rgb(mix(lipA, [255, 225, 215], 0.34)) + '"/>' +
      '<stop offset="1" stop-color="' + rgb(mix(lipA, [80, 34, 38], 0.3)) + '"/></linearGradient>' +
      '<radialGradient id="aliceGroundGrad" cx=".5" cy=".5" r=".5">' +
      '<stop offset="0" stop-color="rgba(0,0,0,.42)"/><stop offset=".7" stop-color="rgba(0,0,0,.22)"/>' +
      '<stop offset="1" stop-color="rgba(0,0,0,0)"/></radialGradient>' +
      '<filter id="aliceSoft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.2"/></filter>' +
      '<clipPath id="aliceBodyClip"><path d="' + d + '"/></clipPath>' +
      '</defs>';

    host.innerHTML =
      '<svg viewBox="0 0 200 420" role="img" aria-label="Finished full body figure following the Tailor sliders" data-live-figure="3" style="height:100%;max-height:400px;width:auto;max-width:100%;display:block;margin:0 auto">' +
      defs +
      '<ellipse cx="' + cx + '" cy="' + n(feet + 5) + '" rx="' + n(hipHalf + 20) + '" ry="7.5" fill="url(#aliceGroundGrad)"/>' +
      backHair +
      armDetailed(L) + armDetailed(R) +
      path(d, 'url(#aliceSkinGrad)') +
      bodyShading() +
      sideDetail(L) + sideDetail(R) + torsoDetail +
      path(d, 'none', ink, 1.65) +
      path(d, 'none', rgba(mix(skinA, [255, 248, 232], 0.7), 0.28), 0.7) +
      neckSvg + face + eye(L) + eye(R) + noseLips + frontHair +
      '</svg>';
  }

  function showFigure() {
    /* Moving a tailor slider brings the live figure back into view
       over any generated portrait, so the morph is always seen. */
    if (img && !img.hidden && img.getAttribute('src')) {
      img.hidden = true; img.style.display = 'none';
      host.hidden = false; host.style.display = '';
      if (status) status.textContent = 'Figure updated from the Tailor sliders — generate the portrait again when the shape is right.';
    }
    if (hint && /Empty figure/.test(hint.textContent || '')) {
      hint.textContent = 'The figure follows the Tailor sliders — generate a full body portrait when the shape is right.';
      hint.style.display = '';
    }
  }
  var ids = ['bustSize', 'bustHeight', 'shoulderWidth', 'sleeveLength', 'neck', 'bodyWaist', 'bodyHips', 'legLength', 'thigh', 'bodyFat', 'bodyMuscle',
             'm-bust', 'm-shoulder', 'm-sleeve', 'm-waist', 'm-hips', 'm-fat', 'm-muscle', 'heightFeet', 'heightInches', 'height-ft', 'height-in'];
  ids.forEach(function (id) {
    var e = document.getElementById(id);
    if (e) { e.addEventListener('input', function () { showFigure(); render(); }); e.addEventListener('change', function () { showFigure(); render(); }); }
  });
  /* Preset / sex pills set slider values without input events. */
  document.querySelectorAll('[data-preset], [data-sex]').forEach(function (b) {
    b.addEventListener('click', function () { setTimeout(function () { showFigure(); render(); }, 0); });
  });
  /* Skin & Hair picks repaint the detailed figure. */
  document.addEventListener('click', function (ev) {
    if (ev.target.closest && ev.target.closest('.swatch-btn, .len-btn, .hair-pill, [data-swatch-group]')) {
      setTimeout(render, 0);
    }
  });
  render();
  window.__aliceLiveFigure = { render: render };
})();

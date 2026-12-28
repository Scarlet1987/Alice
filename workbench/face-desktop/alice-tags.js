// Alice stabilize (2026-12-27): chat feature tags, paired always.
// Speak "…" · Act *…* · Narrate ((…)) · {{char}} / {{user}} inserts.
// Preview approved by Elaina; wiring both faces, parity, no overhaul.
(function (global) {
  "use strict";
  var MARKERS = { Speak: ['"', '"'], Act: ["*", "*"], Narrate: ["((", "))"] };

  function stripMarkerTail(text) {
    // Stray turn-end markers (…awareness."*") never reach transcript.
    var s = String(text == null ? "" : text);
    var odd = (s.split("*").length % 2 === 0) || (s.split('"').length % 2 === 0);
    return odd ? s.replace(/([.!?…]["”])\s*[*"]+\s*$/, "$1") : s;
  }

  // Parse into a tree; crossed pairs close intervening first, orphan
  // closers drop, unclosed openers auto-close, empty pairs prune.
  function parse(text) {
    var s = stripMarkerTail(text);
    var root = { mode: null, children: [] };
    var stack = [root];
    var i = 0, buf = "";
    function flush() {
      if (buf) { stack[stack.length - 1].children.push(buf); buf = ""; }
    }
    function closeTo(mode) {
      for (var k = stack.length - 1; k >= 1; k--) {
        if (stack[k].mode === mode) { flush(); stack.length = k; return true; }
      }
      return false;
    }
    function toggle(mode) {
      if (stack[stack.length - 1].mode === mode) { flush(); stack.pop(); return; }
      if (closeTo(mode)) return;
      flush();
      var node = { mode: mode, children: [] };
      stack[stack.length - 1].children.push(node);
      stack.push(node);
    }
    while (i < s.length) {
      if (s.substr(i, 2) === "((") { toggle("Narrate"); i += 2; }
      else if (s.substr(i, 2) === "))") { closeTo("Narrate"); i += 2; }
      else if (s[i] === "*") { toggle("Act"); i += 1; }
      else if (s[i] === '"') { toggle("Speak"); i += 1; }
      else { buf += s[i]; i += 1; }
    }
    flush();
    return root;
  }

  function renderRaw(node) {
    return node.children.map(function (c) {
      if (typeof c === "string") return c;
      var inner = renderRaw(c);
      if (!inner.trim()) return "";
      var m = MARKERS[c.mode];
      return m[0] + inner + m[1];
    }).join("");
  }

  function normalizeTags(text) {
    return renderRaw(parse(text)).trim();
  }

  function hasTags(text) {
    return /[*"]|\(\(/.test(String(text || ""));
  }

  function tagModes(text) {
    var found = {};
    (function walk(n) {
      n.children.forEach(function (c) {
        if (typeof c !== "string") { found[c.mode] = true; walk(c); }
      });
    })(parse(text));
    return Object.keys(found);
  }

  // Rendered prose: Act italic, Speak quoted, Narrate muted italic,
  // tokens substituted in render only. Raw payload keeps {{char}}.
  function renderProse(el, text, names) {
    names = names || {};
    el.textContent = "";
    (function walk(node, mode) {
      node.children.forEach(function (c) {
        if (typeof c === "string") {
          var t = c.replace(/\{\{char\}\}/g, names.char || "{{char}}")
                   .replace(/\{\{user\}\}/g, names.user || "{{user}}");
          if (!t) return;
          var span = document.createElement("span");
          span.textContent = t;
          if (mode === "Act") span.style.fontStyle = "italic";
          if (mode === "Narrate") {
            span.style.fontStyle = "italic";
            span.style.color = "#B7C9BC";
          }
          el.appendChild(span);
        } else {
          if (c.mode === "Speak") {
            var q = document.createElement("span");
            q.textContent = '"'; el.appendChild(q);
            walk(c, c.mode);
            var q2 = document.createElement("span");
            q2.textContent = '"'; el.appendChild(q2);
          } else walk(c, c.mode);
        }
      });
    })(parse(text), null);
    return el;
  }

  // Chip wiring: tap opens (marker inserted, cursor inside), tap again
  // finishes, selection wraps, switching closes first. Pill shows state.
  function wireComposer(opts) {
    var input = opts.input, pill = opts.pill, open = null;
    function paint() {
      (opts.chips || []).forEach(function (chip) {
        var on = chip.getAttribute("data-mode") === open;
        chip.setAttribute("aria-pressed", on ? "true" : "false");
        if (opts.paintChip) opts.paintChip(chip, on);
      });
      if (pill) {
        pill.textContent = open ? ("● " + open + " on · tap it again to finish") : "";
        pill.hidden = !open;
      }
    }
    function insertAtCursor(text, cursorBack) {
      var start = input.selectionStart == null ? input.value.length : input.selectionStart;
      var end = input.selectionEnd == null ? start : input.selectionEnd;
      var selected = input.value.slice(start, end);
      input.value = input.value.slice(0, start) + text + input.value.slice(end);
      var pos = start + text.length - (cursorBack || 0);
      input.focus();
      try { input.setSelectionRange(pos, pos); } catch (e) {}
      return selected;
    }
    function tap(mode) {
      var m = MARKERS[mode];
      var start = input.selectionStart, end = input.selectionEnd;
      if (open === mode) {
        // Pair already sits around cursor: finish steps past closer.
        // Tap-tap with nothing typed removes the pair, no empty pair.
        if (input.value.slice(start - m[0].length, start) === m[0] &&
            input.value.slice(start, start + m[1].length) === m[1]) {
          input.value = input.value.slice(0, start - m[0].length) +
                        input.value.slice(start + m[1].length);
          try { input.setSelectionRange(start - m[0].length, start - m[0].length); } catch (e) {}
        } else if (input.value.slice(start, start + m[1].length) === m[1]) {
          try { input.setSelectionRange(start + m[1].length, start + m[1].length); } catch (e) {}
          input.focus();
        } else insertAtCursor(m[1], 0);
        open = null;
      } else {
        if (open) {
          var om = MARKERS[open];
          if (input.value.slice(start, start + om[1].length) === om[1]) {
            try { input.setSelectionRange(start + om[1].length, start + om[1].length); } catch (e) {}
            start = start + om[1].length; end = start;
          } else { insertAtCursor(om[1], 0); start = input.selectionStart; end = start; }
          open = null;
        }
        if (start != null && end > start) {
          var sel = input.value.slice(start, end);
          input.value = input.value.slice(0, start) + m[0] + sel + m[1] + input.value.slice(end);
          input.focus();
          try { input.setSelectionRange(end + m[0].length + m[1].length,
                                         end + m[0].length + m[1].length); } catch (e) {}
        } else {
          insertAtCursor(m[0] + m[1], m[1].length);
          open = mode;
        }
      }
      paint();
      if (opts.onChange) opts.onChange();
    }
    (opts.chips || []).forEach(function (chip) {
      chip.addEventListener("mousedown", function (e) { e.preventDefault(); });
      chip.addEventListener("click", function () { tap(chip.getAttribute("data-mode")); });
    });
    (opts.tokenChips || []).forEach(function (chip) {
      chip.addEventListener("mousedown", function (e) { e.preventDefault(); });
      chip.addEventListener("click", function () {
        insertAtCursor(chip.getAttribute("data-token"), 0);
        if (opts.onChange) opts.onChange();
      });
    });
    input.addEventListener("input", function () {
      // Hand-typing the closer / deleting opener reconciles state.
      if (open && !hasTags(input.value)) open = null;
      paint();
      if (opts.onChange) opts.onChange();
    });
    paint();
    return {
      finish: function () { open = null; paint(); },
      openMode: function () { return open; }
    };
  }

  // Plain model picker words: best for, spill, default. Measured on
  // Elaina's RX 580 (2026-12-25/27); unknown models say so plainly.
  var MODEL_INFO = {
    "hf.co/FadedRedStar/Anubis-Mini-8B-v1-heretic-GGUF:Q4_K_M": {
      label: "Anubis-Mini · 8B heretic", best: "Live-person roleplay voice",
      spill: "no spill · ~34 tok/s · context 6,144", isDefault: true },
    "hf.co/mlabonne/Hermes-3-Llama-3.1-8B-lorablated-GGUF:Q4_K_M": {
      label: "Hermes-3 · 8B lorablated", best: "Fast chat fallback",
      spill: "no spill · ~34 tok/s", isDefault: false },
    "alice-text:latest": { label: "alice-text · 8B", best: "Fast everyday chat",
      spill: "~226 MB spill · 37–39 tok/s", isDefault: false },
    "alice-cli:latest": { label: "alice-cli", best: "Command-line work",
      spill: "spill not measured", isDefault: false },
    "qwen3-8b-heretic:latest": { label: "Qwen3-8B-heretic · 8B",
      best: "Same weights as alice-text, alternate name",
      spill: "~226 MB spill", isDefault: false },
    "rocinante-x-heresy:latest": { label: "Rocinante-X · 12B",
      best: "Voice first, deliberate roleplay",
      spill: "~2.3 GB spill · 6.65 tok/s", isDefault: false },
    "rocinante-12b:latest": { label: "Rocinante-12B",
      best: "Fallback roleplay voice",
      spill: "spills beside display stack", isDefault: false }
  };
  function modelInfo(name) {
    var info = MODEL_INFO[String(name || "")];
    if (info) return info;
    var tail = String(name || "").split("/").pop().replace(/:latest$/, "");
    return { label: tail || "Model", best: "Installed on this computer",
             spill: "spill not measured", isDefault: false };
  }
  function modelLine(name) {
    var i = modelInfo(name);
    return i.label + (i.isDefault ? " · Default" : "") +
           " — best for: " + i.best + " · " + i.spill;
  }

  function estimateTokens(text) {
    return Math.ceil(String(text || "").length / 4);
  }
  // Context budget visible: estimate vs bridge NUM_CTX cap 6144.
  function contextLine(chars, limit, note) {
    var used = Math.ceil((chars || 0) / 4);
    return contextLineTokens(used, limit || 6144, 0, note);
  }
  function contextLineTokens(used, limit, dropped, note) {
    limit = limit || 6144;
    return "Context ~" + (used || 0).toLocaleString() + " / " +
      limit.toLocaleString() + " tokens" +
      (dropped ? " — " + dropped + " oldest turn" + (dropped === 1 ? "" : "s") +
        " left out to fit" : "") +
      (used > limit ? " — over budget, oldest turns drop first" : "") +
      (note ? " (" + note + ")" : "");
  }

  global.ALICE_TAGS = {
    normalizeTags: normalizeTags, hasTags: hasTags, tagModes: tagModes,
    renderProse: renderProse, wireComposer: wireComposer,
    modelInfo: modelInfo, modelLine: modelLine,
    estimateTokens: estimateTokens, contextLine: contextLine,
    contextLineTokens: contextLineTokens
  };
})(typeof window !== "undefined" ? window : globalThis);

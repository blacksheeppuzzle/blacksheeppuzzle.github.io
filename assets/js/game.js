// The playable 4×4 on the phone. Rules, visuals and timings follow the app (kara-koyun lib/features/game):
// RuleChecker, GameViewCell, the motion presets of AppMotion and the "Level Complete!" overlay. The website has no
// hay bales, wool or ads, and a tap cycles empty → white → black → empty.
(function () {
  'use strict';
  var root = document.querySelector('[data-game]');
  var source = document.getElementById('game-data');
  if (!root || !source) return;

  var data = JSON.parse(source.textContent);
  var level = data.level, text = data.text, assets = data.assets;
  var N = level.rows, COUNT = N * level.cols;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  // audio.js stays silent by itself while sound is off; the game also runs if that file did not load.
  var quiet = function () {};
  var sound = window.BS_SOUND || { play: quiet, lineComplete: quiet, win: quiet, stopWin: quiet };

  // AppMotion, in milliseconds.
  var DOUBLE_TAP = 220;   // a rule-breaking sheep waits this long, so passing through white costs nothing
  var STAGGER = 70;
  var WIN_DELAY = 900;
  var REMOVE = 140;

  function $(s, el) { return (el || root).querySelector(s); }
  function $$(s, el) { return Array.prototype.slice.call((el || root).querySelectorAll(s)); }

  var cells = $$('.cell');
  var phone = root.closest('.phone');
  var playArea = $('[data-play-area]'), startLayer = $('[data-start]'), rulesLayer = $('[data-rules]'), winLayer = $('[data-win]');
  var messageBox = $('[data-msg]');

  var given = new Array(COUNT).fill(null);
  level.fixed.forEach(function (f) { given[f[0] * N + f[1]] = f[2]; });
  var links = [];
  [['eq', true], ['x', false]].forEach(function (pair) {
    level[pair[0]].forEach(function (l) {
      var a = l[0] * N + l[1];
      var b = a + (l[2] === 'R' ? 1 : N);
      links.push({ a: a, b: b, same: pair[1], id: pair[0] + '-' + l[0] + '-' + l[1] + '-' + l[2] });
    });
  });

  var board, locked, pending, timer, status, mistakes, hints, shown, celebrated, timers = [];

  function later(fn, ms) { var t = setTimeout(fn, ms); timers.push(t); return t; }

  /* ---- Rules (port of RuleChecker: reports only what is already broken) ---- */
  var lines = [];
  for (var r = 0; r < N; r++) {
    var row = [], col = [];
    for (var c = 0; c < N; c++) { row.push(r * N + c); col.push(c * N + r); }
    lines.push({ axis: 'row', at: row }, { axis: 'column', at: col });
  }

  function violations(values) {
    var found = [];
    lines.forEach(function (line) {
      var colors = line.at.map(function (i) { return values[i]; });
      ['W', 'B'].forEach(function (color) {
        var of = line.at.filter(function (i) { return values[i] === color; });
        if (of.length > N / 2) found.push({ kind: 'balance', cells: of, color: color, axis: line.axis });
      });
      for (var i = 0; i + 2 < colors.length; i++) {
        if (colors[i] && colors[i] === colors[i + 1] && colors[i] === colors[i + 2]) {
          found.push({ kind: 'no_fighting', cells: line.at.slice(i, i + 3), color: colors[i] });
        }
      }
    });
    links.forEach(function (link) {
      var a = values[link.a], b = values[link.b];
      if (a && b && (a === b) !== link.same) {
        found.push({ kind: link.same ? 'sibling' : 'sulking', cells: [link.a, link.b], color: a, link: link.id });
      }
    });
    return found;
  }

  function isSolved() {
    return board.every(Boolean) && violations(board).length === 0;
  }

  /* ---- Drawing ---- */
  function colorName(color) { return color === 'W' ? 'white' : 'black'; }

  function sheepSrc(color, mood) { return assets + 'cell-' + colorName(color) + '-' + mood; }

  function makeImg(cls, name) {
    var img = new Image();
    img.className = cls;
    img.alt = '';
    img.src = name + '.webp';
    img.srcset = name + '.webp 1x, ' + name + '@2x.webp 2x';
    return img;
  }

  function label(i) {
    var parts = [board[i] ? text[colorName(board[i])] : text.empty];
    if (given[i]) parts.push(text.fixed);
    if (locked.has(i)) parts.push(text.locked);
    cells[i].setAttribute('aria-label', text.cell
      .replace('{row}', Math.floor(i / N) + 1).replace('{col}', i % N + 1).replace('{state}', parts.join(', ')));
    if (given[i] || locked.has(i)) cells[i].setAttribute('aria-disabled', 'true');
    else cells[i].removeAttribute('aria-disabled');
  }

  /* Puts the right sheep (colour and mood) into a cell; `enter` plays the drop-in with its wool puff. */
  function draw(i, enter) {
    var cell = cells[i], slot = $('.sheep-slot', cell);
    var current = $('.sheep:not(.leaving)', slot);
    var color = board[i];
    var error = shown.has(i);
    var mood = error ? 'angry' : (status === 'won' ? 'happy' : 'normal');
    cell.classList.toggle('error', error);

    if (current && current.dataset.color !== (color || '')) {
      var leaving = current;
      leaving.classList.add('leaving');
      setTimeout(function () { leaving.remove(); }, REMOVE);
      current = null;
    }
    if (color) {
      var key = sheepSrc(color, mood);
      if (!current) {
        current = makeImg('sheep', key);
        current.dataset.color = color;
        current.dataset.key = key;
        if (enter) {
          current.classList.add('entering');
          var puff = makeImg('puff', assets + 'wool-fluff');
          slot.appendChild(puff);
          setTimeout(function () { puff.remove(); }, 320);
        }
        slot.appendChild(current);
      } else if (current.dataset.key !== key) {
        current.dataset.key = key;
        current.src = key + '.webp';
        current.srcset = key + '.webp 1x, ' + key + '@2x.webp 2x';
      }
    }
    var badge = $('.badge-error', cell);
    if (error && !badge) $('.cell-in', cell).appendChild(makeImg('badge-error', assets + 'badge-error'));
    if (!error && badge) badge.remove();
    var lock = $('.badge-lock', cell);
    if (locked.has(i) && !lock) $('.cell-in', cell).appendChild(makeImg('badge-lock', assets + 'badge-lock'));
    if (!locked.has(i) && lock) lock.remove();
    label(i);
  }

  function say(title, detail, kind) {
    messageBox.textContent = '';
    if (!title) return;
    var box = document.createElement('div');
    box.className = 'g-banner' + (kind ? ' ' + kind : '');
    var b = document.createElement('b');
    b.textContent = title;
    box.appendChild(b);
    if (detail) {
      var small = document.createElement('span');
      small.textContent = detail;
      box.appendChild(small);
    }
    messageBox.appendChild(box);
  }

  var lastMessage = '';
  /* Shows what is broken. A sheep placed a moment ago is left out until its double-tap window is over. */
  function check(placed) {
    var found = violations(board).filter(function (v) { return pending === null || v.cells.indexOf(pending) === -1; });
    var now = new Set(), signs = new Set();
    found.forEach(function (v) {
      v.cells.forEach(function (i) { now.add(i); });
      if (v.link) signs.add(v.link);
    });
    var fresh = Array.from(now).filter(function (i) { return !shown.has(i); });
    var touched = new Set(fresh);
    // The cell just placed shakes its whole conflict again, even if parts of it were already red.
    var mine = placed === undefined ? [] : found.filter(function (v) { return v.cells.indexOf(placed) > -1; });
    mine.forEach(function (v) { v.cells.forEach(function (i) { touched.add(i); }); });
    var before = shown;
    shown = now;
    for (var i = 0; i < COUNT; i++) if (before.has(i) || now.has(i)) draw(i, false);
    touched.forEach(function (i) { window.BS.replay(cells[i], 'shake', 320); });
    $$('.sign').forEach(function (sign) {
      var broken = signs.has(sign.dataset.sign);
      if (broken && (!sign.classList.contains('error') || mine.length)) window.BS.replay(sign, 'shake', 320);
      sign.classList.toggle('error', broken);
    });
    if (mine.length) {
      mistakes++;
      sound.play('violation_bonk');
    }

    if (!found.length) { if (lastMessage) say(''); lastMessage = ''; return; }
    var order = ['no_fighting', 'sibling', 'sulking', 'balance'];
    var pool = mine.length ? mine : found;
    pool = pool.slice().sort(function (a, b) { return order.indexOf(a.kind) - order.indexOf(b.kind); });
    var main = pool[0];
    var key = main.kind === 'balance' ? 'violation_balance_' + main.axis : 'violation_' + main.kind;
    var title = text[key].replace('{color}', text['color_' + colorName(main.color)]);
    if (title !== lastMessage || mine.length) say(title, main.kind === 'balance' ? text.violation_balance_hint : '');
    lastMessage = title;
  }

  /* A row or column that is now full and right hops in a wave. */
  function wave(i) {
    var completed = false;
    lines.forEach(function (line) {
      if (line.at.indexOf(i) === -1) return;
      var key = line.at.join();
      var right = line.at.every(function (j) { return board[j] === level.sol[j]; });
      if (!right) { celebrated.delete(key); return; }
      if (celebrated.has(key)) return;
      celebrated.add(key);
      completed = true;
      line.at.forEach(function (j, order) { hop(j, order * STAGGER); });
    });
    // One chime, even when a row and a column are finished by the same sheep.
    if (completed) sound.lineComplete();
  }

  function hop(i, delay) {
    var slot = $('.sheep-slot', cells[i]);
    later(function () { window.BS.replay(slot, 'hop', 380); }, delay);
  }

  function settle(i) {
    clearTimeout(timer);
    pending = null;
    check(i);
    if (i !== undefined && board[i] && !shown.has(i)) wave(i);
  }

  /* ---- Moves ---- */
  function tap(i) {
    if (status !== 'playing') return;
    if (given[i] || locked.has(i)) { sound.play('sheep_nope'); window.BS.replay(cells[i], 'shake', 320); return; }
    // A sheep still waiting elsewhere is judged now.
    if (pending !== null && pending !== i) settle(pending);
    clearTimeout(timer);
    board[i] = board[i] === null ? 'W' : (board[i] === 'W' ? 'B' : null);
    shown.delete(i);
    if (board[i] === null) {
      sound.play('sheep_remove');
      pending = null;
      draw(i, false);
      check();
      wave(i);
      return;
    }
    pending = i;
    // As in the app, a sheep that breaks a rule gets the bonk (when it is judged, in check) instead of its own sound.
    if (!violations(board).some(function (v) { return v.cells.indexOf(i) > -1; })) {
      sound.play('sheep_place_' + colorName(board[i]));
    }
    draw(i, true);
    check();
    if (isSolved()) { pending = null; check(); win(); return; }
    timer = later(function () { settle(i); }, DOUBLE_TAP);
  }

  function hint() {
    if (status !== 'playing') return;
    if (pending !== null) settle(pending);
    // As in the app: a wrong sheep is shown first; otherwise a cell that can be worked out right now.
    var free = [];
    for (var i = 0; i < COUNT; i++) if (!given[i] && !locked.has(i)) free.push(i);
    var target = free.find(function (j) { return board[j] && board[j] !== level.sol[j]; });
    if (target === undefined) {
      var empty = free.filter(function (j) { return !board[j]; });
      target = empty.find(function (j) {
        var legal = ['W', 'B'].filter(function (color) {
          var trial = board.slice();
          trial[j] = color;
          return violations(trial).length === 0;
        });
        return legal.length === 1;
      });
      if (target === undefined) target = empty[0];
    }
    if (target === undefined) return;
    board[target] = level.sol[target];
    sound.play('hint_reveal');
    locked.add(target);
    hints++;
    shown.delete(target);
    draw(target, true);
    var ring = document.createElement('span');
    ring.className = 'ring';
    $('.cell-in', cells[target]).appendChild(ring);
    later(function () { ring.remove(); }, 2400);
    check();
    if (isSolved()) { win(); return; }
    if (!shown.size) {
      say(text.hint_given.replace('{row}', Math.floor(target / N) + 1).replace('{col}', target % N + 1)
        .replace('{state}', text[colorName(board[target])]), '', 'info');
      later(function () { if ($('.g-banner.info')) say(''); }, 2400);
      lastMessage = '';
    }
    wave(target);
  }

  function reset() {
    timers.forEach(clearTimeout);
    timers = [];
    board = given.slice();
    locked = new Set();
    shown = new Set();
    celebrated = new Set();
    pending = null;
    mistakes = hints = 0;
    lastMessage = '';
    say('');
    $$('.sheep-slot').forEach(function (slot) { slot.textContent = ''; });
    $$('.ring, .badge-error, .badge-lock').forEach(function (el) { el.remove(); });
    $$('.sign').forEach(function (s) { s.classList.remove('error'); });
    for (var i = 0; i < COUNT; i++) draw(i, false);
  }

  /* ---- Layers ---- */
  function hideLayer(layer, then) {
    layer.classList.add('leaving');
    setTimeout(function () { layer.hidden = true; layer.classList.remove('leaving'); if (then) then(); }, reduce.matches ? 0 : 220);
  }

  function focusCell(i) {
    cells.forEach(function (cell, j) { cell.tabIndex = j === i ? 0 : -1; });
    cells[i].focus({ preventScroll: true });
  }

  var winAssets = false;
  function loadWinAssets() {
    if (winAssets) return;
    winAssets = true;
    $$('[data-src]', winLayer).forEach(function (img) {
      var still = reduce.matches && img.dataset.still;
      img.src = still || img.dataset.src;
    });
  }

  function start(event) {
    reset();
    status = 'playing';
    playArea.inert = false;
    phone.classList.add('playing');
    hideLayer(startLayer);
    setTimeout(loadWinAssets, 1500);
    // Only move the focus for keyboard users, so a mouse or finger sees no focus ring.
    if (event && event.detail === 0) focusCell(given.indexOf(null));
    var box = phone.getBoundingClientRect();
    if (box.top < 0 || box.bottom > window.innerHeight) {
      phone.scrollIntoView({ block: 'center', behavior: reduce.matches ? 'auto' : 'smooth' });
    }
  }

  function confetti() {
    var box = $('[data-confetti]');
    box.textContent = '';
    if (reduce.matches) return;
    var colors = ['#ffc62b', '#e2473b', '#7cc21b', '#f5932a', '#f4a9a0'];
    for (var i = 0; i < 26; i++) {
      var bit = document.createElement('i');
      var angle = Math.random() * Math.PI * 2, far = 90 + Math.random() * 150;
      bit.style.setProperty('--x', (Math.cos(angle) * far * 0.8).toFixed(0));
      bit.style.setProperty('--y', (Math.sin(angle) * far).toFixed(0));
      bit.style.setProperty('--a', (Math.random() * 720 - 360).toFixed(0) + 'deg');
      bit.style.background = colors[i % colors.length];
      box.appendChild(bit);
    }
  }

  function win() {
    status = 'won';
    clearTimeout(timer);
    pending = null;
    playArea.inert = true;
    say('');
    loadWinAssets();
    for (var i = 0; i < COUNT; i++) {
      draw(i, false);
      hop(i, (Math.floor(i / N) + i % N) * STAGGER);
    }
    later(function () {
      $('[data-mistakes]').textContent = text.win_mistakes.replace('{n}', mistakes);
      $('[data-hints]').textContent = text.win_hints.replace('{n}', hints);
      winLayer.hidden = false;
      confetti();
      sound.win();
      $('#win-title').focus({ preventScroll: true });
    }, reduce.matches ? 200 : WIN_DELAY);
  }

  function openRules() {
    if (pending !== null) settle(pending);
    rulesLayer.hidden = false;
    sound.play('popup_open');
    playArea.inert = true;
    $('.g-rules .game-btn').focus({ preventScroll: true });
  }

  function closeRules() {
    if (rulesLayer.classList.contains('leaving')) return;
    sound.play('popup_close');
    hideLayer(rulesLayer, function () {
      playArea.inert = false;
      $('[data-action="rules"]').focus({ preventScroll: true });
    });
  }

  /* ---- Events ---- */
  root.addEventListener('click', function (e) {
    // Every button of the game taps, as in the app; the sheep cells have their own sounds.
    if (e.target.closest('button:not(.cell), a[href]')) sound.play('ui_tap');
    var cell = e.target.closest('.cell');
    if (cell) {
      var i = Number(cell.dataset.r) * N + Number(cell.dataset.c);
      cells.forEach(function (other) { other.tabIndex = other === cell ? 0 : -1; });
      tap(i);
      return;
    }
    if (e.target.closest('[data-play]')) { start(e); return; }
    var action = e.target.closest('[data-action]');
    if (action) {
      var kind = action.dataset.action;
      if (kind === 'rules') openRules();
      else if (kind === 'hint') hint();
      else { reset(); status = 'playing'; }
      return;
    }
    if (e.target.closest('[data-rules-close]')) { closeRules(); return; }
    if (e.target.closest('[data-again]')) {
      sound.stopWin();
      hideLayer(winLayer, function () { reset(); status = 'playing'; playArea.inert = false; focusCell(given.indexOf(null)); });
    }
  });

  root.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !rulesLayer.hidden) { e.preventDefault(); closeRules(); return; }
    var cell = e.target.closest('.cell');
    if (!cell) return;
    var move = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[e.key];
    if (!move) return;
    e.preventDefault();
    var r = Math.min(N - 1, Math.max(0, Number(cell.dataset.r) + move[0]));
    var c = Math.min(N - 1, Math.max(0, Number(cell.dataset.c) + move[1]));
    focusCell(r * N + c);
  });

  // Idle life: every few seconds one sheep sways.
  setInterval(function () {
    if (reduce.matches || document.hidden || status === 'won') return;
    var sheep = $$('.cell:not(.error) .sheep-slot .sheep');
    if (sheep.length) window.BS.replay(sheep[Math.floor(Math.random() * sheep.length)], 'sway', 900);
  }, 7000);

  status = 'ready';
  reset();
})();

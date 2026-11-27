// Site behaviour: store switch, download modal, menu sheet, scroll pops, hero sheep, clouds, world rail, legal TOC.
(function () {
  'use strict';
  var config = window.BS_CONFIG;
  var root = document.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var ua = navigator.userAgent;
  var isPhone = /iPhone|iPad|iPod|Android/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);

  function $(s, el) { return (el || document).querySelector(s); }
  function $$(s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); }

  /* Restarts a one-shot CSS animation that is tied to a class. */
  function replay(el, cls, ms) {
    el.classList.remove(cls);
    void el.offsetWidth;
    el.classList.add(cls);
    clearTimeout(el['_t' + cls]);
    if (ms) el['_t' + cls] = setTimeout(function () { el.classList.remove(cls); }, ms);
  }

  /* ---- Stores (config.js is the single switch) ---- */
  $$('a[data-store="apple"], a[data-win-apple]').forEach(function (a) { a.href = config.APP_STORE_URL; });
  if (config.ANDROID_LIVE) {
    root.classList.add('android-live');
    $$('[data-store="play"], [data-store-game="play"]').forEach(function (a) {
      a.href = config.PLAY_URL;
      a.removeAttribute('role');
      a.removeAttribute('aria-disabled');
      a.removeAttribute('tabindex');
      var label = a.getAttribute('data-live-label');
      if (a.hasAttribute('data-store-game')) {
        a.classList.add('bouncy');
        a.querySelector('span').textContent = label;
      } else a.setAttribute('aria-label', label);
    });
  } else {
    // Store badge "soon": a friendly wiggle instead of a dead click. The win card's button is simply disabled.
    $$('[data-store="play"]').forEach(function (a) {
      a.addEventListener('click', function () { replay(a, 'nope', 500); });
      a.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); replay(a, 'nope', 500); }
      });
    });
  }

  /* ---- Dialogs with a spring in and out ---- */
  function openDialog(dialog) {
    if (!dialog || dialog.open) return;
    dialog.classList.remove('closing');
    dialog.showModal();
    root.classList.add('locked');
    var title = $('[tabindex="-1"]', dialog);
    if (title) title.focus({ preventScroll: true });
  }

  function closeDialog(dialog, done) {
    if (!dialog || !dialog.open || dialog.classList.contains('closing')) return;
    dialog.classList.add('closing');
    setTimeout(function () {
      dialog.close();
      dialog.classList.remove('closing');
      if (!$('dialog[open]')) root.classList.remove('locked');
      if (done) done();
    }, reduce.matches ? 0 : 260);
  }

  $$('dialog').forEach(function (dialog) {
    var downOutside = false;
    dialog.addEventListener('cancel', function (e) { e.preventDefault(); closeDialog(dialog); });
    dialog.addEventListener('close', function () { if (!$('dialog[open]')) root.classList.remove('locked'); });
    dialog.addEventListener('pointerdown', function (e) { downOutside = e.target === dialog; });
    dialog.addEventListener('click', function (e) {
      // A click on the dialog element itself is a click on the backdrop around the card.
      if ((e.target === dialog && downOutside) || e.target.closest('[data-close]')) closeDialog(dialog);
    });
  });

  var downloadModal = document.getElementById('download');
  var menu = document.getElementById('menu');

  document.addEventListener('click', function (e) {
    var download = e.target.closest('[data-download]');
    if (download) {
      // Phones go straight to /get; desktops get the QR code.
      if (isPhone || !downloadModal || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      if (menu && menu.open) closeDialog(menu, function () { openDialog(downloadModal); });
      else openDialog(downloadModal);
      return;
    }
    if (e.target.closest('[data-menu-open]')) openDialog(menu);
    if (e.target.closest('[data-menu-link]')) closeDialog(menu);
  });

  function openFromHash() {
    if (location.hash !== '#download' || !downloadModal) return;
    history.replaceState(null, '', location.pathname + location.search);
    openDialog(downloadModal);
  }
  openFromHash();
  window.addEventListener('hashchange', openFromHash);

  // Switching language keeps your place on the page.
  $$('[data-lang]').forEach(function (a) {
    a.addEventListener('click', function () {
      if (location.hash && a.getAttribute('href').indexOf('#') === -1) a.href = a.getAttribute('href') + location.hash;
    });
  });

  /* ---- Scroll: staggered pops, phones rising, streak filling ---- */
  var targets = $$('[data-pop], [data-rise], [data-streak], [data-island]');
  function show(el) { el.classList.add('in'); }
  if (!('IntersectionObserver' in window)) targets.forEach(show);
  else {
    var pops = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        show(entry.target);
        pops.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    targets.forEach(function (el) { pops.observe(el); });
  }

  // Looping animations only run while they are on screen.
  if ('IntersectionObserver' in window) {
    var live = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { entry.target.classList.toggle('offscreen', !entry.isIntersecting); });
    });
    $$('[data-hero], .daily, [data-rail]').forEach(function (el) { live.observe(el); });
  }

  /* ---- Hero: sheep hiding behind the bushes ---- */
  var hero = $('[data-hero]');
  if (hero) {
    var spots = $$('[data-peek]', hero).map(function (button) {
      var key = button.getAttribute('data-peek');
      return { button: button, sheep: $('[data-sheep="' + key + '"]', hero), bush: $('[data-bush="' + key + '"]', hero), timer: 0 };
    });

    // The idle hint: one bush rustles and its sheep takes a quick look. Never more than one at a time.
    var peeking = null, peekTimers = [], lastPeek = null;
    var stopPeek = function () {
      peekTimers.forEach(clearTimeout);
      peekTimers = [];
      if (!peeking) return;
      peeking.sheep.classList.remove('is-peeking');
      peeking.bush.classList.remove('is-shaking');
      peeking = null;
    };
    var idle = function () {
      var busy = reduce.matches || document.hidden || hero.classList.contains('offscreen') ||
        spots.some(function (s) { return s.sheep.classList.contains('is-up'); });
      if (!busy) {
        stopPeek();
        var choices = spots.filter(function (s) { return s !== lastPeek; });
        var spot = peeking = lastPeek = choices[Math.floor(Math.random() * choices.length)];
        replay(spot.bush, 'is-shaking', 650);
        peekTimers = [
          setTimeout(function () { spot.sheep.classList.add('is-peeking'); }, 300),
          setTimeout(function () { spot.sheep.classList.remove('is-peeking'); peeking = null; }, 1600)
        ];
      }
      setTimeout(idle, 3200 + Math.random() * 2200);
    };
    setTimeout(idle, 2600);

    spots.forEach(function (spot) {
      var pointer = '';
      var up = function () { clearTimeout(spot.timer); stopPeek(); spot.sheep.classList.add('is-up'); };
      var down = function () { clearTimeout(spot.timer); spot.sheep.classList.remove('is-up'); };
      // Mouse: up for as long as it is over the bush or the sheep.
      spot.button.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') up(); });
      spot.button.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') down(); });
      // Keyboard: up while focused.
      spot.button.addEventListener('focus', function () { if (spot.button.matches(':focus-visible')) up(); });
      spot.button.addEventListener('blur', down);
      // Touch and pen: a tap brings it up for two seconds.
      spot.button.addEventListener('pointerdown', function (e) { pointer = e.pointerType; });
      spot.button.addEventListener('click', function (e) {
        if ((e.detail && pointer === 'mouse') || spot.button.matches(':focus-visible')) return;
        spots.forEach(function (other) { if (other !== spot) { clearTimeout(other.timer); other.sheep.classList.remove('is-up'); } });
        up();
        spot.timer = setTimeout(down, 2000);
      });
    });

    // The clouds lean a little towards the mouse (±10 px across, ±5 px down).
    var clouds = $('.clouds', hero), frame = 0, cx = 0, cy = 0;
    var drift = function () { frame = 0; clouds.style.translate = cx.toFixed(1) + 'px ' + cy.toFixed(1) + 'px'; };
    hero.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse' || reduce.matches) return;
      var box = hero.getBoundingClientRect();
      cx = ((e.clientX - box.left) / box.width - 0.5) * 20;
      cy = ((e.clientY - box.top) / box.height - 0.5) * 10;
      if (!frame) frame = requestAnimationFrame(drift);
    });
    hero.addEventListener('pointerleave', function () { cx = cy = 0; if (!frame) frame = requestAnimationFrame(drift); });
  }

  /* ---- Daily puzzle: the cloud drifts against the scroll ---- */
  var daily = $('.daily');
  if (daily) {
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking || reduce.matches || daily.classList.contains('offscreen')) return;
      ticking = true;
      requestAnimationFrame(function () {
        ticking = false;
        daily.style.setProperty('--sy', (daily.getBoundingClientRect().top * 0.16).toFixed(1));
      });
    }, { passive: true });
  }

  /* ---- Cozy cards: a tap wiggles the sheep where there is no hover ---- */
  $$('.cozy-card').forEach(function (card) {
    card.addEventListener('pointerdown', function () { replay(card, 'wiggle', 900); });
  });

  /* ---- World rail: a finger held on it pauses the marquee ---- */
  var rail = $('[data-rail]');
  if (rail) {
    rail.addEventListener('pointerdown', function () { rail.classList.add('held'); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (type) {
      rail.addEventListener(type, function () { rail.classList.remove('held'); });
    });
  }

  /* ---- Legal pages: table of contents ---- */
  var toc = $('[data-toc]');
  if (toc) {
    var narrow = window.matchMedia('(max-width: 900px)');
    var sync = function () { toc.open = !narrow.matches; };
    sync();
    narrow.addEventListener('change', sync);
    $('summary', toc).addEventListener('click', function (e) { if (!narrow.matches) e.preventDefault(); });
    var links = $$('a', toc);
    var heads = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
    var current = -1, queued = false;
    var mark = function () {
      queued = false;
      var at = 0;
      heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < 160) at = i; });
      if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4) at = heads.length - 1;
      var hashAt = links.findIndex(function (a) { return a.getAttribute('href') === location.hash; });
      if (hashAt > -1 && heads[hashAt]) {
        var top = heads[hashAt].getBoundingClientRect().top;
        if (top > -4 && top < window.innerHeight * 0.6) at = hashAt;
      }
      if (at === current) return;
      if (links[current]) links[current].removeAttribute('aria-current');
      links[at].setAttribute('aria-current', 'true');
      current = at;
    };
    window.addEventListener('scroll', function () { if (!queued) { queued = true; requestAnimationFrame(mark); } }, { passive: true });
    window.addEventListener('hashchange', mark);
    links.forEach(function (a) { a.addEventListener('click', function () { if (narrow.matches) toc.open = false; }); });
    mark();
  }

  window.BS = { isPhone: isPhone, replay: replay };
})();

// Sound: the menu loop, the mini game's effects and the sound button. Volumes, ducking and the praise cooldown follow
// the app (kara-koyun SoloudAudioService and FeedbackServiceImpl).
// Everything goes through Web Audio: taps never lag or cut each other off, the music loops without a gap, volumes and
// fades also work on iPhone, and there the ring / silent switch mutes the site just as it mutes the game.
(function () {
  'use strict';

  var MUSIC_VOLUME = 0.45;
  var SOUND_VOLUME = 0.9;
  var FIRST_FADE = 1.5;     // seconds: the music's entrance
  var TOGGLE_FADE = 0.4;
  // The loop's exact length (3736005 samples at 44.1 kHz). Safari's AAC decoder leaves some padding after it.
  var MUSIC_SECONDS = 3736005 / 44100;
  var VOICE_DUCK = 0.3;     // the share of its volume the music keeps under a voice line
  var WIN_DUCK = 0.15;
  var WIN_TIME = 4;         // seconds until the music comes back after a win
  var WIN_VOICE_DELAY = 600;
  var VOICE_COOLDOWN = 5000;
  var LINES_PER_VOICE = 3;  // at most one word of praise every third completed line
  var KEY = 'bs-sound';

  var GAME_SOUNDS = ['ui_tap', 'popup_open', 'popup_close', 'sheep_place_white', 'sheep_place_black', 'sheep_remove',
    'sheep_nope', 'line_complete', 'violation_bonk', 'hint_reveal', 'win_jingle_big', 'win_celebration',
    'voice_nice', 'voice_great', 'voice_keep_going', 'voice_you_did_it'];
  var PRAISE = ['voice_nice', 'voice_great', 'voice_keep_going'];

  var Context = window.AudioContext || window.webkitAudioContext;
  var Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  var buttons = Array.prototype.slice.call(document.querySelectorAll('[data-sound-toggle]'));
  var base = new URL('../audio/', document.currentScript.src).href;

  // On unless the visitor muted it before. Storage can be blocked (private windows): then the choice lasts one visit.
  function stored() {
    try { return window.localStorage.getItem(KEY); } catch (e) { return null; }
  }

  function store(on) {
    try { window.localStorage.setItem(KEY, on ? 'on' : 'off'); } catch (e) { /* not remembered */ }
  }

  var enabled = stored() !== 'off';
  var entrance = FIRST_FADE;
  var ctx = null, musicLevel, duckLevel, soundLevel;
  var music = null, musicLoading = null;
  var buffers = {}, pending = {};
  var nearGame = false;
  var suspendTimer = 0, duckTimer = 0, duckUntil = 0, duckShare = 1;
  var winSources = [], winTimer = 0;
  var linesSinceVoice = 1, lastVoiceAt = 0, voiceTurn = 0;

  /* ---- Files ---- */
  // AAC for Safari and iPhone, Ogg Vorbis for browsers without it. The second one is also the retry.
  var probe = document.createElement('audio');
  var formats = probe.canPlayType('audio/mp4; codecs="mp4a.40.2"') ? ['m4a', 'ogg'] : ['ogg', 'm4a'];
  var decoder = null;

  function decode(context, data) {
    // The callback form also works in older Safari.
    return new Promise(function (resolve, reject) { context.decodeAudioData(data, resolve, reject); });
  }

  function load(name, context) {
    function attempt(n) {
      return fetch(base + name + '.' + formats[n])
        .then(function (response) {
          if (!response.ok) throw new Error(response.status);
          return response.arrayBuffer();
        })
        .then(function (data) { return decode(context, data); })
        .catch(function (error) {
          if (n + 1 < formats.length) return attempt(n + 1);
          throw error;
        });
    }
    return attempt(0);
  }

  // The game's sounds are decoded ahead, without needing a visitor gesture, so the first tap already sounds.
  function preload() {
    if (!enabled || !nearGame || !Offline) return;
    decoder = decoder || new Offline(1, 1, 44100);
    GAME_SOUNDS.forEach(function (name) {
      if (buffers[name] || pending[name]) return;
      pending[name] = load(name, decoder).then(
        function (buffer) { buffers[name] = buffer; delete pending[name]; },
        function () { delete pending[name]; }); // one bad file mutes only itself
    });
  }

  /* ---- Engine ---- */
  function ramp(node, value, seconds) {
    var gain = node.gain, now = ctx.currentTime, from = gain.value;
    gain.cancelScheduledValues(now);
    gain.setValueAtTime(from, now);
    gain.linearRampToValueAtTime(value, now + Math.max(seconds, 0.01));
  }

  function gainNode(value, to) {
    var node = ctx.createGain();
    node.gain.value = value;
    node.connect(to);
    return node;
  }

  function engine() {
    if (ctx || !Context) return ctx;
    // Like the game: respect the silent switch and never stop the visitor's own music (Safari 16.4+).
    try { if (navigator.audioSession) navigator.audioSession.type = 'ambient'; } catch (e) { /* default */ }
    ctx = new Context();
    musicLevel = gainNode(0, ctx.destination);
    duckLevel = gainNode(1, musicLevel);
    soundLevel = gainNode(SOUND_VOLUME, ctx.destination);
    ctx.onstatechange = startMusic;
    return ctx;
  }

  function startMusic() {
    if (!enabled || music || ctx.state !== 'running') return;
    if (!musicLoading) {
      musicLoading = load('music_menu', ctx);
      musicLoading.catch(function () { musicLoading = null; });
    }
    musicLoading.then(function (buffer) {
      if (!enabled || music) return;
      music = ctx.createBufferSource();
      music.buffer = buffer;
      music.loop = true;
      music.loopEnd = Math.min(MUSIC_SECONDS, buffer.duration);
      music.connect(duckLevel);
      music.start();
      ramp(musicLevel, MUSIC_VOLUME, entrance);
    }, function () {});
  }

  /* Starts or wakes the audio. Browsers only allow it from a real gesture, so it is safe to call again and again. */
  function wake() {
    if (!enabled || document.hidden || !engine()) return;
    if (ctx.state !== 'running') {
      var resumed = ctx.resume();
      if (resumed) resumed.then(startMusic, function () {});
      // Older iPhones unlock only when something is played inside the gesture.
      var silent = ctx.createBufferSource();
      silent.buffer = ctx.createBuffer(1, 1, 22050);
      silent.connect(ctx.destination);
      silent.start();
    }
    startMusic();
  }

  /* ---- Music under voices and the win ---- */
  function duck(share, seconds, back) {
    if (!ctx) return;
    var until = Date.now() + seconds * 1000;
    // A deeper dip that lasts longer already covers this one.
    if (duckUntil >= until && duckShare <= share) return;
    duckUntil = until;
    duckShare = share;
    ramp(duckLevel, share, 0.12);
    clearTimeout(duckTimer);
    duckTimer = setTimeout(function () { unduck(back); }, seconds * 1000);
  }

  function unduck(seconds) {
    clearTimeout(duckTimer);
    duckUntil = 0;
    duckShare = 1;
    if (ctx) ramp(duckLevel, 1, seconds);
  }

  /* ---- Effects ---- */
  function play(name) {
    var buffer = buffers[name];
    if (!enabled || document.hidden || !ctx || !buffer) return null;
    var source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(soundLevel);
    source.start();
    return source;
  }

  function voice(name) {
    if (play(name)) duck(VOICE_DUCK, buffers[name].duration, 0.5);
  }

  function lineComplete() {
    play('line_complete');
    linesSinceVoice++;
    var now = Date.now();
    if (linesSinceVoice < LINES_PER_VOICE || now - lastVoiceAt < VOICE_COOLDOWN) return;
    linesSinceVoice = 0;
    lastVoiceAt = now;
    voice(PRAISE[voiceTurn++ % PRAISE.length]);
  }

  function win() {
    if (!enabled || !ctx) return;
    stopWin();
    duck(WIN_DUCK, WIN_TIME, 1);
    winSources = [play('win_jingle_big'), play('win_celebration')];
    // As in the app, the word of praise follows the celebration by a moment.
    winTimer = setTimeout(function () { winSources.push(play('voice_you_did_it')); }, WIN_VOICE_DELAY);
    lastVoiceAt = Date.now();
  }

  function stopWin() {
    clearTimeout(winTimer);
    winSources.forEach(function (source) { if (source) source.stop(); });
    if (winSources.length) unduck(TOGGLE_FADE);
    winSources = [];
  }

  /* ---- The button ---- */
  function paint() {
    buttons.forEach(function (button) { button.setAttribute('aria-pressed', String(enabled)); });
  }

  function setEnabled(on) {
    enabled = on;
    paint();
    clearTimeout(suspendTimer);
    if (on) {
      entrance = TOGGLE_FADE;
      preload();
      if (!engine()) return;
      soundLevel.gain.cancelScheduledValues(ctx.currentTime);
      soundLevel.gain.setValueAtTime(SOUND_VOLUME, ctx.currentTime);
      wake();
      if (music) ramp(musicLevel, MUSIC_VOLUME, TOGGLE_FADE);
    } else if (ctx) {
      stopWin();
      soundLevel.gain.cancelScheduledValues(ctx.currentTime);
      soundLevel.gain.setValueAtTime(0, ctx.currentTime);
      ramp(musicLevel, 0, TOGGLE_FADE);
      suspendTimer = setTimeout(function () { ctx.suspend(); }, TOGGLE_FADE * 1000 + 50);
    }
  }

  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      setEnabled(!enabled);
      store(enabled);
    });
  });
  paint();

  // The first interaction anywhere starts the sound. A scroll or wheel alone is not enough for most browsers, and a
  // finger only counts when it lifts, so every kind is listened to for as long as the page lives (this also wakes the
  // sound again after a phone call or another interruption).
  ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'click', 'keydown', 'wheel', 'scroll'].forEach(function (type) {
    window.addEventListener(type, function (e) {
      // The sound button speaks for itself: pressing it while "on" must mute, not start the music first.
      var target = e.target;
      if (target && target.closest && target.closest('[data-sound-toggle]')) return;
      if (ctx && ctx.state === 'running' && music) return;
      wake();
    }, { capture: true, passive: true });
  });

  // A hidden tab is silent; it picks up where it was.
  document.addEventListener('visibilitychange', function () {
    if (!ctx) return;
    if (document.hidden) ctx.suspend();
    else if (enabled) wake();
  });

  // Coming back with the Back button: the choice may have changed on another page.
  window.addEventListener('pageshow', function (e) {
    var choice = stored();
    if (e.persisted && choice && (choice !== 'off') !== enabled) setEnabled(choice !== 'off');
  });

  // Section 02's game, a little before it scrolls into view.
  var game = document.querySelector('[data-game]');
  if (game && 'IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      if (!entries.some(function (entry) { return entry.isIntersecting; })) return;
      nearGame = true;
      observer.disconnect();
      preload();
    }, { rootMargin: '0px 0px 200px 0px' });
    observer.observe(game);
  } else if (game) {
    nearGame = true;
    preload();
  }

  window.BS_SOUND = { play: play, lineComplete: lineComplete, win: win, stopWin: stopWin };
})();

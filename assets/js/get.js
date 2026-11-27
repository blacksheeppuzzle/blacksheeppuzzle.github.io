// /get: send each device to the right place. Runs in <head>, before anything is painted.
(function () {
  var config = window.BS_CONFIG;
  var ua = navigator.userAgent;
  var isIOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var isAndroid = /Android/i.test(ua);
  var first = (navigator.languages && navigator.languages[0]) || navigator.language || '';
  var lang = /^tr\b/i.test(first) ? 'tr' : 'en';

  if (isIOS) location.replace(config.APP_STORE_URL);
  else if (isAndroid && config.ANDROID_LIVE) location.replace(config.PLAY_URL);
  else if (!isAndroid) location.replace('../' + lang + '/#download');

  // What is on screen while (or instead of) redirecting.
  document.addEventListener('DOMContentLoaded', function () {
    var words = JSON.parse(document.getElementById('get-words').textContent)[lang];
    var live = config.ANDROID_LIVE;
    document.documentElement.lang = lang;
    document.title = words.get_title;
    function set(selector, text) {
      var el = document.querySelector(selector);
      if (el) el.textContent = text;
    }
    set('[data-t="get_title"]', isAndroid ? words[live ? 'get_android_live_title' : 'get_android_title'] : words.get_title);
    set('[data-t="get_redirect"]', isAndroid ? words[live ? 'get_android_live_body' : 'get_android_body'] : words.get_redirect);
    set('[data-t="get_home"]', words.get_home);
    set('.store-apple small', words.apple_small);
    set('.store-play small', words.play_small);
    set('.store-play .soon', words.play_soon);
    var apple = document.querySelector('.store-apple');
    var play = document.querySelector('.store-play');
    var sheep = document.querySelector('[data-alt="modal_sheep"]');
    if (apple) apple.setAttribute('aria-label', words.apple_aria);
    if (play) {
      play.setAttribute('aria-label', words[live ? 'play_aria_live' : 'play_aria_soon']);
      play.setAttribute('data-live-label', words.play_aria_live);
    }
    if (sheep) sheep.alt = words.modal_sheep;
    var home = document.querySelector('.get-home');
    if (home) home.href = '../' + lang + '/';
  });
})();

// Shows Inkfall's live worldwide kill total; the box stays hidden until the first number arrives.
(function () {
  var URL = 'https://inkfall-e62a5-default-rtdb.firebaseio.com/stats/zombieKills.json', EVERY = 10000;
  var boxes = document.querySelectorAll('[data-kills]');
  if (!boxes.length || !window.fetch) return;
  var format = new Intl.NumberFormat(document.documentElement.lang), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var shown = 0, from = 0, to = 0, start = 0, ticking = false, timer = 0;

  function draw(value) {
    shown = value;
    boxes.forEach(function (box) { box.querySelector('b').textContent = format.format(value); box.hidden = false; });
  }
  // Counts up to the newest total over one refresh, so the number keeps moving between two reads.
  function tick(now) {
    var part = Math.min(1, (now - start) / EVERY);
    draw(Math.round(from + (to - from) * part));
    ticking = part < 1;
    if (ticking) requestAnimationFrame(tick);
  }
  function load() {
    clearTimeout(timer);
    if (document.hidden) return;
    fetch(URL, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (total) {
      if (typeof total !== 'number' || total <= 0) return;
      if (!shown || still || total < shown) { from = to = total; return draw(total); }
      from = shown; to = total; start = performance.now();
      if (!ticking) { ticking = true; requestAnimationFrame(tick); }
    }).catch(function () {}).then(function () { clearTimeout(timer); timer = setTimeout(load, EVERY); });
  }
  document.addEventListener('visibilitychange', load);
  load();
})();

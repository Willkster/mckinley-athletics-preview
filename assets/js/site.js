(function () {
  // Phone menu
  var top = document.querySelector('.top'), btn = document.querySelector('.menu');
  if (top && btn) {
    btn.addEventListener('click', function () {
      var open = top.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && top.classList.contains('open')) { top.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
    });
  }

  // Games: the page is rebuilt on every save, but a game can pass between saves.
  // Hide anything dated before today in Hawaii (UTC minus 10, no daylight saving).
  var today = new Date(Date.now() - 10 * 3600e3).toISOString().slice(0, 10);
  document.querySelectorAll('[data-upcoming]').forEach(function (list) {
    var limit = parseInt(list.getAttribute('data-limit') || '0', 10), shown = 0;
    list.querySelectorAll('[data-date]').forEach(function (el) {
      var keep = el.getAttribute('data-date') >= today && (!limit || shown < limit);
      el.hidden = !keep;
      if (keep) shown++;
    });
    var empty = list.nextElementSibling;
    if (empty && empty.classList.contains('empty')) empty.hidden = shown > 0;
    if (!shown) list.hidden = true;
  });

  // Reveal on scroll, once
  var els = document.querySelectorAll('.rv');
  if (!('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('vis'); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  els.forEach(function (el) { io.observe(el); });
})();

/* BharatBazaro shop pages. The pages work without this file; it only helps with counting and the price chart. */
(function () {
  'use strict';

  // Visitors who came from a Google ad get their own sub-tag (bb-gads-...), so their orders can be told apart.
  // Only the sub-tag changes: never the tag, the product or the host.
  if (/[?&](gclid|gbraid|wbraid)=/.test(location.search)) {
    var ads = function (s) { return s.replace(/^bb-(?!gads-)/, 'bb-gads-'); };
    document.querySelectorAll('a[href^="https://www.amazon.in/"]').forEach(function (a) {
      a.href = a.href.replace(/([?&]ascsubtag=)([\w-]+)/, function (m, key, value) { return key + ads(value); });
    });
    document.querySelectorAll('input[name="ascsubtag"]').forEach(function (i) { i.value = ads(i.value); });
  }

  // Send a search through a normal link, so that it is counted like every other click to Amazon.
  document.querySelectorAll('form[data-amazon]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var a = document.createElement('a');
      a.href = form.action + '?' + new URLSearchParams(new FormData(form)).toString();
      a.target = '_blank';
      a.rel = 'sponsored nofollow noopener';
      document.body.appendChild(a);
      a.click();
      a.remove();
    });
  });

  // The price chart is heavy, so it loads only when somebody opens it.
  document.querySelectorAll('details[data-history]').forEach(function (box) {
    box.addEventListener('toggle', function () {
      if (!box.open || box.dataset.loaded) return;
      box.dataset.loaded = '1';
      var css = document.createElement('link');
      css.rel = 'stylesheet';
      css.href = '/price-chart.css';
      var js = document.createElement('script');
      js.src = '/price_chart_widget.js';
      document.head.append(css, js);
    });
  });
})();

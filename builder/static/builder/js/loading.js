(function () {
  'use strict';

  var PHRASES = [
    'Analizando componentes disponibles',
    'Consultando stock en tiempo real',
    'Optimizando compatibilidad',
    'Calculando presupuesto',
    'Tu PC se está armando',
    'Comparando precios',
    'En breve te damos una recomendación',
    'Revisando disponibilidad',
    'Ajustando detalles finales',
    'Preparando tu build personalizada',
  ];

  var INTERVAL_MIN = 2000;
  var INTERVAL_MAX = 4000;

  var phraseInterval = null;
  var dotsInterval = null;
  var currentIndex = 0;
  var dotCount = 0;

  function showLoading() {
    var overlay = document.getElementById('loading-overlay');
    if (overlay) overlay.classList.add('active');
    document.body.classList.add('body-loading');
    var form = document.getElementById('build-form');
    if (form) form.classList.add('form-skeleton');
  }

  function hideLoading() {
    var overlay = document.getElementById('loading-overlay');
    if (overlay) overlay.classList.remove('active');
    document.body.classList.remove('body-loading');
    var form = document.getElementById('build-form');
    if (form) form.classList.remove('form-skeleton');
  }

  function displayPhrase(index) {
    var el = document.getElementById('loading-phrase');
    if (el) el.textContent = PHRASES[index];
  }

  function startPhraseCycle() {
    var el = document.getElementById('loading-phrase');
    if (!el) return;

    currentIndex = Math.floor(Math.random() * PHRASES.length);
    displayPhrase(currentIndex);

    phraseInterval = setInterval(function () {
      el.classList.add('fading');
      setTimeout(function () {
        currentIndex = (currentIndex + 1) % PHRASES.length;
        displayPhrase(currentIndex);
        el.classList.remove('fading');
      }, 350);
    }, randomInterval());
  }

  function startDotCycle() {
    var el = document.getElementById('loading-dots');
    if (!el) return;
    dotCount = 0;
    el.textContent = '.';

    dotsInterval = setInterval(function () {
      dotCount = (dotCount + 1) % 4;
      el.textContent = dotCount === 0 ? '' : new Array(dotCount + 1).join('.');
    }, 500);
  }

  function randomInterval() {
    return INTERVAL_MIN + Math.random() * (INTERVAL_MAX - INTERVAL_MIN);
  }

  function stopCycles() {
    if (phraseInterval) { clearInterval(phraseInterval); phraseInterval = null; }
    if (dotsInterval) { clearInterval(dotsInterval); dotsInterval = null; }
  }

  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (form.id !== 'build-form' && form.id !== 'refine-form') return;

    e.preventDefault();

    var submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;

    showLoading();
    startPhraseCycle();
    startDotCycle();

    fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
      .then(function (res) {
        if (!res.ok) throw new Error('Server error: ' + res.status);
        return res.text();
      })
      .then(function (html) {
        var parser = new DOMParser();
        var doc = parser.parseFromString(html, 'text/html');
        document.body.innerHTML = doc.body.innerHTML;
        document.title = doc.title;
        stopCycles();
        hideLoading();
      })
      .catch(function (err) {
        console.error('Loading error:', err);
        stopCycles();
        hideLoading();
        if (submitBtn) submitBtn.disabled = false;
        alert('Ocurrió un error al procesar tu solicitud. Por favor intentá de nuevo.');
      });
  });
})();

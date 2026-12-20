/* Premium Motion — 3D tilt, staggered reveal, magnetic buttons, jiggle. */
(function () {
  'use strict';

  var reduced = false;
  try { reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}

  function ready(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }

  /* Staggered reveal: mark grids of cards */
  function revealCards() {
    if (reduced) return;
    var selectors = '.product-card, .category-card, .kpi-card, .recon-card, .atelier-pillar, .hero-tile, .filter-card, .empty-state';
    var nodes = document.querySelectorAll(selectors);
    nodes.forEach(function (el, i) {
      if (el.classList.contains('card-reveal')) return;
      el.classList.add('card-reveal');
      el.style.animationDelay = (Math.min(i, 12) * 55 + 40) + 'ms';
    });
  }

  /* 3D tilt on hover for .tilt elements */
  function initTilt() {
    if (reduced) return;
    var nodes = document.querySelectorAll('.tilt');
    nodes.forEach(function (el) {
      var rect, cx, cy;
      function onMove(e) {
        rect = el.getBoundingClientRect();
        cx = rect.left + rect.width / 2;
        cy = rect.top + rect.height / 2;
        var dx = (e.clientX - cx) / (rect.width / 2);
        var dy = (e.clientY - cy) / (rect.height / 2);
        var rx = (-dy * 6).toFixed(2);
        var ry = (dx * 8).toFixed(2);
        el.style.transform = 'perspective(1200px) rotateX(' + rx + 'deg) rotateY(' + ry + 'deg) translateY(-6px) scale(1.012)';
      }
      function onLeave() {
        el.style.transform = '';
      }
      el.addEventListener('mousemove', onMove);
      el.addEventListener('mouseleave', onLeave);
    });
  }

  /* Magnetic buttons: subtle pull toward cursor */
  function initMagnetic() {
    if (reduced) return;
    var btns = document.querySelectorAll('.btn-primary, .btn-accent, .btn-icon');
    btns.forEach(function (btn) {
      btn.addEventListener('mousemove', function (e) {
        var r = btn.getBoundingClientRect();
        var x = e.clientX - (r.left + r.width / 2);
        var y = e.clientY - (r.top + r.height / 2);
        btn.style.transform = 'translate(' + (x * 0.18).toFixed(1) + 'px, ' + (y * 0.18).toFixed(1) + 'px)';
      });
      btn.addEventListener('mouseleave', function () { btn.style.transform = ''; });
    });
  }

  /* Jiggle on add-to-cart / wishlist submit */
  function initJiggle() {
    document.addEventListener('submit', function (e) {
      var form = e.target;
      if (!form) return;
      var btn = form.querySelector('button[type="submit"]');
      if (btn && /cart_add|wishlist_toggle/i.test(form.action || '')) {
        btn.classList.remove('jiggle');
        void btn.offsetWidth;
        btn.classList.add('jiggle');
      }
    }, true);
  }

  /* Floating hero parallax on mouse */
  function initHeroParallax() {
    if (reduced) return;
    var visual = document.querySelector('.hero-visual');
    if (!visual) return;
    var tiles = visual.querySelectorAll('.hero-tile');
    visual.addEventListener('mousemove', function (e) {
      var r = visual.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width - 0.5;
      var y = (e.clientY - r.top) / r.height - 0.5;
      tiles.forEach(function (t, i) {
        var depth = (i + 1) * 4;
        t.style.transform = 'translate(' + (x * depth).toFixed(1) + 'px, ' + (y * depth).toFixed(1) + 'px)';
      });
    });
    visual.addEventListener('mouseleave', function () {
      tiles.forEach(function (t) { t.style.transform = ''; });
    });
  }

  /* Smooth scroll for in-page anchors */
  function initSmooth() {
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        var id = a.getAttribute('href');
        if (id.length < 2) return;
        var target = document.querySelector(id);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  ready(function () {
    revealCards();
    initTilt();
    initMagnetic();
    initJiggle();
    initHeroParallax();
    initSmooth();
  });
})();

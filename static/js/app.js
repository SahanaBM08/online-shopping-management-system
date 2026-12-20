/* ShopSphere 2.0 — shared interactions (vanilla JS) */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    injectCsrfTokens();
    initToasts();
    initConfirmModal();
    initSteppers();
    initPasswordToggles();
    initSubmitOnce();
    initAdminSidebar();
    initThemeToggle();
  });

  /* Add the CSRF token to every POST form on the page. */
  function injectCsrfTokens() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    var token = meta ? meta.getAttribute('content') : '';
    if (!token) return;
    document.querySelectorAll('form').forEach(function (form) {
      var method = (form.getAttribute('method') || 'get').toLowerCase();
      if (method !== 'post') return;
      if (!form.querySelector('input[name="csrf_token"]')) {
        var input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'csrf_token';
        input.value = token;
        form.appendChild(input);
      }
    });
  }

  /* Show flash messages as auto-hiding toasts. */
  function initToasts() {
    if (typeof bootstrap === 'undefined') return;
    document.querySelectorAll('.flash-toast').forEach(function (el) {
      var toast = new bootstrap.Toast(el, { delay: 4500, autohide: true });
      toast.show();
    });
  }

  /* Custom confirmation dialog for destructive actions. */
  function initConfirmModal() {
    var modalEl = document.getElementById('confirmModal');
    var confirmBtn = document.getElementById('confirmModalBtn');
    var messageEl = document.getElementById('confirmMessage');
    var pendingForm = null;
    if (!modalEl || !confirmBtn || !messageEl || typeof bootstrap === 'undefined') return;
    var modal = new bootstrap.Modal(modalEl);

    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        if (form.dataset.confirmed === '1') return;
        event.preventDefault();
        pendingForm = form;
        messageEl.textContent = form.dataset.confirm || 'Are you sure you want to continue?';
        modal.show();
      });
    });

    confirmBtn.addEventListener('click', function () {
      if (!pendingForm) return;
      pendingForm.dataset.confirmed = '1';
      modal.hide();
      pendingForm.submit();
    });

    modalEl.addEventListener('hidden.bs.modal', function () {
      pendingForm = null;
    });
  }

  /* Quantity +/- buttons (product detail page). */
  function initSteppers() {
    document.querySelectorAll('[data-qty]').forEach(function (group) {
      var input = group.querySelector('input[type="number"]');
      if (!input) return;
      group.querySelectorAll('button[data-step]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var step = parseInt(btn.dataset.step, 10);
          var min = parseInt(input.min || '1', 10);
          var max = parseInt(input.max || '999', 10);
          var value = parseInt(input.value || '1', 10) + step;
          if (isNaN(value) || value < min) value = min;
          if (value > max) value = max;
          input.value = value;
        });
      });
    });
  }

  /* Show/hide password buttons. */
  function initPasswordToggles() {
    document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var input = document.getElementById(btn.dataset.togglePassword);
        if (!input) return;
        var show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        btn.setAttribute('aria-pressed', show ? 'true' : 'false');
        var icon = btn.querySelector('i');
        if (icon) icon.className = show ? 'bi bi-eye-slash' : 'bi bi-eye';
      });
    });
  }

  /* Disable the submit button after submit to prevent double clicks. */
  function initSubmitOnce() {
    document.querySelectorAll('form[data-submit-once]').forEach(function (form) {
      form.addEventListener('submit', function () {
        var btn = form.querySelector('button[type="submit"]');
        if (!btn) return;
        var label = btn.dataset.loadingLabel || 'Please wait...';
        setTimeout(function () {
          btn.disabled = true;
          btn.classList.add('disabled');
          btn.innerHTML = '<span class="spinner-border spinner-border-sm" aria-hidden="true"></span> ' +
            (label === 'Please wait...' ? 'Please wait...' : label.replace(/[<>&]/g, ''));
        }, 20);
      });
    });
  }

  /* Dark/light theme toggle with a slime-mold (accumulating blobs) transition. */
  function initThemeToggle() {
    var btn = document.getElementById('themeToggle');
    if (!btn) return;
    syncThemeIcon();
    btn.addEventListener('click', function () {
      if (btn.dataset.busy === '1') return;
      btn.dataset.busy = '1';
      var toDark = document.documentElement.getAttribute('data-theme') !== 'dark';
      var rect = btn.getBoundingClientRect();
      var origin = { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
      runSlimeTransition(origin, toDark, function () {
        document.documentElement.setAttribute('data-theme', toDark ? 'dark' : 'light');
        try { localStorage.setItem('shopsphere-theme', toDark ? 'dark' : 'light'); } catch (e) {}
        syncThemeIcon();
        btn.dataset.busy = '0';
      });
    });

    function syncThemeIcon() {
      var icon = btn.querySelector('i');
      if (!icon) return;
      var dark = document.documentElement.getAttribute('data-theme') === 'dark';
      icon.className = dark ? 'bi bi-sun' : 'bi bi-moon-stars';
      btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
      btn.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
    }

    function runSlimeTransition(origin, toDark, done) {
      var canvas = document.createElement('canvas');
      canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:9999;pointer-events:none;';
      var dpr = window.devicePixelRatio || 1;
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      document.body.appendChild(canvas);
      var ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      var newBg = toDark ? '#0F172A' : '#F8FAFC';
      var particles = [];
      for (var i = 0; i < 150; i++) {
        var a = Math.random() * Math.PI * 2;
        var s = 1.5 + Math.random() * 5;
        particles.push({ x: origin.x, y: origin.y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, r: 3 + Math.random() * 6, life: 0 });
      }
      var childrenSpawned = false;
      var finished = false;
      function finish() { if (finished) return; finished = true; if (canvas.parentNode) canvas.remove(); if (typeof done === "function") done(); }
      var start = performance.now();
      var dur = 950;
      var switched = false;
      function frame(now) {
        var elapsed = now - start;
        var p = Math.min(1, elapsed / dur);
        // fade old trails slightly so blobs accumulate
        ctx.globalCompositeOperation = 'source-over';
        ctx.fillStyle = newBg;
        // paint blobs with low alpha to accumulate
        var alpha = p < 0.5 ? 0.18 : 0.28;
        ctx.globalAlpha = alpha;
        for (var i = 0; i < particles.length; i++) {
          var pt = particles[i];
          pt.x += pt.vx;
          pt.y += pt.vy;
          pt.vx *= 0.96;
          pt.vy *= 0.96;
          pt.r += 0.35;
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, pt.r, 0, Math.PI * 2);
          ctx.fill();
        }
        // spawn extra branches once for slime-mold feel
        if (!childrenSpawned && p > 0.25) {
          childrenSpawned = true;
          for (var j = 0; j < 80; j++) {
            var a2 = Math.random() * Math.PI * 2;
            var s2 = 0.5 + Math.random() * 3;
            particles.push({ x: origin.x, y: origin.y, vx: Math.cos(a2) * s2, vy: Math.sin(a2) * s2, r: 2 + Math.random() * 4, life: 0 });
          }
        }
        ctx.globalAlpha = 1;
        if (!switched && p >= 0.42) {
          switched = true;
          if (typeof done === 'function') { /* theme switch handled by caller after canvas */ }
        }
        if (p < 1) {
          requestAnimationFrame(frame);
        } else {
          finish();
        }
      }
      // switch theme at 42% progress
      var switchTimer = setTimeout(function () {
        document.documentElement.setAttribute('data-theme', toDark ? 'dark' : 'light');
      }, Math.round(dur * 0.42));
      requestAnimationFrame(frame);
      // safety cleanup
      setTimeout(finish, dur + 200);
    }
  }

  /* Admin sidebar toggle (mobile). */
  function initAdminSidebar() {
    var openBtn = document.getElementById('adminMenuBtn');
    var backdrop = document.getElementById('adminBackdrop');
    if (!openBtn) return;
    openBtn.addEventListener('click', function () {
      document.body.classList.toggle('sidebar-open');
      openBtn.setAttribute('aria-expanded', document.body.classList.contains('sidebar-open') ? 'true' : 'false');
    });
    if (backdrop) {
      backdrop.addEventListener('click', function () {
        document.body.classList.remove('sidebar-open');
        openBtn.setAttribute('aria-expanded', 'false');
      });
    }
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        document.body.classList.remove('sidebar-open');
        openBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }
})();

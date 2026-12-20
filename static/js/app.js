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
    initInlineValidation();
    initPasswordStrength();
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

  /* Dark/light theme toggle with a Venom-style crawl transition.
     The new theme spreads from the toggle like a symbiote acquiring the page. */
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
      runVenomTransition(origin, toDark, function () {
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

    function runVenomTransition(origin, toDark, done) {
      // Respect reduced-motion: instant swap, no animation.
      var reduce = false;
      try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
      if (reduce) {
        if (typeof done === 'function') done();
        return;
      }
      var canvas = document.createElement('canvas');
      canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:9999;pointer-events:none;';
      var dpr = window.devicePixelRatio || 1;
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      document.body.appendChild(canvas);
      var ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      var W = window.innerWidth, H = window.innerHeight;
      var newBg = toDark ? '#0F172A' : '#F8FAFC';
      var tendrilColour = toDark ? 'rgba(15,23,42,0.9)' : 'rgba(248,250,252,0.9)';
      // max radius to cover the whole viewport from origin
      var corners = [
        { x: 0, y: 0 }, { x: W, y: 0 }, { x: 0, y: H }, { x: W, y: H }
      ];
      var maxR = 0;
      for (var c = 0; c < corners.length; c++) {
        var dx = corners[c].x - origin.x, dy = corners[c].y - origin.y;
        var d = Math.sqrt(dx * dx + dy * dy);
        if (d > maxR) maxR = d;
      }
      maxR += 60;

      // tendril particles that creep outward
      var tendrils = [];
      for (var i = 0; i < 60; i++) {
        var a = (i / 60) * Math.PI * 2 + (Math.random() - 0.5) * 0.4;
        tendrils.push({
          x: origin.x, y: origin.y,
          vx: Math.cos(a) * (2 + Math.random() * 3),
          vy: Math.sin(a) * (2 + Math.random() * 3),
          life: 0, maxLife: 0.5 + Math.random() * 0.4,
          branch: Math.random() < 0.35
        });
      }

      var finished = false;
      function finish() { if (finished) return; finished = true; if (canvas.parentNode) canvas.remove(); if (typeof done === 'function') done(); }
      var start = performance.now();
      var dur = 1050;
      var switchAt = 0.28;
      var switched = false;
      function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

      function frame(now) {
        var elapsed = now - start;
        var p = Math.min(1, elapsed / dur);
        var eased = easeOutCubic(p);
        var r = maxR * eased;
        ctx.clearRect(0, 0, W, H);

        // creeping main blob with noisy organic edge (Venom-like tendrils)
        ctx.save();
        ctx.beginPath();
        var segs = 96;
        for (var i = 0; i <= segs; i++) {
          var ang = (i / segs) * Math.PI * 2;
          var noise = 1
            + 0.16 * Math.sin(ang * 6 + p * 8)
            + 0.10 * Math.sin(ang * 13 - p * 5)
            + 0.06 * Math.sin(ang * 23 + p * 11);
          // tendrils: occasional spikes
          if (Math.sin(ang * 7 + p * 3) > 0.82) noise += 0.22;
          var rr = r * noise;
          var x = origin.x + Math.cos(ang) * rr;
          var y = origin.y + Math.sin(ang) * rr;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.closePath();
        ctx.fillStyle = newBg;
        ctx.fill();
        ctx.restore();

        // creeping tendrils that shoot ahead of the front
        for (var t = 0; t < tendrils.length; t++) {
          var tn = tendrils[t];
          if (tn.life >= tn.maxLife) continue;
          tn.life += 0.016 / dur * 60 * 0.6; // normalise roughly
          // advance
          tn.x += tn.vx;
          tn.y += tn.vy;
          tn.vx *= 0.985;
          tn.vy *= 0.985;
          var a = Math.atan2(tn.y - origin.y, tn.x - origin.x);
          // draw tendril segment
          ctx.strokeStyle = tendrilColour;
          ctx.lineWidth = tn.branch ? 1.2 : 2.2;
          ctx.globalAlpha = 0.55 * (1 - tn.life / tn.maxLife);
          ctx.beginPath();
          ctx.moveTo(origin.x, origin.y);
          // curve toward tip
          var mx = origin.x + (tn.x - origin.x) * 0.4;
          var my = origin.y + (tn.y - origin.y) * 0.4;
          ctx.quadraticCurveTo(mx + Math.cos(a + 1.2) * 18, my + Math.sin(a + 1.2) * 18, tn.x, tn.y);
          ctx.stroke();
          // tip blob
          ctx.globalAlpha = 0.8 * (1 - tn.life / tn.maxLife);
          ctx.fillStyle = newBg;
          ctx.beginPath();
          ctx.arc(tn.x, tn.y, tn.branch ? 3 : 5, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;

        if (!switched && p >= switchAt) {
          switched = true;
          document.documentElement.setAttribute('data-theme', toDark ? 'dark' : 'light');
        }
        if (p < 1) {
          requestAnimationFrame(frame);
        } else {
          finish();
        }
      }
      requestAnimationFrame(frame);
      setTimeout(finish, dur + 250);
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
  /* Inline validation for forms marked data-validate. */
  function initInlineValidation() {
    document.querySelectorAll('form[data-validate]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        var ok = true;
        form.querySelectorAll('input[required], select[required], textarea[required]').forEach(function (field) {
          var valid = true;
          if (field.type === 'email') {
            valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(field.value.trim());
          } else if (field.type === 'tel' || field.inputMode === 'numeric') {
            valid = field.value.trim() === '' || /^[0-9]{10}$/.test(field.value.trim());
          } else {
            valid = field.value.trim() !== '';
          }
          if (field.minLength && field.value.length > 0 && field.value.length < field.minLength) valid = false;
          if (!valid) {
            ok = false;
            field.classList.add('is-invalid');
            if (!field.nextElementSibling || !field.nextElementSibling.classList || !field.nextElementSibling.classList.contains('invalid-feedback')) {
              var fb = document.createElement('div');
              fb.className = 'invalid-feedback';
              fb.textContent = 'Please check this field.';
              field.parentNode.insertBefore(fb, field.nextSibling);
            }
          } else {
            field.classList.remove('is-invalid');
          }
        });
        if (!ok) event.preventDefault();
      });
      form.querySelectorAll('input, select, textarea').forEach(function (field) {
        field.addEventListener('input', function () { field.classList.remove('is-invalid'); });
      });
    });
  }

  /* Live password strength meter for inputs marked data-password-strength. */
  function initPasswordStrength() {
    document.querySelectorAll('input[data-password-strength]').forEach(function (input) {
      var meter = input.parentNode.querySelector('.password-strength');
      if (!meter) {
        meter = document.createElement('div');
        meter.className = 'form-text password-strength';
        meter.setAttribute('aria-live', 'polite');
        input.parentNode.appendChild(meter);
      }
      function score(pw) {
        var s = 0;
        if (pw.length >= 6) s++;
        if (pw.length >= 10) s++;
        if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) s++;
        if (/[0-9]/.test(pw)) s++;
        if (/[^A-Za-z0-9]/.test(pw)) s++;
        return s;
      }
      function label(s) {
        if (s <= 1) return 'Weak';
        if (s <= 3) return 'Fair';
        return 'Strong';
      }
      input.addEventListener('input', function () {
        var pw = input.value;
        if (!pw) { meter.textContent = ''; meter.className = 'form-text password-strength'; return; }
        var s = score(pw);
        meter.textContent = 'Password strength: ' + label(s);
        meter.className = 'form-text password-strength ' + (s <= 1 ? 'text-danger' : s <= 3 ? 'text-warning' : 'text-success');
      });
    });
  }

})();

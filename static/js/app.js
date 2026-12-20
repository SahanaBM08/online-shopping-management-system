/* SanaCart 2.0 — shared interactions (vanilla JS) */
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

  /* Dark/light theme toggle with a subtle radial iris wipe synced to our palette. */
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
      runThemeTransition(origin, toDark, function () {
        document.documentElement.setAttribute('data-theme', toDark ? 'dark' : 'light');
        try { localStorage.setItem('sanacart-theme', toDark ? 'dark' : 'light'); } catch (e) {}
        if (typeof window.updateChartTheme === 'function') window.updateChartTheme();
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

    function runThemeTransition(origin, toDark, done) {
      var reduce = false;
      try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
      if (reduce) {
        if (typeof done === 'function') done();
        return;
      }
      var maxR = Math.hypot(
        Math.max(origin.x, window.innerWidth - origin.x),
        Math.max(origin.y, window.innerHeight - origin.y)
      ) + 32;
      var veil = document.createElement('div');
      veil.style.cssText =
        'position:fixed;inset:0;z-index:9999;pointer-events:none;' +
        'background:' + (toDark ? '#131416' : '#F4F1EC') + ';' +
        'clip-path:circle(0px at ' + origin.x + 'px ' + origin.y + 'px);' +
        'opacity:0.92;' +
        'transition:clip-path 420ms cubic-bezier(0.22,1,0.36,1),opacity 220ms cubic-bezier(0.22,1,0.36,1);';
      document.body.appendChild(veil);
      void veil.offsetWidth;
      veil.style.clipPath = 'circle(' + Math.ceil(maxR) + 'px at ' + origin.x + 'px ' + origin.y + 'px)';
      setTimeout(function () {
        document.documentElement.setAttribute('data-theme', toDark ? 'dark' : 'light');
        try { localStorage.setItem('sanacart-theme', toDark ? 'dark' : 'light'); } catch (e) {}
        if (typeof window.updateChartTheme === 'function') window.updateChartTheme();
        syncThemeIcon();
        veil.style.opacity = '0';
        setTimeout(function () {
          if (veil.parentNode) veil.remove();
          btn.dataset.busy = '0';
        }, 220);
      }, 280);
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

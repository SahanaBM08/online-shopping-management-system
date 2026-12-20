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

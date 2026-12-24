/* «Шунгит» — ванильный JS: sticky-шапка, мобильное меню <dialog>,
   открытие FAQ по якорю и клиентская валидация форм.
   Отправка форм НЕ подключена: на валидных данных показывается честное
   уведомление, данные никуда не отправляются (демо-режим). */
(function () {
  'use strict';

  /* ---------------------- Шапка: тень после скролла --------------------- */
  var header = document.getElementById('site-header');
  if (header) {
    var onScroll = function () {
      if (window.scrollY > 8) header.classList.add('is-scrolled');
      else header.classList.remove('is-scrolled');
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ----------------------- Мобильное меню <dialog> ---------------------- */
  /* v1.3: тот же .menu-toggle (бургер) переносится в .nav-drawer__bar при открытии,
     морфится в крестик по aria-expanded="true", закрывает меню и возвращается в шапку. */
  var toggle = document.querySelector('.menu-toggle');
  var drawer = document.getElementById('mobile-menu');
  if (toggle && drawer && typeof drawer.showModal === 'function') {
    var actions = toggle.parentElement;                 // .site-header__actions
    var bar = drawer.querySelector('.nav-drawer__bar');
    var setOpen = function (open) {
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
    };
    var closeDrawer = function () { if (drawer.open) drawer.close(); };
    var openDrawer = function () {
      setOpen(true);
      drawer.showModal();
      if (bar) bar.appendChild(toggle);                 // тот же DOM-узел → top layer
      toggle.focus();
      document.documentElement.style.overflow = 'hidden';
    };
    toggle.addEventListener('click', function () { drawer.open ? closeDrawer() : openDrawer(); });
    drawer.addEventListener('click', function (e) { if (e.target === drawer) closeDrawer(); });
    drawer.querySelectorAll('a').forEach(function (a) { a.addEventListener('click', closeDrawer); });
    drawer.addEventListener('close', function () {
      if (actions) actions.appendChild(toggle);         // вернуть в шапку до focus()
      setOpen(false);
      document.documentElement.style.overflow = '';
      toggle.focus();
    });
    var desktop = window.matchMedia('(min-width: 1200px)');
    var onDesktop = function (e) { if (e.matches) closeDrawer(); };
    if (desktop.addEventListener) desktop.addEventListener('change', onDesktop);
    else if (desktop.addListener) desktop.addListener(onDesktop);
  }

  /* ------------------------ FAQ: открыть по якорю ---------------------- */
  function openFaqByHash() {
    if (!location.hash) return;
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (err) { return; }
    var el = document.getElementById(id);
    if (el && el.tagName && el.tagName.toLowerCase() === 'details') {
      el.open = true;
    }
  }
  window.addEventListener('hashchange', openFaqByHash);
  openFaqByHash();

  /* --------------------- Формы: клиентская валидация -------------------- */
  var MESSAGES = {
    required: 'Заполните это поле',
    phone: 'Проверьте номер телефона',
    email: 'Проверьте адрес электронной почты',
    product: 'Выберите категорию',
    region: 'Укажите регион доставки',
    volume: 'Укажите примерное количество или объём',
    consent: 'Заполните это поле'
  };

  function digitsOnly(v) { return (v || '').replace(/[^\d]/g, ''); }
  function validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v); }

  function fieldError(control) {
    var name = control.getAttribute('name');
    var value = (control.value || '').trim();
    var required = control.hasAttribute('required');
    if (required && (control.type === 'checkbox' ? !control.checked : !value)) {
      return MESSAGES[name] || MESSAGES.required;
    }
    if (value) {
      if (name === 'phone') {
        var d = digitsOnly(value);
        if (d.length < 10 || d.length > 15) return MESSAGES.phone;
      }
      if (name === 'email' && !validEmail(value)) return MESSAGES.email;
    }
    return '';
  }

  function setError(form, control, message) {
    var name = control.getAttribute('name');
    var prefix = form.getAttribute('data-form-prefix') || 'lead';
    var errEl = document.getElementById(prefix + '-' + name + '-error');
    var wrap = control.closest('.field');
    if (message) {
      control.setAttribute('aria-invalid', 'true');
      if (wrap) wrap.classList.add('field--error');
      if (errEl) {
        var textEl = errEl.querySelector('.field__error-text');
        if (textEl) textEl.textContent = message;
        errEl.hidden = false;
      }
    } else {
      control.removeAttribute('aria-invalid');
      if (wrap) wrap.classList.remove('field--error');
      if (errEl) errEl.hidden = true;
    }
  }

  function labelFor(form, control) {
    // Для согласия полный юридический текст в сводке ошибок раздувает её на несколько строк;
    // используем короткое понятное имя (сам label и текст на странице не меняются).
    if (control.type === 'checkbox') return 'Согласие на обработку персональных данных';
    var id = control.id;
    var label = form.querySelector('label[for="' + id + '"]');
    var text = label ? label.textContent : (control.getAttribute('name') || '');
    return text.replace('*', '').trim();
  }

  document.querySelectorAll('form.form').forEach(function (form) {
    var prefix = form.getAttribute('data-form-prefix') || 'lead';
    var controls = Array.prototype.slice.call(
      form.querySelectorAll('input:not([type="hidden"]), select, textarea')
    );
    var focusWithoutScroll = function (control) {
      try { control.focus({ preventScroll: true }); } catch (err) { control.focus(); }
    };
    var bringIntoView = function (control) {
      // SHOULD-FIX v3: фокус + центрирование поля, чтобы label/ошибка были ниже sticky-шапки.
      focusWithoutScroll(control);
      if (typeof control.scrollIntoView === 'function') {
        try { control.scrollIntoView({ block: 'center', behavior: 'instant' }); }
        catch (err) { control.scrollIntoView({ block: 'center' }); }
      }
    };
    var summary = form.querySelector('.form__errors');
    var summaryList = form.querySelector('.form__errors-list');
    var result = form.querySelector('.form__result');
    var started = false;

    controls.forEach(function (control) {
      var name = control.getAttribute('name');
      if (!name) return;
      // очистка ошибки при исправлении
      control.addEventListener('input', function () {
        if (!started) return;
        if (control.getAttribute('aria-invalid') === 'true') {
          var msg = fieldError(control);
          if (!msg) setError(form, control, '');
        }
      });
      control.addEventListener('change', function () {
        if (!started) return;
        var msg = fieldError(control);
        if (!msg) setError(form, control, '');
      });
      control.addEventListener('blur', function () {
        if (control.type === 'checkbox') return;
        if (control.value === '') return; // не ругаемся до ввода/отправки
        started = true;
        var msg = fieldError(control);
        if (msg) setError(form, control, msg);
        else if (control.getAttribute('aria-invalid') === 'true') setError(form, control, '');
      });
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      started = true;
      var problems = [];
      controls.forEach(function (control) {
        if (!control.getAttribute('name')) return;
        var msg = fieldError(control);
        setError(form, control, msg);
        if (msg) problems.push({ control: control, message: msg });
      });
      if (problems.length) {
        if (result) { result.hidden = true; result.textContent = ''; }
        if (summary && summaryList) {
          summaryList.innerHTML = '';
          problems.forEach(function (p) {
            var li = document.createElement('li');
            var a = document.createElement('a');
            a.href = '#' + p.control.id;
            a.textContent = labelFor(form, p.control) + ': ' + p.message;
            a.addEventListener('click', function (ev) {
              ev.preventDefault();
              bringIntoView(p.control);
            });
            li.appendChild(a);
            summaryList.appendChild(li);
          });
          summary.hidden = false;
        }
        var first = problems[0].control;
        if (summary) {
          // SHOULD-FIX v3 (ревью 3): при пустом submit скроллим к началу сводки ошибок,
          // чтобы она не уезжала под sticky-шапку; фокус остаётся на первом невалидном поле.
          try { summary.scrollIntoView({ block: 'start', behavior: 'instant' }); }
          catch (err) { summary.scrollIntoView({ block: 'start' }); }
          focusWithoutScroll(first);
        } else {
          bringIntoView(first);
        }
        return;
      }
      if (summary) summary.hidden = true;
      // Отправка не подключена: честно сообщаем, форма и значения остаются.
      if (result) {
        result.textContent = 'Отправка формы пока не подключена: данные не ушли на сервер. Позвоните по телефону +7 (921) 326-26-53 или напишите в Telegram либо WhatsApp.';
        result.hidden = false;
        result.focus();
      }
    });
  });
})();

/* v3 site 3_0 — progressive reveal (page-patterns.md §3.8): контент видим по умолчанию,
   скрытие включает только JS после проверки IntersectionObserver и reduced-motion. */
(function () {
  if (!('IntersectionObserver' in window)) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var root = document.documentElement;
  root.classList.add('js-reveal');
  var els = document.querySelectorAll('.section-head, .card, .tile, .fact, .info-card, .flow__step, .cta-band, .link-band, .related-link');
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } });
  }, { threshold: 0.08, rootMargin: '0px 0px -5% 0px' });
  els.forEach(function (el) { el.classList.add('reveal'); io.observe(el); });
})();

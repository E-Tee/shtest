// Визуальная проверка и проверка адаптива через headless Chrome + CDP (без MCP).
// Запуск: node _build/visual_check.mjs
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.resolve(HERE, '..');
const WORK = path.resolve(SITE, '..');
const OUT = path.resolve(WORK, 'AGENTS', 'artifacts', 'dev', 'site3-a', 'screens');
fs.mkdirSync(OUT, { recursive: true });

const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8', '.csv': 'text/csv; charset=utf-8', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  try {
    const u = new URL(req.url, 'http://x');
    let p = decodeURIComponent(u.pathname);
    let file;
    if (p.endsWith('/')) file = path.join(SITE, p, 'index.html');
    else file = path.join(SITE, p);
    if (!file.startsWith(SITE)) { res.writeHead(403); return res.end(); }
    if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) {
      if (p.endsWith('/')) file = path.join(file, 'index.html');
      if (!fs.existsSync(file)) {
        const nf = path.join(SITE, '404.html');
        res.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' });
        return res.end(fs.existsSync(nf) ? fs.readFileSync(nf) : 'not found');
      }
    }
    const ext = path.extname(file).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    res.end(fs.readFileSync(file));
  } catch (e) { res.writeHead(500); res.end(String(e)); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const base = `http://127.0.0.1:${port}`;

const CHROME = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => fs.existsSync(p));
if (!CHROME) { console.error('Chrome/Edge not found'); process.exit(1); }
const dbgPort = 9300 + Math.floor(Math.random() * 300);
const profile = path.join(OUT, `_chrome-profile-${dbgPort}`);
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${dbgPort}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--disable-dev-shm-usage',
  '--disable-extensions', '--hide-scrollbars', '--force-device-scale-factor=1', 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function getWsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${dbgPort}/json/list`);
      const list = await r.json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { /* not ready */ }
    await sleep(250);
  }
  throw new Error('CDP not ready');
}
const wsUrl = await getWsUrl();
const ws = new WebSocket(wsUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let msgId = 0;
const pending = new Map();
const events = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(JSON.stringify(msg.error)));
    else resolve(msg.result);
  } else if (msg.method) events.push(msg);
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++msgId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + JSON.stringify(r.exceptionDetails.exception || ''));
  return r.result.value;
}
await send('Page.enable');
await send('Runtime.enable');

async function goto(url, waitMs = 500) {
  events.length = 0;
  await send('Page.navigate', { url });
  for (let i = 0; i < 80; i++) {
    if (events.some((e) => e.method === 'Page.loadEventFired')) break;
    await sleep(100);
  }
  await sleep(waitMs);
}
async function setViewport(w, h) {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
}
async function scrollThroughPage() {
  // Проходим страницу сверху вниз шагами ~0.75 viewport, чтобы IntersectionObserver
  // выдал .is-in всем .reveal (иначе full-page capture показывает opacity:0-блоки).
  return await evaluate(`(async () => {
    const sleep = (ms) => new Promise(r => setTimeout(r, ms));
    const de = document.documentElement;
    window.scrollTo({ top: 0, behavior: 'instant' }); await sleep(80);
    const step = Math.max(240, Math.round(window.innerHeight * 0.75));
    const max = Math.max(0, de.scrollHeight - window.innerHeight);
    let y = 0;
    for (let i = 0; i < 240; i++) {
      window.scrollTo({ top: Math.min(y, max), behavior: 'instant' });
      await sleep(90);
      if (y >= max) break;
      y += step;
    }
    window.scrollTo({ top: max, behavior: 'instant' }); await sleep(220);
    return { max, scrollHeight: de.scrollHeight, steps: Math.ceil(max / step) + 1 };
  })()`);
}

async function waitRevealsSettled(timeoutMs = 7000) {
  const t0 = Date.now();
  let state = null;
  while (Date.now() - t0 < timeoutMs) {
    state = await evaluate(`(() => {
      const els = [...document.querySelectorAll('.reveal')];
      const bad = els.filter(e => !e.classList.contains('is-in') || parseFloat(getComputedStyle(e).opacity) < 0.99);
      return { total: els.length, isIn: els.filter(e => e.classList.contains('is-in')).length, hidden: bad.length,
        hiddenSample: bad.slice(0, 5).map(e => (e.tagName + '.' + (typeof e.className === 'string' ? e.className.split(/\\s+/).slice(0, 2).join('.') : '')).slice(0, 90)) };
    })()`);
    if (state.hidden === 0) return state;
    await sleep(130);
  }
  return state;
}

async function prepareRevealsForShot() {
  let settled = null;
  for (let attempt = 1; attempt <= 3; attempt++) {
    await scrollThroughPage();
    settled = await waitRevealsSettled();
    if (settled && settled.hidden === 0) break;
    // Страховка: дотягиваем оставшиеся .reveal в область видимости.
    await evaluate(`document.querySelectorAll('.reveal:not(.is-in)').forEach(e => e.scrollIntoView({ block: 'center' }))`);
    await sleep(300);
    settled = await waitRevealsSettled();
    if (settled && settled.hidden === 0) break;
  }
  await evaluate(`window.scrollTo({ top: 0, behavior: 'instant' })`);
  await sleep(220);
  const after = await evaluate(`(() => { const els = [...document.querySelectorAll('.reveal')]; const bad = els.filter(e => !e.classList.contains('is-in') || parseFloat(getComputedStyle(e).opacity) < 0.99); return { total: els.length, isIn: els.filter(e => e.classList.contains('is-in')).length, hidden: bad.length, hiddenSample: bad.slice(0, 5).map(e => (e.tagName + '.' + (typeof e.className === 'string' ? e.className.split(/\\s+/).slice(0, 2).join('.') : '')).slice(0, 90)), scrollY: Math.round(window.scrollY) }; })()`);
  return after;
}

async function fullScreenshot(file) {
  // Сначала прокручиваем всю страницу и дожидаемся opacity:1 у всех .reveal (включая ниже фолда),
  // затем возвращаемся наверх и только после этого снимаем full-page PNG.
  const reveal = await prepareRevealsForShot();
  const m = await send('Page.getLayoutMetrics');
  const cs = m.cssContentSize || m.contentSize;
  const height = Math.min(Math.ceil(cs.height), 30000);
  const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: Math.ceil(cs.width), height, scale: 1 } });
  fs.writeFileSync(file, Buffer.from(r.data, 'base64'));
  return { width: Math.ceil(cs.width), height, revealTotal: reveal.total, revealIn: reveal.isIn, revealHidden: reveal.hidden, revealReady: reveal.hidden === 0, revealHiddenSample: reveal.hiddenSample };
}

const report = { base, screens: [], widths: {}, interactions: {}, consoleErrors: [] };

// Список страниц — по §9 аддендума v2 (+ прежние ключевые страницы для регрессии).
const visualPages = [
  ['home', '/'],
  ['hub', '/shungit-kupit/'],
  ['geo-spb', '/shungit-kupit/spb/'],
  ['geo-kareliya', '/shungit-kupit/kareliya/'],
  ['geo-moskva', '/shungit-kupit/moskva/'],
  ['category-bruschatka', '/catalog/shungitovaya-bruschatka/'],
  ['category-glyby', '/catalog/glyby-shungita/'],
  ['dobycha', '/dobycha-shungita-v-karelii/'],
  ['article-chto-eto', '/blog/shungit-chto-eto/'],
  ['article-kachestvo', '/blog/kak-proverit-kachestvo-shungita/'],
  ['faq', '/faq/'],
  ['contacts', '/kontakty/'],
  ['delivery', '/dostavka/'],
  ['optom', '/shungit-optom/'],
  ['producer', '/shungit-ot-proizvoditelya/'],
  ['catalog', '/catalog/'],
  ['o-zavode', '/o-zavode/'],
];
// Ширины из §9: 320, 768, 1200, 1440 + прежние 375/390/820 для регрессии.
const widths = [[1440, 900], [1200, 900], [820, 1000], [768, 1000], [390, 844], [375, 812], [320, 812]];
const shotWidths = [1440, 1200, 768, 320];
for (const [w, h] of widths) {
  await setViewport(w, h);
  for (const [name, url] of visualPages) {
    await goto(base + url, 300);
    const metrics = await evaluate(`(() => {
      const de = document.documentElement;
      const over = [];
      const vw = de.clientWidth;
      if (de.scrollWidth > vw + 1) {
        document.querySelectorAll('body *').forEach(el => {
          const r = el.getBoundingClientRect();
          if (r.width > 0 && r.right > vw + 1 && !el.closest('.table-scroll') && !el.closest('.logi-scroll')) {
            if (getComputedStyle(el).position === 'fixed') return;
            over.push(el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(/\\s+/).slice(0,2).join('.') : '') + ' right=' + Math.round(r.right));
          }
        });
      }
      const st = (sel) => { const el = document.querySelector(sel); if (!el) return null; const s = getComputedStyle(el); return { bg: s.backgroundColor, color: s.color, borderLeft: s.borderLeftWidth + ' ' + s.borderLeftStyle + ' ' + s.borderLeftColor, borderBottom: s.borderBottomWidth + ' ' + s.borderBottomStyle + ' ' + s.borderBottomColor, borderTop: s.borderTopWidth + ' ' + s.borderTopStyle + ' ' + s.borderTopColor }; };
      const hdr = document.querySelector('.site-header');
      const hs = hdr ? getComputedStyle(hdr) : null;
      const elStyle = (el) => { if (!el) return null; const c = getComputedStyle(el); const r = el.getBoundingClientRect(); return { display: c.display, color: c.color, background: c.backgroundColor, textDecorationLine: c.textDecorationLine, textDecorationColor: c.textDecorationColor, textDecorationThickness: c.textDecorationThickness, width: Math.round(r.width), height: Math.round(r.height) }; };
      const rootCS = getComputedStyle(document.documentElement);
      const bCS = getComputedStyle(document.body);
      const h1El = document.querySelector('main h1');
      const microEl = document.querySelector('.micro');
      const siEl = document.querySelector('.section-index');
      const footerEl = document.querySelector('.site-footer');
      const stylesheetHrefs = [...document.querySelectorAll('link[rel="stylesheet"]')].map(l => l.getAttribute('href'));
      const v3a = {
        colorScheme: rootCS.colorScheme, bodyBg: bCS.backgroundColor, bodyColor: bCS.color, bodyFont: bCS.fontFamily,
        h1Font: h1El ? getComputedStyle(h1El).fontFamily : null, h1Size: h1El ? getComputedStyle(h1El).fontSize : null, h1Color: h1El ? getComputedStyle(h1El).color : null,
        microFont: microEl ? getComputedStyle(microEl).fontFamily : null, microColor: microEl ? getComputedStyle(microEl).color : null,
        sectionIndexCount: document.querySelectorAll('main .section-index').length, sectionIndexes: document.querySelectorAll('.section-index').length, sectionIndexText: siEl ? siEl.textContent : null, sectionIndexColor: siEl ? getComputedStyle(siEl).color : null, sectionIndexFont: siEl ? getComputedStyle(siEl).fontFamily : null,
        footerBrand: !!document.querySelector('.site-footer .footer-brand .wordmark__mark'), footerBg: footerEl ? getComputedStyle(footerEl).backgroundColor : null,
        themeLinkCount: stylesheetHrefs.filter(h => /theme-a\.css$/.test(h || '')).length, lastStylesheet: stylesheetHrefs[stylesheetHrefs.length - 1] || null,
        ogImage: (document.querySelector('meta[property="og:image"]') || {}).content || null,
        noscript: !!document.querySelector('noscript'), strataCount: document.querySelectorAll('.media__box--strata').length,
        photoCount: document.querySelectorAll('img.media__img, img.hero__bg').length,
        marksCount: document.querySelectorAll('.wordmark__mark').length,
        heroBg: (() => { const e = document.querySelector('.hero__bg'); if (!e) return null; const cs = getComputedStyle(e); return { objectFit: cs.objectFit, objectPosition: cs.objectPosition, opacity: cs.opacity, filter: cs.filter, src: e.getAttribute('src') }; })(),
        heroStrataSpans: document.querySelectorAll('.hero--home .hero__strata > span').length,
        heroMediaPresent: !!document.querySelector('.hero--home .hero__media'),
        surfaces: (() => { const sels = ['.section--inset', '.card', '.tile:not(.tile--media)', '.fact', '.info-card', '.contact-tile', '.cta-band', '.form', '.toc--dark', '.table-scroll thead th', '.faq', '.site-footer', '.addr-tile', '.link-band', '.flow__step', '.related-link', '.topic-card', '.faq__q', '.blog-group > .sub-title']; const out = {}; for (const sel of sels) { const el = document.querySelector(sel); if (el) { const cs = getComputedStyle(el); out[sel] = { bg: cs.backgroundColor, color: cs.color }; } } return out; })(),
      };
      return { scrollWidth: de.scrollWidth, clientWidth: vw, bodyScrollWidth: document.body.scrollWidth, overflowElements: over.slice(0, 8), h1: (document.querySelector('main h1')||{}).textContent?.trim().slice(0, 60), v3a,
        headerGlass: hs ? { position: hs.position, background: hs.backgroundColor, backdropFilter: hs.backdropFilter || hs.webkitBackdropFilter, borderBottom: hs.borderBottomWidth + ' ' + hs.borderBottomStyle + ' ' + hs.borderBottomColor, color: hs.color, innerHeight: Math.round((document.querySelector('.site-header__inner') || {}).getBoundingClientRect?.().height || 0), wordmark: elStyle(document.querySelector('.site-header .wordmark')), nav: elStyle(document.querySelector('.site-nav')), navLink: elStyle(document.querySelector('.site-nav a')), navCurrent: elStyle(document.querySelector('.site-nav a[aria-current]')), phone: elStyle(document.querySelector('.header-phone')), phoneIcon: elStyle(document.querySelector('.header-phone--icon')), toggle: elStyle(document.querySelector('.menu-toggle')) } : null,
        v2: {
          footer: st('.site-footer'), addr: st('.site-footer .addr-tile'), footerMicro: st('.site-footer .addr-tile .micro'), footerGroupTitle: st('.footer-group__title'), legal: st('.legal'), sitemapTitle: st('.footer-sitemap__title'),
          inset: st('.section--inset'), accentRule: st('.media--accent-rule .media__box'),
          factAccent: st('.fact--accent'), factDark: st('.fact--dark'), factDeep: st('.fact--deep'),
          tocDark: st('.toc--dark'), tocMicro: st('.toc--dark .micro'),
          thead: st('.table-scroll thead th'), infoAccent: st('.info-card--accent'), infoDark: st('.info-card--dark'),
          contactAccent: st('.contact-tile--accent'), faqGroupTitle: st('.faq-group > .section-title, .faq-group > .sub-title')
        } };
    })()`);
    report.widths[`${name}@${w}`] = metrics;
    if (shotWidths.includes(w)) {
      const file = path.join(OUT, `${name}-${w}.png`);
      const sz = await fullScreenshot(file);
      report.screens.push({ name, width: w, file: path.relative(WORK, file).replace(/\\/g, '/'), ...sz });
    }
  }
}

// --- интерактив: бургер-меню, морфинг X и возврат (320/390/768) — аддендум v1.3 ---
let shot;
async function runHeaderMenuScenario(width, height, screenshotFile) {
  await setViewport(width, height);
  await goto(base + '/');
  const revealState = await prepareRevealsForShot();
  const before = await evaluate(`(() => {
    const t = document.querySelector('.menu-toggle'); const d = document.getElementById('mobile-menu');
    const lines = [...t.querySelectorAll('.menu-toggle__lines > span')].map(s => { const c = getComputedStyle(s); return { transform: c.transform, opacity: c.opacity, bg: c.backgroundColor, h: c.height }; });
    const r = t.getBoundingClientRect();
    return { expanded: t.getAttribute('aria-expanded'), ariaLabel: t.getAttribute('aria-label'), ariaControls: t.getAttribute('aria-controls'), ariaHasPopup: t.getAttribute('aria-haspopup'), lineCount: t.querySelectorAll('.menu-toggle__lines > span').length, visibleText: t.textContent.trim(), visibleLabelEl: !!t.querySelector('.menu-toggle__label'), parentClass: t.parentElement.className, toggleSize: { w: Math.round(r.width), h: Math.round(r.height) }, lines, closeBtnExists: !!document.querySelector('.nav-drawer__close'), dialogOpen: d.open };
  })()`);
  await evaluate(`document.querySelector('.menu-toggle').click()`);
  await sleep(380);
  const opened = await evaluate(`(() => {
    const t = document.querySelector('.menu-toggle'); const d = document.getElementById('mobile-menu'); const bar = d.querySelector('.nav-drawer__bar');
    const lines = [...t.querySelectorAll('.menu-toggle__lines > span')].map(s => { const c = getComputedStyle(s); return { transform: c.transform, opacity: c.opacity, bg: c.backgroundColor }; });
    const navCur = d.querySelector('.nav-drawer__nav a[aria-current]'); const ds = getComputedStyle(d); const bs = getComputedStyle(bar); const navFirst = d.querySelector('.nav-drawer__nav a');
    return { open: d.open, expanded: t.getAttribute('aria-expanded'), ariaLabel: t.getAttribute('aria-label'), parentClass: t.parentElement.className, inBar: !!t.closest('.nav-drawer__bar'), focusOnToggle: document.activeElement === t, lines, closeBtnExists: !!document.querySelector('.nav-drawer__close'), onlyOneToggle: document.querySelectorAll('.menu-toggle').length, htmlOverflow: document.documentElement.style.overflow, dialogBg: ds.backgroundColor, dialogBackdropFilter: ds.backdropFilter || ds.webkitBackdropFilter, dialogColor: ds.color, barHeight: Math.round(bar.getBoundingClientRect().height), headerHeight: Math.round(document.querySelector('.site-header__inner').getBoundingClientRect().height), barBg: bs.backgroundColor, navLinkColor: navFirst ? getComputedStyle(navFirst).color : null, navCurrentDecoration: navCur ? getComputedStyle(navCur).textDecorationColor : null, phoneColor: d.querySelector('.nav-drawer__phone') ? getComputedStyle(d.querySelector('.nav-drawer__phone')).color : null, drawerDisplay: ds.display, toggleSize: (() => { const r = t.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; })() };
  })()`);
  if (screenshotFile) { await sleep(100); shot = await send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(screenshotFile, Buffer.from(shot.data, 'base64')); }
  // Закрытие тем же крестиком: та же кнопка .menu-toggle внутри .nav-drawer__bar
  await evaluate(`document.querySelector('.menu-toggle').click()`);
  await sleep(420);
  const closedByX = await evaluate(`(() => { const t = document.querySelector('.menu-toggle'); const d = document.getElementById('mobile-menu'); const lines = [...t.querySelectorAll('.menu-toggle__lines > span')].map(s => { const c = getComputedStyle(s); return { transform: c.transform, opacity: c.opacity }; }); return { open: d.open, expanded: t.getAttribute('aria-expanded'), ariaLabel: t.getAttribute('aria-label'), parentClass: t.parentElement.className, inHeaderActions: !!t.closest('.site-header__actions'), focusOnToggle: document.activeElement === t, htmlOverflow: document.documentElement.style.overflow, lines }; })()`);
  // Повторно открыть и закрыть Esc
  await evaluate(`document.querySelector('.menu-toggle').click()`); await sleep(350);
  const reopened = await evaluate(`({ open: document.getElementById('mobile-menu').open, expanded: document.querySelector('.menu-toggle').getAttribute('aria-expanded'), inBar: !!document.querySelector('.menu-toggle').closest('.nav-drawer__bar') })`);
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await sleep(420);
  const afterEsc = await evaluate(`(() => { const t = document.querySelector('.menu-toggle'); const d = document.getElementById('mobile-menu'); return { open: d.open, expanded: t.getAttribute('aria-expanded'), ariaLabel: t.getAttribute('aria-label'), parentClass: t.parentElement.className, inHeaderActions: !!t.closest('.site-header__actions'), focusOnToggle: document.activeElement === t, htmlOverflow: document.documentElement.style.overflow }; })()`);
  return { before, opened, closedByX, reopened, afterEsc, reveal: revealState };
}
report.interactions.headerMenu = {};
for (const [w, h] of [[320, 812], [390, 844], [768, 1000]]) {
  const shotPath = path.join(OUT, `mobile-menu-${w}.png`);
  report.interactions.headerMenu[w] = await runHeaderMenuScenario(w, h, shotPath);
  report.screens.push({ name: 'mobile-menu', width: w, file: `AGENTS/artifacts/dev/site3-a/screens/mobile-menu-${w}.png`, revealTotal: report.interactions.headerMenu[w].reveal.total, revealIn: report.interactions.headerMenu[w].reveal.isIn, revealHidden: report.interactions.headerMenu[w].reveal.hidden, revealReady: report.interactions.headerMenu[w].reveal.hidden === 0 });
}
report.interactions.mobileMenu = report.interactions.headerMenu[390];

// --- v1.3: current-пункт в тёмном меню и шапке на /catalog/ (390) ---
await setViewport(390, 844);
await goto(base + '/catalog/');
await evaluate(`document.querySelector('.menu-toggle').click()`); await sleep(380);
const mobileCurrent = await evaluate(`(() => { const d = document.getElementById('mobile-menu'); const cur = d.querySelector('.nav-drawer__nav a[aria-current]'); const s = cur ? getComputedStyle(cur) : null; const hcur = document.querySelector('.site-nav a[aria-current]'); const hs = hcur ? getComputedStyle(hcur) : null; const res = { dialogOpen: d.open, drawerCurrent: cur ? cur.textContent.trim() : null, drawerCurrentColor: s ? s.color : null, drawerCurrentLine: s ? s.textDecorationLine : null, drawerCurrentDeco: s ? s.textDecorationColor : null, drawerCurrentThickness: s ? s.textDecorationThickness : null, headerCurrentText: hcur ? hcur.textContent.trim() : null, headerCurrentLine: hs ? hs.textDecorationLine : null, headerCurrentDeco: hs ? hs.textDecorationColor : null, headerCurrentThickness: hs ? hs.textDecorationThickness : null, headerCurrentColor: hs ? hs.color : null }; document.querySelector('.menu-toggle').click(); return res; })()`);
await sleep(420);
report.interactions.mobileMenuCurrent = mobileCurrent;

// --- интерактив: FAQ по якорю ---
await goto(base + '/faq/#faq-g1-item-1');
const faqHash = await evaluate(`(() => { const d = document.getElementById('faq-g1-item-1'); return { open: d?.open, detailsCount: document.querySelectorAll('details.faq__item').length, openSummaryBoxShadow: d ? getComputedStyle(d.querySelector('summary')).boxShadow : null }; })()`);
report.interactions.faqHash = faqHash;

// --- интерактив: валидация формы, видимость ошибок/подписей ниже sticky-шапки и честное уведомление (320/390/768, /kontakty/) ---
report.interactions.formValidation = {};
async function runFormScenario(width, height) {
  await setViewport(width, height);
  await goto(base + '/kontakty/');
  const revealState = await prepareRevealsForShot();
  // 1) пустой submit: фокус на первом невалидном поле; сводка ошибок и label/контрол/ошибка первого поля ниже шапки
  const initial = await evaluate(`(async () => {
    const form = document.querySelector('form.form');
    form.requestSubmit();
    await new Promise(r => setTimeout(r, 280));
    const invalid = [...form.querySelectorAll('[aria-invalid="true"]')].map(e => e.id);
    const summary = form.querySelector('.form__errors');
    const summaryVisible = !summary.hidden;
    const summaryText = summary.textContent.replace(/\\s+/g, ' ').trim().slice(0, 140);
    const errTexts = [...form.querySelectorAll('.field__error:not([hidden]) .field__error-text')].map(e => e.textContent);
    const header = document.querySelector('.site-header').getBoundingClientRect();
    const sr = summary.getBoundingClientRect();
    const firstItem = summary.querySelector('.form__errors-list li:first-child a');
    const fir = firstItem ? firstItem.getBoundingClientRect() : null;
    const wrap = document.querySelector('.field[data-field="name"]');
    const label = wrap ? wrap.querySelector('.field__label') : null;
    const control = document.getElementById('lead-name');
    const err = document.getElementById('lead-name-error');
    const lr = label ? label.getBoundingClientRect() : null; const cr = control ? control.getBoundingClientRect() : null; const er = err ? err.getBoundingClientRect() : null;
    return { focusId: document.activeElement ? document.activeElement.id : null, focusOnFirstInvalid: document.activeElement === control, invalid, summaryVisible, summaryText, errTexts, headerBottom: Math.round(header.bottom), summaryTop: Math.round(sr.top), summaryBottom: Math.round(sr.bottom), summaryBelowHeader8: sr.top >= header.bottom + 8, summaryFirstItemTop: fir ? Math.round(fir.top) : null, summaryFirstItemBottom: fir ? Math.round(fir.bottom) : null, summaryFirstItemVisible: !!(fir && fir.top >= header.bottom + 8 && fir.bottom <= window.innerHeight), labelTop: lr ? Math.round(lr.top) : null, controlTop: cr ? Math.round(cr.top) : null, errorTop: er ? Math.round(er.top) : null, errorBottom: er ? Math.round(er.bottom) : null, fullyVisibleBelowHeader: !!(lr && cr && er && lr.top >= header.bottom && cr.top >= header.bottom && er.top >= header.bottom && er.bottom <= window.innerHeight && cr.bottom <= window.innerHeight), scrollY: Math.round(window.scrollY) };
  })()`);
  // 2) клик по каждому пункту сводки ошибок: соответствующий label/контрол/ошибка видны ниже шапки, фокус на поле
  const summaryLinks = await evaluate(`(async () => {
    const form = document.querySelector('form.form'); const header = document.querySelector('.site-header');
    const links = [...form.querySelectorAll('.form__errors-list a')]; const results = [];
    for (const a of links) {
      a.click(); await new Promise(r => setTimeout(r, 320));
      const id = (a.getAttribute('href') || '').slice(1); const control = document.getElementById(id);
      const label = document.querySelector('label[for="' + id + '"]'); const name = control ? control.getAttribute('name') : '';
      const err = document.getElementById('lead-' + name + '-error'); const hb = header.getBoundingClientRect().bottom;
      const lr = label ? label.getBoundingClientRect() : null; const cr = control ? control.getBoundingClientRect() : null; const er = err ? err.getBoundingClientRect() : null;
      results.push({ id, focused: document.activeElement === control, activeId: document.activeElement ? document.activeElement.id : null, headerBottom: Math.round(hb), labelTop: lr ? Math.round(lr.top) : null, controlTop: cr ? Math.round(cr.top) : null, errorTop: er ? Math.round(er.top) : null, errorBottom: er ? Math.round(er.bottom) : null, labelBelowHeader: !!(lr && lr.top >= hb), controlBelowHeader: !!(cr && cr.top >= hb), errorBelowHeader: !!(er && er.top >= hb), fullyInViewport: !!(lr && cr && er && lr.top >= hb && cr.top >= hb && er.top >= hb && er.bottom <= window.innerHeight && cr.bottom <= window.innerHeight) });
    }
    return results;
  })()`);
  // 3) повторный пустой submit → сводка и первое поле ниже шапки, фокус на первом невалидном поле; снимаем PNG
  const firstAgain = await evaluate(`(async () => {
    const form = document.querySelector('form.form'); form.requestSubmit(); await new Promise(r => setTimeout(r, 320));
    const header = document.querySelector('.site-header').getBoundingClientRect(); const wrap = document.querySelector('.field[data-field="name"]');
    const summary = form.querySelector('.form__errors'); const sr = summary.getBoundingClientRect();
    const firstItem = summary.querySelector('.form__errors-list li:first-child a'); const fir = firstItem ? firstItem.getBoundingClientRect() : null;
    const label = wrap.querySelector('.field__label').getBoundingClientRect(); const control = document.getElementById('lead-name').getBoundingClientRect(); const err = document.getElementById('lead-name-error').getBoundingClientRect();
    return { focusId: document.activeElement ? document.activeElement.id : null, focusOnFirstInvalid: document.activeElement === document.getElementById('lead-name'), headerBottom: Math.round(header.bottom), summaryTop: Math.round(sr.top), summaryBottom: Math.round(sr.bottom), summaryBelowHeader8: sr.top >= header.bottom + 8, summaryFirstItemTop: fir ? Math.round(fir.top) : null, summaryFirstItemBottom: fir ? Math.round(fir.bottom) : null, summaryFirstItemVisible: !!(fir && fir.top >= header.bottom + 8 && fir.bottom <= window.innerHeight), labelTop: Math.round(label.top), controlTop: Math.round(control.top), errorTop: Math.round(err.top), errorBottom: Math.round(err.bottom), fullyVisibleBelowHeader: label.top >= header.bottom && control.top >= header.bottom && err.top >= header.bottom && err.bottom <= window.innerHeight && control.bottom <= window.innerHeight, scrollY: Math.round(window.scrollY) };
  })()`);
  const shotForm = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT, `form-validation-${width}.png`), Buffer.from(shotForm.data, 'base64'));
  // 4) валидное заполнение → честное уведомление (отправка не подключена)
  const valid = await evaluate(`(async () => {
    const form = document.querySelector('form.form');
    const set = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
    set('lead-name', 'Иван'); set('lead-phone', '+7 (921) 000-00-00'); set('lead-topic', 'Вопрос по продукции'); set('lead-message', 'Тестовое сообщение');
    form.querySelector('#lead-consent').click();
    form.requestSubmit(); await new Promise(r => setTimeout(r, 200));
    const result = form.querySelector('.form__result');
    return { invalidLeft: [...form.querySelectorAll('[aria-invalid="true"]')].length, resultVisible: !result.hidden, resultText: result.textContent.slice(0, 220), resultFocused: document.activeElement === result, formStillVisible: getComputedStyle(form).display !== 'none' };
  })()`);
  return { width, height, initial, summaryLinks, firstAgain, valid, reveal: revealState };
}
for (const [w, h] of [[320, 812], [390, 844], [768, 1000]]) {
  const res = await runFormScenario(w, h);
  report.interactions.formValidation[w] = res;
  report.screens.push({ name: 'form-validation', width: w, file: `AGENTS/artifacts/dev/site3-a/screens/form-validation-${w}.png`, revealTotal: res.reveal.total, revealIn: res.reveal.isIn, revealHidden: res.reveal.hidden, revealReady: res.reveal.hidden === 0 });
}
report.interactions.form = report.interactions.formValidation[390].valid;

// --- v3 A: progressive reveal (page-patterns.md §3.8) ---
await setViewport(1440, 900);
await goto(base + '/');
await sleep(500);
const revealBefore = await evaluate(`({ jsReveal: document.documentElement.classList.contains('js-reveal'), reveals: document.querySelectorAll('.reveal').length, inCount: document.querySelectorAll('.reveal.is-in').length, hiddenVisible: [...document.querySelectorAll('.reveal')].filter(e => getComputedStyle(e).opacity === '0').length })`);
await evaluate(`window.scrollTo(0, document.documentElement.scrollHeight)`); await sleep(900);
const revealAfter = await evaluate(`({ inCount: document.querySelectorAll('.reveal.is-in').length, reveals: document.querySelectorAll('.reveal').length, hiddenVisible: [...document.querySelectorAll('.reveal')].filter(e => getComputedStyle(e).opacity === '0').length })`);
report.interactions.reveal = { before: revealBefore, after: revealAfter };

// --- v3 A: no-JS fallback (390, scripts disabled) ---
await send('Emulation.setScriptExecutionDisabled', { value: true });
await setViewport(390, 844);
await goto(base + '/');
await sleep(350);
const nojs = await evaluate(`(() => { const nav = document.querySelector('.site-nav'); const toggle = document.querySelector('.menu-toggle'); const navS = getComputedStyle(nav); return { jsRevealClass: document.documentElement.classList.contains('js-reveal'), navDisplay: navS.display, navHeight: Math.round(nav.getBoundingClientRect().height), navLinks: nav.querySelectorAll('a').length, toggleDisplay: getComputedStyle(toggle).display, hiddenReveal: [...document.querySelectorAll('.reveal')].filter(e => parseFloat(getComputedStyle(e).opacity) < 0.5).length, mainTextLen: document.querySelector('main').innerText.length, htmlScrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth }; })()`);
await send('Emulation.setScriptExecutionDisabled', { value: false });
report.interactions.noJs = nojs;

// --- desktop: видимость навигации, скролл-тень ---
await setViewport(1440, 900);
await goto(base + '/');
const desktop = await evaluate(`(async () => {
  const nav = document.querySelector('.site-nav'); const toggle = document.querySelector('.menu-toggle');
  window.scrollTo({ top: 200, behavior: 'instant' }); await new Promise(r => setTimeout(r, 200)); const scrolled = document.getElementById('site-header').classList.contains('is-scrolled');
  return { navDisplay: getComputedStyle(nav).display, navLinks: nav.querySelectorAll('a').length, toggleDisplay: getComputedStyle(toggle).display, headerScrolled: scrolled, headerHeight: document.querySelector('.site-header__inner').getBoundingClientRect().height };
})()`);
report.interactions.desktop = desktop;

// --- v1.3: янтарное hover-подчёркивание nav на десктопе (1440, /catalog/) ---
await setViewport(1440, 900);
await goto(base + '/catalog/');
const hoverInfo = await evaluate(`(() => { const a = [...document.querySelectorAll('.site-nav a')].find(x => x.textContent.trim() === 'Опт'); const r = a.getBoundingClientRect(); return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), beforeLine: getComputedStyle(a).textDecorationLine, beforeDeco: getComputedStyle(a).textDecorationColor, color: getComputedStyle(a).color }; })()`);
await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: hoverInfo.x, y: hoverInfo.y }); await sleep(160);
const hovered = await evaluate(`(() => { const a = [...document.querySelectorAll('.site-nav a')].find(x => x.textContent.trim() === 'Опт'); const s = getComputedStyle(a); return { line: s.textDecorationLine, deco: s.textDecorationColor, thickness: s.textDecorationThickness, color: s.color }; })()`);
await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: 5, y: 500 }); await sleep(120);
report.interactions.desktopNavHover = { before: hoverInfo, hovered };

// --- HTTP: навигация по относительным ссылкам (сайт переписан на относительные href) ---
await goto(base + '/');
events.length = 0;
await evaluate(`[...document.querySelectorAll('.site-nav a')].find(a => a.textContent.trim() === 'Каталог').click()`);
{
  const t0 = Date.now();
  while (Date.now() - t0 < 8000) { if (events.some((e) => e.method === 'Page.loadEventFired')) break; await sleep(100); }
  await sleep(350);
}
const httpNav1 = await evaluate(`({ url: location.href, path: location.pathname, title: document.title, h1: (document.querySelector('main h1')||{}).textContent?.trim(), bodyBg: getComputedStyle(document.body).backgroundColor })`);
events.length = 0;
await evaluate(`document.querySelector('.catalog-grid .card__link').click()`);
{
  const t0 = Date.now();
  while (Date.now() - t0 < 8000) { if (events.some((e) => e.method === 'Page.loadEventFired')) break; await sleep(100); }
  await sleep(350);
}
const httpNav2 = await evaluate(`({ url: location.href, path: location.pathname, title: document.title, h1: (document.querySelector('main h1')||{}).textContent?.trim(), bodyBg: getComputedStyle(document.body).backgroundColor })`);
report.interactions.httpRelativeNavigation = [httpNav1, httpNav2];

// --- геометрия/типографика/тач-цели по ширинам ---
const layout = { widths: {} };
const layoutUrls = ['/', '/shungit-kupit/', '/shungit-kupit/spb/', '/shungit-kupit/kareliya/', '/shungit-kupit/moskva/', '/catalog/shungitovaya-bruschatka/', '/catalog/glyby-shungita/', '/dobycha-shungita-v-karelii/', '/blog/shungit-chto-eto/', '/blog/kak-proverit-kachestvo-shungita/', '/faq/', '/kontakty/', '/dostavka/', '/shungit-optom/', '/shungit-ot-proizvoditelya/', '/catalog/', '/catalog/shungitovaya-lapsha/', '/o-zavode/'];
for (const w of [1440, 1200, 820, 768, 390, 375, 320]) {
  await setViewport(w, w >= 1200 ? 900 : 1000);
  for (const url of layoutUrls) {
    await goto(base + url, 350);
    const res = await evaluate(`(() => {
      const de = document.documentElement;
      const vw = de.clientWidth;
      const vis = (el) => { const s = getComputedStyle(el); const r = el.getBoundingClientRect(); return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
      const headerInner = document.querySelector('.site-header__inner');
      const header = { height: Math.round(headerInner.getBoundingClientRect().height), nav: getComputedStyle(document.querySelector('.site-nav')).display, toggle: getComputedStyle(document.querySelector('.menu-toggle')).display, phoneText: getComputedStyle(document.querySelector('.header-phone')).display, phoneIcon: getComputedStyle(document.querySelector('.header-phone--icon')).display };
      const imgs = [...document.querySelectorAll('img')].map(i => ({ok: i.complete && i.naturalWidth > 0, nw: i.naturalWidth, nh: i.naturalHeight, alt: i.getAttribute('alt'), lazy: i.getAttribute('loading')}));
      const footerGroups = [...document.querySelectorAll('.footer-sitemap .footer-group')].map(g => g.querySelectorAll('a').length);
      function parseRGB(s) {
        const m = s.match(/rgba?\\(([^)]+)\\)/);
        if (!m) return null;
        const p = m[1].split(',').map(x => parseFloat(x));
        return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
      }
      function lum(c) { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); }
      function bgOf(el) {
        let cur = el;
        while (cur && cur.nodeType === 1) {
          const s = getComputedStyle(cur);
          if (s.backgroundImage && s.backgroundImage !== 'none') return null;
          const c = parseRGB(s.backgroundColor);
          if (c && c[3] >= 0.999) return c;
          if (c && c[3] > 0.02) return null;
          cur = cur.parentElement;
        }
        return [236, 237, 234, 1];
      }
      const contrastBad = [];
      const contrastSeen = new Set();
      document.querySelectorAll('main *, footer *, header *').forEach(el => {
        if (!vis(el) || el.closest('.media__box') || el.closest('.tile__cap') || el.closest('.logi-panel')) return;
        const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim().length > 1);
        if (!own.length) return;
        const s = getComputedStyle(el);
        const fg = parseRGB(s.color); const bg = bgOf(el);
        if (!fg || !bg) return;
        const L1 = lum(fg), L2 = lum(bg); const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
        const fs = parseFloat(s.fontSize); const fw = parseInt(s.fontWeight, 10) || 400;
        const need = (fs >= 24 || (fs >= 18.66 && fw >= 600)) ? 3.0 : 4.5;
        if (ratio + 0.02 < need) {
          const key = s.color + '/' + s.backgroundColor + '/' + fs;
          if (!contrastSeen.has(key)) { contrastSeen.add(key); contrastBad.push({ el: (el.tagName + '.' + (typeof el.className === 'string' ? el.className.split(/\\s+/).slice(0,2).join('.') : '')).slice(0, 50), ratio: Math.round(ratio*100)/100, need, text: own[0].textContent.trim().slice(0, 22) }); }
        }
      });
      const smallText = [];
      const clip = [];
      document.querySelectorAll('main *, footer *, header *').forEach(el => {
        if (!vis(el) || el.closest('.visually-hidden') || el.classList.contains('visually-hidden')) return;
        const s = getComputedStyle(el);
        const fs = parseFloat(s.fontSize);
        const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
        if (own && fs < 11) smallText.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 50) + ' ' + fs + 'px');
        if (own && el.scrollWidth > el.clientWidth + 2 && ['hidden', 'clip'].includes(s.overflowX) && !el.closest('.table-scroll') && !el.closest('.logi-scroll') && !el.closest('.media__box')) clip.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 60) + ' ' + el.scrollWidth + '>' + el.clientWidth);
      });
      const tap = [];
      document.querySelectorAll('a, button, summary, input, select, textarea').forEach(el => {
        if (!vis(el)) return;
        if (el.matches('.card__link, .related-link, .footer-brand')) return; // stretched-link карточки; footer-brand — бренд-лок-ап 270×36 (WCAG 2.5.8 ≥24px; вне 44px-контролов D3)
        if (el.matches('a.link') && !el.classList.contains('link--standalone') && el.closest('p, li, label, dd, address, .note-todo, .form__note, .legal, .faq__a, .prose')) return; // inline-исключение
        if (el.matches('input[type="checkbox"]')) { const lab = document.querySelector('label[for="' + el.id + '"]'); if (lab && lab.closest('.checkbox').getBoundingClientRect().height >= 44) return; }
        const r = el.getBoundingClientRect();
        if (r.height < 43.5 || r.width < 43.5) tap.push({ el: (el.tagName + (el.id ? '#' + el.id : '') + '.' + (typeof el.className === 'string' ? el.className.split(/\\s+/).slice(0,2).join('.') : '')).slice(0,64), w: Math.round(r.width*10)/10, h: Math.round(r.height*10)/10, text: (el.textContent || '').trim().slice(0, 24) });
      });
      const cards = [...document.querySelectorAll('.card')].slice(0, 3).map(c => { const r = c.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; });
      const btnRects = [...document.querySelectorAll('main .btn')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), t: b.textContent.trim().slice(0, 20) }; });
      const hOverflow = de.scrollWidth > vw + 1;
      return { hOverflow, header, imagesBad: imgs.filter(i => !i.ok && !i.lazy).length, images: imgs.length, footerGroups, smallText: [...new Set(smallText)].slice(0, 8), clip: [...new Set(clip)].slice(0, 8), tap: tap.slice(0, 12), tapCount: tap.length, cards, btns: btnRects.slice(0, 8), contrastBad: contrastBad.slice(0, 10), contrastBadCount: contrastBad.length, h1: (document.querySelector('main h1')||{}).textContent?.trim().slice(0, 60) };
    })()`);
    layout.widths[`${w} ${url}`] = res;
  }
}
report.layout = layout;

// --- SHOULD-FIX v3: H1 главной на узких ширинах — ни одного разрыва слова, текст не выходит за контейнер ---
report.homeTitleCheck = {};
for (const w of [320, 360, 375, 390]) {
  await setViewport(w, 844);
  await goto(base + '/', 250);
  const r = await evaluate(`(() => {
    const h1 = document.querySelector('.hero--home .hero__title'); const cs = getComputedStyle(h1);
    const node = h1.firstChild; const text = node.textContent; const tokens = text.split(' '); let pos = 0;
    const broken = []; let widest = 0; let maxRight = 0; let minLeft = 1e9;
    for (const tok of tokens) { const idx = text.indexOf(tok, pos); pos = idx + tok.length; const rg = document.createRange(); rg.setStart(node, idx); rg.setEnd(node, idx + tok.length); const rects = [...rg.getClientRects()].filter(x => x.width > 1 && x.height > 1); if (rects.length > 1) broken.push({ word: tok, rects: rects.length }); for (const q of rects) { widest = Math.max(widest, q.width); maxRight = Math.max(maxRight, q.right); minLeft = Math.min(minLeft, q.left); } }
    const contEl = h1.closest('.container'); const cont = contEl.getBoundingClientRect(); const ccs = getComputedStyle(contEl);
    const contentLeft = cont.left + parseFloat(ccs.paddingLeft); const contentRight = cont.right - parseFloat(ccs.paddingRight);
    return { width: ${w}, fontSize: cs.fontSize, letterSpacing: cs.letterSpacing, overflowWrap: cs.overflowWrap, wordBreak: cs.wordBreak, hyphens: cs.hyphens, h1ClientWidth: h1.clientWidth, h1ScrollWidth: h1.scrollWidth, containerContentW: Math.round(contentRight - contentLeft), widestWordPx: Math.round(widest), textLeft: Math.round(minLeft), textRight: Math.round(maxRight), contentRight: Math.round(contentRight), textFitsContainer: maxRight <= contentRight + 1, brokenWords: broken, scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth };
  })()`);
  report.homeTitleCheck[w] = r;
}

// --- v3 A: тёмные поверхности на всех 32 HTML (доп. страницы вне набора скриншотов, 1440) ---
const extraUrls = ['/dokumenty-i-sertifikaty/', '/blog/', '/catalog/shungitovaya-lapsha/', '/catalog/slanecz-shungita/', '/catalog/bulyzhniki-shungita/', '/catalog/kamni-dlya-akvariuma/', '/catalog/kamni-dlya-kolodczev/', '/catalog/shungit-dlya-vody/', '/catalog/plitka-iz-shungita/', '/catalog/kroshka-shungita/', '/blog/shungit-primenenie/', '/blog/svoystva-i-primenenie-shungita/', '/blog/proizvoditeli-shungita/', '/oplata/', '/404.html'];
await setViewport(1440, 900);
report.allPagesDark = {};
for (const u of extraUrls) {
  await goto(base + u, 250);
  const r = await evaluate(`(() => { const b = getComputedStyle(document.body); const sels = ['.section', '.section--inset', '.card', '.tile', '.fact', '.info-card', '.form', '.toc--dark', '.table-scroll thead th', '.faq', '.site-footer', '.link-band', '.cta-band']; const bgs = {}; for (const sel of sels) { const el = document.querySelector(sel); if (el) bgs[sel] = getComputedStyle(el).backgroundColor; } return { bodyBg: b.backgroundColor, color: b.color, colorScheme: getComputedStyle(document.documentElement).colorScheme, sectionIndexes: document.querySelectorAll('main .section-index').length, bgs }; })()`);
  report.allPagesDark[u] = r;
}

// --- console errors ---
report.consoleErrors = events.filter((e) => e.method === 'Runtime.exceptionThrown').map((e) => e.params.exceptionDetails?.text);

ws.close();
// Chrome на Windows порождает дерево процессов — завершаем всё дерево профиля, иначе остаются headless-процессы.
try { spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch (e) { /* ignore */ }
try { chrome.kill(); } catch (e) { /* ignore */ }
// На Windows дочерние процессы Chrome могут пережить родителя — добиваем только процессы нашего уникального профиля.
if (process.platform === 'win32') {
  const marker = path.basename(profile);
  const ps = `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like '*${marker}*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }`;
  try { spawnSync('powershell', ['-NoProfile', '-Command', ps], { stdio: 'ignore', windowsHide: true }); } catch (e) { /* ignore */ }
}
await new Promise((r) => server.close(r));
const screensWithHiddenReveal = report.screens.filter(s => s.revealHidden !== 0);
report.screensRevealProblems = screensWithHiddenReveal.map(s => ({ name: s.name, width: s.width, file: s.file, revealHidden: s.revealHidden, revealTotal: s.revealTotal, revealHiddenSample: s.revealHiddenSample }));
report.screensReveal = { screens: report.screens.length, withRevealData: report.screens.filter(s => typeof s.revealHidden === 'number').length, totalReveal: report.screens.reduce((a, s) => a + (s.revealTotal || 0), 0), totalHidden: screensWithHiddenReveal.reduce((a, s) => a + s.revealHidden, 0), problems: report.screensRevealProblems.length };
// v3.1: декоративные .section-index удалены — проверяем 0 узлов на всех страницах/ширинах
const siWidthProblems = Object.entries(report.widths).filter(([k, v]) => v.v3a.sectionIndexes !== 0 || v.v3a.sectionIndexCount !== 0).map(([k]) => k);
const siExtraProblems = Object.entries(report.allPagesDark).filter(([k, v]) => v.sectionIndexes !== 0).map(([k]) => k);
report.sectionIndexCheck = { widthsChecked: Object.keys(report.widths).length, widthsNonZero: siWidthProblems, extraPagesChecked: Object.keys(report.allPagesDark).length, extraPagesNonZero: siExtraProblems, nodesInWidths: Object.values(report.widths).reduce((a, v) => a + v.v3a.sectionIndexes, 0), problems: siWidthProblems.length + siExtraProblems.length };
console.log('sectionIndex check:', JSON.stringify(report.sectionIndexCheck));
fs.writeFileSync(path.join(HERE, 'visual-report.json'), JSON.stringify(report, null, 2));
await sleep(800);
try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 400 }); } catch (e) { /* профиль Chrome может оставаться заблокированным недолго */ }
console.log('widths:', Object.entries(report.widths).filter(([k, v]) => v.scrollWidth > v.clientWidth + 1).length, 'overflow cases of', Object.keys(report.widths).length);
console.log('interactions:', JSON.stringify(report.interactions, null, 1));
console.log('screens:', report.screens.length, 'consoleErrors:', report.consoleErrors.length, 'revealProblems:', report.screensRevealProblems.length);
const homeTitleBroken = Object.entries(report.homeTitleCheck).filter(([w, r]) => r.brokenWords.length || !r.textFitsContainer || r.scrollWidth > r.clientWidth + 1);
console.log('homeTitleCheck:', JSON.stringify(report.homeTitleCheck));
console.log('homeTitle problems:', homeTitleBroken.length);
const layoutIssues = Object.entries(layout.widths).filter(([k, v]) => v.hOverflow || v.smallText.length || v.clip.length || v.tapCount || v.imagesBad || v.contrastBadCount);
console.log('layout rows with findings:', layoutIssues.length, 'of', Object.keys(layout.widths).length);
for (const [k, v] of layoutIssues.slice(0, 12)) console.log('LAYOUT', k, JSON.stringify({ overflow: v.hOverflow, smallText: v.smallText, clip: v.clip, tapCount: v.tapCount, tap: v.tap.slice(0, 4), imagesBad: v.imagesBad, contrastBadCount: v.contrastBadCount, contrastBad: v.contrastBad.slice(0, 4) }));
process.exit(0);

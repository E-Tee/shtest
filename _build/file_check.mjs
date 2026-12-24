// Проверка сценария file://: headless Chrome открывает site 2_0/index.html и вложенные
// страницы напрямую с диска (двойной клик), без HTTP-сервера. Проверяются применение CSS
// (computed-стили), загрузка локальных ресурсов, отсутствие 404/CSS-ошибок/исключений
// и навигация по относительным ссылкам кликами. Запуск: node _build/file_check.mjs
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SITE = fs.realpathSync(path.resolve(HERE, '..'));
const CHROME = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => fs.existsSync(p));
if (!CHROME) { console.error('Chrome/Edge not found'); process.exit(1); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const dbgPort = 9500 + Math.floor(Math.random() * 300);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'shungit-file-'));
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${dbgPort}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--disable-dev-shm-usage',
  '--disable-extensions', '--hide-scrollbars', '--force-device-scale-factor=1', 'about:blank',
], { stdio: 'ignore' });

const report = {
  file_urls: {}, pages: [], navigations: [], network_failures: [], console_entries: [], exceptions: [],
  checks: {}, summary: {},
};
let currentLabel = 'init';
let msgId = 0;
const pending = new Map();
const events = [];
const reqUrl = new Map();
const consoleEntries = [];
const exceptions = [];
const failures = [];

let ws;
async function getWsUrl() {
  for (let i = 0; i < 80; i++) {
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
ws = new WebSocket(await getWsUrl());
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(JSON.stringify(msg.error))); else resolve(msg.result);
    return;
  }
  if (!msg.method) return;
  events.push(msg);
  const p = msg.params || {};
  if (msg.method === 'Network.requestWillBeSent') {
    reqUrl.set(p.requestId, p.request?.url || '');
  } else if (msg.method === 'Network.loadingFailed') {
    const url = reqUrl.get(p.requestId) || '';
    const ext = /^https?:\/\//.test(url);
    if (!ext) failures.push({ label: currentLabel, url, errorText: p.errorText, blockedReason: p.blockedReason || '', type: p.type });
  } else if (msg.method === 'Log.entryAdded') {
    const e = p.entry || {};
    consoleEntries.push({ label: currentLabel, level: e.level, source: e.source, text: e.text, url: e.url || '' });
  } else if (msg.method === 'Runtime.exceptionThrown') {
    exceptions.push({ label: currentLabel, text: p.exceptionDetails?.text, url: p.exceptionDetails?.url });
  }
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
await send('Network.enable');
await send('Log.enable');
// Внешние Google Fonts в офлайн-проверке не нужны: блокируем, чтобы не смешивать сетевые ошибки
// внешнего CDN с локальными ресурсами; сработает системный fallback из дизайн-токенов.
await send('Network.setBlockedURLs', { urls: ['*fonts.googleapis.com*', '*fonts.gstatic.com*'] });

async function waitLoad(ms = 10000) {
  const start = events.length;
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (events.slice(start).some((e) => e.method === 'Page.loadEventFired')) break;
    await sleep(100);
  }
  await sleep(350);
}
async function goto(url, label) {
  currentLabel = label;
  const start = events.length;
  await send('Page.navigate', { url });
  const t0 = Date.now();
  while (Date.now() - t0 < 10000) {
    if (events.slice(start).some((e) => e.method === 'Page.loadEventFired')) break;
    await sleep(100);
  }
  await sleep(500);
}

const EXPECT = {
  bg: 'rgb(13, 14, 15)', // тема A: --color-bg #0D0E0F
  color: 'rgb(236, 234, 228)', // --color-text #ECEAE4
  ink: 'rgb(13, 14, 15)', // --color-ink / text-on-accent
  accent: 'rgb(227, 168, 87)', // --color-accent #E3A857
  headerBg: 'rgba(13, 14, 15, 0.9)', // тема A: glass rgba(13,14,15,.90) + blur(18px) saturate(1.25)
  headerBorder: 'rgb(44, 48, 52)', // --color-border #2C3034 (верх страницы)
  headerBorderStrong: 'rgb(58, 63, 68)', // --color-border-strong #3A3F44 (.is-scrolled после прокрутки)
  headerColor: 'rgb(236, 234, 228)',
  footerBg: 'rgb(13, 14, 15)',
  surfaceLow: 'rgb(17, 19, 21)', // #111315 — toc/table low
  border: 'rgb(44, 48, 52)',
};

async function collect(label, filePath, extras = {}) {
  currentLabel = label;
  // Принудительно подгружаем lazy-изображения для проверки, что файл-заглушка читается с диска.
  await evaluate(`(async () => {
    document.querySelectorAll('img[loading="lazy"]').forEach(i => { i.loading = 'eager'; });
    window.scrollTo(0, document.documentElement.scrollHeight);
    await new Promise(r => setTimeout(r, 900));
    window.scrollTo(0, 0);
    await new Promise(r => setTimeout(r, 150));
  })()`);
  const info = await evaluate(`(() => {
    const cs = (sel) => { const el = document.querySelector(sel); if (!el) return null; const s = getComputedStyle(el); return { display: s.display, position: s.position, backgroundColor: s.backgroundColor, color: s.color, fontFamily: s.fontFamily, fontSize: s.fontSize, fontWeight: s.fontWeight, lineHeight: s.lineHeight, borderRadius: s.borderRadius, borderBottom: s.borderBottomWidth + ' ' + s.borderBottomStyle + ' ' + s.borderBottomColor, backdropFilter: s.backdropFilter || s.webkitBackdropFilter }; };
    const b = getComputedStyle(document.body);
    const sheets = [];
    for (const sheet of document.styleSheets) {
      let rules = -1; try { rules = sheet.cssRules ? sheet.cssRules.length : -1; } catch (e) { rules = 'blocked:' + e.name; }
      sheets.push({ href: sheet.href, rules });
    }
    const imgs = [...document.images].map(i => ({ src: i.getAttribute('src'), cur: i.currentSrc, ok: i.complete && i.naturalWidth > 0, nw: i.naturalWidth, nh: i.naturalHeight, loading: i.loading }));
    const links = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
    const badRoot = [];
    document.querySelectorAll('[href],[src]').forEach(el => { for (const at of ['href', 'src']) { const v = el.getAttribute(at); if (v && v.startsWith('/') && !v.startsWith('//')) badRoot.push(el.tagName + ':' + v); } });
    const stylesheetLinks = [...document.querySelectorAll('link[rel="stylesheet"]')].map(l => l.getAttribute('href'));
    const scriptSrcs = [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src'));
    return {
      url: location.href, title: document.title, h1: (document.querySelector('main h1') || {}).textContent?.trim(),
      bodyBg: b.backgroundColor, bodyColor: b.color, bodyFont: b.fontFamily, bodyFontSize: b.fontSize, bodyLineHeight: b.lineHeight,
      header: cs('.site-header'), headerInner: cs('.site-header__inner'), primaryBtn: cs('.btn--primary'), outlineBtn: cs('.btn--outline'), sectionTitle: cs('.section-title'), card: cs('.card'), footer: cs('.site-footer'), micro: cs('.micro'), price: cs('.price, .card__price-value'),
      sheetCount: document.styleSheets.length, sheets, stylesheetLinks, scriptSrcs, imgs, links, badRoot,
      footerBg: (() => { const f = document.querySelector('.site-footer'); return f ? getComputedStyle(f).backgroundColor : null; })(),
      addrBg: (() => { const a = document.querySelector('.addr-tile'); return a ? getComputedStyle(a).backgroundColor : null; })(),
      accentRuleBorder: (() => { const a = document.querySelector('.media--accent-rule .media__box'); if (!a) return null; const s = getComputedStyle(a); return s.borderBottomWidth + ' ' + s.borderBottomStyle + ' ' + s.borderBottomColor; })(),
      tocDarkBg: (() => { const t = document.querySelector('.toc--dark'); return t ? getComputedStyle(t).backgroundColor : null; })(),
      docScrollW: document.documentElement.scrollWidth, docClientW: document.documentElement.clientWidth,
      pageTitleH1Match: !!document.querySelector('main h1'),
    };
  })()`);

  // Проверка существования всех локальных ссылок страницы (включая якоря) на диске.
  const baseUrl = pathToFileURL(filePath).href;
  const missingLinks = [], missingAnchors = [];
  for (const raw of info.links) {
    if (!raw || /^(https?:|mailto:|tel:|data:|#)/.test(raw)) continue;
    let u; try { u = new URL(raw, baseUrl); } catch (e) { missingLinks.push(raw + ' (bad URL)'); continue; }
    if (u.protocol !== 'file:') continue;
    let f; try { f = fileURLToPath(u); } catch (e) { missingLinks.push(raw + ' (not local)'); continue; }
    if (!fs.existsSync(f)) { missingLinks.push(raw); continue; }
    if (u.hash) {
      const id = decodeURIComponent(u.hash.slice(1));
      if (!fs.statSync(f).isFile() || !fs.readFileSync(f, 'utf8').includes(`id="${id}"`)) missingAnchors.push(raw);
    }
  }
  const imgSrcBad = info.imgs.filter(i => !i.ok).map(i => i.src);
  const localSheets = info.sheets.filter(s => s.href && s.href.startsWith('file:'));
  const localStylesheetLinks = info.stylesheetLinks.filter(h => h && !/^https?:/.test(h));
  const css = {
    bodyBgOk: info.bodyBg === EXPECT.bg,
    bodyColorOk: info.bodyColor === EXPECT.color,
    notDefaultWhite: info.bodyBg !== 'rgb(255, 255, 255)' && info.bodyBg !== 'rgba(0, 0, 0, 0)',
    headerSticky: info.header && info.header.position === 'sticky',
    headerBgOk: info.header && info.header.backgroundColor === EXPECT.headerBg,
    headerBorderOk: info.header && info.header.borderBottom.includes('1px') && (info.header.borderBottom.includes(EXPECT.headerBorder) || info.header.borderBottom.includes(EXPECT.headerBorderStrong)),
    headerLightTextOk: info.header && info.header.color === EXPECT.headerColor,
    headerBackdropOk: info.header && /blur\(18px\)/.test(info.header.backdropFilter || '') && /saturate/.test(info.header.backdropFilter || ''),
    footerDarkOk: info.footerBg === EXPECT.footerBg,
    mediaRuleNeutralOk: info.accentRuleBorder === null ? null : (info.accentRuleBorder.startsWith('1px') && info.accentRuleBorder.includes(EXPECT.border)),
    tocDarkOk: info.tocDarkBg === null ? null : info.tocDarkBg === EXPECT.surfaceLow,
    primaryBtnAccentOk: info.primaryBtn ? info.primaryBtn.backgroundColor === EXPECT.accent && info.primaryBtn.color === EXPECT.ink : null,
    sectionTitleStyled: info.sectionTitle ? (parseFloat(info.sectionTitle.fontSize) >= 24 && info.sectionTitle.fontWeight >= 500) : null,
    // На file:// Chrome скрывает cssRules (opaque origin) — факт применения CSS проверяем по computed-стилям ниже.
    // Здесь проверяем, что локальные таблицы существуют как отдельные листы и подключены относительными путями.
    threeCssSheets: localSheets.length === 3,
    stylesheetLinksRelative: localStylesheetLinks.length === 3 && localStylesheetLinks.every(h => !h.startsWith('/')) && localStylesheetLinks[0].endsWith('assets/css/design-tokens.css') && localStylesheetLinks[1].endsWith('assets/css/site.css') && localStylesheetLinks[2].endsWith('assets/css/theme-a.css'),
    scriptRelative: info.scriptSrcs.length === 1 && !info.scriptSrcs[0].startsWith('/') && info.scriptSrcs[0].endsWith('assets/js/site.js'),
    noRootAttrsInDom: info.badRoot.length === 0,
    imagesLoaded: info.imgs.length === 0 ? true : imgSrcBad.length === 0,
    imagesTotal: info.imgs.length,
    noMissingLinks: missingLinks.length === 0,
    noMissingAnchors: missingAnchors.length === 0,
    noPageHorizontalOverflow: info.docScrollW <= info.docClientW + 1,
  };
  const page = {
    label, file: path.relative(SITE, filePath).replace(/\\/g, '/'), ...extras,
    url: info.url, title: info.title, h1: info.h1,
    computed: {
      bodyBg: info.bodyBg, bodyColor: info.bodyColor, bodyFont: info.bodyFont, bodyFontSize: info.bodyFontSize, bodyLineHeight: info.bodyLineHeight,
      header: info.header, headerInnerHeight: info.headerInner?.lineHeight, primaryBtn: info.primaryBtn, sectionTitle: info.sectionTitle && { fontSize: info.sectionTitle.fontSize, fontWeight: info.sectionTitle.fontWeight, color: info.sectionTitle.color },
      card: info.card && { borderRadius: info.card.borderRadius, backgroundColor: info.card.backgroundColor, borderBottom: info.card.borderBottom },
      footerBg: info.footerBg, addrBg: info.addrBg, accentRuleBorder: info.accentRuleBorder, tocDarkBg: info.tocDarkBg,
      micro: info.micro && { fontFamily: info.micro.fontFamily, fontSize: info.micro.fontSize, letterSpacing: info.micro.letterSpacing },
    },
    sheets: info.sheets, localSheets: localSheets.map(s => s.href), stylesheetLinks: info.stylesheetLinks, localStylesheetLinks, scriptSrcs: info.scriptSrcs,
    linksCount: info.links.length, images: { total: info.imgs.length, loaded: info.imgs.filter(i => i.ok).length, broken: imgSrcBad.slice(0, 5), sample: info.imgs.slice(0, 2) },
    missingLinks, missingAnchors, css,
    badRoot: info.badRoot,
    networkFailuresLocal: failures.filter(f => f.label === label),
    consoleEntries: consoleEntries.filter(c => c.label === label),
    runtimeExceptions: exceptions.filter(e => e.label === label),
  };
  report.pages.push(page);
  return page;
}

async function clickWait(jsExpr, label, ms = 10000) {
  currentLabel = label;
  const start = events.length;
  await evaluate(jsExpr);
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (events.slice(start).some((e) => e.method === 'Page.loadEventFired')) break;
    await sleep(100);
  }
  await sleep(500);
  const loc = await evaluate(`({ url: location.href, title: document.title, h1: (document.querySelector('main h1')||{}).textContent?.trim(), bodyBg: getComputedStyle(document.body).backgroundColor, headerPosition: getComputedStyle(document.querySelector('.site-header')).position, html: document.documentElement.outerHTML.length })`);
  report.navigations.push({ label, ...loc });
  return loc;
}

await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

// --- 1. Главная через file:// (двойной клик по index.html) ---
const rootFile = path.join(SITE, 'index.html');
const rootUrl = pathToFileURL(rootFile).href;
report.file_urls.root = rootUrl;
await goto(rootUrl, 'root');
await collect('root', rootFile);

// --- 2. Навигация по относительным ссылкам кликами: root → Каталог → категория → О заводе ---
await clickWait(`[...document.querySelectorAll('.site-nav a')].find(a => a.textContent.trim() === 'Каталог').click()`, 'click: Главная → Каталог');
const catalogFile = path.join(SITE, 'catalog', 'index.html');
await collect('catalog (после клика по «Каталог»)', catalogFile, { via: 'click from index.html' });

await clickWait(`document.querySelector('.catalog-grid .card__link').click()`, 'click: Каталог → первая категория');
const categoryFile = path.join(SITE, 'catalog', 'shungitovaya-lapsha', 'index.html');
await collect('category (после клика по карточке)', categoryFile, { via: 'click from catalog/index.html' });

await clickWait(`[...document.querySelectorAll('.site-nav a')].find(a => a.textContent.trim() === 'О заводе').click()`, 'click: Категория → О заводе');
const aboutFile = path.join(SITE, 'o-zavode', 'index.html');
await collect('about (после клика по «О заводе»)', aboutFile, { via: 'click from category page' });

// --- 3. Прямое открытие вложенных страниц ---
const nested = [
  ['category-bruschatka (прямое открытие)', path.join(SITE, 'catalog', 'shungitovaya-bruschatka', 'index.html')],
  ['article-kachestvo (прямое открытие)', path.join(SITE, 'blog', 'kak-proverit-kachestvo-shungita', 'index.html')],
  ['faq (прямое открытие)', path.join(SITE, 'faq', 'index.html')],
  ['kontakty (прямое открытие)', path.join(SITE, 'kontakty', 'index.html')],
  ['404 (прямое открытие)', path.join(SITE, '404.html')],
];
for (const [label, file] of nested) {
  const u = pathToFileURL(file).href;
  if (label.startsWith('category-bruschatka')) report.file_urls.category = u;
  if (label.startsWith('article-kachestvo')) report.file_urls.article = u;
  if (label.startsWith('404')) report.file_urls['404'] = u;
  await goto(u, label);
  await collect(label, file, { via: 'direct file://' });
}

// --- 4. Якорь ../o-zavode/index.html#proizvodstvo и переход по крошке/статье ---
const articleFile = path.join(SITE, 'blog', 'kak-proverit-kachestvo-shungita', 'index.html');
await goto(pathToFileURL(articleFile).href, 'article-before-click');
// на странице статьи клик по хлебной крошке «Блог» (href="../index.html")
await clickWait(`(() => { const a = [...document.querySelectorAll('.breadcrumbs a')].find(x => x.textContent.trim() === 'Блог'); a.click(); })()`, 'click: Статья → хлебная крошка «Блог»');
await collect('blog (после клика по крошке)', path.join(SITE, 'blog', 'index.html'), { via: 'click breadcrumb from article' });

// Якорный переход из другого файла: статья → ссылка на /o-zavode/#proizvodstvo (если есть в тексте) или прямой file://...#proizvodstvo
const anchorUrl = pathToFileURL(aboutFile).href + '#proizvodstvo';
await goto(anchorUrl, 'about-anchor');
await sleep(500);
const anchorInfo = await evaluate(`(() => { const el = document.getElementById('proizvodstvo'); const r = el ? el.getBoundingClientRect() : null; return { hash: location.hash, exists: !!el, top: r ? Math.round(r.top) : null, scrollY: Math.round(window.scrollY), headerH: Math.round(document.querySelector('.site-header').getBoundingClientRect().height) }; })()`);
report.navigations.push({ label: 'прямое открытие o-zavode/index.html#proizvodstvo', ...anchorInfo, url: anchorUrl });
const anchorPage = await collect('about-anchor', aboutFile, { via: 'direct file://#proizvodstvo' });
report.checks.anchorTarget = anchorInfo;

// --- v1.3: бургер-крестик по file:// (390px, index.html) ---
await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
await goto(rootUrl, 'file-menu-390');
const fileMenu = await evaluate(`(async () => {
  const t = () => document.querySelector('.menu-toggle'); const d = document.getElementById('mobile-menu');
  t().click(); await new Promise(r => setTimeout(r, 380));
  const opened = { open: d.open, expanded: t().getAttribute('aria-expanded'), ariaLabel: t().getAttribute('aria-label'), inBar: !!t().closest('.nav-drawer__bar'), focusOnToggle: document.activeElement === t(), closeBtnExists: !!document.querySelector('.nav-drawer__close'), dialogBg: getComputedStyle(d).backgroundColor, dialogBackdrop: getComputedStyle(d).backdropFilter || getComputedStyle(d).webkitBackdropFilter, span1Transform: getComputedStyle(t().querySelectorAll('.menu-toggle__lines > span')[0]).transform };
  t().click(); await new Promise(r => setTimeout(r, 420));
  const closed = { open: d.open, expanded: t().getAttribute('aria-expanded'), ariaLabel: t().getAttribute('aria-label'), inHeaderActions: !!t().closest('.site-header__actions'), focusOnToggle: document.activeElement === t(), htmlOverflow: document.documentElement.style.overflow, span1Transform: getComputedStyle(t().querySelectorAll('.menu-toggle__lines > span')[0]).transform };
  return { opened, closed };
})()`);
report.checks.fileMenu = fileMenu;

// --- 5. Сводка ---
const cssKeys = ['bodyBgOk', 'bodyColorOk', 'notDefaultWhite', 'headerSticky', 'headerBgOk', 'headerBorderOk', 'headerLightTextOk', 'headerBackdropOk', 'footerDarkOk', 'threeCssSheets', 'stylesheetLinksRelative', 'scriptRelative', 'noRootAttrsInDom', 'imagesLoaded', 'noMissingLinks', 'noMissingAnchors', 'noPageHorizontalOverflow'];
const failingCss = {};
for (const p of report.pages) {
  for (const k of cssKeys) {
    const v = p.css[k];
    if (v === false || v === null) { (failingCss[p.label] ||= []).push(k); }
  }
  // primaryBtnAccentOk допускает null на страницах без .btn--primary; если кнопка есть — должен быть true
  if (p.css.primaryBtnAccentOk === false) (failingCss[p.label] ||= []).push('primaryBtnAccentOk');
  if (p.css.sectionTitleStyled === false) (failingCss[p.label] ||= []).push('sectionTitleStyled');
  if (p.css.mediaRuleNeutralOk === false) (failingCss[p.label] ||= []).push('mediaRuleNeutralOk');
  if (p.css.tocDarkOk === false) (failingCss[p.label] ||= []).push('tocDarkOk');
}
const fileFails = failures.filter(f => !/^https?:/.test(f.url));
const localConsole = consoleEntries.filter(c => !/fonts\.(googleapis|gstatic)\.com/.test(c.url || '') && c.level === 'error');
const infoEntries = consoleEntries.filter(c => c.level !== 'error');
report.network_failures = failures;
report.console_entries = consoleEntries;
report.exceptions = exceptions;
report.summary = {
  pages_checked: report.pages.length,
  css_or_link_failures: failingCss,
  local_network_failures: fileFails.length,
  runtime_exceptions: exceptions.length,
  local_console_errors: localConsole.length,
  non_error_console_entries: infoEntries.length,
  external_fonts_blocked: failures.filter(f => /^https?:/.test(f.url)).length,
  files_all_opened: report.pages.map(p => p.label),
};
report.checks.rootFileUrl = rootUrl;
report.checks.computedDifferFromDefaults = report.pages.map(p => ({ label: p.label, bodyBg: p.computed.bodyBg, bodyColor: p.computed.bodyColor, headerPosition: p.computed.header?.position, sheetCount: p.sheets.length, rules: p.sheets.map(s => s.rules), imagesLoaded: `${p.images.loaded}/${p.images.total}`, links: p.linksCount }));

fs.writeFileSync(path.join(HERE, 'file-report.json'), JSON.stringify(report, null, 2));
console.log('FILE-URL:', rootUrl);
console.log('pages checked:', report.pages.length);
console.log('failing css/link checks:', JSON.stringify(failingCss, null, 1));
console.log('local network failures:', fileFails.length, 'runtime exceptions:', exceptions.length, 'local console errors:', localConsole.length, 'external fonts blocked:', report.summary.external_fonts_blocked);
console.log('navigations:', JSON.stringify(report.navigations.map(n => ({ label: n.label, url: n.url, ok: !!n.h1 || n.hash })), null, 1));
console.log('anchor:', JSON.stringify(anchorInfo));

// --- очистка ---
try { ws.close(); } catch (e) { /* ignore */ }
try { spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch (e) { /* ignore */ }
try { chrome.kill(); } catch (e) { /* ignore */ }
if (process.platform === 'win32') {
  const marker = path.basename(profile);
  const ps = `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like '*${marker}*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }`;
  try { spawnSync('powershell', ['-NoProfile', '-Command', ps], { stdio: 'ignore', windowsHide: true }); } catch (e) { /* ignore */ }
}
await sleep(800);
try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 400 }); } catch (e) { /* ignore */ }
process.exit(0);

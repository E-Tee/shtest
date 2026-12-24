# «Шунгит» — site 3_0 · тема A «Глубина карьера»

Самостоятельный локальный статический сайт Кондопожского шунгитного завода (shungite.spb.ru):
**31 индексируемая страница + 404.html** в полностью тёмной графитовой теме A «Глубина карьера»:
фон `#0D0E0F`, поверхности `#16181A`/`#111315`/`#1E2124`, текст `#ECEAE4`, вторичный `#C9CDD1`,
приглушённый `#A3A8AD`, янтарь `#E3A857` / hover `#F0BB73`. Тексты, структура URL, заголовки и SEO
унаследованы без изменений от site 2_0 (C v2 + page-meta.csv + schema-notes.md); дизайн — по пакету
`AGENTS/artifacts/design/site3-a/` (README, design-tokens.css, page-patterns.md, image-map.md, acceptance.md).

## Как открыть локально

**Вариант 1 — без сервера, двойным кликом.** Откройте `site 3_0/index.html` в браузере
(`file:///…/site%203_0/index.html`). После сборки все `href`/`src` относительные, поэтому стили,
скрипт, фото и переходы по меню/карточкам/крошкам/якорям работают по `file://`.

**Вариант 2 — через локальный HTTP-сервер** (работает так же; URL повторяют структуру каталогов):

```powershell
# из корня проекта
python -m http.server 8000 --directory "site 3_0"
# затем http://127.0.0.1:8000/
```

Оба варианта проверены в headless Chrome (`check.py`, `visual_check.mjs`, `file_check.mjs`).
Внутренние ссылки ведут на файлы `…/index.html`: по `file://` это обязательно, на хостинге с
правилом `/path/index.html` → 301 `/path/` даст один редирект на «красивый» URL (SEO-бриф §6.1).

## Сборка и проверки

Все команды — из корня проекта. Нужен Python 3.10+ (для сборки OG-обложки — Pillow; при его отсутствии
остаётся ранее собранный `og-cover.jpg`), для браузерных проверок — Node.js 22+ и Chrome/Edge.

```powershell
python "site 3_0/_build/build.py"            # пересобрать 32 HTML, токены, theme-a.css, 8 фото, OG-обложку
python "site 3_0/_build/check.py"            # структурная/SEO/ассетная самопроверка → _build/qa-report.json
node   "site 3_0/_build/visual_check.mjs"    # headless Chrome (HTTP): скриншоты, адаптив, контраст, интерактив
node   "site 3_0/_build/file_check.mjs"      # headless Chrome (file://): CSS, ресурсы, меню, навигация
python "site 3_0/_build/make_og_cover.py"    # пересобрать OG-обложку 1200×630 отдельно (опционально)
```

`build.py`:
- копирует `AGENTS/artifacts/design/site3-a/design-tokens.css` → `assets/css/design-tokens.css`
  (токены тёмной темы A; `site.css` — унаследованный слой site 2_0, не переписывается);
- собирает `assets/css/theme-a.css` из **8 CSS-блоков §3** `page-patterns.md` (3.1–3.8, порядок сохраняется);
  слой подключается в `<head>` **после** `site.css` и перекрывает legacy, включая адденды v1.2/v1.3;
- копирует 8 иллюстративных JPG из `reference/src/assets/*.jpg` → `assets/img/photo-*.jpg`
  (`block`, `gravel`, `sand`, `quarry`, `warehouse`, `plant`, `pond`, `lake`), удаляет старый placeholder;
- собирает `assets/img/og-cover.jpg` 1200×630 из `photo-block.jpg` (тёмный кроп, затемнение слева,
  янтарная линия, «Кондопожский шунгитный завод» / «Шунгит · Карелия»);
- переписывает корневые `href`/`src` в относительные (`relativize_html`), копирует robots/sitemap/redirects.

## Состав

```
site 3_0/
├─ index.html, 404.html
├─ robots.txt, sitemap.xml, redirects.csv
├─ README.md
├─ assets/
│  ├─ css/design-tokens.css   # токены site3-a (тёмная схема по умолчанию, color-scheme: dark)
│  ├─ css/site.css            # унаследованные компоненты/раскладка site 2_0 (не переписывается)
│  ├─ css/theme-a.css         # слой темы A из page-patterns.md §3 (8 блоков, идёт последним)
│  ├─ js/site.js              # меню/dialog/бургер v1.3, FAQ, формы + progressive reveal §3.8
│  └─ img/                    # photo-block/gravel/sand/quarry/warehouse/plant/pond/lake.jpg + og-cover.jpg
├─ catalog/, blog/, shungit-kupit/, o-zavode/ … /index.html
└─ _build/                    # генератор, проверки, отчёты (в продакшн-выкладку не входит)
```

### Карта страниц (31 + 404)

Та же, что в site 2_0: `/`; `/o-zavode/` (+ якорь `#proizvodstvo` внутри); `/dobycha-shungita-v-karelii/`;
`/dokumenty-i-sertifikaty/`; `/shungit-kupit/` и 3 города; `/shungit-ot-proizvoditelya/`; `/shungit-optom/`;
`/catalog/` и 10 категорий (`shungitovaya-lapsha`, `slanecz-shungita`, `shungitovaya-bruschatka`,
`bulyzhniki-shungita`, `glyby-shungita`, `kamni-dlya-akvariuma`, `kamni-dlya-kolodczev`, `shungit-dlya-vody`,
`plitka-iz-shungita`, `kroshka-shungita`); `/blog/` и 5 статей; `/dostavka/`, `/oplata/`, `/faq/`, `/kontakty/`;
`404.html`. Это 31 `index.html` + `404.html`; якорь `#proizvodstvo` не отдельный файл.

## Тема A — что реализовано

- **Токены/шрифты:** `color-scheme: dark`, база `#0D0E0F`, поверхности `#16181A`/`#111315`/`#1E2124`;
  Montserrat 700/800/900 (заголовки), Inter 400/500/600 (body/UI), IBM Plex Mono 400/500 (метки, номера,
  mono-цифры) через Google Fonts (`display=swap`) с системным fallback; `theme-color` `#0D0E0F`;
  favicon — inline SVG (графитовый квадрат + янтарный знак A).
- **Шапка/меню:** тёмное стекло `rgba(13,14,15,.90)` + `blur(18px) saturate(1.25)` (fallback — непрозрачный
  `#0D0E0F`), светлые знак+название, nav `#C9CDD1`/hover amber/current amber-подчёркивание; механика v1.3
  сохранена: бургер 44×44 из 3 линий без текста (`aria-label="Открыть меню"`), тот же DOM-узел переносится
  в `.nav-drawer__bar`, морфится в X, закрывает меню и возвращается в шапку; `<dialog>` с тёмным стеклом
  `rgba(13,14,15,.96)` + `blur(24px) saturate(1.25)`, Esc/focus-trap/возврат фокуса/блокировка скролла.
  В `<head>` — `<noscript>`-фолбэк навигации для <1200 (nav раскрывается списком, бургер/меню скрыты).
- **Бренд:** inline SVG-знак A (`.wordmark__mark`) + реальное название «Кондопожский шунгитный завод» в
  header, drawer-баре и футере (`.footer-brand`); `logo.jpg`/`placeholder-logo.jpg` не используются.
- **Hero главной:** фон `photo-block.jpg` (`.hero__bg`, `alt=""`, `aria-hidden`, `fetchpriority="high"`),
  два тёмных градиента, три слоя `.hero__strata`, H1 Montserrat 900: 72px (1440–1200), 56px (768–820), 40px (390–767), на ≤479 — clamp 32.96–40px (320/360/375/390: 32.96/37.08/38.625/40px; без разрыва слов), лид `#C9CDD1`, две CTA
  (amber/outline); `.hero__media` удалён.
- **Секции:** декоративная нумерация `.section-index` (`01 —`, `02 —`, …) **удалена по запросу пользователя**
  (v3.1: 0 узлов во всех 32 HTML; CSS-правила остались неиспользуемыми в `theme-a.css`, сверка с D3 сохранена);
  `.section--inset` — полосы `#111315` с 1px рамками; нумерация карточек каталога `01…10` и TOC сохранены;
  тёмные карточки/таблицы/FAQ/формы/CTA-band/link-band/футер.
- **Фото и страты (image-map.md, 8 уникальных фото, 22 страницы с фото):** главная hero → `photo-block`,
  `#production` bento → `photo-plant`, `#about` → `photo-warehouse`; карточки/hero категорий: только
  «Глыбы» → `block`, «Крошка» → `sand`, «Шунгит для воды» → `lake`, остальные 7 категорий → `.media__box--strata`
  (без `<img>`/тега `[ФОТО]`); статьи: `chto-eto→block`, `primenenie→pond`, `svoystva→gravel`,
  `kachestvo→sand`, `proizvoditeli→quarry`; о заводе/производитель → `plant`, добыча/Карелия → `quarry`,
  СПб → `warehouse`, Москва → `gravel`; карта в контактах — `.media__box--strata.media__box--map` с тегом
  `[КАРТА]` и прежней подписью. Alt описательные, без ложной локации; карточные фото grayscale .35→0 + zoom
  на hover (700ms, hover-capable), hero — eager, карточки — lazy.
- **Прогрессивный reveal:** в `site.js` IIFE из §3.8 — `html.js-reveal` + IntersectionObserver на
  `.section-head, .card, .tile, .fact, .info-card, .flow__step, .cta-band, .link-band, .related-link`;
  при `prefers-reduced-motion`/отсутствии IO/ошибке JS контент видим. Без JS `html.js-reveal` не ставится.
- **OG-обложка:** `assets/img/og-cover.jpg` 1200×630 (JPEG), `og:image`/`twitter:image` =
  `https://shungite.spb.ru/assets/img/og-cover.jpg`, `og:image:width=1200`, `height=630`;
  `og:image:alt` — «Кондопожский шунгитный завод — шунгит из Карелии». На 404 OG-изображение не выводится.
- **SHOULD-FIX v3 (24.12.2026):** мобильный H1 главной на ≤479 — `clamp(1.95rem, 10.3vw, 2.5rem)` + обычные правила переноса (слово «Кондопожский» не рвётся, выход за контейнер исключён; см. `homeTitleCheck` в visual-отчёте); при пустом submit страница прокручивается к началу `.form__errors` (`.form__errors` ниже шапки, верх и первый пункт видны), фокус остаётся на первом невалидном поле; при клике по пункту сводки поле центрируется (`scrollIntoView({block:"center", behavior:"instant"})`); у полей есть `scroll-margin-top`, поэтому label и сообщение не уходят под sticky-шапку. В сводке согласие подписано кратко «Согласие на обработку персональных данных» (полный label на странице не менялся). Проверено на 320/390/768; см. `formValidation`. Правки — в конце `assets/css/site.css` и в `assets/js/site.js`; `theme-a.css`/`design-tokens.css` не менялись.
- **v3.1 (24.12.2026):** по прямому запросу пользователя декоративные `.section-index` (`01 —`, `02 —` …) удалены из генератора (`site 3_0/_build/site_common.py`) и всех 32 HTML: было 144 узла на 31 странице → 0 узлов, 0 вхождений `section-index`, 0 текстов `NN —`; H1/H2/H3, тексты, структура, ID, ссылки и SEO не изменились (0 расхождений baseline). Это отклонение от D3 (§2 аддендума A): CSS-правила `.section-index` оставлены в `theme-a.css` неиспользуемыми, чтобы точное совпадение с артефактом сохранялось. Нумерация карточек каталога `01…10` и TOC не затронута.
- **Неизменные инварианты:** 31 страница + 404; тексты/цены/ссылки/alt-смысл/JSON-LD/структура заголовков
  H1–H3; canonical/robots/sitemap/redirects; формы — клиентская валидация + честная заметка «Отправка формы
  пока не подключена…» без отправки; FAQ — нативные `<details>`; значения H2-аутлайна и SEO-теги совпадают
  с `site 2_0` и `page-meta.csv`.

## Честные ограничения и риски

1. **Фото иллюстративные.** 8 JPG взяты из `reference/src/assets` как дизайн-материал A (не документальные
   подтверждения площадок). Alt не утверждает «наше месторождение/наш склад». Перед публичным запуском —
   подтвердить лицензию/происхождение и при необходимости заменить на съёмку завода (слоты — image-map.md;
   при отказе от кадра слот меняется на `.media__box--strata`, а не на другой файл).
2. **TODO из копи-дека C v2 сохранены:** доставка, оплата, документы, часть цен/характеристик, реквизиты,
   e-mail и т.д. не придумывались; неподтверждённые места — нейтральные заметки «Информация уточняется»
   (реестр 180 строк / 199 маркеров — в `site 2_0` → `AGENTS/artifacts/dev/implementation-log.md`, приложение A;
   копия `_build/todo-register.md`).
3. **Формы не подключены:** 21 форма — разметка + клиентская валидация; `action`/`method` отсутствуют,
   данные никуда не уходят; ссылка на политику ПД не выводится (URL — TODO).
4. **301 и 404 на хостинге:** `redirects.csv` (19 правил) — копия из SEO; статика не умеет 301 сама.
   Нужны серверные правила `/path` → `/path/`, `/path/index.html` → `/path/`, `http`→`https`, `www`→без `www`,
   отдача `404.html` со статусом 404. `404.html` с относительными путями корректен при открытии файла/`/404.html`;
   для произвольного глубокого URL потребуется `<base>`/настройка сервера.
5. **OG-обложка:** собрана Pillow из `photo-block.jpg` системным шрифтом Segoe UI Bold (кириллица проверена);
   при отсутствии шрифта/Pillow остаётся чистый кроп либо ранее собранный файл. Соцсети-превью не проверялись.
6. **Шрифты Google Fonts** внешние: без сети/в офлайне срабатывает системный fallback-стек
   (`Segoe UI`/`Arial`/`system-ui`/`ui-monospace`), кириллица читаема. `font-display: swap`.
7. **`backdrop-filter`:** в Chrome/Edge стекло видно; без поддержки — непрозрачный `#0D0E0F` (правило
   fallback в CSS); не проверялось в браузере с принудительно отключённой поддержкой.
8. **Проверки:** автоматические (HTTP + file://, 119 замеров на 7 ширинах, 126 строк геометрии, 74 PNG)
   — 0 нарушений/ошибок консоли; ручной визуальный просмотр скриншотов моделью-исполнителем не выполнялся.
 200% zoom, полный Tab-прогон, Firefox/Safari, печать/forced-colors — не автоматизированы.
9. **Служебные файлы:** `_build/` и README не предназначены для индексации; при деплое их можно исключить.

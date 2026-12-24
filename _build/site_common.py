# -*- coding: utf-8 -*-
"""Общие утилиты генератора статического сайта «Шунгит» (site 2_0).

Только стандартная библиотека Python. Запуск: python build.py (см. README).
"""
import csv
import html
import json
import re
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent.parent          # site 2_0
WORK_DIR = SITE_DIR.parent                                 # L:\Работа\Сайт шунгит
ART_DIR = WORK_DIR / "AGENTS" / "artifacts"
COPY_DIR = ART_DIR / "copy"
SEO_DIR = ART_DIR / "seo"
DESIGN_DIR = ART_DIR / "design" / "site3-a"

BASE = "https://shungite.spb.ru"
BRAND = "Кондопожский шунгитный завод"
PHONE_DISPLAY = "+7 (921) 326-26-53"
PHONE_HREF = "tel:+79213262653"
PHONE_SCHEMA = "+7-921-326-26-53"
TELEGRAM_URL = "https://t.me/Shungite_Spb"
WHATSAPP_URL = "https://wa.me/+79213262653"
EMAIL_TODO = None
YEAR = 2026

# ---------------------------------------------------------------------------
# Фотоматериалы темы A «Глубина карьера» (image-map.md): 8 иллюстративных JPG
# из reference/src/assets — копируются в site 3_0/assets/img/photo-*.jpg.
# ---------------------------------------------------------------------------
PHOTOS = {
    "block": ("photo-block.jpg", 1888, 1248, "Блок шунгита на тёмном фоне"),
    "gravel": ("photo-gravel.jpg", 1888, 1248, "Гранулированная фракция шунгита крупным планом"),
    "sand": ("photo-sand.jpg", 1888, 1248, "Мелкая фракция шунгитовой породы крупным планом"),
    "quarry": ("photo-quarry.jpg", 2048, 1152, "Уступы карьерной выработки"),
    "warehouse": ("photo-warehouse.jpg", 2048, 1152, "Складское помещение"),
    "plant": ("photo-plant.jpg", 2048, 1152, "Дробильно-сортировочная линия"),
    "pond": ("photo-pond.jpg", 1888, 1248, "Пейзаж с прудом"),
    "lake": ("photo-lake.jpg", 2048, 1152, "Пейзаж лесного озера"),
}

# Слоты, для которых по image-map.md фото не предусмотрено → strata.
CAT_PHOTO = {
    "glyby-shungita": "block",
    "kroshka-shungita": "sand",
    "shungit-dlya-vody": "lake",
}
ARTICLE_PHOTO = {
    "shungit-chto-eto": ("block", None),
    "shungit-primenenie": ("pond", None),
    "svoystva-i-primenenie-shungita": ("gravel", "Фактура шунгитовой породы крупным планом"),
    "kak-proverit-kachestvo-shungita": ("sand", "Фактура мелкой шунгитовой фракции крупным планом"),
    "proizvoditeli-shungita": ("quarry", None),
}


def photo_img(photo_key, alt=None, eager=False, decorative=False, cls="media__img", fetchpriority=False):
    """<img> для фото-слота по image-map.md (без placeholder-логотипа)."""
    fname, w, h, default_alt = PHOTOS[photo_key]
    if decorative:
        alt_html = ' alt="" aria-hidden="true"'
    else:
        alt_html = f' alt="{attr(alt or default_alt)}"'
    loading = ' loading="eager"' if eager else ' loading="lazy"'
    fp = ' fetchpriority="high"' if fetchpriority else ''
    return (
        f'<img class="{cls}" src="/assets/img/{fname}" width="{w}" height="{h}"'
        f'{alt_html}{loading}{fp} decoding="async">'
    )


SVG_MARK = (
    '<svg class="wordmark__mark" viewBox="0 0 32 32" fill="none" stroke="currentColor" '
    'stroke-width="1.5" aria-hidden="true" focusable="false">'
    '<path d="M4 22 12 6l6 10 4-5 6 11H4Z"/>'
    '<path d="M12 6v16M18 16v6" opacity=".6"/></svg>'
)

# ---------------------------------------------------------------------------
# Метаданные страниц (page-meta.csv) — title, description, H1, H2 outline...
# ---------------------------------------------------------------------------
def load_meta():
    meta = {}
    order = []
    with open(SEO_DIR / "page-meta.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            url_path = row["url_path"].strip()
            row = {k: (v or "").strip() for k, v in row.items()}
            row["h2_list"] = [s.strip() for s in row["h2_outline"].split(";") if s.strip()]
            meta[url_path] = row
            order.append(url_path)
    return meta, order


# ---------------------------------------------------------------------------
# Парсер копи-деков: url -> {section: [(line_no, key, value), ...]}
# ---------------------------------------------------------------------------
DECKS = [
    "copy-deck-main.md",
    "copy-deck-commercial.md",
    "copy-deck-catalog.md",
    "copy-deck-info.md",
    "copy-deck-blog.md",
]

KNOWN_KEYS = [
    "Карточки (цены сайта на 17.12.2026)",
    "Карточки (цены на 17.12.2026)",
    "Вторичная CTA",
    "Вторичное действие",
    "Карточка «Доставка»", "Карточка «Самовывоз»", "Карточка «Оплата»",
    "Карточка «Склад»", "Карточка «Оптовый заказ»",
    "Плитка «Калибры»", "Плитка «Цикл»", "Плитка «Склад»", "Плитка «Факт»",
    "Цена на 17.12.2026",
    "H1", "H2", "Лид", "Текст", "CTA", "MICRO", "Карточка", "Карточки",
    "Ссылка", "Ссылки", "Схема", "Этапы", "Условия", "Факт", "Поля",
    "Альтернатива", "Параметры", "TOC", "Подпись", "Медиа", "Телефон",
    "Telegram", "WhatsApp", "E-mail", "Адрес", "Согласие", "Плитки",
    "Вопрос", "Ответ",
]


def parse_copy_decks():
    pages = {}
    for deck in DECKS:
        cur_url = None
        cur_sec = None
        with open(COPY_DIR / deck, encoding="utf-8") as f:
            for no, raw in enumerate(f, 1):
                line = raw.rstrip("\n").rstrip("\r")
                m = re.match(r"^##\s+(/\S*)\s+—", line)
                if m:
                    cur_url = m.group(1)
                    pages.setdefault(cur_url, {})
                    cur_sec = None
                    continue
                m = re.match(r"^###\s+([^\s—]+)", line)
                if m and cur_url is not None:
                    cur_sec = m.group(1)
                    pages[cur_url].setdefault(cur_sec, [])
                    continue
                if cur_url is None or cur_sec is None or not line.strip():
                    continue
                key = None
                value = line.strip()
                for k in KNOWN_KEYS:
                    if line.startswith(k + ":") or line.startswith(k + ": "):
                        key = k
                        value = line[len(k) + 1:].strip()
                        break
                pages[cur_url][cur_sec].append((no, key, value))
    return pages


def sec_lines(pages, url, section):
    return pages.get(url, {}).get(section, [])


def sec_values(pages, url, section, key=None):
    out = []
    for no, k, v in sec_lines(pages, url, section):
        if key is None or k == key:
            out.append((no, k, v))
    return out


def sec_texts(pages, url, section, key="Текст"):
    return [v for no, k, v in sec_lines(pages, url, section) if k == key]


def parse_faq(pages, url, section):
    """Возвращает [(no, вопрос, ответ)] из строк «Вопрос: ... Ответ: ...»."""
    out = []
    for no, k, v in sec_lines(pages, url, section):
        if k != "Вопрос" and not v.startswith("Вопрос:"):
            continue
        m = re.match(r"^(?:Вопрос:\s*)?(.*?)\s+Ответ:\s*(.*)$", v, re.S)
        if m:
            out.append((no, m.group(1).strip(), m.group(2).strip()))
    return out


# ---------------------------------------------------------------------------
# Очистка текста от TODO и редакторских ремарок
# ---------------------------------------------------------------------------
TODO_RE = re.compile(r"\{\{TODO[^{}]*\}\}")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[А-ЯЁ«A-Z0-9])")

# Явные редакторские инструкции верстальщику/владельцу (не текст для посетителя)
INSTR_RE = re.compile(
    r"^(?:Не\s+(?:заявлять|обещать|переносить|приравнивать|выводить|размещать|включать|"
    r"добавлять|заполнять|публиковать|придумывать|выдумывать|трактовать|подменять|"
    r"смешивать|переносить|использовать|обещать)|"
    r"Подтвердить\b|Подтвердите\b|Уточнить\b|Проверить\b|Согласовать\b|Запросить\b|"
    r"До публикации\b|Добавить\b|Использовать\b|Проверять\b)"
)
# Внутренние/технические пометки, которых не должно быть на странице
INTERNAL_RE = re.compile(
    r"SEO-бриф|SEO-outline|SEO-структур|копи-дек|Store API|HTTP\s*\d{3}|возвращает\s+\d{3}|"
    r"возвращает\s+HTTP|картой секций|В структуре проекта|в структуре проекта|"
    r"структуре проекта|исходных заметках|В исходных заметках|прежних материалах|"
    r"проектных материалах|локальных материалах|исходных материалах|"
    r"в предоставленных источниках|В предоставленных источниках|"
    r"в предоставленных материалах|На проверенных публичных|на проверенных публичных|"
    r"на проверенной странице|На проверенной странице|публичных разделах|"
    r"в текущих публичных|доступных материалах|в материалах:|"
    r"В локальном SEO|в локальных материалах|в локальных данных|"
    r"в текущей карточке не описаны|в текущей карточке|в описании той же страницы|"
    r"Текущая публичная страница|Текущий URL|Публичная страница|"
    r"Публичных правил|не удалось проверить|не была доступна|"
    r"в проверенных|В проверенных|на текущем публичном сайте|"
    r"на доступной странице|На доступной публичной странице|"
    r"в деталях страницы|В деталях страницы|В селекторе текущей карточки|"
    r"Проверено\s+17\.12\.2026|на дату проверки|проверки 17\.12\.2026"
)

TODO_NOTE_PLAIN = "Информация уточняется. Уточните у завода по телефону +7 (921) 326-26-53."
TODO_NOTE_HTML = (
    '<p class="note-todo"><strong>Информация уточняется.</strong> '
    '<a class="link" href="/kontakty/">Уточните у завода</a></p>'
)


def split_sentences(text):
    return [s.strip() for s in SENT_SPLIT_RE.split(text.strip()) if s.strip()]


def clean_text(text, stats=None, ctx=None):
    """Очищает строку копи-дека.

    Возвращает (текст, had_todo). Предложения с {{TODO}} или внутренними
    пометками опускаются; если после очистки ничего не осталось, но TODO был —
    вызывающий код выводит нейтральную заметку «Информация уточняется».
    """
    if text is None:
        return "", False
    raw = text.strip()
    had_todo = "{{TODO" in raw
    # убрать markdown-код вокруг путей
    raw = raw.replace("`", "")
    sents = split_sentences(raw)
    kept = []
    for s in sents:
        if "{{TODO" in s:
            continue
        if INTERNAL_RE.search(s):
            continue
        if INSTR_RE.search(s):
            continue
        kept.append(s.strip())
    out = " ".join(kept).strip()
    out = re.sub(r"\s+", " ", out)
    out = out.replace(" .", ".").replace(" ,", ",").replace(" :", ":")
    # последствия удаления предложений: висящее «;»/«:» в конце
    out = re.sub(r"[\s;:,—–-]+$", "", out).strip()
    if out:
        out = out[0].upper() + out[1:] if out[0].islower() else out
    return out, had_todo


# ---------------------------------------------------------------------------
# HTML-хелперы
# ---------------------------------------------------------------------------
def esc(text):
    return html.escape(str(text), quote=True)


def attr(text):
    return html.escape(str(text), quote=True)


ICONS = {
    "arrow-right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "arrow-left": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "chevron-down": '<path d="M6 9l6 6 6-6"/>',
    "chevron-right": '<path d="M9 6l6 6-6 6"/>',
    "phone": '<path d="M6.5 3.5h3l1.5 4-2 1.5a12 12 0 0 0 5.5 5.5l1.5-2 4 1.5v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.5 5.7 2 2 0 0 1 6.5 3.5z"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "download": '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7"/>',
    "alert": '<path d="M12 4l9 16H3L12 4zM12 10v4.5M12 17.5v.2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.2"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
}


def icon(name, cls=""):
    # ведущий пробел обязателен: атрибут class идёт сразу после имени тега <svg …>
    cls_attr = ("icon " + cls).strip()
    cls_attr = f' class="{cls_attr}"'
    return (
        f'<svg{cls_attr} viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
        f'focusable="false" stroke="currentColor" fill="none" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
    )


def e(text):
    """Экранирует и экранирует кавычки-ёлочки как есть."""
    return esc(text)


# ---------------------------------------------------------------------------
# Ссылки и автолинковка внутренних путей
# ---------------------------------------------------------------------------
# будет заполнено после загрузки метаданных/каталога
LINK_NAMES = {}


def set_link_names(names):
    LINK_NAMES.clear()
    LINK_NAMES.update(names)


def linkify(text):
    """Превращает внутренние пути и конструкции «→ /path/» в ссылки.

    На вход — обычный (неэкранированный) текст; на выход — безопасный HTML.
    """
    s = esc(text)
    # 1) «ТЕКСТ → /path/#anchor» — ссылка на фразу перед стрелкой, если она короткая
    def arrow_repl(m):
        label = m.group(1).strip(" .;:,—-–")
        path = m.group(2)
        if not label or len(label) > 60 or "\n" in label:
            name = LINK_NAMES.get(path.split("#")[0], path)
            prefix = (label + " — ") if label else ""
            return prefix + f'<a class="link" href="{attr(path)}">{esc(name)}</a>'
        return f'<a class="link" href="{attr(path)}">{label}</a>'
    # фраза перед стрелкой: от начала строки/после «. »/«; »/«: » до →
    s = re.sub(
        r"(?:^|(?<=[.;:]\s)|(?<=[.;:]))([^.!?;:]{1,80}?)\s*→\s*(/(?:[A-Za-z0-9_\-]+/)*(?:#[A-Za-z0-9_\-]+)?)",
        lambda m: (m.group(0)[: len(m.group(0)) - len(m.group(1))].strip(" ") + " " if m.group(0)[0] in " .;:" else "") + arrow_repl(m),
        s,
    )
    # 2) остальные «→ /path» (без текста-метки перед стрелкой)
    s = re.sub(
        r"→\s*(/(?:[A-Za-z0-9_\-]+/)*(?:#[A-Za-z0-9_\-]+)?)",
        lambda m: f'<a class="link" href="{attr(m.group(1))}">{esc(LINK_NAMES.get(m.group(1).split("#")[0], m.group(1)))}</a>',
        s,
    )
    # 3) голые внутренние пути /catalog/..., /blog/..., /o-zavode/#... и т.п.
    def bare_repl(m):
        path = m.group(0)
        if path.startswith("//") or path == "/":
            return path
        return f'<a class="link" href="{attr(path)}">{esc(LINK_NAMES.get(path.split("#")[0], path))}</a>'
    s = re.sub(
        r"(?<![\w=\"'/])(/(?:[a-z0-9\-]+/)+(?:#[A-Za-z0-9_\-]+)?|/o-zavode/#proizvodstvo)(?![\w/])",
        bare_repl,
        s,
    )
    return s


# ---------------------------------------------------------------------------
# Мелкие строительные блоки
# ---------------------------------------------------------------------------
def h2(text, hid=None, cls="section-title"):
    id_attr = f' id="{attr(hid)}"' if hid else ""
    return f'<h2{id_attr} class="{cls}">{esc(text)}</h2>'


def h3(text, hid=None, cls="sub-title"):
    id_attr = f' id="{attr(hid)}"' if hid else ""
    return f'<h3{id_attr} class="{cls}">{esc(text)}</h3>'


def micro(text, cls=""):
    c = ("micro " + cls).strip()
    return f'<p class="{c}">{esc(text)}</p>'


def section_head(micro_text=None, title=None, lead=None, hid=None, cls="section-head"):
    out = [f'<header class="{cls}">']
    if micro_text:
        out.append(f'<p class="micro">{esc(micro_text)}</p>')
    if title:
        out.append(h2(title, hid) if hid else h2(title))
    if lead:
        out.append(f'<p class="lede">{linkify(lead)}</p>')
    out.append("</header>")
    return "".join(out)


def clean_paras(raw_texts, link=True, note_on_empty_todo=True):
    """Превращает список строк «Текст: ...» в <p>; TODO -> заметка."""
    out = []
    for raw in raw_texts:
        txt, had_todo = clean_text(raw)
        if txt:
            out.append(f"<p>{linkify(txt) if link else esc(txt)}</p>")
        elif had_todo and note_on_empty_todo:
            out.append(TODO_NOTE_HTML)
    return "\n".join(out)


def note_todo(html_text=None):
    return html_text or TODO_NOTE_HTML


def media(ratio="4x3", photo=None, alt=None, eager=False, cls=""):
    """Медиа-слот темы A: фото по image-map.md либо CSS-страты (без placeholder-логотипа)."""
    fig_cls = f"media media--{ratio} {cls}".strip()
    if photo:
        inner = f'<div class="media__box">{photo_img(photo, alt=alt, eager=eager)}</div>'
    else:
        inner = '<div class="media__box media__box--strata" aria-hidden="true"></div>'
    return (
        f'<figure class="{fig_cls}">'
        f'{inner}'
        f"</figure>"
    )


def btn(label, href, variant="primary", cls="", icon_after=None):
    ic = f" {icon(icon_after)}" if icon_after else ""
    return f'<a class="btn btn--{variant} {cls}".strip() href="{attr(href)}">{esc(label)}{ic}</a>'


def link_standalone(label, href, icon_name="arrow-right"):
    return f'<a class="link link--standalone" href="{attr(href)}">{esc(label)} {icon(icon_name)}</a>'


def link_inline(label, href):
    return f'<a class="link" href="{attr(href)}">{esc(label)}</a>'


def breadcrumbs_html(items):
    """items: [(name, path)] — последний пункт текущая страница."""
    lis = []
    for i, (name, path) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li><span aria-current="page">{esc(name)}</span></li>')
        else:
            lis.append(f'<li><a href="{attr(path)}">{esc(name)}</a></li>')
    return (
        '<nav class="breadcrumbs container" aria-label="Хлебные крошки">'
        "<ol>" + "".join(lis) + "</ol></nav>"
    )


# ---------------------------------------------------------------------------
# Оболочка: шапка, мобильное меню, подвал
# ---------------------------------------------------------------------------
NAV = [
    ("Каталог", "/catalog/", "catalog"),
    ("Купить шунгит", "/shungit-kupit/", "kupit"),
    ("Опт", "/shungit-optom/", "optom"),
    ("О заводе", "/o-zavode/", "zavod"),
    ("Блог", "/blog/", "blog"),
    ("Контакты", "/kontakty/", "kontakty"),
]


def nav_state_for(url_path):
    """Возвращает {nav_key: 'page'|'parent'}."""
    st = {}
    if url_path == "/catalog/":
        st["catalog"] = "page"
    elif url_path.startswith("/catalog/"):
        st["catalog"] = "parent"
    if url_path == "/shungit-kupit/":
        st["kupit"] = "page"
    elif url_path.startswith("/shungit-kupit/") or url_path == "/shungit-ot-proizvoditelya/":
        st["kupit"] = "parent" if url_path != "/shungit-ot-proizvoditelya/" else "parent"
    if url_path == "/shungit-optom/":
        st["optom"] = "page"
    if url_path == "/o-zavode/":
        st["zavod"] = "page"
    elif url_path in ("/dobycha-shungita-v-karelii/", "/dokumenty-i-sertifikaty/"):
        st["zavod"] = "parent"
    if url_path == "/blog/":
        st["blog"] = "page"
    elif url_path.startswith("/blog/"):
        st["blog"] = "parent"
    if url_path == "/kontakty/":
        st["kontakty"] = "page"
    return st


def header_html(url_path):
    st = nav_state_for(url_path)
    nav_links = []
    for label, href, key in NAV:
        cur = f' aria-current="{st[key]}"' if key in st else ""
        nav_links.append(f'<a href="{href}"{cur}>{esc(label)}</a>')
    drawer_items = []
    for label, href, key in NAV:
        cur = f' aria-current="{st[key]}"' if key in st else ""
        drawer_items.append(f'<li><a href="{href}"{cur}>{esc(label)}</a></li>')
    return f'''<a class="skip-link" href="#main-content">Перейти к содержимому</a>
<header class="site-header" id="site-header">
  <div class="container site-header__inner">
    <a class="wordmark" href="/" aria-label="{BRAND} — на главную">{SVG_MARK}<span class="wordmark__text">{BRAND}</span></a>
    <nav class="site-nav" aria-label="Основная навигация">{''.join(nav_links)}</nav>
    <div class="site-header__actions">
      <a class="header-phone" href="{PHONE_HREF}">{PHONE_DISPLAY}</a>
      <a class="header-phone--icon" href="{PHONE_HREF}" aria-label="Позвонить: {PHONE_DISPLAY}">{icon("phone")}</a>
      <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-haspopup="dialog" aria-label="Открыть меню">
        <span class="menu-toggle__lines" aria-hidden="true"><span></span><span></span><span></span></span>
      </button>
    </div>
  </div>
</header>
<dialog class="nav-drawer" id="mobile-menu" aria-label="Меню сайта">
  <div class="nav-drawer__inner">
    <div class="nav-drawer__bar">
      <a class="wordmark" href="/" aria-label="{BRAND} — на главную">{SVG_MARK}<span class="wordmark__text">{BRAND}</span></a>
    </div>
    <nav class="nav-drawer__nav" aria-label="Мобильная навигация">
      <ul>{''.join(drawer_items)}</ul>
    </nav>
    <div class="nav-drawer__foot">
      <a class="nav-drawer__phone" href="{PHONE_HREF}">{PHONE_DISPLAY}</a>
      <a class="btn btn--primary btn--block" href="/catalog/">Выбрать продукцию</a>
    </div>
  </div>
</dialog>'''


FOOTER_GROUPS = [
    ("Каталог", [
        ("Каталог", "/catalog/"),
        ("Шунгитовая лапша", "/catalog/shungitovaya-lapsha/"),
        ("Сланец шунгита", "/catalog/slanecz-shungita/"),
        ("Шунгитовая брусчатка (тротуарная плитка)", "/catalog/shungitovaya-bruschatka/"),
        ("Булыжники шунгита", "/catalog/bulyzhniki-shungita/"),
        ("Глыбы шунгита", "/catalog/glyby-shungita/"),
        ("Камни для аквариума", "/catalog/kamni-dlya-akvariuma/"),
        ("Камни для колодцев", "/catalog/kamni-dlya-kolodczev/"),
        ("Шунгит для воды", "/catalog/shungit-dlya-vody/"),
        ("Плитка из шунгита", "/catalog/plitka-iz-shungita/"),
        ("Крошка шунгита", "/catalog/kroshka-shungita/"),
    ]),
    ("Купить шунгит", [
        ("Купить шунгит", "/shungit-kupit/"),
        ("Шунгит купить в СПб", "/shungit-kupit/spb/"),
        ("Шунгит купить в Карелии", "/shungit-kupit/kareliya/"),
        ("Шунгит купить в Москве", "/shungit-kupit/moskva/"),
        ("Шунгит от производителя", "/shungit-ot-proizvoditelya/"),
        ("Шунгит оптом", "/shungit-optom/"),
    ]),
    ("О заводе и блог", [
        ("О заводе", "/o-zavode/"),
        ("Добыча шунгита в Карелии", "/dobycha-shungita-v-karelii/"),
        ("Документы и сертификаты", "/dokumenty-i-sertifikaty/"),
        ("Блог", "/blog/"),
        ("Шунгит: что это такое", "/blog/shungit-chto-eto/"),
        ("Применение шунгита", "/blog/shungit-primenenie/"),
        ("Свойства и применение шунгита", "/blog/svoystva-i-primenenie-shungita/"),
        ("Как проверить качество шунгита", "/blog/kak-proverit-kachestvo-shungita/"),
        ("Производители шунгита: как выбрать", "/blog/proizvoditeli-shungita/"),
    ]),
    ("Покупателям", [
        ("Доставка", "/dostavka/"),
        ("Оплата", "/oplata/"),
        ("FAQ", "/faq/"),
        ("Контакты", "/kontakty/"),
    ]),
]


def footer_html():
    groups = []
    for title, links in FOOTER_GROUPS:
        lis = "".join(f'<li><a href="{href}">{esc(label)}</a></li>' for label, href in links)
        groups.append(
            f'<div class="footer-group"><h3 class="footer-group__title micro">{esc(title)}</h3>'
            f'<ul>{lis}</ul></div>'
        )
    return f'''<footer class="site-footer on-dark">
  <div class="container">
    <a class="footer-brand" href="/">{SVG_MARK}<span class="footer-brand__name">{BRAND}</span></a>
    <section class="footer-contacts" id="footer-contacts" aria-labelledby="footer-contacts-title">
      <h2 class="footer-title" id="footer-contacts-title">Контакты завода</h2>
      <div class="addr-grid">
        <div class="addr-tile"><p class="micro">Производство</p><p>Республика Карелия, г. Кондопога, Медведегорское шоссе, д. 5.</p></div>
        <div class="addr-tile"><p class="micro">Склад</p><p>Санкт-Петербург, г. Колпино, ул. Загородная, д. 9.</p></div>
        <div class="addr-tile"><p class="micro">Телефон и мессенджеры</p><p><a href="{PHONE_HREF}">{PHONE_DISPLAY}</a><br><a href="{TELEGRAM_URL}" rel="noopener">Telegram</a> · <a href="{WHATSAPP_URL}" rel="noopener">WhatsApp</a></p></div>
        <div class="addr-tile"><p class="micro">Реквизиты</p><p>Юридические реквизиты уточняются. <a href="/kontakty/">Уточнить у завода</a></p></div>
      </div>
    </section>
    <nav class="footer-sitemap" aria-labelledby="footer-sitemap-title">
      <h3 class="micro footer-sitemap__title" id="footer-sitemap-title">Разделы сайта</h3>
      <div class="footer-groups">{''.join(groups)}</div>
    </nav>
    <p class="legal"><span>© {YEAR} {BRAND}</span><span>Информация на сайте носит справочный характер; цены и наличие уточняйте у завода.</span></p>
  </div>
</footer>'''


NOSCRIPT_HEAD = """<noscript><style>
  @media (max-width: 1199px) {
    .site-header__inner { flex-wrap: wrap; padding-block: 10px; gap: 10px 16px; }
    .site-header .site-nav { display: flex; order: 3; flex-basis: 100%; flex-wrap: wrap; gap: 4px 16px; }
    .site-header .site-nav a { font-size: 13px; }
    .menu-toggle, .nav-drawer { display: none !important; }
    .site-header__actions { margin-left: auto; }
  }
  .reveal { opacity: 1 !important; transform: none !important; }
</style></noscript>"""


def page_shell(url_path, title, desc, main_html, breadcrumbs=None, extra_head="",
               body_class="", robots=None):
    """Собирает полный HTML-документ темы A «Глубина карьера» (site 3_0)."""
    meta, _ = META
    m = meta.get(url_path, {})
    if url_path == "/404.html":
        canonical = ""
    else:
        canonical = m.get("canonical") or (BASE + url_path)
    robots_content = robots or m.get("robots") or "index,follow"
    if robots_content == "index,follow":
        robots_content = "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"
    full_title = title
    bc = breadcrumbs_html(breadcrumbs) if breadcrumbs else ""
    # v3.1 (24.12.2026): декоративные .section-index удалены по запросу пользователя —
    # main_html выводится как есть, без NN — над заголовками.
    og_image = BASE + "/assets/img/og-cover.jpg" if url_path != "/404.html" else ""
    og_type = "article" if (url_path.startswith("/blog/") and url_path != "/blog/") else "website"
    og = [
        f'<meta property="og:locale" content="ru_RU">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{attr(BRAND)}">',
        f'<meta property="og:title" content="{attr(title)}">',
        f'<meta property="og:description" content="{attr(desc)}">',
    ]
    if canonical:
        og.append(f'<meta property="og:url" content="{attr(canonical)}">')
    if og_image:
        og += [
            f'<meta property="og:image" content="{og_image}">',
            '<meta property="og:image:type" content="image/jpeg">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            '<meta property="og:image:alt" content="Кондопожский шунгитный завод — шунгит из Карелии">',
        ]
    og += [
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{attr(title)}">',
        f'<meta name="twitter:description" content="{attr(desc)}">',
    ]
    if og_image:
        og.append(f'<meta name="twitter:image" content="{og_image}">')
        og.append('<meta name="twitter:image:alt" content="Кондопожский шунгитный завод — шунгит из Карелии">')
    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' fill='%230D0E0F'/%3E"
        "%3Cpath d='M4 22 12 6l6 10 4-5 6 11H4Z' fill='none' stroke='%23E3A857' stroke-width='1.5'/%3E"
        "%3Cpath d='M12 6v16M18 16v6' fill='none' stroke='%23E3A857' stroke-width='1.5' opacity='.6'/%3E%3C/svg%3E"
    )
    canonical_tag = f'<link rel="canonical" href="{attr(canonical)}">' if canonical else ""
    return f'''<!DOCTYPE html>
<html lang="ru-RU" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{attr(desc)}">
{canonical_tag}
<meta name="robots" content="{attr(robots_content)}">
<meta name="theme-color" content="#0D0E0F">
<link rel="icon" href="{favicon}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800;900&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/design-tokens.css">
<link rel="stylesheet" href="/assets/css/site.css">
<link rel="stylesheet" href="/assets/css/theme-a.css">
{NOSCRIPT_HEAD}
{chr(10).join(og)}
{extra_head}
<script src="/assets/js/site.js" defer></script>
</head>
<body class="{body_class}">
{header_html(url_path)}
{bc}
<main id="main-content" tabindex="-1">
{main_html}
</main>
{footer_html()}
</body>
</html>
'''

META = None


# ---------------------------------------------------------------------------
# Простые компоненты, используемые несколькими шаблонами
# ---------------------------------------------------------------------------
def info_card(title, text_html, links=None):
    links_html = ""
    if links:
        links_html = '<p class="info-card__links">' + " ".join(
            f'<a class="link link--standalone" href="{href}">{esc(label)} {icon("arrow-right")}</a>'
            for label, href in links
        ) + "</p>"
    return (
        f'<article class="info-card"><h3 class="info-card__title">{esc(title)}</h3>'
        f'<p class="info-card__text">{text_html}</p>{links_html}</article>'
    )


def info_grid(cards_html):
    return f'<div class="info-grid">{"".join(cards_html)}</div>'


def cta_band(hid, heading, text, buttons, variant="accent", heading_tag="h3", heading_cls=None):
    """CTA-band. heading_tag='h3' по умолчанию: H2-слоты заняты outline из page-meta."""
    tag = heading_tag
    hcls = heading_cls or ("cta-band__title" if tag == "h2" else "cta-band__title cta-band__title--h3")
    hid_attr = f' id="{attr(hid)}"' if hid else ""
    band_cls = "cta-band cta-band--dark on-dark" if variant == "dark" else "cta-band cta-band--accent"
    btn_variants = ("ink", "outline") if variant == "accent" else ("primary", "outline")
    btns = []
    for i, (label, href) in enumerate(buttons):
        v = btn_variants[min(i, 1)]
        btns.append(f'<a class="btn btn--{v}" href="{attr(href)}">{esc(label)}</a>')
    return f'''<section class="section cta-section" aria-labelledby="{attr(hid)}-title">
  <div class="container">
    <div class="{band_cls}">
      <div class="cta-band__content">
        <{tag} id="{attr(hid)}-title" class="{hcls}">{esc(heading)}</{tag}>
        <p class="cta-band__text">{linkify(text)}</p>
      </div>
      <div class="cta-band__actions">{''.join(btns)}</div>
    </div>
  </div>
</section>'''


def link_band(hid, heading, text, buttons, heading_level=3):
    """Компактная полоса-ссылка (surface). heading_level=2/3."""
    tag = f"h{heading_level}"
    cls = "link-band__title" + ("" if heading_level == 2 else " link-band__title--h3")
    btns = []
    for i, (label, href) in enumerate(buttons):
        if i == 0:
            btns.append(f'<a class="btn btn--primary btn--compact" href="{attr(href)}">{esc(label)}</a>')
        else:
            btns.append(f'<a class="btn btn--outline btn--compact" href="{attr(href)}">{esc(label)}</a>')
    return f'''<section class="section section--band" aria-labelledby="{attr(hid)}-title">
  <div class="container">
    <div class="link-band" id="{attr(hid)}">
      <{tag} id="{attr(hid)}-title" class="{cls}">{esc(heading)}</{tag}>
      <p class="link-band__text">{linkify(text)}</p>
      <div class="link-band__actions">{''.join(btns)}</div>
    </div>
  </div>
</section>'''


def faq_block(items, group_id=None):
    """items: [(вопрос, ответ_html_or_text)] HTML-безопасные ответы уже готовы."""
    out = []
    for i, (q, a) in enumerate(items, 1):
        fid = f"{group_id or 'faq'}-item-{i}"
        out.append(
            f'<details class="faq__item" id="{fid}">'
            f'<summary class="faq__q"><span class="faq__q-text">{esc(q)}</span>'
            f'<span class="faq__icon" aria-hidden="true"></span></summary>'
            f'<div class="faq__a">{a}</div></details>'
        )
    return f'<div class="faq">{"".join(out)}</div>'


# ---------------------------------------------------------------------------
# Локальные ссылки (страницы) — для ссылок и JSON-LD
# ---------------------------------------------------------------------------
def abs_url(path):
    return BASE + path

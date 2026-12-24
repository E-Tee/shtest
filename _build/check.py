# -*- coding: utf-8 -*-
"""Автоматическая самопроверка статического сайта «Шунгит» site 3_0 — тема A «Глубина карьера».

Запуск: python _build/check.py
Результат: _build/qa-report.json и краткий вывод в консоль.
Только стандартная библиотека + BeautifulSoup (bs4).
"""
import csv
import hashlib
import json
import re
import sys
import threading
import urllib.request
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
WORK = SITE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import site_common as C

META, ORDER = C.load_meta()
ALLOWED_PHOTOS = {
    "photo-block.jpg": (1888, 1248),
    "photo-gravel.jpg": (1888, 1248),
    "photo-sand.jpg": (1888, 1248),
    "photo-quarry.jpg": (2048, 1152),
    "photo-warehouse.jpg": (2048, 1152),
    "photo-plant.jpg": (2048, 1152),
    "photo-pond.jpg": (1888, 1248),
    "photo-lake.jpg": (2048, 1152),
}
EXPECTED_IMG_TARGETS = {str((SITE / "assets/img" / n).resolve()) for n in ALLOWED_PHOTOS}
ALLOWED_TYPES = {
    "Organization", "LocalBusiness", "WebSite", "WebPage", "AboutPage", "ContactPage",
    "CollectionPage", "Blog", "ItemList", "BreadcrumbList", "FAQPage", "Question", "Answer",
    "ListItem", "PostalAddress", "Thing",
}
EXPECTED_FAQ = {
    "/", "/shungit-kupit/", "/shungit-kupit/spb/", "/shungit-kupit/kareliya/",
    "/shungit-kupit/moskva/", "/shungit-optom/",
    "/blog/svoystva-i-primenenie-shungita/", "/blog/kak-proverit-kachestvo-shungita/",
    "/blog/proizvoditeli-shungita/",
    "/dokumenty-i-sertifikaty/", "/dostavka/", "/oplata/", "/faq/",
}
EXPECTED_ITEMLIST = {
    "/", "/shungit-kupit/", "/shungit-kupit/spb/", "/shungit-kupit/kareliya/",
    "/shungit-kupit/moskva/", "/shungit-ot-proizvoditelya/", "/shungit-optom/",
    "/catalog/", "/blog/",
}
ANCHOR_URL = "/o-zavode/#proizvodstvo"

report = {"issues": [], "warnings": [], "pages": [], "global": {}, "http": {}}
issues = report["issues"]
warnings = report["warnings"]


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def add_issue(url, msg):
    issues.append(f"{url}: {msg}")


def add_warn(url, msg):
    warnings.append(f"{url}: {msg}")


def rel_file_for(url_path):
    p = url_path.strip("/")
    return (SITE / p / "index.html") if p else (SITE / "index.html")


@lru_cache(maxsize=None)
def soup_of(file_str):
    return BeautifulSoup(Path(file_str).read_text(encoding="utf-8"), "lxml")


@lru_cache(maxsize=None)
def ids_of(file_str):
    return {t.get("id") for t in soup_of(file_str).find_all(id=True)}


def check_page(url):
    m = META[url]
    f = rel_file_for(url)
    if not f.exists():
        add_issue(url, f"файл не найден: {f}")
        return
    raw = f.read_text(encoding="utf-8")
    soup = soup_of(str(f))
    main = soup.find("main")
    title = norm(soup.title.string if soup.title else "")
    h1s = soup.find_all("h1")
    h2_main = [norm(h.get_text(" ", strip=True)) for h in main.find_all("h2")] if main else []
    desc_tag = soup.find("meta", attrs={"name": "description"})
    canon_tag = soup.find("link", rel="canonical")
    robots_tag = soup.find("meta", attrs={"name": "robots"})

    # --- базовые SEO-теги ---
    if title != norm(m["title"]):
        add_issue(url, f"title не совпадает с page-meta: {title!r}")
    if len(h1s) != 1:
        add_issue(url, f"H1 не один: {len(h1s)}")
    h1_text = norm(h1s[0].get_text(" ", strip=True)) if h1s else ""
    if h1_text != norm(m["h1"]):
        add_issue(url, f"H1 не совпадает с page-meta: {h1_text!r}")
    if not desc_tag or norm(desc_tag.get("content")) != norm(m["meta_description"]):
        add_issue(url, "meta description не совпадает с page-meta")
    if not canon_tag or canon_tag.get("href") != m["canonical"]:
        add_issue(url, f"canonical не совпадает: {canon_tag.get('href') if canon_tag else None}")
    if not robots_tag or not robots_tag.get("content", "").startswith("index,follow") or "noindex" in robots_tag.get("content", ""):
        add_issue(url, f"robots некорректен: {robots_tag.get('content') if robots_tag else None}")
    if h2_main != m["h2_list"]:
        add_issue(url, f"H2 в <main> не совпадают с h2_outline.\n      ожидалось: {m['h2_list']}\n      получено:  {h2_main}")
    if soup.find("meta", attrs={"name": "keywords"}):
        add_issue(url, "неожиданный meta keywords")
    if soup.find(attrs={"hreflang": True}):
        add_issue(url, "неожиданный hreflang")

    html_tag = soup.find("html")
    if not html_tag or html_tag.get("lang") != "ru-RU":
        add_issue(url, "html lang != ru-RU")
    if not raw.lstrip().lower().startswith("<!doctype html>"):
        add_issue(url, "нет DOCTYPE html")
    if not soup.find("meta", attrs={"name": "viewport"}):
        add_issue(url, "нет viewport")
    if not main or main.get("id") != "main-content":
        add_issue(url, "main#main-content отсутствует")
    if not main or main.get("tabindex") != "-1":
        add_issue(url, "main без tabindex=-1")

    # --- Open Graph / Twitter ---
    def mt(prop, name=False):
        tag = soup.find("meta", attrs={"property": prop}) if not name else soup.find("meta", attrs={"name": prop})
        return norm(tag.get("content")) if tag else None
    if mt("og:title") != norm(m["title"]):
        add_issue(url, "og:title не совпадает с title")
    if mt("og:description") != norm(m["meta_description"]):
        add_issue(url, "og:description не совпадает с description")
    if mt("og:url") != m["canonical"]:
        add_issue(url, "og:url не совпадает с canonical")
    if mt("og:locale") != "ru_RU" or mt("og:type") not in ("website", "article"):
        add_issue(url, "og:locale/og:type некорректны")
    if mt("twitter:card", True) != "summary_large_image":
        add_issue(url, "twitter:card некорректен")
    if not mt("og:image") or not mt("twitter:image", True):
        add_warn(url, "og:image/twitter:image не заданы (заглушка OG не создавалась)")
    if mt("og:image") and not mt("og:image").startswith("https://shungite.spb.ru/"):
        add_issue(url, "og:image не абсолютный URL продакшн-домена")
    if mt("og:image") != C.BASE + "/assets/img/og-cover.jpg":
        add_issue(url, f"og:image должен вести на /assets/img/og-cover.jpg: {mt('og:image')}")
    if mt("twitter:image", True) != C.BASE + "/assets/img/og-cover.jpg":
        add_issue(url, "twitter:image должен вести на /assets/img/og-cover.jpg")
    if mt("og:image:width") != "1200" or mt("og:image:height") != "630":
        add_issue(url, "og:image:width/height должны быть 1200×630")

    # --- хлебные крошки ---
    bc = soup.find("nav", attrs={"aria-label": "Хлебные крошки"})
    if url != "/":
        if not bc:
            add_issue(url, "нет хлебных крошек")
        else:
            cur = bc.find(attrs={"aria-current": "page"})
            if not cur:
                add_issue(url, "в крошках нет aria-current")
            else:
                crumbs_visible = [norm(li.get_text(" ", strip=True).replace("/", " ")) for li in bc.find_all("li")]
                # простая проверка последнего пункта
                if not norm(cur.get_text(" ", strip=True)):
                    add_issue(url, "пустой текущий пункт крошек")
    else:
        if bc:
            add_issue(url, "крошки не должны выводиться на главной")

    # --- иерархия заголовков в main ---
    prev_level = 1
    for h in main.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]) if main else []:
        lvl = int(h.name[1])
        if lvl > prev_level + 1:
            add_issue(url, f"пропуск уровня заголовков: h{prev_level} -> h{lvl} ({norm(h.get_text())[:50]})")
        prev_level = lvl

    # --- дубли id ---
    ids = [t.get("id") for t in soup.find_all(id=True)]
    dups = sorted({x for x in ids if ids.count(x) > 1})
    if dups:
        add_issue(url, f"дублирующиеся id: {dups}")

    # --- JSON-LD ---
    ld_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    graph = []
    if len(ld_scripts) != 1:
        add_issue(url, f"ожидался 1 блок JSON-LD, найдено {len(ld_scripts)}")
    for sc in ld_scripts:
        try:
            data = json.loads(sc.string or "")
        except Exception as ex:
            add_issue(url, f"JSON-LD не парсится: {ex}")
            continue
        graph += data.get("@graph", [data])
    types = [n.get("@type") for n in graph]
    for t in types:
        if t not in ALLOWED_TYPES:
            add_issue(url, f"недопустимый тип JSON-LD: {t}")
    for n in graph:
        if not n.get("@id"):
            add_issue(url, f"узел {n.get('@type')} без @id")
        elif not str(n["@id"]).startswith("https://shungite.spb.ru/"):
            add_issue(url, f"@id не абсолютный URL продакшн-домена: {n['@id']}")
    if "Product" in types or "Offer" in types:
        add_issue(url, "Product/Offer не должны публиковаться без подтверждённых цены и фото")
    if "BlogPosting" in types or "Article" in types:
        add_issue(url, "BlogPosting/Article не должны публиковаться без подтверждённой даты")
    if "ImageObject" in types:
        add_issue(url, "ImageObject не должен размечать заглушку")
    for forbidden in ("Review", "AggregateRating", "HowTo", "MedicalWebPage"):
        if forbidden in types:
            add_issue(url, f"запрещённый тип {forbidden}")
    # обязательные типы
    required = ["Organization"]
    if url != "/":
        required.append("BreadcrumbList")
    if url == "/":
        required += ["LocalBusiness", "WebSite", "WebPage"]
    elif url == "/kontakty/":
        required += ["ContactPage", "LocalBusiness"]
    elif url == "/o-zavode/" or url == "/dobycha-shungita-v-karelii/":
        required.append("AboutPage")
    elif url in ("/shungit-kupit/", "/catalog/", "/blog/") or url.startswith("/catalog/"):
        required.append("CollectionPage")
    else:
        required.append("WebPage")
    for r in required:
        if r not in types:
            add_issue(url, f"в JSON-LD отсутствует обязательный тип {r}")
    if (url in EXPECTED_FAQ) != ("FAQPage" in types):
        add_issue(url, f"наличие FAQPage не соответствует page-meta/schema-notes ({'FAQPage' in types})")
    if (url in EXPECTED_ITEMLIST) != ("ItemList" in types):
        add_issue(url, f"наличие ItemList не соответствует плану ({'ItemList' in types})")
    if "FAQPage" in types:
        faq_node = next(n for n in graph if n.get("@type") == "FAQPage")
        qa = [(norm(q.get("name")), norm(q.get("acceptedAnswer", {}).get("text"))) for q in faq_node.get("mainEntity", [])]
        if len(qa) < 2:
            add_issue(url, "FAQPage содержит менее 2 вопросов")
        rendered = []
        for det in (main.select("details.faq__item") if main else []):
            q = norm(det.select_one(".faq__q-text").get_text(" ", strip=True))
            a = norm(det.select_one(".faq__a").get_text(" ", strip=True))
            rendered.append((q, a))
        for q, a in qa:
            if (q, a) not in rendered:
                add_issue(url, f"FAQPage Q/A не совпадает с видимым FAQ: {q[:60]!r}")
        if len(set(qa)) != len(set(rendered)):
            add_warn(url, "число пар FAQPage и видимых пар FAQ различается")
    if "BreadcrumbList" in types and url != "/":
        bcn = next(n for n in graph if n.get("@type") == "BreadcrumbList")
        crumb_items = bcn.get("itemListElement", [])
        if not crumb_items or crumb_items[-1].get("item") != m["canonical"]:
            add_issue(url, "последний пункт BreadcrumbList не совпадает с canonical")
        if bc:
            visible_names = [norm(li.get_text(" ", strip=True)) for li in bc.find_all("li")]
            ld_names = [norm(x.get("name")) for x in crumb_items]
            if visible_names != ld_names:
                add_issue(url, f"BreadcrumbList не совпадает с видимыми крошками: {ld_names} vs {visible_names}")

    # --- ссылки ---
    all_ids_cache = {}

    def target_ids(file_path):
        key = str(file_path)
        if key not in all_ids_cache:
            all_ids_cache[key] = ids_of(key) if Path(key).exists() else set()
        return all_ids_cache[key]

    page_dir = f.parent.resolve()
    site_root = SITE.resolve()

    def resolve_ref(ref):
        """Внутренняя ссылка (относительная от файла страницы) -> (абсолютный путь, fragment)."""
        sp = urlsplit(ref)
        path = unquote(sp.path)
        if path.startswith("/"):
            target = (site_root / path.lstrip("/")).resolve()
        else:
            target = (page_dir / path).resolve()
        if target.is_dir():
            target = target / "index.html"
        return target, sp.fragment

    href_count = 0
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        href_count += 1
        if href.startswith(("http://", "https://")):
            sp = urlsplit(href)
            if sp.netloc not in ("t.me", "wa.me"):
                add_issue(url, f"неожиданная внешняя ссылка: {href}")
            continue
        if href.startswith(("mailto:", "tel:")):
            continue
        if href.startswith("#"):
            frag = href[1:]
            if frag and frag not in ids_of(str(f)):
                add_issue(url, f"битый якорь {href} на текущей странице")
            continue
        if href.startswith("//"):
            add_issue(url, f"протокольно-относительная ссылка: {href}")
            continue
        if href.startswith("/"):
            add_issue(url, f"осталась корневая ссылка (не работает по file://): {href}")
        target, frag = resolve_ref(href)
        if not str(target).startswith(str(site_root)):
            add_issue(url, f"ссылка выходит за пределы site 2_0: {href}")
            continue
        if not target.exists():
            add_issue(url, f"битая внутренняя ссылка: {href}")
            continue
        if frag and frag not in target_ids(str(target)):
            add_issue(url, f"битый якорь: {href}")
    # якорные ссылки без href
    for a in soup.find_all("a"):
        if not a.get("href") and a.get("id") != "skip-link":
            add_issue(url, f"ссылка без href: {a}")

    # --- ассеты темы A ---
    local_styles = []
    for link in soup.find_all("link", href=True):
        href = link["href"]
        rels = [r.lower() for r in (link.get("rel") or [])]
        if "canonical" in rels or "icon" in rels or "alternate" in rels:
            continue
        if href.startswith("https://fonts.googleapis.com") or href.startswith("https://fonts.gstatic.com"):
            continue
        if href.startswith("data:"):
            continue
        if href.startswith(("http://", "https://")):
            add_issue(url, f"неожиданный внешний <link>: {href}")
            continue
        if href.startswith("/"):
            add_issue(url, f"осталась корневая ссылка в <link>: {href}")
        target, _ = resolve_ref(href)
        if not str(target).startswith(str(site_root)) or not target.exists():
            add_issue(url, f"битый <link>: {href}")
        if "stylesheet" in rels:
            local_styles.append(target)
    expected_styles = [(site_root / "assets" / "css" / n).resolve() for n in ("design-tokens.css", "site.css", "theme-a.css")]
    if local_styles != expected_styles:
        add_issue(url, f"порядок локальных CSS неверный (ожидается design-tokens → site → theme-a): {[str(x.name) for x in local_styles]}")
    tc = soup.find("meta", attrs={"name": "theme-color"})
    if not tc or tc.get("content") != "#0D0E0F":
        add_issue(url, "theme-color должен быть #0D0E0F")
    font_links = [l.get("href", "") for l in soup.find_all("link", href=True) if "fonts.googleapis.com/css2" in (l.get("href") or "")]
    if not font_links or not all(x in font_links[0] for x in ("Montserrat", "Inter", "IBM+Plex+Mono")):
        add_issue(url, "ссылка Google Fonts не содержит Montserrat/Inter/IBM Plex Mono")
    icon = soup.find("link", rel="icon")
    if not icon or not icon.get("href", "").startswith("data:image/svg+xml"):
        add_issue(url, "favicon должен быть inline SVG data-URI")
    ns = soup.find("noscript")
    if not ns or ".site-nav" not in str(ns):
        add_issue(url, "нет <noscript>-фолбэка навигации")
    for sc in soup.find_all("script"):
        if sc.get("type") == "application/ld+json":
            continue
        src = sc.get("src")
        if src:
            if src.startswith("/"):
                add_issue(url, f"осталась корневая ссылка в <script src>: {src}")
            if src.startswith(("http://", "https://", "//")):
                add_issue(url, f"внешний скрипт: {src}")
                continue
            target, _ = resolve_ref(src)
            if target != (site_root / "assets/js/site.js"):
                add_issue(url, f"неожиданный скрипт: {src}")
            if not target.exists():
                add_issue(url, f"битый скрипт: {src}")
            if not sc.has_attr("defer"):
                add_warn(url, "у site.js нет defer")
        else:
            add_issue(url, "inline-скрипт без type=application/ld+json")
    for im in soup.find_all("img"):
        src = im.get("src") or ""
        if src.startswith("/"):
            add_issue(url, f"осталась корневая ссылка в img src: {src}")
        target, _ = resolve_ref(src)
        if str(target) not in EXPECTED_IMG_TARGETS or not target.exists():
            add_issue(url, f"изображение не из image-map.md: {src}")
        alt = im.get("alt")
        cls = im.get("class") or []
        if alt is None:
            add_issue(url, "у img нет alt")
        elif "hero__bg" in cls:
            if alt != "" or im.get("aria-hidden") != "true":
                add_issue(url, 'hero__bg должен быть декоративным: alt="" aria-hidden="true"')
        elif not alt.strip():
            add_issue(url, f"у фото {target.name} должен быть описательный alt")
        if not im.get("width") or not im.get("height"):
            add_issue(url, "у img нет width/height")
        elif target.name in ALLOWED_PHOTOS and (str(ALLOWED_PHOTOS[target.name][0]), str(ALLOWED_PHOTOS[target.name][1])) != (im.get("width"), im.get("height")):
            add_issue(url, f"width/height не совпадают с image-map для {target.name}")
        if not im.get("decoding"):
            add_warn(url, "у img нет decoding")
        if "hero__bg" not in cls and im.get("loading") not in ("lazy", "eager"):
            add_issue(url, "у img нет loading lazy/eager")
    # --- тема A: знак, footer-brand, отсутствие section-index (v3.1), hero главной, strata/map ---
    marks = soup.select(".wordmark__mark")
    if len(marks) != 3 or not soup.select_one(".site-header .wordmark .wordmark__mark") or not soup.select_one(".nav-drawer .wordmark .wordmark__mark") or not soup.select_one(".site-footer .footer-brand .wordmark__mark"):
        add_issue(url, f"ожидалось 3 SVG-знака (header/drawer/footer-brand), найдено {len(marks)}")
    idx_nodes = soup.select(".section-index")
    if idx_nodes:
        add_issue(url, f".section-index должен отсутствовать (v3.1), найдено {len(idx_nodes)}")
    if "section-index" in raw:
        add_issue(url, "в HTML осталось упоминание section-index (v3.1)")
    if re.search(r">\s*\d{2}\s+—\s*<", raw):
        add_issue(url, "в HTML остался текст NN — над заголовком (v3.1)")
    if url == "/":
        bg = soup.select_one(".hero--home > .hero__bg")
        if not bg or not bg.get("src", "").endswith("assets/img/photo-block.jpg") or bg.get("alt") != "" or bg.get("aria-hidden") != "true" or bg.get("fetchpriority") != "high":
            add_issue(url, 'hero главной: нет корректного .hero__bg (photo-block.jpg, alt="", aria-hidden, fetchpriority=high)')
        if len(soup.select(".hero--home .hero__strata > span")) != 3:
            add_issue(url, "hero главной: .hero__strata должен содержать 3 <span>")
        if soup.select_one(".hero--home .hero__media"):
            add_issue(url, "hero главной: .hero__media должен быть удалён")
    for box in soup.select(".media__box--strata"):
        if box.find("img"):
            add_issue(url, "в .media__box--strata не должно быть <img>")
    for tag in soup.select(".media__tag"):
        if not tag.find_parent(class_="media__box--map"):
            add_issue(url, "media__tag допустим только в .media__box--map")
    if "placeholder-logo" in raw or "logo.jpg" in raw:
        add_issue(url, "в HTML осталась ссылка на placeholder-logo.jpg/logo.jpg")
    # --- формы ---
    forms = soup.find_all("form")
    for form in forms:
        if form.has_attr("action") or form.has_attr("method"):
            add_issue(url, "у формы не должно быть action/method (отправка не подключена)")
        for ctrl in form.find_all(["input", "select", "textarea"]):
            cid = ctrl.get("id")
            if not cid:
                add_issue(url, "поле формы без id")
                continue
            lab = form.find("label", attrs={"for": cid})
            if not lab:
                add_issue(url, f"у поля {cid} нет label[for]")
            if ctrl.name == "select":
                if ctrl.get("required") and not ctrl.get("aria-describedby"):
                    add_warn(url, "у select нет aria-describedby")
        if not form.has_attr("novalidate"):
            add_warn(url, "у формы нет novalidate (JS-валидация не сработает как задумано)")
    for btn in soup.find_all("button"):
        if not btn.has_attr("type"):
            add_issue(url, f"<button> без type: {btn.get_text(strip=True)[:30]}")

    # --- сырые TODO ---
    if "{{" in raw or "TODO" in raw:
        add_issue(url, "в HTML остались следы шаблонизатора/TODO")
    if re.search(r"<svg[a-zA-Z]", raw) or "<svgclass" in raw:
        add_issue(url, "найден повреждённый тег <svg…> (склеенное имя тега и атрибута)")
    # --- в видимом тексте не должно быть литеральной HTML-разметки ---
    if main:
        leaked = [str(n) for n in main.find_all(string=re.compile(r"<[a-zA-Z/]|&lt;a|href=|class=\"link\""))]
        if leaked:
            add_issue(url, f"в видимом тексте осталась HTML-разметка: {leaked[0][:80]!r}")

    # --- размеры ---
    report["pages"].append({
        "url": url, "file": str(f.relative_to(SITE)).replace("\\", "/"),
        "title": title, "h1": h1_text, "h2_count": len(h2_main), "href_count": href_count,
        "img_count": len(soup.find_all("img")), "form_count": len(forms),
        "faq_count": len(main.select("details.faq__item")) if main else 0,
        "ld_types": types, "bytes": len(raw.encode("utf-8")),
    })


def check_404():
    f = SITE / "404.html"
    if not f.exists():
        add_issue("404.html", "файл отсутствует")
        return
    raw = f.read_text(encoding="utf-8")
    soup = soup_of(str(f))
    m = soup.find("main")
    h1 = soup.find("h1")
    if not h1 or norm(h1.get_text(" ", strip=True)) != "Страница не найдена":
        add_issue("404.html", "H1 не «Страница не найдена»")
    if soup.find("link", rel="canonical"):
        add_issue("404.html", "на 404 не должно быть canonical")
    rb = soup.find("meta", attrs={"name": "robots"})
    if not rb or rb.get("content") != "noindex,follow":
        add_issue("404.html", "robots у 404 должен быть noindex,follow")
    if not m or m.get("id") != "main-content":
        add_issue("404.html", "main#main-content отсутствует")
    if soup.find("script", attrs={"type": "application/ld+json"}):
        add_issue("404.html", "JSON-LD на 404 не нужен")
    # 404.html лежит в корне site 2_0: относительные ссылки резолвим от корня
    resolved_targets = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("http://", "https://", "mailto:", "tel:", "#")):
            continue
        if href.startswith("/") or href.startswith("//"):
            add_issue("404.html", f"осталась корневая/протокольная ссылка: {href}")
        sp = urlsplit(href)
        target = (SITE.resolve() / unquote(sp.path)).resolve()
        if not target.exists():
            add_issue("404.html", f"битая ссылка {href}")
        resolved_targets.add(target)
    for must in ("index.html", "catalog/index.html", "shungit-kupit/index.html", "kontakty/index.html"):
        if (SITE / must).resolve() not in resolved_targets:
            add_issue("404.html", f"нет ссылки на {must}")
    for link in soup.find_all("link", href=True):
        href = link["href"]
        rels = [r.lower() for r in (link.get("rel") or [])]
        if "canonical" in rels or "icon" in rels or "alternate" in rels:
            continue
        if href.startswith(("http://", "https://", "data:")):
            continue
        if href.startswith("/"):
            add_issue("404.html", f"осталась корневая ссылка в <link>: {href}")
        if not (SITE / href).resolve().exists():
            add_issue("404.html", f"битый <link>: {href}")
    for sc in soup.find_all("script", src=True):
        src = sc["src"]
        if src.startswith("/"):
            add_issue("404.html", f"осталась корневая ссылка в <script src>: {src}")
        if not (SITE / src).resolve().exists():
            add_issue("404.html", f"битый <script src>: {src}")
    if "{{" in raw or "TODO" in raw:
        add_issue("404.html", "остались TODO")
    if len(soup.find_all("h1")) != 1:
        add_issue("404.html", "H1 не один")


def check_global():
    g = report["global"]
    # после релятивизации в HTML не должно остаться корневых href="/…" и src="/…"
    root_left = []
    for hp in sorted(SITE.rglob("*.html")):
        txt = hp.read_text(encoding="utf-8")
        for m in re.finditer(r'\b(href|src)="(/(?!/)[^"]*)"', txt):
            root_left.append(f"{hp.relative_to(SITE)}: {m.group(1)}=\"{m.group(2)}\"")
    g["root_relative_attrs_remaining"] = len(root_left)
    if root_left:
        add_issue("files", f"остались корневые href/src: {root_left[:5]}")
    # v3.1: декоративные .section-index удалены со всех 32 HTML по запросу пользователя
    sec_index_nodes = 0
    sec_index_raw_occurrences = 0
    sec_index_dash_text = 0
    for hp in sorted(SITE.rglob("*.html")):
        txt = hp.read_text(encoding="utf-8")
        sp = soup_of(str(hp))
        sec_index_nodes += len(sp.select(".section-index"))
        sec_index_raw_occurrences += txt.count("section-index")
        sec_index_dash_text += len(re.findall(r">\s*\d{2}\s+—\s*<", txt))
    g["section_index_nodes"] = sec_index_nodes
    g["section_index_raw_occurrences"] = sec_index_raw_occurrences
    g["section_index_dash_text_nodes"] = sec_index_dash_text
    if sec_index_nodes or sec_index_raw_occurrences or sec_index_dash_text:
        add_issue("v3.1", f"section-index должен отсутствовать: nodes={sec_index_nodes}, raw={sec_index_raw_occurrences}, dash={sec_index_dash_text}")
    # файлы
    html_files = sorted(str(p.relative_to(SITE)).replace("\\", "/") for p in SITE.rglob("*.html"))
    expected = []
    for url in ORDER:
        expected.append(str(rel_file_for(url).relative_to(SITE)).replace("\\", "/"))
    expected.append("404.html")
    g["html_files_count"] = len(html_files)
    g["html_expected_count"] = len(expected)
    g["html_files_extra"] = sorted(set(html_files) - set(expected))
    g["html_files_missing"] = sorted(set(expected) - set(html_files))
    if g["html_files_extra"] or g["html_files_missing"]:
        add_issue("files", f"состав HTML не совпадает: extra={g['html_files_extra']} missing={g['html_files_missing']}")

    # sitemap
    import xml.etree.ElementTree as ET
    sm = SITE / "sitemap.xml"
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    root = ET.parse(sm).getroot()
    locs = [el.text.strip() for el in root.findall("s:url/s:loc", ns)]
    prios = {el.find("s:loc", ns).text.strip(): el.find("s:priority", ns).text.strip() for el in root.findall("s:url", ns)}
    exp_canon = [META[u]["canonical"] for u in ORDER]
    g["sitemap_count"] = len(locs)
    g["sitemap_matches_meta"] = locs == exp_canon
    if locs != exp_canon:
        add_issue("sitemap.xml", "loc не совпадают с canonical страниц")
    for u in ORDER:
        if prios.get(META[u]["canonical"]) != META[u]["priority"]:
            add_issue("sitemap.xml", f"priority не совпадает с page-meta для {u}")
    if any("404" in x or "#" in x for x in locs):
        add_issue("sitemap.xml", "в sitemap есть 404 или якорь")
    if any(not rel_file_for(u).exists() for u in ORDER):
        add_issue("sitemap.xml", "sitemap указывает на отсутствующий файл")

    # robots / redirects / assets
    g["robots_equals_artifact"] = (SITE / "robots.txt").read_bytes() == (C.SEO_DIR / "robots.txt").read_bytes()
    if not g["robots_equals_artifact"]:
        add_issue("robots.txt", "отличается от утверждённого артефакта")
    g["redirects_equals_artifact"] = (SITE / "redirects.csv").read_bytes() == (C.SEO_DIR / "redirects.csv").read_bytes()
    if not g["redirects_equals_artifact"]:
        add_issue("redirects.csv", "отличается от утверждённого артефакта")
    with open(SITE / "redirects.csv", encoding="utf-8", newline="") as fh:
        g["redirect_rows"] = sum(1 for _ in csv.DictReader(fh))
    g["tokens_equals_artifact"] = (SITE / "assets/css/design-tokens.css").read_bytes() == (C.DESIGN_DIR / "design-tokens.css").read_bytes()
    if not g["tokens_equals_artifact"]:
        add_issue("design-tokens.css", "отличается от токенов site3-a/design-tokens.css")
    # theme-a.css = 8 CSS-блоков §3 page-patterns.md, порядок 3.1–3.8
    md_txt = (C.DESIGN_DIR / "page-patterns.md").read_text(encoding="utf-8")
    ta = md_txt.index("## 3.")
    tb = md_txt.index("## 4.", ta)
    blocks = re.findall(r"```css\n(.*?)```", md_txt[ta:tb], re.S)
    expected_theme = "\n\n".join(blk.strip("\n") for blk in blocks) + "\n"
    theme_path = SITE / "assets/css/theme-a.css"
    g["theme_css_blocks"] = len(blocks)
    g["theme_css_equals_artifact"] = theme_path.is_file() and theme_path.read_text(encoding="utf-8") == expected_theme and len(blocks) == 8
    if not g["theme_css_equals_artifact"]:
        add_issue("theme-a.css", "theme-a.css не совпадает с CSS-блоками §3 page-patterns.md (8 блоков)")

    def sha(p):
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    PHOTO_SRC = {
        "photo-block.jpg": "block.jpg", "photo-gravel.jpg": "gravel.jpg", "photo-sand.jpg": "sand.jpg",
        "photo-quarry.jpg": "quarry.jpg", "photo-warehouse.jpg": "warehouse.jpg", "photo-plant.jpg": "plant.jpg",
        "photo-pond.jpg": "pond.jpg", "photo-lake.jpg": "lake.jpg",
    }
    ref_assets = WORK / "reference" / "src" / "assets"
    photo_sha_ok = True
    for dst, src_name in PHOTO_SRC.items():
        site_f = SITE / "assets/img" / dst
        if not site_f.is_file() or sha(site_f) != sha(ref_assets / src_name):
            photo_sha_ok = False
            add_issue("assets/img", f"{dst} отсутствует или не байт-в-байт равен reference/src/assets/{src_name}")
    g["photos_byte_equal"] = photo_sha_ok
    img_files = sorted(str(p.relative_to(SITE)).replace("\\", "/") for p in (SITE / "assets/img").rglob("*") if p.is_file())
    g["image_files"] = img_files
    expected_img_files = sorted(["assets/img/" + n for n in PHOTO_SRC] + ["assets/img/og-cover.jpg"])
    if img_files != expected_img_files:
        add_issue("assets/img", f"состав файлов не совпадает с ожидаемым: {img_files}")
    other_img_files = sorted(str(p.relative_to(SITE)).replace("\\", "/") for p in SITE.rglob("*")
                             if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".ico"))
    g["all_image_like_files"] = other_img_files
    if other_img_files != expected_img_files:
        add_issue("assets", f"найдены неожиданные изображения: {other_img_files}")
    og_path = SITE / "assets/img/og-cover.jpg"
    g["og_cover_exists"] = og_path.is_file()
    g["og_cover_size"] = None
    if og_path.is_file():
        try:
            from PIL import Image
            with Image.open(og_path) as im:
                g["og_cover_size"] = f"{im.width}x{im.height}"
                g["og_cover_format"] = im.format
                if (im.width, im.height) != (1200, 630) or im.format != "JPEG":
                    add_issue("og-cover.jpg", f"ожидалось JPEG 1200×630, получено {im.format} {im.width}×{im.height}")
        except Exception as ex:
            add_issue("og-cover.jpg", f"не читается Pillow: {ex}")
    else:
        add_issue("og-cover.jpg", "файл отсутствует")
    # placeholder-logo не должен упоминаться в HTML/CSS/JS
    bad_refs = []
    for pat in ("*.html", "_build/*.html"):
        pass
    for fpath in list(SITE.rglob("*.html")) + list((SITE / "assets").rglob("*.css")) + list((SITE / "assets").rglob("*.js")):
        txt = fpath.read_text(encoding="utf-8")
        if "placeholder-logo" in txt or "logo.jpg" in txt:
            bad_refs.append(str(fpath.relative_to(SITE)).replace("\\", "/"))
    g["placeholder_refs"] = bad_refs
    if bad_refs:
        add_issue("assets", f"placeholder-logo.jpg/logo.jpg ещё упоминаются: {bad_refs}")
    g["css_bytes"] = (SITE / "assets/css/site.css").stat().st_size
    g["theme_css_bytes"] = theme_path.stat().st_size if theme_path.is_file() else 0
    g["js_bytes"] = (SITE / "assets/js/site.js").stat().st_size
    g["total_html_bytes"] = sum(p.stat().st_size for p in SITE.rglob("*.html"))
    # --- v2 accent addendum: классы разметки и CSS-блок (§6–§7 аддендума) ---
    v2 = {"footer_on_dark": 0, "media--accent-rule": 0, "toc--dark": 0, "info-card--accent": 0,
          "info-card--dark": 0, "contact-tile--accent": 0, "fact--accent": 0, "fact--dark": 0, "fact--deep": 0}
    for rel in html_files:
        sp = soup_of(str(SITE / rel))
        if sp.select_one("footer.site-footer.on-dark"):
            v2["footer_on_dark"] += 1
        for k in ("media--accent-rule", "toc--dark", "info-card--accent", "info-card--dark",
                  "contact-tile--accent", "fact--accent", "fact--dark", "fact--deep"):
            v2[k] += len(sp.select("." + k))
    v2_expected = {"footer_on_dark": 32, "media--accent-rule": 22, "toc--dark": 5,
                   "info-card--accent": 17, "info-card--dark": 17, "contact-tile--accent": 1,
                   "fact--accent": 2, "fact--dark": 2, "fact--deep": 2}
    g["v2_classes"] = v2
    for k, exp in v2_expected.items():
        if v2[k] != exp:
            add_issue("v2 addendum", f"{k}: ожидалось {exp}, получено {v2[k]}")
    home_soup = soup_of(str(SITE / "index.html"))
    if home_soup.select("#logistics .info-card--accent, #logistics .info-card--dark"):
        add_issue("v2 addendum", "карточки #logistics главной не должны получать тональные классы")
    css_txt = (SITE / "assets/css/site.css").read_text(encoding="utf-8")
    g["v2_css_block_present"] = "v2 accent addendum" in css_txt and ".site-footer.on-dark" in css_txt and ".media--accent-rule" in css_txt
    if not g["v2_css_block_present"]:
        add_issue("v2 addendum", "CSS-блок аддендума v2 не найден в assets/css/site.css")

    # --- v1.3 header addendum: стеклянная шапка и бургер-крестик ---
    v3 = {"files": 0, "toggle_attrs_ok": 0, "triple_lines": 0, "no_visible_label": 0,
          "no_close_button": 0, "drawer_bar_without_button": 0, "toggle_in_actions": 0}
    for rel in html_files:
        sp = soup_of(str(SITE / rel))
        v3["files"] += 1
        toggles = sp.select("button.menu-toggle")
        t = toggles[0] if len(toggles) == 1 else None
        if (t and t.get("type") == "button" and t.get("aria-expanded") == "false"
                and t.get("aria-controls") == "mobile-menu" and t.get("aria-haspopup") == "dialog"
                and t.get("aria-label") == "Открыть меню"):
            v3["toggle_attrs_ok"] += 1
        else:
            add_issue("v1.3", f"{rel}: неверные атрибуты/количество .menu-toggle")
        if t:
            lines = t.select(".menu-toggle__lines > span")
            if len(lines) == 3 and t.select_one(".menu-toggle__lines").get("aria-hidden") == "true":
                v3["triple_lines"] += 1
            else:
                add_issue("v1.3", f"{rel}: бургер должен содержать 3 линии в .menu-toggle__lines[aria-hidden=true]")
            texts = [n for n in t.find_all(string=True) if n.strip()]
            if "menu-toggle__label" not in str(t) and not texts:
                v3["no_visible_label"] += 1
            else:
                add_issue("v1.3", f"{rel}: у бургера не должно быть видимой подписи/старых иконок")
            if t.find_parent(class_="site-header__actions") is not None:
                v3["toggle_in_actions"] += 1
            else:
                add_issue("v1.3", f"{rel}: .menu-toggle должен изначально находиться в .site-header__actions")
        if not sp.select(".nav-drawer__close, .menu-toggle__label, .menu-toggle__icon-open, .menu-toggle__icon-close"):
            v3["no_close_button"] += 1
        else:
            add_issue("v1.3", f"{rel}: остался старый .nav-drawer__close или элементы меню-иконок")
        bar = sp.select_one("#mobile-menu .nav-drawer__bar")
        if bar and not bar.find("button") and not bar.find("a", class_="wordmark") is None:
            v3["drawer_bar_without_button"] += 1
        else:
            add_issue("v1.3", f"{rel}: в статическом HTML в .nav-drawer__bar должен быть только wordmark (кнопка переносится JS)")
    g["v3_header"] = v3
    v3_expected = {"files": 32, "toggle_attrs_ok": 32, "triple_lines": 32, "no_visible_label": 32,
                   "no_close_button": 32, "drawer_bar_without_button": 32, "toggle_in_actions": 32}
    for k, exp in v3_expected.items():
        if v3[k] != exp:
            add_issue("v1.3", f"{k}: ожидалось {exp}, получено {v3[k]}")
    js_txt = (SITE / "assets/js/site.js").read_text(encoding="utf-8")
    g["v3_js"] = {
        "moves_toggle_to_bar": "bar.appendChild(toggle)" in js_txt,
        "returns_toggle": "actions.appendChild(toggle)" in js_txt,
        "sets_close_label": "Закрыть меню" in js_txt and "Открыть меню" in js_txt,
        "no_old_refs": "nav-drawer__close" not in js_txt and "menu-toggle__label" not in js_txt,
    }
    if not all(g["v3_js"].values()):
        add_issue("v1.3", f"JS меню не соответствует аддендуму: {g['v3_js']}")
    g["v3_css_block_present"] = all(x in css_txt for x in (
        "v1.3 header-addendum", ".menu-toggle__lines", "backdrop-filter: blur(18px) saturate(120%)",
        "backdrop-filter: blur(24px) saturate(120%)", "rgba(22, 24, 22, 0.78)", "rgba(22, 24, 22, 0.92)"))
    if not g["v3_css_block_present"]:
        add_issue("v1.3", "CSS-блок аддендума v1.3 не найден в assets/css/site.css")

    # --- site 3_0 / тема A: сводные проверки ---
    g["js_reveal"] = ("IntersectionObserver" in js_txt and "js-reveal" in js_txt and "is-in" in js_txt
                      and "prefers-reduced-motion" in js_txt and "querySelectorAll" in js_txt)
    if not g["js_reveal"]:
        add_issue("theme-a", "в site.js не найден progressive reveal из §3.8")
    g["theme_css_has_reveal"] = "html.js-reveal .reveal" in expected_theme and ".media__box--strata" in expected_theme
    if not g["theme_css_has_reveal"]:
        add_issue("theme-a", "в theme-a.css нет reveal/strata-правил")
    # hole: noscript во всех HTML
    nos = sum(1 for rel in html_files if soup_of(str(SITE / rel)).find("noscript"))
    g["noscript_pages"] = nos
    if nos != 32:
        add_issue("theme-a", f"<noscript> есть только на {nos}/32 страницах")

    # schema uniqueness of FAQ
    faq_sets = {}
    for url in ORDER:
        f = rel_file_for(url)
        if not f.exists():
            continue
        soup = soup_of(str(f))
        for sc in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                data = json.loads(sc.string)
            except Exception:
                continue
            for n in data.get("@graph", []):
                if n.get("@type") == "FAQPage":
                    key = tuple(q.get("name") for q in n.get("mainEntity", []))
                    faq_sets.setdefault(key, []).append(url)
    g["faq_pages"] = sum(len(v) for v in faq_sets.values())
    g["duplicate_faq_question_sets"] = [v for v in faq_sets.values() if len(v) > 1]
    if g["duplicate_faq_question_sets"]:
        add_issue("schema", f"одинаковые FAQPage на нескольких страницах: {g['duplicate_faq_question_sets']}")
    # вопросы FAQ не должны повторяться между страницами
    q_pages = {}
    for url in ORDER:
        f = rel_file_for(url)
        if not f.exists():
            continue
        soup = soup_of(str(f))
        for det in soup.select("details.faq__item"):
            q = norm(det.select_one(".faq__q-text").get_text(" ", strip=True))
            q_pages.setdefault(q, set()).add(url)
    g["duplicate_visible_questions"] = {q: sorted(v) for q, v in q_pages.items() if len(v) > 1}
    g["faq_question_count"] = sum(len(v) for v in q_pages.values())


def check_http():
    class Quiet(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(SITE), **kw)
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    port = server.server_address[1]
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    results = {}
    try:
        targets = [META[u]["canonical"] for u in ORDER] + [C.BASE + ANCHOR_URL, C.BASE + "/404.html"]
        for t in targets:
            path = urlsplit(t).path
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method="GET")
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    code = resp.status
                    body = resp.read()
                results[t] = {"status": code, "bytes": len(body)}
                if code != 200:
                    add_issue("http", f"{path} -> {code}")
            except Exception as ex:
                results[t] = {"error": str(ex)}
                add_issue("http", f"{path} -> ошибка {ex}")
        # несуществующий URL должен отдаваться как 404 (не soft-404)
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/net-takoy-stranicy/", timeout=10)
            report["http"]["missing_page_status"] = "200 (неожиданно)"
            add_warn("http", "тестовый несуществующий URL вернул 200 — проверьте поведение хостинга")
        except urllib.error.HTTPError as e:
            report["http"]["missing_page_status"] = e.code
    finally:
        server.shutdown()
        server.server_close()
    report["http"]["urls_checked"] = len(results)
    report["http"]["non_200"] = {k: v for k, v in results.items() if v.get("status") != 200}
    report["http"]["results"] = results


def main():
    for url in ORDER:
        check_page(url)
    check_404()
    check_global()
    check_http()
    report["summary"] = {
        "pages_checked": len(ORDER),
        "html_files_checked": len(ORDER) + 1,
        "issues": len(issues),
        "warnings": len(warnings),
        "status": "PASS" if not issues else "FAIL",
    }
    (HERE / "qa-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("QA:", report["summary"])
    print("Global:", json.dumps({k: v for k, v in report["global"].items() if k not in ("all_image_like_files",)}, ensure_ascii=False, indent=1))
    print("HTTP urls checked:", report["http"]["urls_checked"], "non-200:", report["http"]["non_200"], "missing:", report["http"].get("missing_page_status"))
    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print("  -", w)
    if issues:
        print("\nISSUES:")
        for i in issues:
            print("  -", i)
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())

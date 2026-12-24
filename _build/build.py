# -*- coding: utf-8 -*-
"""Генератор статического сайта «Шунгит» site 3_0 — тема A «Глубина карьера».

Запуск (из корня проекта):
    python "site 3_0/_build/build.py"

Скрипт читает утверждённые артефакты AGENTS/artifacts/{design/site3-a,seo,copy}, собирает
31 HTML-страницу + 404.html в site 3_0, копирует токены/фото, собирает theme-a.css и OG-обложку.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import site_common as C
import site_pages as P
import site_components as K
import site_schema as S

# Корневые href/src в готовом HTML (не трогаем https:, tel:, mailto:, data:, // и #-якоря).
ROOT_ATTR_RE = re.compile(r'\b(href|src)="(/(?!/)[^"]*)"')


def relativize_html(html_text, page_rel, site):
    """Переписывает все корневые href="/…" и src="/…" в относительные от файла страницы.

    page_rel — путь HTML-файла относительно site (например, "catalog/index.html").
    "/" -> index.html страницы-каталога, "/a/b/" -> a/b/index.html,
    /assets/... -> относительный путь к файлу ассета; #fragment сохраняется.
    Нужно для работы и по file://, и по HTTP с той же структуро й каталогов.
    """
    page_dir = (site / page_rel).parent
    stats = {"rewritten": 0}

    def repl(m):
        attr_name, ref = m.group(1), m.group(2)
        sp = urlsplit(ref)
        path = unquote(sp.path)
        if path == "/":
            target = site / "index.html"
        elif path.endswith("/"):
            target = site / path.strip("/") / "index.html"
        else:
            target = site / path.lstrip("/")
            if target.is_dir():
                target = target / "index.html"
        if not target.is_file():
            raise SystemExit(f"relativize_html: не найден файл для {ref!r} со страницы {page_rel}")
        rel = os.path.relpath(str(target), str(page_dir)).replace("\\", "/")
        if sp.query:
            rel += "?" + sp.query
        if sp.fragment:
            rel += "#" + sp.fragment
        stats["rewritten"] += 1
        return f'{attr_name}="{rel}"'

    out = ROOT_ATTR_RE.sub(repl, html_text)
    left = ROOT_ATTR_RE.findall(out)
    if left:
        raise SystemExit(f"relativize_html: остались корневые атрибуты на {page_rel}: {left[:5]}")
    return out, stats


THEME_CSS_BLOCK_RE = re.compile(r"```css\n(.*?)```", re.S)
PHOTO_SRC = {
    "photo-block.jpg": "block.jpg",
    "photo-gravel.jpg": "gravel.jpg",
    "photo-sand.jpg": "sand.jpg",
    "photo-quarry.jpg": "quarry.jpg",
    "photo-warehouse.jpg": "warehouse.jpg",
    "photo-plant.jpg": "plant.jpg",
    "photo-pond.jpg": "pond.jpg",
    "photo-lake.jpg": "lake.jpg",
}


def build_theme_css(site):
    """Собирает assets/css/theme-a.css из CSS-блоков §3 page-patterns.md (3.1–3.8, порядок сохраняется)."""
    md = (C.DESIGN_DIR / "page-patterns.md").read_text(encoding="utf-8")
    a = md.index("## 3.")
    b = md.index("## 4.", a)
    blocks = THEME_CSS_BLOCK_RE.findall(md[a:b])
    if len(blocks) != 8:
        raise SystemExit(f"theme-a.css: ожидалось 8 CSS-блоков (3.1–3.8), найдено {len(blocks)}")
    css = "\n\n".join(blk.strip("\n") for blk in blocks) + "\n"
    out = site / "assets" / "css" / "theme-a.css"
    out.write_text(css, encoding="utf-8", newline="\n")
    return len(blocks), len(css.encode("utf-8"))


def copy_photos(site):
    """Копирует 8 иллюстративных JPG из reference/src/assets под именами photo-*.jpg; лишние img удаляет."""
    ref = C.WORK_DIR / "reference" / "src" / "assets"
    img = site / "assets" / "img"
    img.mkdir(parents=True, exist_ok=True)
    for dst, src_name in PHOTO_SRC.items():
        src = ref / src_name
        if not src.is_file():
            raise SystemExit(f"copy_photos: не найден исходник {src}")
        shutil.copyfile(src, img / dst)
    allowed = set(PHOTO_SRC) | {"og-cover.jpg"}
    for f in img.iterdir():
        if f.is_file() and f.name not in allowed:
            f.unlink()
    return sorted(PHOTO_SRC)

def main():
    meta, order = C.load_meta()
    C.META = (meta, order)
    pages_raw = C.parse_copy_decks()
    P.init(pages_raw, meta, order)

    K.set_form_requirements({
        "general": {"name", "phone"},
        "general_hub": {"name", "phone"},
        "general_catalog": {"name", "phone"},
        "geo": {"name", "phone", "region"},
        "producer": {"name", "phone"},
        "b2b": {"name", "company", "phone", "email", "region", "product"},
        "product": {"name", "phone", "product"},
        "delivery": {"name", "phone", "region"},
        "contact": {"name", "phone", "topic", "message"},
    })

    site = C.SITE_DIR
    # --- ассеты ---
    (site / "assets" / "css").mkdir(parents=True, exist_ok=True)
    (site / "assets" / "js").mkdir(parents=True, exist_ok=True)
    (site / "assets" / "img").mkdir(parents=True, exist_ok=True)
    # Токены темы A «Глубина карьера» (design/site3-a/design-tokens.css)
    shutil.copyfile(C.DESIGN_DIR / "design-tokens.css", site / "assets" / "css" / "design-tokens.css")
    # theme-a.css собирается из §3 page-patterns.md (8 блоков 3.1–3.8, порядок сохраняется)
    theme_blocks, theme_bytes = build_theme_css(site)
    # 8 иллюстративных JPG из reference/src/assets → assets/img/photo-*.jpg; placeholder-logo.jpg удаляется
    photos = copy_photos(site)
    # OG-обложка 1200×630 из photo-block.jpg (Pillow; при сбое остаётся ранее собранный файл)
    og_bytes = 0
    og_cover = site / "assets" / "img" / "og-cover.jpg"
    try:
        from make_og_cover import make_og_cover
        make_og_cover(C.WORK_DIR / "reference" / "src" / "assets" / "block.jpg", og_cover)
        og_bytes = og_cover.stat().st_size
    except Exception as ex:  # pragma: no cover
        print("WARN: OG cover not regenerated:", ex)
        og_bytes = og_cover.stat().st_size if og_cover.is_file() else 0
    for name in ("robots.txt", "sitemap.xml", "redirects.csv"):
        shutil.copyfile(C.SEO_DIR / name, site / name)

    reg = P.page_registry()
    report = {"pages": [], "page_count": len(order)}
    manifest = {"count": 0, "pages": []}
    for url in order:
        m = meta[url]
        ctx = {"url": url, "faqs": [], "items": []}
        entry = reg[url]
        if isinstance(entry, tuple):
            builder, arg = entry
            main_html = builder(ctx, arg)
        else:
            main_html = entry(ctx)
        crumbs = P.breadcrumbs_for(url)
        graph = S.build_graph(url, m, ctx, crumbs)
        extra_head = S.jsonld_script(graph)
        html = C.page_shell(url, m["title"], m["meta_description"], main_html,
                            breadcrumbs=crumbs if url != "/" else None,
                            extra_head=extra_head, robots=m["robots"])
        rel = url.strip("/")
        out = site / rel / "index.html" if rel else site / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        page_rel = str(out.relative_to(site)).replace("\\", "/")
        html, rstat = relativize_html(html, page_rel, site)
        out.write_text(html, encoding="utf-8")
        report["pages"].append({"url": url, "file": str(out.relative_to(site)).replace("\\", "/"),
                                "title": m["title"], "h1": m["h1"], "h2_count": len(m["h2_list"]),
                                "faq_count": len(ctx.get("faqs", [])), "schema_types": [n.get("@type") for n in graph["@graph"]],
                                "relative_attrs": rstat["rewritten"]})
        manifest["pages"].append({"url": url, "h1": m["h1"], "faq": ctx.get("faqs", []),
                                   "item_groups": [k for k, _ in ctx.get("items", [])]})

    # --- 404 ---
    ctx404 = {"url": "/404.html", "faqs": [], "items": []}
    main404 = P.build_404(ctx404)
    title404 = "Страница не найдена — Кондопожский шунгитный завод"
    desc404 = "Возможно, адрес изменился или страница больше недоступна. Перейдите в каталог или свяжитесь с нами."
    html404 = C.page_shell("/404.html", title404, desc404, main404, breadcrumbs=None,
                           extra_head="", robots="noindex,follow")
    html404, rstat404 = relativize_html(html404, "404.html", site)
    (site / "404.html").write_text(html404, encoding="utf-8")
    report["page_count"] += 1
    report["has_404"] = True
    report["relative_attrs_total"] = sum(p.get("relative_attrs", 0) for p in report["pages"]) + rstat404["rewritten"]

    (site / "_build" / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (site / "_build" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    report["theme_a"] = {"css_blocks": theme_blocks, "css_bytes": theme_bytes}
    report["photos"] = photos
    report["og_cover_bytes"] = og_bytes
    (site / "_build" / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Built {report['page_count']} HTML files (31 pages + 404).")
    print(f"Relativized root href/src attributes: {report['relative_attrs_total']}.")
    print(f"theme-a.css: {theme_blocks} CSS blocks, {theme_bytes} bytes; photos: {len(photos)}; og-cover.jpg: {og_bytes} bytes.")


if __name__ == "__main__":
    main()

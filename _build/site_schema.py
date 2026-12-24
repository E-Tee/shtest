# -*- coding: utf-8 -*-
"""JSON-LD (schema.org) по утверждённой спецификации schema-notes.md.

Только подтверждённые данные. Намеренно НЕ публикуются:
- Product/Offer — нет подтверждённых цен и реальных фото;
- BlogPosting — нет подтверждённых дат публикации и реальных изображений;
- ImageObject — вместо фото используются заглушки;
- foundingDate/email/logo/openingHours/geo — не подтверждены.
"""
import json
from site_common import *
from site_data import *
from site_components import BLOG_POSTS

ORG_ID = BASE + "/#organization"
WEBSITE_ID = BASE + "/#website"
LOCALBUSINESS_ID = BASE + "/#localbusiness-spb"

FAQ_SCHEMA_PAGES = {
    "/", "/shungit-kupit/", "/shungit-kupit/spb/", "/shungit-kupit/kareliya/",
    "/shungit-kupit/moskva/", "/shungit-optom/",
    "/blog/svoystva-i-primenenie-shungita/", "/blog/kak-proverit-kachestvo-shungita/",
    "/blog/proizvoditeli-shungita/",
    "/dokumenty-i-sertifikaty/", "/dostavka/", "/oplata/", "/faq/",
    "/catalog/shungit-dlya-vody/",
}
COLLECTION_PAGES = {"/shungit-kupit/", "/catalog/", "/blog/"}
COLLECTION_PAGES |= {cat_path(s) for s in CAT_ORDER}
ABOUT_PAGES = {"/o-zavode/", "/dobycha-shungita-v-karelii/"}
ARTICLE_PAGES = {f"/blog/{p['slug']}/" for p in BLOG_POSTS}

ITEMLIST_NAMES = {
    "/": "Продукция Кондопожского шунгитного завода",
    "/shungit-kupit/": "Продукция завода",
    "/catalog/": "Категории продукции из шунгита",
    "/blog/": "Статьи о шунгите",
    "/shungit-ot-proizvoditelya/": "Ассортимент продукции завода",
    "/shungit-optom/": "Ассортимент для оптовых закупок",
}


def org_node():
    return {
        "@type": "Organization",
        "@id": ORG_ID,
        "name": BRAND,
        "alternateName": "Кондопожский шунгитовый завод",
        "url": BASE + "/",
        "telephone": PHONE_SCHEMA,
        "sameAs": [TELEGRAM_URL],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "Медведегорское шоссе, д. 5",
            "addressLocality": "Кондопога",
            "addressRegion": "Республика Карелия",
            "addressCountry": "RU",
        },
        "description": "Кондопожский шунгитный завод — производитель шунгита из Карелии: добыча и переработка шунгита, оптовые и розничные поставки.",
    }


def localbusiness_node():
    return {
        "@type": "LocalBusiness",
        "@id": LOCALBUSINESS_ID,
        "name": BRAND,
        "parentOrganization": {"@id": ORG_ID},
        "url": BASE + "/kontakty/",
        "telephone": PHONE_SCHEMA,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "ул. Загородная, д. 9",
            "addressLocality": "Колпино",
            "addressRegion": "Санкт-Петербург",
            "addressCountry": "RU",
        },
        "areaServed": ["Санкт-Петербург", "Ленинградская область"],
        "description": "Склад шунгита в Колпино (Санкт-Петербург). Условия посещения и самовывоза уточняйте у менеджера.",
    }


def website_node():
    return {
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        "url": BASE + "/",
        "name": BRAND,
        "inLanguage": "ru-RU",
        "publisher": {"@id": ORG_ID},
    }


def breadcrumb_node(url, breadcrumbs):
    items = []
    for i, (name, href) in enumerate(breadcrumbs, 1):
        items.append({"@type": "ListItem", "position": i, "name": name, "item": abs_url(href)})
    return {
        "@type": "BreadcrumbList",
        "@id": abs_url(url) + "#breadcrumb",
        "itemListElement": items,
    }


def webpage_node(url, m, page_type, breadcrumbs, main_entity=None):
    node = {
        "@type": page_type,
        "@id": abs_url(url) + "#webpage",
        "url": abs_url(url),
        "name": m["title"],
        "description": m["meta_description"],
        "inLanguage": "ru-RU",
        "isPartOf": {"@id": WEBSITE_ID},
        "publisher": {"@id": ORG_ID},
    }
    if url != "/":
        node["breadcrumb"] = {"@id": abs_url(url) + "#breadcrumb"}
    if main_entity:
        node["mainEntity"] = {"@id": main_entity}
    if url in ABOUT_PAGES:
        node["about"] = {"@id": ORG_ID}
    if url in ARTICLE_PAGES:
        node["about"] = {"@type": "Thing", "name": "Шунгит"}
    return node


def itemlist_node(url, name, items):
    return {
        "@type": "ItemList",
        "@id": abs_url(url) + "#itemlist",
        "name": name,
        "numberOfItems": len(items),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "url": abs_url(h)}
            for i, (n, h) in enumerate(items, 1)
        ],
    }


def faq_node(url, m, faqs):
    return {
        "@type": "FAQPage",
        "@id": abs_url(url) + "#faq",
        "url": abs_url(url),
        "name": m["title"],
        "description": m["meta_description"],
        "inLanguage": "ru-RU",
        "isPartOf": {"@id": WEBSITE_ID},
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }


def build_graph(url, m, ctx, breadcrumbs):
    graph = []
    faqs = [tuple(x[:2]) for x in ctx.get("faqs", [])]
    item_groups = ctx.get("items", [])
    itemlist_entries = []
    for key, items in item_groups:
        itemlist_entries.append(items)

    if url == "/":
        graph += [org_node(), localbusiness_node(), website_node()]
        graph.append(webpage_node(url, m, "WebPage", breadcrumbs))
        graph.append({
            "@type": "ItemList",
            "@id": BASE + "/#products",
            "name": ITEMLIST_NAMES["/"],
            "numberOfItems": len(itemlist_entries[0]) if itemlist_entries else 0,
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": n, "url": abs_url(h)}
                for i, (n, h) in enumerate(itemlist_entries[0] if itemlist_entries else [], 1)
            ],
        })
        # FAQPage для главной — только по реально опубликованным уникальным вопросам
        if url in FAQ_SCHEMA_PAGES and len(faqs) >= 2:
            graph.append(faq_node(url, m, faqs))
        return {"@context": "https://schema.org", "@graph": graph}

    if url == "/kontakty/":
        graph += [breadcrumb_node(url, breadcrumbs), webpage_node(url, m, "ContactPage", breadcrumbs),
                  org_node(), localbusiness_node()]
        return {"@context": "https://schema.org", "@graph": graph}

    # Остальные страницы
    if url in COLLECTION_PAGES:
        ptype = "CollectionPage"
    elif url in ABOUT_PAGES:
        ptype = "AboutPage"
    else:
        ptype = "WebPage"
    graph.append(breadcrumb_node(url, breadcrumbs))

    main_entity = None
    il_nodes = []
    if itemlist_entries:
        for items in itemlist_entries:
            il_name = ITEMLIST_NAMES.get(url)
            if url.startswith("/shungit-kupit/") and url != "/shungit-kupit/":
                il_name = "Продукция завода"
            if url == "/blog/":
                il_name = ITEMLIST_NAMES["/blog/"]
            iln = itemlist_node(url, il_name or "Список", items)
            il_nodes.append(iln)
            main_entity = iln["@id"]
    graph.append(webpage_node(url, m, ptype, breadcrumbs, main_entity))
    if url == "/blog/":
        graph.append({
            "@type": "Blog",
            "@id": abs_url(url) + "#blog",
            "name": "Блог Кондопожского шунгитного завода",
            "url": abs_url(url),
            "description": m["meta_description"],
            "inLanguage": "ru-RU",
            "publisher": {"@id": ORG_ID},
            "isPartOf": {"@id": WEBSITE_ID},
        })
    graph.extend(il_nodes)
    if url in FAQ_SCHEMA_PAGES and len(faqs) >= 2:
        graph.append(faq_node(url, m, faqs))
    graph.append(org_node())
    return {"@context": "https://schema.org", "@graph": graph}


def jsonld_script(graph):
    raw = json.dumps(graph, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("</", "<\\/")
    return '<script type="application/ld+json">' + raw + "</script>"

# -*- coding: utf-8 -*-
"""Сборка HTML-содержимого всех страниц сайта «Шунгит» (31 страница + 404)."""
import re
from site_common import *
from site_data import *
from site_components import *

# Инициализируются в build.py
PAGES = None
META = None
META_ORDER = None


def init(pages, meta, order):
    global PAGES, META, META_ORDER
    PAGES = pages
    META = meta
    META_ORDER = order
    set_link_names(link_names(meta))


# ---------------------------------------------------------------------------
# Хелперы доступа к копи-деку
# ---------------------------------------------------------------------------
def vals(url, sec, key):
    return [v for no, k, v in sec_lines(PAGES, url, sec) if k == key]


def first_val(url, sec, key, default=""):
    vs = vals(url, sec, key)
    return vs[0] if vs else default


def clean_val(url, sec, key, index=0):
    vs = vals(url, sec, key)
    if index >= len(vs):
        return "", False
    return clean_text(vs[index])


def lead_of(url, sec="hero"):
    if url in LEAD_OVERRIDES:
        return LEAD_OVERRIDES[url]
    raw = first_val(url, sec, "Лид")
    txt, _ = clean_text(raw)
    return txt


def parse_cta_parts(value):
    """«A → /x; вторичная CTA: B → /y.» -> [(A,/x),(B,/y)]."""
    value = value.strip()
    value = re.sub(r"^(?:вторичная|Вторичная)\s+CTA:\s*", "", value)
    parts = re.split(r";\s*(?:вторичная|Вторичная)\s+CTA:\s*", value)
    out = []
    for part in parts:
        part = part.strip().rstrip(".")
        m = re.match(r"^(.*?)\s*→\s*(\S+)$", part)
        if m:
            out.append((m.group(1).strip().rstrip(".;"), m.group(2).strip().rstrip(".")))
        else:
            m2 = re.match(r"^(/\S+)$", part)
            if m2:
                out.append((LINK_NAMES.get(m2.group(1), m2.group(1)), m2.group(1)))
    return out


def ctas_of(url, sec):
    out = []
    for no, k, v in sec_lines(PAGES, url, sec):
        if k == "CTA":
            out += parse_cta_parts(v)
        elif k in ("Вторичная CTA", "Вторичное действие"):
            out += parse_cta_parts(v)
    return out


def hero_buttons(ctas, outline=True):
    if not ctas:
        return ""
    btns = []
    for i, (label, href) in enumerate(ctas[:2]):
        variant = "primary" if i == 0 else ("outline" if outline else "outline")
        btns.append(f'<a class="btn btn--{variant}" href="{attr(href)}">{esc(label)}</a>')
    return f'<div class="hero__actions">{"".join(btns)}</div>'


def split_source_links(parts):
    return parts


def faq_plain(txt):
    """Убирает стрелки/пути из ответа FAQ (ответ должен дословно совпадать со schema)."""
    def arrow_repl(m):
        label = m.group(1).strip(" .;:,—-–")
        path = m.group(2).rstrip(".;,")
        name = LINK_NAMES.get(path.split("#")[0], path)
        if label and len(label) <= 60:
            return f"{label} — «{name}»"
        return f"«{name}»"
    txt = re.sub(r"([^.!?;:]{1,70}?)\s*→\s*(/(?:[A-Za-z0-9_\-]+/)*(?:#[A-Za-z0-9_\-]+)?)", arrow_repl, txt)
    txt = re.sub(r"(?<![\w/])(/(?:[a-z0-9\-]+/)+)(?![\w/])", lambda m: "«" + LINK_NAMES.get(m.group(1), m.group(1)) + "»", txt)
    txt = txt.replace("  ", " ").strip()
    return txt


def faq_items_for(url, section, overrides=None, unknown_answer=None):
    """Возвращает [(вопрос, ответ_plain)] с нейтральной заметкой вместо TODO."""
    overrides = overrides if overrides is not None else FAQ_ANS_OVERRIDES.get(url, {})
    items = []
    for no, q, a in parse_faq(PAGES, url, section):
        q = q.strip()
        if q in overrides:
            ans = overrides[q]
        else:
            txt, had_todo = clean_text(a)
            ans = faq_plain(txt) if txt else (unknown_answer or TODO_NOTE_PLAIN)
        items.append((q, ans))
    return items


def faq_render(items, group_id="faq"):
    return faq_block([(q, f"<p>{esc(a)}</p>") for q, a in items], group_id)


# ---------------------------------------------------------------------------
# ГЛАВНАЯ
# ---------------------------------------------------------------------------
def build_home(ctx):
    url = "/"
    m = META[url]
    H = m["h2_list"]
    parts = []
    # hero
    hero = first_val(url, "hero", "H1")
    lead = lead_of(url)
    ctas = ctas_of(url, "hero")
    parts.append(f'''<section class="hero hero--home" id="hero" aria-labelledby="hero-title">
  <img class="hero__bg" src="/assets/img/photo-block.jpg" width="1888" height="1248" alt="" aria-hidden="true" decoding="async" fetchpriority="high">
  <div class="hero__strata" aria-hidden="true"><span></span><span></span><span></span></div>
  <div class="container hero__grid">
    <div class="hero__text">
      <h1 id="hero-title" class="hero__title">{esc(hero)}</h1>
      <p class="hero__lead">{linkify(lead)}</p>
      {hero_buttons(ctas)}
    </div>
  </div>
</section>''')

    # production bento
    prod_lead = clean_text(first_val(url, "production", "Лид"))[0]
    parts.append(f'''<section class="section" id="production" aria-labelledby="production-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ПРОИСХОЖДЕНИЕ · ПЕРЕРАБОТКА · ПОСТАВКА</p><h2 class="section-title" id="production-title">{esc(H[0])}</h2></div>
      <p class="lede">{linkify(prod_lead)}</p>
    </header>
    <div class="bento bento--4">
      <figure class="tile tile--media bento__main on-dark">
        <div class="media__box media--fill">
          {photo_img("plant", eager=False)}
        </div>
        <figcaption class="tile__cap"><p class="micro">КОНДОПОГА · РЕСПУБЛИКА КАРЕЛИЯ</p><p class="tile__cap-title">Производство в Кондопоге</p></figcaption>
      </figure>
      <article class="tile tile--accent bento__cycle">
        <p class="micro">ЦИКЛ</p>
        <h3 class="tile__title">Цикл</h3>
        <p>От добычи до готовой продукции. Точные этапы и операции уточняются у завода.</p>
      </article>
      <article class="tile bento__sklad">
        <p class="micro">СКЛАД</p>
        <h3 class="tile__title">Склад</h3>
        <p>Склад в Колпино. Адрес: Санкт-Петербург, г. Колпино, ул. Загородная, д. 9.</p>
      </article>
      <article class="tile tile--dark bento__fact on-dark">
        <p class="micro">ФАКТ</p>
        <h3 class="tile__title">Факт</h3>
        <p>Производство в Кондопоге, Республика Карелия. Сведения о начале работы с 1972 года — по данным сайта завода.</p>
      </article>
    </div>
  </div>
</section>''')

    # products (all 10 cards) + landscaping block
    prod_items = []
    # порядок карточек — как в копи-деке (строки «Карточка:»)
    for no, k, v in sec_lines(PAGES, url, "products"):
        if k == "Карточка":
            mm = re.search(r"(/catalog/[a-z0-9\-]+/)", v)
            if mm:
                slug = mm.group(1).strip("/").split("/")[-1]
                if slug in CATS and slug not in prod_items:
                    prod_items.append(slug)
    if not prod_items:
        prod_items = list(CAT_ORDER)
    micro_products = "ПРОДУКЦИЯ · 10 КАТЕГОРИЙ"
    land_text_raw = first_val(url, "products", "Текст")
    land_text = clean_text(land_text_raw)[0]
    parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">{micro_products}</p><h2 class="section-title" id="products-title">{esc(H[1])}</h2></div>
      <p class="lede">{esc(clean_text(first_val(url, "products", "Лид"))[0])}</p>
    </header>
    {catalog_grid(prod_items)}
  </div>
</section>''')
    ctx["items"].append(("products", [(CATS[s]["card_title"], cat_path(s)) for s in prod_items]))

    # about (H2[2]) + geography
    about_lead = clean_text(first_val(url, "about", "Лид"))[0]
    geo_lead = clean_text(first_val(url, "geography", "Лид"))[0]
    facts_html = f'''<dl class="facts facts--3">
      <div class="fact fact--accent"><dt class="micro">Производство</dt><dd>Кондопога, Республика Карелия.</dd></div>
      <div class="fact fact--dark on-dark"><dt class="micro">Склад</dt><dd>Колпино, Санкт-Петербург.</dd></div>
      <div class="fact fact--deep on-dark"><dt class="micro">Телефон</dt><dd><a class="link" href="tel:+79213262653">+7 (921) 326-26-53</a></dd></div>
    </dl>'''
    parts.append(f'''<section class="section" id="about" aria-labelledby="about-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ЗАВОД · КАРЬЕР · СКЛАД</p><h2 class="section-title" id="about-title">{esc(H[2])}</h2></div>
      <p class="lede">{linkify(about_lead)}</p>
    </header>
    <div class="about-grid">
{hero_figure("4x3", "media--accent-rule about-grid__media", "warehouse", eager=False)}
      <div class="about-grid__body">
        {facts_html}
        <p><a class="link link--standalone" href="/o-zavode/">О заводе и производстве {icon("arrow-right")}</a></p>
      </div>
    </div>
  </div>
</section>
<section class="section section--geo" id="geography" aria-labelledby="geography-title">
  <div class="container">
    <h3 class="sub-title" id="geography-title">География поставок</h3>
    <p class="lede">{linkify(geo_lead)}</p>
    {geo_grid([GEO_CARDS["spb"], GEO_CARDS["kareliya"], GEO_CARDS["moskva"]])}
    <p class="section-tail"><a class="link link--standalone" href="/shungit-kupit/">Все варианты покупки {icon("arrow-right")}</a></p>
  </div>
</section>
<section class="section section--inset" id="landscape" aria-labelledby="landshaft-title">
  <div class="container">
    <div class="prose prose--wide">
      <p class="micro">БЛАГОУСТРОЙСТВО · ЛАНДШАФТ</p>
      <h2 class="section-title section-title--h3" id="landshaft-title">{esc(H[3])}</h2>
      <p>{linkify(land_text)}</p>
      <p><a class="link link--standalone" href="/catalog/">Смотреть все категории {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')

    # wholesale (H2[4])
    whole_lead = clean_text(first_val(url, "wholesale", "Лид"))[0]
    steps_raw = first_val(url, "wholesale", "Этапы")
    step_titles = re.findall(r"\d+\.\s*([^0-9]+?)(?=\s*\d+\.|$)", steps_raw)
    step_titles = [s.strip().rstrip(".") for s in step_titles if s.strip()]
    steps = [dict(title=t) for t in step_titles]
    parts.append(f'''<section class="section" id="wholesale" aria-labelledby="wholesale-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ОПТ · ОТ 1 ФУРЫ</p><h2 class="section-title" id="wholesale-title">{esc(H[4])}</h2></div>
      <p class="lede">{linkify(whole_lead)}</p>
    </header>
    {flow(steps, "5")}
    <p class="note-todo">Условия оптовых поставок уточняются: минимальная партия и её применимость по категориям, скидки, срок отгрузки, доставка и документы. <a class="link" href="/shungit-optom/">Запросить условия</a></p>
    <p><a class="link link--standalone" href="/shungit-optom/">Условия оптового заказа {icon("arrow-right")}</a></p>
  </div>
</section>''')

    # logistics (H3 - not in outline)
    lg_title = "Отгрузка и получение заказа"
    deliv_card = info_card("Доставка", "География, перевозчик, срок и стоимость рассчитываются по адресу и заказу. Уточните детали до оплаты.", [("Условия доставки", "/dostavka/")])
    pickup_card = info_card("Самовывоз", "Адрес склада указан в Колпино. Порядок визита, часы работы и осмотр товара уточняются у завода.", [("Контакты", "/kontakty/")])
    parts.append(f'''<section class="section" id="logistics" aria-labelledby="logistics-title">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="logistics-title">{esc(lg_title)}</h3></header>
    {logi_svg("Схема: производство в Кондопоге — склад в Колпино — адрес покупателя. Расстояния и сроки не указаны.")}
    {info_grid([deliv_card, pickup_card])}
  </div>
</section>''')

    # retail LinkBand (H3)
    retail_text = clean_text(first_val(url, "retail", "Текст"))[0]
    parts.append(f'''<section class="section section--band" id="retail" aria-labelledby="retail-title">
  <div class="container">
    <div class="link-band">
      <h3 class="link-band__title link-band__title--h3" id="retail-title">Подбор продукции для частной покупки</h3>
      <p class="link-band__text">{linkify(retail_text)}</p>
      <div class="link-band__actions"><a class="link link--standalone" href="/catalog/">Перейти в каталог {icon("arrow-right")}</a></div>
    </div>
  </div>
</section>''')

    # FAQ (H2[5])
    faq_items = faq_items_for(url, "faq")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq" aria-labelledby="faq-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ВОПРОСЫ И ОТВЕТЫ</p><h2 class="section-title" id="faq-title">{esc(H[5])}</h2></div>
    </header>
    {faq_render(faq_items, "home-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')

    # request form
    req_micro = first_val(url, "request", "MICRO")
    req_h = first_val(url, "request", "H2")
    req_lead_raw = first_val(url, "request", "Лид")
    req_lead = clean_text(req_lead_raw)[0]
    if req_lead.endswith(";"):
        req_lead = req_lead[:-1] + "."
    parts.append(lead_form("request", "request-title", req_micro, "h3", req_h, "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "comment"], first_val(url, "request", "CTA") or "Отправить запрос",
                           req_key="general"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# О ЗАВОДЕ
# ---------------------------------------------------------------------------
def build_about(ctx):
    url = "/o-zavode/"
    m = META[url]
    H = m["h2_list"]
    parts = []
    hero_h1 = first_val(url, "hero", "H1")
    hero_lead = lead_of(url)
    ctas = ctas_of(url, "hero")
    parts.append(f'''<section class="page-hero page-hero--split" id="hero" aria-labelledby="hero-title">
  <div class="container page-hero__grid">
    <div class="page-hero__text">
      <h1 id="hero-title" class="hero__title">{esc(hero_h1)}</h1>
      <p class="lead">{linkify(hero_lead)}</p>
      {hero_buttons(ctas)}
    </div>
    {hero_figure("4x3", "media--accent-rule page-hero__media", "plant")}
  </div>
</section>''')

    # about section: H2s 1,2 then proizvodstvo subsection H2 3, then H2 4,5
    about_texts = vals(url, "about", "Текст")
    t1 = clean_text(about_texts[0])[0]
    t2 = ("Текущая страница связывает работу завода с месторождением шунгитосодержащих пород в Нигозерском регионе. "
          "По тексту сайта, нигозерский сланец использовали при строительстве Санкт-Петербурга с начала XVIII века; "
          "ручная добыча шунгитосодержащих сланцев началась в 1803 году. Страница также сообщает, что месторождение "
          "изучали в 1930-х, а применение пород в строительстве разрабатывали с 1960-х; проект завода, по этому же тексту, "
          "подготовил ГИПРОСТРОМ. Сайт приводит прочность 1200 кг/см² и морозостойкость для описываемых брусков и плит; "
          "эти характеристики относятся к историческому описанию и не подтверждают свойства современных товаров без спецификации партии.")
    t3 = clean_text(about_texts[2])[0]
    t4 = clean_text(about_texts[3])[0]
    pz_lead = clean_text(first_val(url, "proizvodstvo", "Лид"))[0]
    pz_steps_raw = first_val(url, "proizvodstvo", "Этапы")
    # подтверждённый этап — месторождение; остальное уточняется
    parts.append(f'''<section class="section" id="about" aria-labelledby="about-history-title">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="about-history-title">{esc(H[0])}</h2>
      <p>{linkify(t1)}</p>
      <h2 class="section-title section-title--h3" id="about-nigozero-title">{esc(H[1])}</h2>
      <p>{linkify(t2)}</p>
    </div>
  </div>
</section>
<section class="section section--inset" id="proizvodstvo" aria-labelledby="proizvodstvo-title">
  <div class="container">
    <header class="section-head">
      <p class="micro">ПРОИЗВОДСТВО · КОНДОПОГА</p>
      <h2 class="section-title" id="proizvodstvo-title">{esc(H[2])}</h2>
      <p class="lede">{linkify(pz_lead)}</p>
    </header>
    <div class="bento bento--steps">
      <article class="tile tile--accent">
        <p class="micro">ЭТАП 01</p>
        <h3 class="tile__title">Месторождение</h3>
        <p>Нигозерский регион.</p>
      </article>
      <article class="tile tile--dark on-dark">
        <p class="micro">ПЕРЕРАБОТКА · ПО ЗАЯВЛЕНИЮ КАРТОЧКИ КРОШКИ</p>
        <h3 class="tile__title">Дробление и классификация</h3>
        <p>На заводе в Карелии — ситовой анализ и паспорт качества партии с результатами лабораторных испытаний.</p>
      </article>
    </div>
    <p class="note-todo">Описание добычи, обработки, оборудования и выпуска продукции уточняется у завода. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    <p><a class="link link--standalone" href="/dobycha-shungita-v-karelii/">Добыча шунгита в Карелии {icon("arrow-right")}</a></p>
  </div>
</section>
<section class="section" id="about-places" aria-labelledby="about-places-title">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="about-places-title">{esc(H[3])}</h2>
      <p>{linkify(t3)}</p>
      <h2 class="section-title section-title--h3" id="about-products-title">{esc(H[4])}</h2>
      <p>{linkify(t4)}</p>
      <p><a class="link link--standalone" href="/catalog/">Каталог {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')

    # mining LinkBand with H2[5]
    mining_blocks = []
    # В секции mining два H2: нужный H2[5] + повтор «Наша продукция...» (не выводим дубль)
    raw_mining = sec_lines(PAGES, url, "mining")
    h2_seen = []
    cur_h2 = None
    para = {}
    for no, k, v in raw_mining:
        if k == "H2":
            cur_h2 = v
            h2_seen.append(v)
            para.setdefault(v, [])
        elif k == "Текст" and cur_h2:
            para[cur_h2].append(v)
    doc_h2 = next((h for h in h2_seen if h == H[5]), H[5])
    doc_text = clean_text(para.get(doc_h2, [""])[0])[0]
    parts.append(f'''<section class="section section--band" id="mining" aria-labelledby="mining-title">
  <div class="container">
    <div class="link-band link-band--stack">
      <h2 class="link-band__title" id="mining-title">{esc(H[5])}</h2>
      <p class="link-band__text">{linkify(doc_text)}</p>
      <div class="link-band__actions">
        <a class="btn btn--primary btn--compact" href="/dokumenty-i-sertifikaty/">Документы и сертификаты</a>
        <a class="btn btn--outline btn--compact" href="/blog/kak-proverit-kachestvo-shungita/">Как проверить качество</a>
      </div>
    </div>
  </div>
</section>''')

    # documents preview -> no doc files available; one confirmed-facts text block with H3
    docs_title = first_val(url, "documents", "H2")
    docs_text, _ = clean_val(url, "documents", "Текст")
    parts.append(f'''<section class="section" id="documents" aria-labelledby="documents-title">
  <div class="container">
    <header class="section-head">
      <p class="micro">ДОКУМЕНТЫ</p>
      <h3 class="sub-title" id="documents-title">{esc(docs_title)}</h3>
      <p class="lede">{linkify(docs_text)}</p>
    </header>
    <p><a class="link link--standalone" href="/kontakty/">Связаться с заводом {icon("arrow-right")}</a></p>
  </div>
</section>''')

    # CTA band (accent), title H3
    cta_h = first_val(url, "cta", "H2")
    cta_t = clean_text(first_val(url, "cta", "Текст"))[0]
    cta_btns = ctas_of(url, "cta")
    parts.append(cta_band("cta", cta_h, cta_t, cta_btns, "accent", "h3"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# ДОБЫЧА В КАРЕЛИИ
# ---------------------------------------------------------------------------
def build_mining(ctx):
    url = "/dobycha-shungita-v-karelii/"
    m = META[url]
    H = m["h2_list"]
    parts = []
    hero_h1 = first_val(url, "hero", "H1")
    ctas = ctas_of(url, "hero")
    parts.append(f'''<section class="page-hero page-hero--split" id="hero" aria-labelledby="hero-title">
  <div class="container page-hero__grid">
    <div class="page-hero__text">
      <h1 id="hero-title" class="hero__title">{esc(hero_h1)}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
      {hero_buttons(ctas)}
    </div>
    {hero_figure("4x3", "media--accent-rule page-hero__media", "quarry")}
  </div>
</section>''')

    # quarry: prose H2[0..2]
    q_texts = [clean_text(t)[0] for t in vals(url, "quarry", "Текст")]
    parts.append(f'''<section class="section" id="quarry">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="quarry-title">{esc(H[0])}</h2>
      <p>{linkify(q_texts[0])}</p>
      <h2 class="section-title section-title--h3" id="history-title">{esc(H[1])}</h2>
      <p>{linkify(q_texts[1])}</p>
      <h2 class="section-title section-title--h3" id="karier-title">{esc(H[2])}</h2>
      <p>{linkify(q_texts[2])}</p>
    </div>
  </div>
</section>''')

    # process: H2[3] + text, H2[4] + stages -> note
    p_lines = [clean_text(t)[0] if clean_text(t)[0] else None for t in vals(url, "process", "Текст")]
    proc_steps_raw = first_val(url, "process", "Этапы")
    parts.append(f'''<section class="section section--inset" id="process">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="kontrol-title">{esc(H[3])}</h2>
      <p>{linkify("На карточке крошки сайт заявляет ситовой анализ каждой партии и паспорт качества с результатами лабораторных испытаний. Эти сведения относятся к крошке и не переносятся автоматически на другие категории.")}</p>
      <h2 class="section-title section-title--h3" id="process-title">{esc(H[4])}</h2>
      <p class="note-todo">Подробная цепочка этапов от добычи до отгрузки уточняется у производства. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    </div>
    <div class="bento bento--steps">
      <article class="tile tile--accent"><p class="micro">ИСТОЧНИК</p><h3 class="tile__title">Нигозерский регион</h3><p>Месторождение, с которым страница завода связывает добычу.</p></article>
      <article class="tile"><p class="micro">ПЕРЕРАБОТКА</p><h3 class="tile__title">Кондопожский завод</h3><p>Упоминается в материалах о заводе; перечень операций уточняется.</p></article>
      <article class="tile tile--dark on-dark"><p class="micro">КОНТРОЛЬ</p><h3 class="tile__title">Паспорт партии</h3><p>По заявлению карточки крошки — ситовой анализ и паспорт качества с результатами испытаний каждой партии.</p></article>
    </div>
  </div>
</section>''')

    # facts section with H2[5] as main heading + H3 "Факты о добыче"
    facts_text = clean_text(first_val(url, "facts", "H2"))  # unused
    facts_blocks = []
    for no, k, v in sec_lines(PAGES, url, "facts"):
        if k == "Факт":
            facts_blocks.append(v)
    parts.append(f'''<section class="section" id="facts">
  <div class="container">
    <header class="section-head">
      <p class="micro">ЦЕНЫ · ОБЪЁМ · ДОСТАВКА</p>
      <h2 class="section-title section-title--h3" id="facts-title">{esc(H[5])}</h2>
      <p class="lede">{linkify(clean_text(vals(url, "facts", "Текст")[0])[0])}</p>
    </header>
    <div class="facts-wrap">
      <h3 class="sub-title" id="facts-subtitle">Факты о добыче</h3>
      {facts([("Регион", "Республика Карелия"), ("Место", "Нигозерское месторождение"), ("Адрес площадки в Кондопоге", "Медведегорское шоссе, д. 5")], "3", tones=True)}
      <p class="note-todo">Объёмы добычи, лицензия, оборудование и даты разработки уточняются у завода. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    </div>
  </div>
</section>''')

    # reference LinkBand H3
    ref_text = clean_text(first_val(url, "reference", "Текст"))[0]
    ref_btns = ctas_of(url, "reference")
    btns_html = []
    for i, (label, href) in enumerate(ref_btns):
        v = "btn--primary" if i == 0 else "btn--outline"
        btns_html.append(f'<a class="btn {v}" href="{attr(href)}">{esc(label)}</a>')
    parts.append(f'''<section class="section section--band" id="reference" aria-labelledby="reference-title">
  <div class="container">
    <div class="link-band">
      <h3 class="link-band__title link-band__title--h3" id="reference-title">Как добыча связана с производством</h3>
      <p class="link-band__text">{linkify(ref_text)}</p>
      <div class="link-band__actions">{''.join(btns_html)}</div>
    </div>
  </div>
</section>''')

    cta_h = first_val(url, "cta", "H2")
    cta_t = clean_text(first_val(url, "cta", "Текст"))[0]
    parts.append(cta_band("cta", cta_h, cta_t, ctas_of(url, "cta"), "accent", "h3"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Коммерческие страницы
# ---------------------------------------------------------------------------
INLINE_NOTE = '<span class="note-inline"><strong>Информация уточняется.</strong> <a class="link" href="/kontakty/">Уточните у завода</a></span>'


def text_or_note(raw):
    txt, had = clean_text(raw)
    if txt:
        return linkify(txt)
    if had:
        return INLINE_NOTE
    return ""


def extract_slugs(text):
    out = []
    for s in re.findall(r"/catalog/([a-z0-9\-]+)/", text):
        if s in CATS and s not in out:
            out.append(s)
    return out


def cards_from_section(url, section):
    for no, k, v in sec_lines(PAGES, url, section):
        if k and (k.startswith("Карточки") or k == "Карточки"):
            slugs = extract_slugs(v)
            if slugs:
                return slugs
    return []


def card_caption(url, section, key):
    """Текст «Карточка «X»: ...» из копи-дека."""
    vs = vals(url, section, key)
    return vs[0] if vs else ""


def build_cta_from_section(ctx, url, section="cta", variant="accent", heading_tag="h3", hid="cta"):
    h = first_val(url, section, "H2")
    t = clean_text(first_val(url, section, "Текст"))[0]
    return cta_band(hid, h, t, ctas_of(url, section), variant, heading_tag)


def build_hub(ctx):
    url = "/shungit-kupit/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(f'''<section class="page-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      <p class="micro">ПОДБОР · РАСЧЁТ · ДОСТАВКА</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
      {hero_buttons(ctas_of(url, "hero"))}
    </div>
  </div>
</section>''')
    # products (H2[0])
    slugs = cards_from_section(url, "products")
    ctx["items"].append(("itemlist", [(CATS[s]["card_title"], cat_path(s)) for s in slugs]))
    parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">КАТАЛОГ · 10 КАТЕГОРИЙ</p><h2 class="section-title" id="products-title">{esc(H[0])}</h2></div>
      <p class="lede">{esc(clean_text(first_val(url, "products", "Лид"))[0])}</p>
    </header>
    {catalog_grid(slugs)}
    <p class="section-tail"><a class="link link--standalone" href="/catalog/">Полный каталог {icon("arrow-right")}</a></p>
  </div>
</section>''')
    # terms: H2[1], H2[2]
    terms_texts = vals(url, "terms", "Текст")
    t_choose = clean_text(terms_texts[0])[0]
    parts.append(f'''<section class="section section--inset" id="terms">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="terms-choose-title">{esc(H[1])}</h2>
      <p>{linkify(t_choose)}</p>
      <h2 class="section-title section-title--h3" id="terms-wholesale-title">{esc(H[2])}</h2>
      <p>Товарные страницы содержат фразу «Специальное предложение для оптовиков». Минимальная партия и условия оптовой поставки уточняются у завода — <a class="link" href="/shungit-optom/">«Шунгит оптом»</a>.</p>
      <p><a class="link link--standalone" href="/shungit-optom/">Условия оптовых поставок {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    # geography: H2[3]
    parts.append(f'''<section class="section" id="geography" aria-labelledby="geography-title">
  <div class="container">
    <header class="section-head">
      <p class="micro">СПБ · КАРЕЛИЯ · МОСКВА</p>
      <h2 class="section-title" id="geography-title">{esc(H[3])}</h2>
      <p class="lede">{linkify(clean_text(first_val(url, "geography", "Лид"))[0])}</p>
    </header>
    {geo_grid([GEO_HUB_CARDS["spb"], GEO_HUB_CARDS["kareliya"], GEO_HUB_CARDS["moskva"]])}
  </div>
</section>''')
    # delivery: H2[4]
    d_del = info_card("Доставка", "Стоимость и срок зависят от адреса и состава заказа; точные условия уточняются у завода.", [("Доставка", "/dostavka/")])
    d_pick = info_card("Самовывоз", "Адрес склада — Колпино; график и порядок получения уточняются у завода.", [("Контакты", "/kontakty/")])
    d_pay = info_card("Оплата", INLINE_NOTE, [("Оплата", "/oplata/")])
    parts.append(f'''<section class="section" id="delivery" aria-labelledby="delivery-title">
  <div class="container">
    <header class="section-head"><p class="micro">ЛОГИСТИКА · ОПЛАТА</p><h2 class="section-title" id="delivery-title">{esc(H[4])}</h2></header>
    {info_grid([d_del, d_pick, d_pay], tones=True)}
  </div>
</section>''')
    # FAQ H2[5]
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq" aria-labelledby="faq-title">
  <div class="container">
    <header class="section-head"><p class="micro">ВОПРОСЫ И ОТВЕТЫ</p><h2 class="section-title" id="faq-title">{esc(H[5])}</h2></header>
    {faq_render(faq_items, "hub-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')
    # request
    req_h = first_val(url, "request", "H2")
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", first_val(url, "request", "MICRO"), "h3", req_h,
                           "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "product", "region", "comment"],
                           first_val(url, "request", "CTA") or "Отправить запрос", req_key="general_hub"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Гео-страницы
# ---------------------------------------------------------------------------
def geo_hero(url, lead, ctas, photo_key=None, alt=None):
    hero_media = hero_figure("4x3", "media--accent-rule page-hero__media", photo_key, alt)
    return f'''<section class="page-hero page-hero--split" id="hero" aria-labelledby="hero-title">
  <div class="container page-hero__grid">
    <div class="page-hero__text">
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead)}</p>
      {hero_buttons(ctas)}
    </div>
    {hero_media}
  </div>
</section>'''


def geo_faq_section(items, title, hid="faq"):
    return f'''<section class="section" id="{hid}">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="{hid}-title">{esc(title)}</h3></header>
    {faq_render(items, hid + "-list")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>'''


def geo_request_section(url, heading_tag, heading_text, heading_cls, lead, submit_label, region_value, faq_items):
    return lead_form("request", "request-title", "", heading_tag, heading_text, heading_cls, lead,
                     ["name", "phone", "email", "region", "product", "volume", "comment"],
                     submit_label, req_key="geo", region_value=region_value)


def build_geo(ctx, key):
    url = f"/shungit-kupit/{key}/"
    H = META[url]["h2_list"]
    geo_photo = {
        "spb": ("warehouse", None),
        "kareliya": ("quarry", None),
        "moskva": ("gravel", "Гранулированная фракция шунгита крупным планом"),
    }.get(key, (None, None))
    parts = [geo_hero(url, lead_of(url), ctas_of(url, "hero"), geo_photo[0], geo_photo[1])]
    p_texts = [clean_text(t)[0] for t in vals(url, "products", "Текст")]
    slugs = cards_from_section(url, "products")
    ctx["items"].append(("itemlist", [(CATS[s]["card_title"], cat_path(s)) for s in slugs]))
    cards_html = catalog_grid(slugs)
    catalog_link = '<p class="section-tail"><a class="link link--standalone" href="/catalog/">Полный каталог шунгита ' + icon("arrow-right") + "</a></p>"
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items

    if key == "spb":
        parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">САНКТ-ПЕТЕРБУРГ · КОЛПИНО</p><h2 class="section-title" id="products-title">{esc(H[0])}</h2></div>
      <p class="lede">{linkify(p_texts[0])}</p>
    </header>
    {cards_html}
    {catalog_link}
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="spb-sklad-title">{esc(H[1])}</h2>
      <p>{linkify(p_texts[1])}</p>
      <p class="note-todo">Время работы, предварительная запись, наличие и возможность осмотра уточняются у завода. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    </div>
  </div>
</section>
<section class="section section--inset" id="delivery" aria-labelledby="delivery-title">
  <div class="container">
    <header class="section-head"><p class="micro">ЛОГИСТИКА ПО СПБ И ОБЛАСТИ</p><h2 class="section-title" id="delivery-title">{esc(H[2])}</h2></header>
    {info_grid([
        info_card("Склад", "Адрес склада — Санкт-Петербург, г. Колпино, ул. Загородная, д. 9. Режим выдачи уточняется у завода.", [("Контакты", "/kontakty/")]),
        info_card("Доставка", "Тарифы, зоны и сроки доставки уточняются у завода.", [("Доставка", "/dostavka/")]),
        info_card("Оплата", INLINE_NOTE, [("Оплата", "/oplata/")]),
    ], tones=True)}
  </div>
</section>
<section class="section" id="terms">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="spb-opt-title">{esc(H[3])}</h2>
      <p>{linkify(p_texts[2])}</p>
      <h2 class="section-title section-title--h3" id="spb-price-title">{esc(H[4])}</h2>
      <p>{linkify(p_texts[3])}</p>
      <p class="note-todo">Условия доставки и самовывоза уточняются у завода. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    </div>
  </div>
</section>''')
        parts.append(geo_faq_section(faq_items, "Частые вопросы о покупке в Санкт-Петербурге"))
        parts.append(geo_request_section(url, "h2", H[5], "section-title section-title--h3", lead_of(url, "request"),
                                         first_val(url, "request", "CTA") or "Запросить наличие и условия", "Санкт-Петербург", faq_items))

    elif key == "kareliya":
        parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">КАРЕЛИЯ · КОНДОПОГА</p><h2 class="section-title" id="products-title">{esc(H[0])}</h2></div>
      <p class="lede">{linkify(p_texts[0])}</p>
    </header>
    {cards_html}
    {catalog_link}
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="kareliya-quarry-title">{esc(H[1])}</h2>
      <p>Адрес площадки: Республика Карелия, г. Кондопога, Медведегорское шоссе, д. 5. Посещение карьера, экскурсии и самовывоз уточняются у завода.</p>
      <h2 class="section-title section-title--h3" id="kareliya-producer-title">{esc(H[2])}</h2>
      <p>Происхождение товара и этапы обработки уточняются для конкретной позиции — <a class="link" href="/shungit-ot-proizvoditelya/">«Шунгит от производителя»</a>.</p>
    </div>
  </div>
</section>
<section class="section section--inset" id="delivery" aria-labelledby="delivery-title">
  <div class="container">
    <header class="section-head"><p class="micro">ДОСТАВКА И ПОЛУЧЕНИЕ</p><h2 class="section-title" id="delivery-title">{esc(H[3])}</h2></header>
    {info_grid([
        info_card("Регион", "Укажите населённый пункт и объём — способ, стоимость и срок уточняются у завода.", [("Доставка", "/dostavka/")]),
        info_card("Самовывоз", "Возможность и часы самовывоза уточняются у завода.", [("Контакты", "/kontakty/")]),
        info_card("Оплата", INLINE_NOTE, [("Оплата", "/oplata/")]),
    ], tones=True)}
  </div>
</section>
<section class="section" id="terms">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="kareliya-opt-title">{esc(H[4])}</h2>
      <p>Укажите объём и категорию; допустимый формат закупки, наличие и условия поставки уточняются у завода — <a class="link" href="/shungit-optom/">«Шунгит оптом»</a>.</p>
    </div>
  </div>
</section>''')
        parts.append(geo_faq_section(faq_items, "Частые вопросы о покупке в Карелии"))
        parts.append(geo_request_section(url, "h2", H[5], "section-title section-title--h3", lead_of(url, "request"),
                                         first_val(url, "request", "CTA") or "Запросить условия заказа", "Карелия", faq_items))

    else:  # moskva
        parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">МОСКВА · ДОСТАВКА ОТ ЗАВОДА</p><h2 class="section-title" id="products-title">{esc(H[0])}</h2></div>
      <p class="lede">Категории доступны для ознакомления; наличие каждой позиции уточняется у завода.</p>
    </header>
    {cards_html}
    {catalog_link}
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="moskva-opt-title">{esc(H[1])}</h2>
      <p>Укажите продукцию, объём и точку доставки. Порог «от 1 фуры» и состав партии уточняются у завода — <a class="link" href="/shungit-optom/">«Шунгит оптом»</a>.</p>
      <h2 class="section-title section-title--h3" id="moskva-delivery-title">{esc(H[2])}</h2>
      <p>Стоимость, срок, перевозчик и доставка до объекта уточняются у завода — <a class="link" href="/dostavka/">«Доставка»</a>.</p>
      <h2 class="section-title section-title--h3" id="moskva-price-title">{esc(H[3])}</h2>
      <p>Товарные карточки показывают цены на 17.12.2026: см. ассортимент выше. Условия отгрузки и стоимость доставки уточняются у менеджера.</p>
      <h2 class="section-title section-title--h3" id="moskva-order-title">{esc(H[4])}</h2>
      <p>{linkify(p_texts[4])}</p>
    </div>
  </div>
</section>
<section class="section section--inset" id="delivery" aria-labelledby="delivery-title">
  <div class="container">
    <header class="section-head"><p class="micro">ЛОГИСТИКА И ОПЛАТА</p><h3 class="sub-title" id="delivery-title">Получение заказа в Москве</h3></header>
    {info_grid([
        info_card("Доставка", "Условия доставки для адреса и заказа уточняются у завода.", [("Доставка", "/dostavka/")]),
        info_card("Самовывоз", "Возможность получения заказа в Москве уточняется у завода.", [("Контакты", "/kontakty/")]),
        info_card("Оплата", "Способ и график оплаты уточняются у завода.", [("Оплата", "/oplata/")]),
    ], tones=True)}
  </div>
</section>''')
        parts.append(f'''<section class="section" id="faq">
  <div class="container">
    <header class="section-head"><h2 class="section-title section-title--h3" id="faq-title">{esc(H[5])}</h2></header>
    {faq_render(faq_items, "moskva-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')
        parts.append(geo_request_section(url, "h3", "Как заказать шунгит в Москве", "section-title section-title--h3",
                                         lead_of(url, "request"), first_val(url, "request", "CTA") or "Запросить расчёт доставки", "Москва", faq_items))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# ШУНГИТ ОТ ПРОИЗВОДИТЕЛЯ
# ---------------------------------------------------------------------------
def build_producer(ctx):
    url = "/shungit-ot-proizvoditelya/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(f'''<section class="page-hero page-hero--split" id="hero" aria-labelledby="hero-title">
  <div class="container page-hero__grid">
    <div class="page-hero__text">
      <p class="micro">ПРОИЗВОДИТЕЛЬ · КАРЕЛИЯ · КОЛПИНО</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
      {hero_buttons(ctas_of(url, "hero"))}
    </div>
    {hero_figure("4x3", "media--accent-rule page-hero__media", "plant")}
  </div>
</section>''')
    # advantages H2[0]
    tiles_raw = first_val(url, "advantages", "Плитки")
    tile_items = [t.strip() for t in tiles_raw.split(";") if t.strip()]
    tiles = []
    for i, item in enumerate(tile_items, 1):
        if " — " in item:
            title, text = item.split(" — ", 1)
        else:
            title, text = item, ""
        cls = "tile"
        extra = ""
        if i == 1:
            cls += " tile--accent"
        elif i == len(tile_items):
            cls += " tile--dark on-dark"
            extra = " on-dark"
        tiles.append(
            f'<article class="{cls}"><p class="micro">0{i}</p>'
            f'<h3 class="tile__title">{esc(title.strip())}</h3><p>{esc(text.strip().rstrip("."))}.</p></article>'
        )
    adv_lead = clean_text(first_val(url, "advantages", "Лид"))[0]
    parts.append(f'''<section class="section" id="advantages" aria-labelledby="advantages-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ПРЯМОЙ ЗАПРОС</p><h2 class="section-title" id="advantages-title">{esc(H[0])}</h2></div>
      <p class="lede">{linkify(adv_lead)}</p>
    </header>
    <div class="benefits-grid">{''.join(tiles)}</div>
  </div>
</section>''')
    # proof: H2[1], H3 documents
    proof_blocks = {}
    cur = None
    for no, k, v in sec_lines(PAGES, url, "proof"):
        if k == "H2":
            cur = v
            proof_blocks[cur] = []
        elif k == "Текст" and cur:
            proof_blocks[cur].append(v)
    parts.append(f'''<section class="section section--inset" id="proof" aria-labelledby="proof-title">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="proof-title">{esc(H[1])}</h2>
      <p>Добыча связана с Нигозерским месторождением, производство расположено в Кондопоге. Операции, лицензии и характеристики сырья уточняются у завода.</p>
      <h3 class="sub-title" id="proof-docs-title">Документы на продукцию</h3>
      <p>Запросите перечень документов на выбранную позицию; сертификаты, декларации и ГОСТ не заявляются без подтверждения.</p>
      <p><a class="link" href="/o-zavode/#proizvodstvo">Производство на заводе</a> · <a class="link" href="/dokumenty-i-sertifikaty/">Документы и сертификаты</a></p>
    </div>
  </div>
</section>''')
    # products H2[2]
    slugs = cards_from_section(url, "products")
    ctx["items"].append(("itemlist", [(CATS[s]["card_title"], cat_path(s)) for s in slugs]))
    prod_text = ("В каталоге представлены категории для разных задач. Для новых категорий и спорных характеристик "
                 "необходимо подтверждение; медицинские и оздоровительные свойства не заявляются.")
    parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ЛИНЕЙКА ПРОДУКЦИИ</p><h2 class="section-title" id="products-title">{esc(H[2])}</h2></div>
      <p class="lede">{linkify(prod_text)}</p>
    </header>
    {catalog_grid(slugs)}
    <p class="section-tail"><a class="link link--standalone" href="/catalog/">Полный каталог {icon("arrow-right")}</a></p>
  </div>
</section>''')
    # wholesale block: H2[3], H2[4], H2[5]
    parts.append(f'''<section class="section section--inset" id="wholesale">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="wholesale-terms-title">{esc(H[3])}</h2>
      <p>Текущие карточки некоторых товаров говорят о специальном предложении для оптовиков. Минимальная партия и условия поставки уточняются у завода. Частный запрос — <a class="link" href="/shungit-kupit/">«Купить шунгит»</a>.</p>
      <h2 class="section-title section-title--h3" id="warehouse-title">{esc(H[4])}</h2>
      <p>Адрес: Санкт-Петербург, г. Колпино, ул. Загородная, д. 9. Наличие, график и осмотр товара уточняются у завода.</p>
      <h2 class="section-title section-title--h3" id="wholesale-distinguish-title">{esc(H[5])}</h2>
      <p>Попросите указать изготовителя, адрес производственной площадки, этапы работ и документы на партию. Сверьте сведения с договором и товарными документами; не считайте рекламный слоган доказательством.</p>
      <p><a class="link link--standalone" href="/shungit-optom/">Оптовые поставки {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    # request H2[6]
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", "", "h2", H[6], "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "product", "region", "volume", "comment"],
                           first_val(url, "request", "CTA") or "Запросить условия", req_key="producer"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# ШУНГИТ ОПТОМ
# ---------------------------------------------------------------------------
def build_optom(ctx):
    url = "/shungit-optom/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(f'''<section class="page-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      <p class="micro">B2B · ОПТ · РАСЧЁТ</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
      {hero_buttons(ctas_of(url, "hero"))}
    </div>
  </div>
</section>''')
    # how: H2[0]
    how_lead = clean_text(first_val(url, "how", "Лид"))[0]
    steps_raw = first_val(url, "how", "Этапы")
    step_titles = []
    for part in re.split(r"\d+\)\s*", steps_raw):
        part = part.strip().rstrip(".")
        if part:
            step_titles.append(part)
    steps = [dict(title=t) for t in step_titles]
    parts.append(f'''<section class="section" id="how" aria-labelledby="how-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ПОРЯДОК ЗАКАЗА</p><h2 class="section-title" id="how-title">{esc(H[0])}</h2></div>
      <p class="lede">{linkify(how_lead)}</p>
    </header>
    {flow(steps, "5") if steps else ""}
    <p class="note-todo">Условия поставки уточняются: минимальная партия и её применимость по категориям, скидки, отсрочка, срок, цена, порядок оплаты и документы. <a class="link" href="/kontakty/">Запросить условия</a></p>
  </div>
</section>''')
    # products H2[1] + H3 materials
    slugs = cards_from_section(url, "products")
    ctx["items"].append(("itemlist", [(CATS[s]["card_title"], cat_path(s)) for s in slugs]))
    prod_text = clean_text(vals(url, "products", "Текст")[0])[0]
    land_text = clean_text(vals(url, "products", "Текст")[1])[0] if len(vals(url, "products", "Текст")) > 1 else ""
    parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ДЛЯ ОПТОВЫХ ЗАКУПОК</p><h2 class="section-title" id="products-title">{esc(H[1])}</h2></div>
      <p class="lede">{linkify(prod_text)}</p>
    </header>
    {catalog_grid(slugs)}
    <div class="topic-block">
      <h3 class="sub-title" id="landshaft-materials-title">Материалы для ландшафта</h3>
      <p class="prose-lead">{linkify(land_text)}</p>
      <p class="section-tail"><a class="link link--standalone" href="/catalog/">Полный каталог {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    # calculator H2[2]
    parts.append(f'''<section class="section section--inset" id="calculator" aria-labelledby="calculator-title">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="calculator-title">{esc(H[2])}</h2>
      <p>Автоматический калькулятор не предусмотрен. Форма собирает данные для запроса расчёта; цену автоматически не рассчитывает.</p>
      <p><a class="link link--standalone" href="#request">Запросить оптовый расчёт {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    # logistics H2[3]
    parts.append(f'''<section class="section" id="logistics" aria-labelledby="logistics-title">
  <div class="container">
    <header class="section-head"><p class="micro">ДОСТАВКА КРУПНЫХ ПАРТИЙ</p><h2 class="section-title" id="logistics-title">{esc(H[3])}</h2></header>
    {info_grid([
        info_card("Маршрут и перевозчик", "Укажите конечный адрес и параметры груза. Маршрут, перевозчик, стоимость и срок уточняются у завода.", [("Доставка", "/dostavka/")]),
        info_card("Отгрузка", "Место формирования отгрузки уточняется у завода; маршрут согласуйте с менеджером до оплаты.", [("Контакты", "/kontakty/")]),
    ], tones=True)}
  </div>
</section>''')
    # documents H2[4]
    parts.append(f'''<section class="section section--inset" id="documents" aria-labelledby="documents-title">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="documents-title">{esc(H[4])}</h2>
      <p class="note-todo">Перечень и наличие документов на партию уточняются у завода. Сертификаты, декларации, ГОСТ и лабораторные протоколы не заявляются без подтверждения. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
      <p><a class="link link--standalone" href="/dokumenty-i-sertifikaty/">Документы и сертификаты {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    # FAQ H3
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="faq-title">Частые вопросы об оптовом заказе</h3></header>
    {faq_render(faq_items, "optom-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')
    # request H2[5]
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", "", "h2", H[5], "section-title section-title--h3", req_lead,
                           ["company", "name", "phone", "email", "region", "product", "volume", "comment"],
                           first_val(url, "request", "CTA") or "Запросить оптовый расчёт", req_key="b2b"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# КАТАЛОГ (ХАБ)
# ---------------------------------------------------------------------------
CATALOG_H2_TEXTS = {
    "Каталог шунгита: все категории продукции": None,
    "Плитка и брусчатка из шунгита": "Это отдельные страницы. Сравнивайте только подтверждённые назначение и форматы; параметры одной категории не переносятся на другую.",
    "Сланец, глыбы и булыжники": "Перейдите к соответствующей категории; варианты и весовые параметры уточняются по текущей карточке.",
    "Шунгит для воды и колодцев": "Используйте только инструкции и характеристики, подтверждённые производителем. Эффективность очистки и влияние на здоровье здесь не заявляются.",
    "Камни для аквариума и декор": "Категория «Камни для аквариума» названа в каталоге. Состав, обработка и рекомендации для применения уточняются у завода.",
    "Крошка и шунгитовая лапша": "Уточните фракцию, форму, фасовку и назначение перед выбором.",
    "Как подобрать продукцию под задачу": "Опишите задачу менеджеру, затем сверьте назначение, характеристики, единицу продажи, наличие и доставку.",
}


def build_catalog(ctx):
    url = "/catalog/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(f'''<section class="page-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      <p class="micro">КАТАЛОГ · 10 КАТЕГОРИЙ</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
      {hero_buttons(ctas_of(url, "hero"))}
    </div>
  </div>
</section>''')
    # products section: 7 H2
    parts.append(f'''<section class="section" id="products" aria-labelledby="products-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">ВСЕ КАТЕГОРИИ ПРОДУКЦИИ</p><h2 class="section-title" id="products-title">{esc(H[0])}</h2></div>
    </header>
    {catalog_grid(CAT_ORDER)}
  </div>
</section>''')
    ctx["items"].append(("itemlist", [(CATS[s]["card_title"], cat_path(s)) for s in CAT_ORDER]))
    parts.append('<section class="section section--topics" id="catalog-topics"><div class="container"><div class="topics-grid">')
    for i, h in enumerate(H[1:], 1):
        text = CATALOG_H2_TEXTS.get(h, "")
        parts.append(
            f'<article class="topic-card"><h2 class="section-title section-title--h3" id="topic-{i}">{esc(h)}</h2>'
            f'<p>{esc(text)}</p></article>'
        )
    parts.append("</div></div></section>")
    # delivery H3
    parts.append(f'''<section class="section section--inset" id="delivery">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="delivery-title">Доставка и получение заказа</h3></header>
    {info_grid([
        info_card("Доставка", "Расчёт для категории и адреса уточняется у завода.", [("Доставка", "/dostavka/")]),
        info_card("Самовывоз", "Адрес склада известен — Колпино; условия выдачи уточняются у завода.", [("Контакты", "/kontakty/")]),
        info_card("Оплата", INLINE_NOTE, [("Оплата", "/oplata/")]),
    ], tones=True)}
  </div>
</section>''')
    # FAQ (H3; schema FAQPage для каталога не предусмотрена page-meta)
    faq_items = faq_items_for(url, "faq")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="faq-title">Вопросы о выборе и покупке</h3></header>
    {faq_render(faq_items, "catalog-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')
    # request
    req_h = first_val(url, "request", "H2")
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", "", "h3", req_h, "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "product", "region", "comment"],
                           first_val(url, "request", "CTA") or "Отправить запрос", req_key="general_catalog"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# КАТЕГОРИИ КАТАЛОГА
# ---------------------------------------------------------------------------
def build_category(ctx, slug):
    url = cat_path(slug)
    c = CATS[slug]
    H = META[url]["h2_list"]
    parts = []
    # --- ProductHero ---
    hero_h1 = first_val(url, "hero", "H1")
    lead = LEAD_OVERRIDES.get(url) or clean_text(first_val(url, "hero", "Лид"))[0]
    specs_dl = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in c["hero_params"])
    p = c["price"]
    if p:
        price_block = (
            f'<p class="micro">Цена на 17.12.2026</p>'
            f'<p class="product-hero__price-line"><span class="price">{esc(p["value"])}</span> '
            f'<span class="price-unit">{esc(p["unit"])}</span></p>'
            + (f'<p class="caption">Первоначальная цена — {esc(p["old"])} · распродажа.</p>' if p.get("old") else "")
            + '<p class="caption">Наличие уточняйте на дату заказа.</p>'
        )
    else:
        price_block = (
            f'<p class="micro">Цена</p>'
            f'<p class="product-hero__price-line"><span class="price price--text">Информация уточняется</span></p>'
            f'<p class="caption">{esc(UNKNOWN_PRICE_TEXT)}</p>'
        )
    ctas = ctas_of(url, "hero")
    primary_label = ctas[0][0] if ctas else "Запросить условия"
    sec_label, sec_href = c["secondary"]
    hero_note = c.get("hero_note") or ""
    parts.append(f'''<section class="product-hero" id="hero" aria-labelledby="hero-title">
  <div class="container product-hero__grid">
    <div class="product-hero__content">
      <p class="micro">КАТЕГОРИЯ</p>
      <h1 id="hero-title" class="hero__title">{esc(hero_h1)}</h1>
      <p class="lead">{linkify(lead)}</p>
      <dl class="product-hero__specs">{specs_dl}</dl>
      <div class="product-hero__price">{price_block}</div>
      {('<p class="caption product-hero__note">' + esc(hero_note) + '</p>') if hero_note else ""}
      <div class="hero__actions">
        <a class="btn btn--primary" href="#request">{esc(primary_label)}</a>
        <a class="btn btn--outline" href="{attr(sec_href)}">{esc(sec_label)}</a>
      </div>
    </div>
    {hero_figure("4x3", "media--accent-rule product-hero__media", CAT_PHOTO.get(slug))}
  </div>
</section>''')

    # --- description: H2s из page-meta ---
    deck_h2_to_texts = {}
    cur_h2 = None
    for no, k, v in sec_lines(PAGES, url, "description"):
        if k == "H2":
            cur_h2 = v.split(" {#")[0].strip()
            deck_h2_to_texts.setdefault(cur_h2, [])
        elif k == "Текст" and cur_h2:
            deck_h2_to_texts[cur_h2].append(v)
    over = DESC_OVERRIDES.get(url, {})
    desc_html = ['<section class="section" id="description"><div class="container"><div class="prose">']
    for i, h in enumerate(H):
        if slug == "kroshka-shungita" and h == "Преимущества покупки у производителя":
            extra_h, extra_p = KROSHKA_EXTRA_H3
            desc_html.append(f'<h3 class="sub-title" id="desc-extra-title">{esc(extra_h)}</h3><p>{linkify(extra_p)}</p>')
        desc_html.append(f'<h2 class="section-title section-title--h3" id="desc-{i + 1}">{esc(h)}</h2>')
        if h in over:
            for item in over[h]:
                if item.strip().startswith("<p") or item.strip().startswith("<div") or item.strip().startswith("<ul") or item.strip().startswith("<ol"):
                    desc_html.append(item)
                else:
                    desc_html.append(f"<p>{linkify(item)}</p>")
        else:
            raws = deck_h2_to_texts.get(h, [])
            if not raws:
                desc_html.append(TODO_NOTE_HTML)
            else:
                for raw in raws:
                    txt, had = clean_text(raw)
                    if txt:
                        desc_html.append(f"<p>{linkify(txt)}</p>")
                    elif had:
                        desc_html.append(TODO_NOTE_HTML)
    desc_html.append("</div></div></section>")
    parts.append("".join(desc_html))

    # --- specs table ---
    if c.get("specs_rows"):
        rows = "".join(
            f'<tr><th scope="row">{esc(k)}</th><td>{esc(v)}</td></tr>' for k, v in c["specs_rows"]
        )
        note = f'<p class="caption spec-table__note">{esc(c["specs_note"])}</p>' if c.get("specs_note") else ""
        parts.append(f'''<section class="section section--inset" id="specs" aria-labelledby="specs-title">
  <div class="container">
    <div class="spec-table">
      <h3 class="spec-table__title sub-title" id="specs-title">Характеристики</h3>
      <div class="table-scroll" role="region" aria-label="Характеристики: {attr(c["card_title"])}" tabindex="0">
        <table>
          <caption class="visually-hidden">Характеристики: {esc(c["card_title"])}</caption>
          <thead><tr><th scope="col">Параметр</th><th scope="col">Значение</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      {note}
    </div>
  </div>
</section>''')

    # --- delivery (общие сведения, без H2) ---
    parts.append(f'''<section class="section" id="delivery">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="delivery-title">Доставка и оплата</h3></header>
    {info_grid([
        info_card("Доставка", "Срок, способ, стоимость и упаковка уточняются у завода.", [("Доставка", "/dostavka/")]),
        info_card("Самовывоз", "Адрес склада — Колпино, ул. Загородная, д. 9. Условия выдачи уточняются у завода.", [("Контакты", "/kontakty/")]),
        info_card("Оплата", "Способы оплаты уточняются у завода.", [("Оплата", "/oplata/")]),
    ], tones=True)}
  </div>
</section>''')

    # --- FAQ ---
    if c.get("faq_show"):
        faq_items = faq_items_for(url, "faq*")
        ctx["faqs"] = faq_items
        parts.append(f'''<section class="section section--inset" id="faq">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="faq-title">Вопросы и ответы</h3></header>
    {faq_render(faq_items, "cat-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')

    # --- related ---
    rel_line = first_val(url, "related", None) if False else ""
    rel_raw = ""
    for no, k, v in sec_lines(PAGES, url, "related"):
        if v:
            rel_raw = v
            break
    rel_items = []
    for m in re.finditer(r"([А-ЯЁA-Zа-яёa-z][^;]*?)\s*→\s*(/catalog/[a-z0-9\-]+/|/catalog/)", rel_raw):
        href = m.group(2)
        if href == "/catalog/":
            rel_items.append(("Каталог", "/catalog/"))
        else:
            s = href.strip("/").split("/")[-1]
            if s in CAT_NAMES and s != slug and all(h != href for _, h in rel_items):
                rel_items.append((CAT_NAMES[s], href))
    # добираем до 4 смежных категорий, если в деке меньше
    if len([1 for _, h in rel_items if h != "/catalog/"]) < 3:
        for s in CAT_ORDER:
            if s != slug and all(h != cat_path(s) for _, h in rel_items):
                rel_items.insert(-1 if rel_items and rel_items[-1][1] == "/catalog/" else len(rel_items), (CAT_NAMES[s], cat_path(s)))
            if len([1 for _, h in rel_items if h != "/catalog/"]) >= 3:
                break
    rel_html = related_links(rel_items[:4], "Похожие категории", "related")
    parts.append(f'<section class="section" id="related"><div class="container">{rel_html}</div></section>')

    # --- request form ---
    req_h = first_val(url, "request", "H2")
    parts.append(lead_form("request", "request-title", "ЗАЯВКА НА КАТЕГОРИЮ", "h3", req_h, "section-title section-title--h3", "",
                           ["name", "phone", "product", "volume", "region", "comment"],
                           first_val(url, "request", "CTA") or "Запросить условия", req_key="product",
                           product_value=slug))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# БЛОГ
# ---------------------------------------------------------------------------
def build_blog(ctx):
    url = "/blog/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(f'''<section class="page-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      <p class="micro">БЛОГ · О ШУНГИТЕ</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
    </div>
  </div>
</section>''')
    # articles section
    groups = [
        (H[1], ["shungit-chto-eto"]),
        (H[2], ["shungit-primenenie", "svoystva-i-primenenie-shungita"]),
        (H[3], ["kak-proverit-kachestvo-shungita"]),
        (H[4], ["proizvoditeli-shungita"]),
    ]
    blocks = []
    for gi, (title, slugs) in enumerate(groups, 1):
        cards = "".join(article_card(s) for s in slugs)
        blocks.append(
            f'<section class="blog-group" aria-labelledby="blog-group-{gi}">'
            f'<h2 class="sub-title" id="blog-group-{gi}">{esc(title)}</h2>'
            f'<div class="article-grid">{cards}</div></section>'
        )
    reader_text = "Ответы на вопросы о качестве, применении и заказе готовятся только по подтверждённым сведениям. Задайте вопрос через <a class=\"link\" href=\"/kontakty/\">страницу контактов</a>."
    parts.append(f'''<section class="section" id="articles" aria-labelledby="articles-title">
  <div class="container">
    <header class="section-head section-head--split">
      <div><p class="micro">МАТЕРИАЛЫ ЗАВОДА</p><h2 class="section-title" id="articles-title">{esc(H[0])}</h2></div>
    </header>
    <div class="blog-groups">{''.join(blocks)}</div>
    <div class="topic-block">
      <h2 class="section-title section-title--h3" id="blog-readers-title">{esc(H[5])}</h2>
      <p class="prose-lead">{reader_text}</p>
      <p><a class="link link--standalone" href="/kontakty/">Задать вопрос {icon("arrow-right")}</a></p>
    </div>
  </div>
</section>''')
    ctx["items"].append(("itemlist", [(META[blog_path(p["slug"])]["h1"], blog_path(p["slug"])) for p in BLOG_POSTS]))
    parts.append(build_cta_from_section(ctx, url, "cta", "accent", "h3", "cta"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# СТАТЬИ БЛОГА
# ---------------------------------------------------------------------------
CYRILLIC_LOOKALIKES = str.maketrans({
    "а": "a", "в": "b", "е": "e", "к": "k", "м": "m", "н": "h", "о": "o",
    "р": "p", "с": "c", "т": "t", "у": "y", "х": "x",
})


def normalize_anchor(raw):
    raw = raw.strip().lstrip("#")
    raw = raw.translate(CYRILLIC_LOOKALIKES)
    raw = re.sub(r"[^a-z0-9\-]+", "-", raw.lower()).strip("-")
    return raw


def build_article(ctx):
    url = ctx["url"]
    m = META[url]
    H = m["h2_list"]
    parts = []
    _art_slug = url.strip("/").split("/")[-1]
    _art_key, _art_alt = ARTICLE_PHOTO.get(_art_slug, (None, None))
    article_hero_media = hero_figure("16x9", "media--accent-rule article-hero__media", _art_key, _art_alt)
    # ---- ArticleHero ----
    parts.append(f'''<section class="article-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="article-hero__text">
      <p class="micro">БЛОГ · О ШУНГИТЕ</p>
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
    </div>
    {article_hero_media}
  </div>
</section>''')
    # ---- article-body ----
    lines = sec_lines(PAGES, url, "article-body")
    toc_items = []
    toc_raw = ""
    for no, k, v in lines:
        if k == "TOC":
            toc_raw = v
            break
    for part in toc_raw.split(";"):
        part = part.strip().rstrip(".")
        if "→" in part:
            label, anchor = part.split("→", 1)
            toc_items.append((label.strip(), normalize_anchor(anchor)))
    body = []
    if toc_items:
        toc_lis = "".join(f'<li><a href="#{attr(a)}">{esc(t)}</a></li>' for t, a in toc_items)
        body.append(f'<nav class="toc toc--dark on-dark" id="toc" aria-label="Содержание статьи"><p class="micro">СОДЕРЖАНИЕ</p><ol>{toc_lis}</ol></nav>')
    qa_items = []
    qa_buffer = []
    in_qa = False
    current_h2_id = ""

    def flush_qa():
        nonlocal qa_buffer
        if qa_buffer:
            body.append(faq_block(qa_buffer, "article-faq"))
            ctx["faqs"].extend(qa_buffer)
            qa_buffer = []

    for no, k, v in lines:
        if k == "TOC":
            continue
        if k == "H2":
            if in_qa:
                flush_qa()
            mm = re.search(r"\{#([^}]+)\}", v)
            raw_anchor = mm.group(1) if mm else ""
            title = re.sub(r"\s*\{#[^}]+\}", "", v).strip()
            aid = normalize_anchor(raw_anchor) if raw_anchor else normalize_anchor(title)[:40]
            current_h2_id = aid
            body.append(f'<h2 id="{attr(aid)}" tabindex="-1">{esc(title)}</h2>')
            in_qa = "вопросы" in title.lower()
            if len(toc_items) and not any(a == aid for _, a in toc_items):
                # на случай расхождения id — всё равно выведем якорь
                pass
            continue
        if k == "Вопрос" or (k is None and v.startswith("Вопрос:")):
            mm = re.match(r"^(?:Вопрос:\s*)?(.*?)\s+Ответ:\s*(.*)$", v, re.S)
            if mm:
                q = mm.group(1).strip()
                a_raw = mm.group(2).strip()
                over = FAQ_ANS_OVERRIDES.get(url, {})
                if q in over:
                    ans = over[q]
                else:
                    txt, had = clean_text(a_raw)
                    ans = faq_plain(txt) if txt else TODO_NOTE_PLAIN
                qa_buffer.append((q, ans))
            continue
        # обычный абзац (иногда с ключом «Текст» или произвольным «Практический вывод: ...»)
        txt, had = clean_text(v)
        if txt:
            body.append(f"<p>{linkify(txt)}</p>")
        elif had:
            body.append(TODO_NOTE_HTML)
    if in_qa:
        flush_qa()
    parts.append(f'''<section class="section" id="article-body">
  <div class="container">
    <div class="article-prose prose">{''.join(body)}</div>
  </div>
</section>''')
    # ---- related ----
    rel_raw = ""
    for no, k, v in sec_lines(PAGES, url, "related"):
        if v:
            rel_raw = v
            break
    rel_items = []
    for part in rel_raw.split(";"):
        if "→" not in part:
            continue
        label, href = part.split("→", 1)
        href = href.strip().rstrip(".")
        if href.startswith("/"):
            rel_items.append((label.strip().rstrip("."), href))
    rel_html = related_links(rel_items, "Похожие материалы", "related")
    parts.append(f'<section class="section section--inset" id="related"><div class="container">{rel_html}</div></section>')
    # ---- cta ----
    parts.append(build_cta_from_section(ctx, url, "cta", "accent", "h3", "cta"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# ИНФОРМАЦИОННЫЕ СТРАНИЦЫ
# ---------------------------------------------------------------------------
def inner_hero(url, micro_text=None):
    micro_html = f'<p class="micro">{esc(micro_text)}</p>' if micro_text else ""
    return f'''<section class="page-hero" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      {micro_html}
      <h1 id="hero-title" class="hero__title">{esc(first_val(url, "hero", "H1"))}</h1>
      <p class="lead">{linkify(lead_of(url))}</p>
    </div>
  </div>
</section>'''


DOCS_OVERRIDES = {
    "Шунгит качества: какие документы подтверждают характеристики": "В карточке крошки есть заявление о паспорте качества с результатами лабораторных испытаний для каждой партии. Запрашивайте документ, относящийся к конкретному товару и партии.",
    "Паспорт качества на партию шунгита": "В карточке крошки указано, что паспорт качества с результатами испытаний сопровождает каждую партию. Копию на выбранную партию уточняйте у завода.",
    "Сертификаты и декларации соответствия": "Информация о сертификатах и декларациях соответствия уточняется у завода. Перечень документов будет опубликован после подтверждения.",
    "Как проверить подлинность шунгита": "Сверьте наименование товара, спецификацию, маркировку и документы партии. Бытовой визуальный осмотр не доказывает состав; подробный чек-лист — в статье /blog/kak-proverit-kachestvo-shungita/.",
    "Как запросить копии документов": "Укажите категорию товара и номер партии, если он известен. Копию документа на выбранную партию запрашивайте у завода до заказа — /kontakty/.",
    "Наша продукция и контроль качества": "Процедуры контроля и перечень проверяемых параметров уточняются у завода. Лабораторные испытания не заявляются без подтверждённых протоколов.",
}


def build_docs(ctx):
    url = "/dokumenty-i-sertifikaty/"
    H = META[url]["h2_list"]
    parts = []
    parts.append(inner_hero(url, "ДОКУМЕНТЫ · КАЧЕСТВО · ПАРТИЯ"))
    blocks = []
    for i, h in enumerate(H):
        txt = DOCS_OVERRIDES.get(h, "")
        blocks.append(f'<h2 class="section-title section-title--h3" id="docs-{i+1}">{esc(h)}</h2><p>{linkify(txt)}</p>')
    parts.append(f'''<section class="section" id="about-docs">
  <div class="container">
    <div class="prose prose--wide">{''.join(blocks)}</div>
  </div>
</section>
<section class="section section--inset" id="documents">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="documents-title">Доступные документы</h3></header>
    <p class="note-todo">Документ пока не опубликован. Запросите сведения у менеджера: паспорт качества партии крошки заявлен в карточке товара, копию на конкретную партию можно запросить у завода.</p>
    <p><a class="link link--standalone" href="/kontakty/">Запросить документы {icon("arrow-right")}</a></p>
  </div>
</section>''')
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq">
  <div class="container">
    <header class="section-head"><h3 class="sub-title" id="faq-title">Вопросы о документах</h3></header>
    {faq_render(faq_items, "docs-faq")}
    <p class="section-tail"><a class="link link--standalone" href="/faq/">Все вопросы {icon("arrow-right")}</a></p>
  </div>
</section>''')
    parts.append(build_cta_from_section(ctx, url, "cta", "accent", "h3", "cta"))
    return "\n".join(parts)


def build_delivery(ctx):
    url = "/dostavka/"
    H = META[url]["h2_list"]
    parts = [inner_hero(url, "ДОСТАВКА · САМОВЫВОЗ · РАСЧЁТ")]
    parts.append(f'''<section class="section" id="delivery" aria-labelledby="delivery-title">
  <div class="container">
    <header class="section-head"><p class="micro">ГЕОГРАФИЯ И СПОСОБЫ</p><h2 class="section-title" id="delivery-title">{esc(H[0])}</h2></header>
    <p class="prose-lead">Производство расположено в Кондопоге, склад — в Колпино. Маршрут, стоимость и сроки доставки уточняются у завода.</p>
    {logi_svg("Схема: производство в Кондопоге — склад в Колпино — адрес покупателя. Расстояния и сроки не указаны.")}
    {info_grid([
        info_card("Доставка", "Порядок расчёта и условия доставки уточняются у завода.", [("Уточнить у завода", "/kontakty/")]),
        info_card("Самовывоз", "Адрес склада в Колпино опубликован. Наличие самовывоза, режим работы, запись и условия выдачи уточняются у завода.", [("Контакты", "/kontakty/")]),
        info_card("Оптовый заказ", "Товарные страницы упоминают специальное предложение для оптовиков; минимальная партия, состав и логистика уточняются у завода.", [("Шунгит оптом", "/shungit-optom/")]),
    ], tones=True)}
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="delivery-spb-title">{esc(H[1])}</h2>
      <p>Адрес склада: Санкт-Петербург, г. Колпино, ул. Загородная, д. 9. Условия доставки по Санкт-Петербургу и области уточняются у завода.</p>
      <h2 class="section-title section-title--h3" id="delivery-regions-title">{esc(H[2])}</h2>
      <p>Маршруты и способы отправки в Карелию, Москву и регионы России уточняются у завода.</p>
      <h2 class="section-title section-title--h3" id="delivery-opt-title">{esc(H[3])}</h2>
      <p>На товарных страницах есть фраза «Специальное предложение для оптовиков». Минимальный объём, тоннаж и условия доставки крупных партий уточняются у завода — <a class="link" href="/shungit-optom/">«Шунгит оптом»</a>.</p>
    </div>
  </div>
</section>
<section class="section section--inset" id="conditions">
  <div class="container">
    <div class="prose prose--wide">
      <h2 class="section-title section-title--h3" id="conditions-price-title">{esc(H[4])}</h2>
      <p>Условия расчёта и стоимость доставки уточняются у завода. Позвоните по телефону +7 (921) 326-26-53 или напишите в Telegram либо WhatsApp.</p>
      <h3 class="sub-title" id="conditions-terms-title">Условия, сроки и упаковка</h3>
      <p class="note-todo">Сроки, перевозчик, упаковка, погрузка, разгрузка и порядок претензий уточняются у завода. <a class="link" href="/kontakty/">Уточнить у завода</a></p>
    </div>
  </div>
</section>''')
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section" id="faq" aria-labelledby="faq-title">
  <div class="container">
    <header class="section-head"><p class="micro">ВОПРОСЫ И ОТВЕТЫ</p><h2 class="section-title" id="faq-title">{esc(H[5])}</h2></header>
    {faq_render(faq_items, "delivery-faq")}
  </div>
</section>''')
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", "", "h3", first_val(url, "request", "H2"), "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "region", "product", "volume", "comment"],
                           first_val(url, "request", "CTA") or "Запросить расчёт", req_key="delivery"))
    return "\n".join(parts)


PAYMENT_TEXTS = {
    "Оплата шунгита: доступные способы": "Способы оплаты уточняются у завода. Актуальную информацию можно получить по телефону +7 (921) 326-26-53, в Telegram или WhatsApp.",
    "Оплата розничных заказов": "Способ, срок оплаты и документы для розничного заказа уточняются у завода.",
    "Условия оплаты оптовых поставок": "Условия расчёта для оптового заказа, включая счёт и срок оплаты, уточняются у завода.",
    "Документы для оплаты и закрытия сделки": "Перечень документов для оплаты и закрытия сделки уточняется у завода.",
    "Как подтвердить заказ": "Список позиций, количество, цена, доставка и способ оплаты должны быть согласованы до перечисления средств.",
}


def build_payment(ctx):
    url = "/oplata/"
    H = META[url]["h2_list"]
    parts = [inner_hero(url, "ОПЛАТА · РОЗНИЦА · ОПТ")]
    blocks = []
    for i, h in enumerate(H[:5]):
        blocks.append(f'<h2 class="section-title section-title--h3" id="pay-{i+1}">{esc(h)}</h2><p>{esc(PAYMENT_TEXTS.get(h, ""))}</p>')
    parts.append(f'''<section class="section" id="methods">
  <div class="container">
    <div class="prose prose--wide">{''.join(blocks)}</div>
  </div>
</section>''')
    faq_items = faq_items_for(url, "faq*")
    ctx["faqs"] = faq_items
    parts.append(f'''<section class="section section--inset" id="faq" aria-labelledby="faq-title">
  <div class="container">
    <header class="section-head"><p class="micro">ВОПРОСЫ ОБ ОПЛАТЕ</p><h2 class="section-title" id="faq-title">{esc(H[5])}</h2><p class="lede">По конкретному заказу свяжитесь с менеджером — <a class="link" href="/kontakty/">контакты завода</a>.</p></header>
    {faq_render(faq_items, "payment-faq")}
  </div>
</section>''')
    parts.append(build_cta_from_section(ctx, url, "cta", "accent", "h3", "cta"))
    return "\n".join(parts)


def build_faq(ctx):
    url = "/faq/"
    H = META[url]["h2_list"]
    parts = [inner_hero(url, "FAQ · ПРОДУКЦИЯ · ЗАКАЗ")]
    # группировка по H2
    groups = []
    cur = None
    for no, k, v in sec_lines(PAGES, url, "faq"):
        if k == "H2":
            cur = {"title": v.split(" {#")[0].strip(), "lines": []}
            groups.append(cur)
        elif k == "Вопрос" and cur is not None:
            cur["lines"].append(v)
    all_items = []
    over = FAQ_ANS_OVERRIDES.get(url, {})
    html_groups = []
    for gi, g in enumerate(groups, 1):
        items = []
        for v in g["lines"]:
            mm = re.match(r"^(?:Вопрос:\s*)?(.*?)\s+Ответ:\s*(.*)$", v, re.S)
            if not mm:
                continue
            q = mm.group(1).strip()
            if q in over:
                ans = over[q]
            else:
                txt, had = clean_text(mm.group(2))
                ans = faq_plain(txt) if txt else TODO_NOTE_PLAIN
            items.append((q, ans))
        all_items.extend(items)
        html_groups.append(
            f'<div class="faq-group"><h2 class="section-title section-title--h3" id="faq-group-{gi}">{esc(g["title"])}</h2>'
            f'{faq_render(items, f"faq-g{gi}")}</div>'
        )
    ctx["faqs"] = all_items
    parts.append(f'''<section class="section" id="faq">
  <div class="container">
    {''.join(html_groups)}
  </div>
</section>''')
    req_lead, _ = clean_val(url, "request", "Лид")
    parts.append(lead_form("request", "request-title", "", "h3", first_val(url, "request", "H2"), "section-title section-title--h3", req_lead,
                           ["name", "phone", "email", "topic", "message"],
                           first_val(url, "request", "CTA") or "Задать вопрос", req_key="contact"))
    return "\n".join(parts)


def build_contacts(ctx):
    url = "/kontakty/"
    H = META[url]["h2_list"]
    parts = [inner_hero(url, "КОНТАКТЫ · СВЯЗЬ С ЗАВОДОМ")]
    phone_link = f'<a class="link" href="{PHONE_HREF}">{PHONE_DISPLAY}</a>'
    tg_link = f'<a class="link" href="{TELEGRAM_URL}" rel="noopener">t.me/Shungite_Spb</a>'
    wa_link = f'<a class="link" href="{WHATSAPP_URL}" rel="noopener">WhatsApp: +7 (921) 326-26-53</a>'
    c1 = f'''<div class="contact-tile contact-tile--accent">
      <h2 class="contact-tile__title" id="contacts-phone-title">{esc(H[0])}</h2>
      <dl class="contact-list">
        <div><dt class="micro">Телефон</dt><dd>{phone_link}</dd></div>
        <div><dt class="micro">Telegram</dt><dd>{tg_link}</dd></div>
        <div><dt class="micro">WhatsApp</dt><dd>{wa_link}</dd></div>
      </dl>
      <p class="note-todo">Электронная почта уточняется у завода. <a class="link" href="tel:+79213262653">Позвонить</a></p>
    </div>'''
    c2 = f'''<div class="contact-tile">
      <h2 class="contact-tile__title" id="contacts-sklad-title">{esc(H[1])}</h2>
      <address class="contact-address">Санкт-Петербург, г. Колпино, ул. Загородная, д. 9.</address>
      <p class="note-todo">Часы работы, предварительная запись, индекс и условия самовывоза уточняются у завода. <a class="link" href="/dostavka/">Доставка</a></p>
    </div>'''
    c3 = f'''<div class="contact-tile">
      <h2 class="contact-tile__title" id="contacts-zavod-title">{esc(H[2])}</h2>
      <address class="contact-address">Республика Карелия, г. Кондопога, Медведегорское шоссе, д. 5.</address>
      <p class="note-todo">Порядок посещения площадки и реквизиты прохода уточняются у завода. <a class="link" href="/o-zavode/">О заводе</a></p>
    </div>'''
    c4 = f'''<div class="contact-tile">
      <h2 class="contact-tile__title" id="contacts-requisites-title">{esc(H[3])}</h2>
      <p class="note-todo">Юридическое наименование, ИНН, ОГРН, КПП и банковские реквизиты уточняются у завода. <a class="link" href="tel:+79213262653">Позвонить</a></p>
    </div>'''
    parts.append(f'''<section class="section" id="contacts">
  <div class="container">
    <div class="contacts-grid">{c1}{c2}{c3}{c4}</div>
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="contacts-find-title">{esc(H[4])}</h2>
      <p>Адреса площадок приведены для ориентира. Координаты, схема проезда, режим работы и доступ для посетителей уточняются у завода.</p>
    </div>
    <div id="map" class="map-slot">
      <figure class="media media--16x9">
        <div class="media__box media__box--strata media__box--map" aria-hidden="true"><span class="media__tag">[КАРТА]</span></div>
        <figcaption class="media__caption">Схема проезда к площадке уточняется: карта будет добавлена после подтверждения координат.</figcaption>
      </figure>
    </div>
    <div class="prose prose--wide topic-block">
      <h2 class="section-title section-title--h3" id="contacts-questions-title">{esc(H[5])}</h2>
      <p>Укажите интересующую продукцию, предполагаемый объём и регион, чтобы ускорить уточнение.</p>
    </div>
  </div>
</section>''')
    parts.append(lead_form("request", "request-title", "", "h3", first_val(url, "request", "H2"), "section-title section-title--h3", "",
                           ["name", "phone", "email", "topic", "message"],
                           first_val(url, "request", "CTA") or "Отправить сообщение", req_key="contact"))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 404
# ---------------------------------------------------------------------------
def build_404(ctx):
    return f'''<section class="page-hero error-page" id="hero" aria-labelledby="hero-title">
  <div class="container">
    <div class="page-hero__text">
      <p class="micro">ОШИБКА 404</p>
      <h1 id="hero-title" class="hero__title">Страница не найдена</h1>
      <p class="lead">Возможно, адрес изменился или страница больше недоступна. Перейдите в каталог или свяжитесь с нами.</p>
      <div class="hero__actions">
        <a class="btn btn--primary" href="/">На главную</a>
        <a class="btn btn--outline" href="/catalog/">Каталог</a>
        <a class="btn btn--outline" href="/shungit-kupit/">Купить шунгит</a>
        <a class="btn btn--outline" href="/kontakty/">Контакты</a>
      </div>
    </div>
  </div>
</section>'''


# Карта «url -> (builder, аргументы)»
def page_registry():
    reg = {
        "/": build_home,
        "/o-zavode/": build_about,
        "/dobycha-shungita-v-karelii/": build_mining,
        "/dokumenty-i-sertifikaty/": build_docs,
        "/shungit-kupit/": build_hub,
        "/shungit-ot-proizvoditelya/": build_producer,
        "/shungit-optom/": build_optom,
        "/catalog/": build_catalog,
        "/blog/": build_blog,
        "/dostavka/": build_delivery,
        "/oplata/": build_payment,
        "/faq/": build_faq,
        "/kontakty/": build_contacts,
    }
    for key in ("spb", "kareliya", "moskva"):
        reg[f"/shungit-kupit/{key}/"] = (build_geo, key)
    for slug in CAT_ORDER:
        reg[cat_path(slug)] = (build_category, slug)
    for p in BLOG_POSTS:
        reg[blog_path(p["slug"])] = build_article
    return reg


def breadcrumbs_for(url):
    """Видимые хлебные крошки по иерархии структура.md."""
    if url == "/":
        return []
    if url.startswith("/catalog/") and url != "/catalog/":
        slug = url.strip("/").split("/")[-1]
        return [("Главная", "/"), ("Каталог", "/catalog/"), (CAT_NAMES[slug], url)]
    if url.startswith("/shungit-kupit/") and url != "/shungit-kupit/":
        key = url.strip("/").split("/")[-1]
        names = {"spb": "Шунгит купить в СПб", "kareliya": "Шунгит купить в Карелии", "moskva": "Шунгит купить в Москве"}
        return [("Главная", "/"), ("Купить шунгит", "/shungit-kupit/"), (names[key], url)]
    if url.startswith("/blog/") and url != "/blog/":
        short = BLOG_BY_SLUG[url.strip("/").split("/")[-1]]["short"]
        return [("Главная", "/"), ("Блог", "/blog/"), (short, url)]
    if url in ("/dobycha-shungita-v-karelii/", "/dokumenty-i-sertifikaty/"):
        return [("Главная", "/"), ("О заводе", "/o-zavode/"), (PAGE_TITLES[url][0], url)]
    return [("Главная", "/"), (PAGE_TITLES[url][0], url)]

# -*- coding: utf-8 -*-
"""Переиспользуемые HTML-компоненты (карточки, формы, факты, этапы, схемы)."""
from site_common import *
from site_data import *

# ---------------------------------------------------------------------------
# Карточки
# ---------------------------------------------------------------------------
def _media_box(ratio, photo_key=None, alt=None):
    """Карточное медиа (image-map.md): фото по ключу либо strata без <img>/тега."""
    if photo_key:
        inner = f'<div class="media__box">{photo_img(photo_key, alt=alt, eager=False)}</div>'
    else:
        inner = '<div class="media__box media__box--strata" aria-hidden="true"></div>'
    return f'<div class="card__media media media--{ratio}">{inner}</div>'


def hero_figure(ratio, cls, photo_key=None, alt=None, eager=True):
    """Hero-медиа внутренних страниц: фото (eager) или strata; без media__tag."""
    if photo_key:
        inner = f'<div class="media__box">{photo_img(photo_key, alt=alt, eager=eager)}</div>'
    else:
        inner = '<div class="media__box media__box--strata" aria-hidden="true"></div>'
    return f'<figure class="media media--{ratio} media--accent-rule {cls}">{inner}</figure>'


def catalog_card(slug):
    c = CATS[slug]
    path = cat_path(slug)
    specs = ""
    if c.get("card_specs"):
        rows = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in c["card_specs"])
        specs = f'<dl class="card__specs">{rows}</dl>'
    p = c.get("price")
    if p:
        note = p["note"]
        if p.get("old"):
            note += " · Распродажа!"
        price_html = (
            f'<p class="card__price"><span class="card__price-note micro">{esc(note)}</span>'
            f'<span class="card__price-value">{esc(p["value"])}</span>'
            f'<span class="card__price-unit">{esc(p["unit"])}</span>'
            + (f'<span class="card__price-old">вместо {esc(p["old"])}</span>' if p.get("old") else "")
            + "</p>"
        )
    else:
        price_html = (
            f'<p class="card__price"><span class="card__price-note micro">Цена и наличие уточняются</span>'
            f'<span class="card__price-value card__price-value--text">Цена уточняется</span></p>'
        )
    return f'''<article class="card card--product">
  {_media_box("4x3", photo_key=CAT_PHOTO.get(slug))}
  <div class="card__body">
    <h3 class="card__title"><a class="card__link" href="{path}">{esc(c["card_title"])}</a></h3>
    <p class="card__text">{esc(c["card_text"])}</p>
    {specs}
    <div class="card__foot">
      {price_html}
      <span class="card__more">Открыть категорию {icon("arrow-right")}</span>
    </div>
  </div>
</article>'''


def catalog_grid(slugs):
    return '<div class="catalog-grid">' + "".join(catalog_card(s) for s in slugs) + "</div>"


BLOG_POSTS = [
    dict(slug="shungit-chto-eto", short="Шунгит: что это такое",
         card_text="Происхождение, термины и вопросы, которые стоит проверить перед покупкой.",
         card_group="Шунгит: что это такое"),
    dict(slug="shungit-primenenie", short="Применение шунгита",
         card_text="Обзор задач и форматов без обещаний эффективности.",
         card_group="Применение и свойства шунгита"),
    dict(slug="svoystva-i-primenenie-shungita", short="Свойства и применение шунгита",
         card_text="Как различать описание материала и рекламные утверждения.",
         card_group="Применение и свойства шунгита"),
    dict(slug="kak-proverit-kachestvo-shungita", short="Как проверить качество шунгита",
         card_text="Документы, спецификация партии и вопросы поставщику.",
         card_group="Как проверить качество шунгита"),
    dict(slug="proizvoditeli-shungita", short="Производители шунгита: как выбрать",
         card_text="Практический чек-лист для покупателя.",
         card_group="Производители шунгита: как выбрать"),
]
BLOG_BY_SLUG = {p["slug"]: p for p in BLOG_POSTS}


def blog_path(slug):
    return f"/blog/{slug}/"


def article_card(slug):
    p = BLOG_BY_SLUG[slug]
    path = blog_path(slug)
    return f'''<article class="card card--article">
  {_media_box("16x9", photo_key=ARTICLE_PHOTO.get(slug, (None, None))[0], alt=ARTICLE_PHOTO.get(slug, (None, None))[1])}
  <div class="card__body">
    <h3 class="card__title"><a class="card__link" href="{path}">{esc(p["short"])}</a></h3>
    <p class="card__text">{esc(p["card_text"])}</p>
    <div class="card__foot"><span class="card__more">Читать статью {icon("arrow-right")}</span></div>
  </div>
</article>'''


def geo_card(city_name, text, href, micro_text="ГОРОД"):
    return f'''<article class="card card--geo">
  <p class="micro">{esc(micro_text)}</p>
  <h3 class="card__title"><a class="card__link" href="{href}">{esc(city_name)}</a></h3>
  <p class="card__text">{esc(text)}</p>
  <span class="card__more">Выбрать город {icon("arrow-right")}</span>
</article>'''


GEO_CARDS = {
    "spb": geo_card("Санкт-Петербург", "Склад указан в Колпино; наличие и возможность осмотра конкретной позиции уточняются.", "/shungit-kupit/spb/"),
    "kareliya": geo_card("Карелия", "Производство находится в Кондопоге; условия получения заказа уточняются.", "/shungit-kupit/kareliya/"),
    "moskva": geo_card("Москва", "Уточните доступные способы и стоимость доставки до адреса.", "/shungit-kupit/moskva/"),
}
GEO_HUB_CARDS = {
    "spb": geo_card("Санкт-Петербург", "Склад в Колпино, адрес и контактные данные.", "/shungit-kupit/spb/"),
    "kareliya": geo_card("Карелия", "Производство в Кондопоге; региональные условия уточняются.", "/shungit-kupit/kareliya/"),
    "moskva": geo_card("Москва", "Запросите доступную схему доставки до адреса.", "/shungit-kupit/moskva/"),
}


def geo_grid(cards):
    return '<div class="geo-grid">' + "".join(cards) + "</div>"


def related_links(items, title="Похожие категории", hid="related"):
    """items: [(name, path)]"""
    lis = "".join(
        f'<li><a class="related-link" href="{href}"><span class="related-link__name">{esc(name)}</span>{icon("arrow-right")}</a></li>'
        for name, href in items
    )
    return f'''<nav class="related" aria-labelledby="{hid}-title">
  <h3 class="related__title sub-title" id="{hid}-title">{esc(title)}</h3>
  <ul class="related-links">{lis}</ul>
</nav>'''


def facts(items, variant="3", tones=False):
    """items: [(label, value)]; выводит dl.facts.

    tones=True — аддендум v2 (§6): первые три факта получают тональность
    accent → dark → deep (как триптих #about на главной)."""
    tone_classes = ["fact fact--accent", "fact fact--dark on-dark", "fact fact--deep on-dark"]
    rows = []
    for i, (k, v) in enumerate(items):
        cls = tone_classes[i] if (tones and i < len(tone_classes)) else "fact"
        rows.append(f'<div class="{cls}"><dt class="micro">{esc(k)}</dt><dd>{esc(v)}</dd></div>')
    rows = "".join(rows)
    return f'<dl class="facts facts--{variant}">{rows}</dl>'


def flow(steps, variant="5"):
    """steps: список dict(title, text, micro)."""
    lis = []
    for i, st in enumerate(steps, 1):
        title = st.get("title", "")
        text = st.get("text", "")
        micro_text = st.get("micro", f"ШАГ {i:02d}")
        lis.append(
            f'<li class="flow__step"><p class="micro">{esc(micro_text)}</p>'
            f'<h3 class="flow__title">{esc(title)}</h3>'
            + (f"<p>{esc(text)}</p>" if text else "")
            + "</li>"
        )
    return f'<ol class="flow flow--{variant}">{"".join(lis)}</ol>'


def info_grid(cards, tones=False):
    """Аддендум v2 (§6): при tones=True первая карточка — accent, вторая — dark on-dark, третья без изменений."""
    cards = list(cards)
    if tones:
        for i in range(min(2, len(cards))):
            new_cls = 'class="info-card info-card--accent"' if i == 0 else 'class="info-card info-card--dark on-dark"'
            if 'class="info-card"' not in cards[i]:
                raise SystemExit("info_grid(tones=True): не найден class=\"info-card\" у карточки — проверьте разметку")
            cards[i] = cards[i].replace('class="info-card"', new_cls, 1)
    return '<div class="info-grid">' + "".join(cards) + "</div>"


def info_card(title, text_html, links=None):
    links_html = ""
    if links:
        links_html = " ".join(
            f'<a class="link link--standalone" href="{href}">{esc(label)} {icon("arrow-right")}</a>'
            for label, href in links
        )
    return (
        f'<article class="info-card"><h3 class="info-card__title">{esc(title)}</h3>'
        f'<p class="info-card__text">{text_html}</p>'
        + (f'<p class="info-card__links">{links_html}</p>' if links_html else "")
        + "</article>"
    )


# ---------------------------------------------------------------------------
# SVG-схема логистики (только подтверждённые узлы, без расстояний и сроков)
# ---------------------------------------------------------------------------
def logi_svg(aria_label, nodes=None):
    """nodes: список (заголовок, подпись) по горизонтали; по умолчанию 3 узла."""
    if nodes is None:
        nodes = [("Производство", "Кондопога, Карелия"), ("Склад", "Колпино, Санкт-Петербург"), ("Адрес покупателя", "доставка по адресу")]
    # координаты трёх узлов
    xs = [170, 600, 1030]
    y = 215
    parts = [
        '<svg viewBox="0 0 1200 430" role="presentation" aria-hidden="true" focusable="false" preserveAspectRatio="xMidYMid meet">',
        '<defs><pattern id="logi-grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0H0V60" fill="none" stroke="var(--color-border)" stroke-width="1"/></pattern></defs>',
        '<rect x="0" y="0" width="1200" height="430" fill="url(#logi-grid)"/>',
        f'<line x1="{xs[0]}" y1="{y}" x2="{xs[2]}" y2="{y}" class="logi-route-accent"/>',
        f'<line x1="{xs[0]}" y1="{y}" x2="{xs[2]}" y2="{y}" class="logi-route-base"/>',
    ]
    for i, (title, sub) in enumerate(nodes):
        x = xs[i]
        parts.append(f'<circle cx="{x}" cy="{y}" r="16" class="logi-node"/>')
        parts.append(f'<circle cx="{x}" cy="{y}" r="7" fill="var(--color-surface)"/>')
        parts.append(f'<text x="{x}" y="{y - 44}" text-anchor="middle" class="logi-label-main">{esc(title)}</text>')
        parts.append(f'<text x="{x}" y="{y + 58}" text-anchor="middle" class="logi-label-sub">{esc(sub)}</text>')
    # стрелка на конце маршрута
    parts.append(f'<path d="M{xs[2] - 22} {y - 12} L{xs[2]} {y} L{xs[2] - 22} {y + 12}" fill="none" class="logi-route-base"/>')
    parts.append("</svg>")
    svg = "".join(parts)
    return (
        f'<figure class="logi-panel" role="img" aria-label="{attr(aria_label)}">'
        f'<div class="logi-scroll" tabindex="0" role="region" aria-label="{attr(aria_label)} — схема, прокручивается по горизонтали на узких экранах">{svg}</div>'
        f'</figure>'
    )


# ---------------------------------------------------------------------------
# Формы (клиентская разметка + валидация; отправка не подключена)
# ---------------------------------------------------------------------------
PRODUCT_OPTIONS = [(slug, CAT_NAMES[slug]) for slug in CAT_ORDER]

CONSENT_TEXT = (
    "Нажимая кнопку „Отправить“, я даю свое согласие на обработку моих персональных данных, "
    "в соответствии с Федеральным законом от 27.07.2006 года №152-ФЗ „О персональных данных“, "
    "на условиях и для целей, определенных в Согласии на обработку персональных данных."
)

FIELD_DEFS = {
    "name": dict(type="text", label="Имя", autocomplete="name", error="Заполните это поле"),
    "phone": dict(type="tel", label="Телефон", autocomplete="tel", inputmode="tel", error="Проверьте номер телефона"),
    "email": dict(type="email", label="Электронная почта (необязательно)", autocomplete="email", inputmode="email", error="Проверьте адрес электронной почты"),
    "company": dict(type="text", label="Компания", autocomplete="organization", error="Заполните это поле"),
    "region": dict(type="text", label="Регион", autocomplete="address-level1", error="Укажите регион доставки"),
    "product": dict(type="select", label="Продукция", error="Выберите категорию"),
    "volume": dict(type="text", label="Количество / объём", error="Укажите примерное количество или объём"),
    "comment": dict(type="textarea", label="Комментарий", hint="Укажите товар, регион и вопрос, который нужно уточнить", error="Заполните это поле"),
    "topic": dict(type="text", label="Тема обращения", error="Заполните это поле"),
    "message": dict(type="textarea", label="Сообщение", error="Заполните это поле"),
}


def _field(name, prefix, required, region_value=None, product_value=None, full=False, optional_label=False):
    d = FIELD_DEFS[name]
    fid = f"{prefix}-{name}"
    req = ' required aria-required="true"' if required else ""
    req_mark = '<span class="field__req" aria-hidden="true"> *</span>' if required else ""
    err_id = f"{fid}-error"
    hint_id = f"{fid}-hint"
    described = err_id + (f" {hint_id}" if d.get("hint") or name == "product" else "")
    cls = "field field--full" if full else "field"
    if d["type"] in ("text", "tel", "email"):
        value_attr = ""
        if name == "region" and region_value:
            value_attr = f' value="{attr(region_value)}"'
        control = (
            f'<input class="field__control" id="{fid}" name="{name}" type="{d["type"]}" '
            + (f' autocomplete="{d["autocomplete"]}"' if d.get("autocomplete") else "")
            + (f' inputmode="{d["inputmode"]}"' if d.get("inputmode") else "")
            + f'{value_attr}{req} aria-describedby="{described}">'
        )
    elif d["type"] == "select":
        opts = ['<option value="">Выберите категорию</option>']
        for slug, label in PRODUCT_OPTIONS:
            sel = " selected" if slug == product_value else ""
            opts.append(f'<option value="{slug}"{sel}>{esc(label)}</option>')
        control = (
            f'<select class="field__control field__control--select" id="{fid}" name="{name}"{req} '
            f'aria-describedby="{described}">{"".join(opts)}</select>'
        )
    else:
        control = (
            f'<textarea class="field__control field__control--textarea" id="{fid}" name="{name}" rows="4" '
            f'{req} aria-describedby="{described}"></textarea>'
        )
    hint_html = ""
    hint_text = d.get("hint")
    if name == "product":
        hint_text = "Можно выбрать категорию из списка."
    if hint_text:
        hint_html = f'<p class="field__hint" id="{hint_id}">{esc(hint_text)}</p>'
    return f'''<div class="{cls}" data-field="{name}">
  <label class="field__label" for="{fid}">{esc(d["label"])}{req_mark}</label>
  {hint_html}
  {control}
  <p class="field__error" id="{err_id}" hidden>{icon("alert")}<span class="field__error-text"></span></p>
</div>'''


def lead_form(section_id, heading_id, micro_text, heading_tag, heading_text, heading_cls, lead, fields_spec, submit_label,
              req_key="general", prefix="lead", region_value=None, product_value=None):
    """fields_spec: список имён полей из FIELD_DEFS в нужном порядке (без consent).
    required-поля задаются в REQUIRED_FIELDS_BY_FORM ниже по имени."""
    out_fields = []
    for name in fields_spec:
        d = FIELD_DEFS[name]
        req = name in REQUIRED_BY_FORM.get(req_key, set())
        full = d["type"] == "textarea"
        out_fields.append(_field(name, prefix, req, region_value, product_value, full=full))
    tag = heading_tag
    intro = [
        '<div class="lead-form__intro">',
    ]
    if micro_text:
        intro.append(f'<p class="micro">{esc(micro_text)}</p>')
    intro.append(f'<{tag} id="{heading_id}" class="{heading_cls}">{esc(heading_text)}</{tag}>')
    if lead:
        intro.append(f'<p class="lede">{linkify(lead)}</p>')
    intro.append(
        '<p class="lead-form__alt">Позвоните: <a class="link" href="tel:+79213262653">+7 (921) 326-26-53</a> · '
        f'<a class="link" href="{TELEGRAM_URL}" rel="noopener">Telegram</a> · '
        f'<a class="link" href="{WHATSAPP_URL}" rel="noopener">WhatsApp</a></p>'
    )
    intro.append("</div>")
    summary_id = f"{prefix}-errors"
    notice_id = f"{prefix}-result"
    form = f'''<form class="form" id="{prefix}-form" novalidate data-form-prefix="{prefix}">
  <div class="form__errors" id="{summary_id}" role="alert" hidden>
    <p class="form__errors-title">{icon("alert")}<span>Проверьте отмеченные поля и попробуйте ещё раз</span></p>
    <ul class="form__errors-list"></ul>
  </div>
  <div class="form__fields">{''.join(out_fields)}</div>
  <div class="checkbox">
    <input class="checkbox__input" id="{prefix}-consent" name="consent" type="checkbox" required aria-describedby="{prefix}-consent-error">
    <label class="checkbox__label" for="{prefix}-consent">{esc(CONSENT_TEXT)}<span class="field__req" aria-hidden="true"> *</span></label>
  </div>
  <p class="field__error" id="{prefix}-consent-error" hidden>{icon("alert")}<span class="field__error-text"></span></p>
  <button class="btn btn--primary btn--block form__submit" type="submit">{esc(submit_label)}</button>
  <p class="form__note caption">Отправка формы пока не подключена: сайт работает в демонстрационном режиме. Данные не уходят на сервер. Свяжитесь с заводом по телефону <a class="link" href="tel:+79213262653">+7 (921) 326-26-53</a>, в <a class="link" href="{TELEGRAM_URL}" rel="noopener">Telegram</a> или <a class="link" href="{WHATSAPP_URL}" rel="noopener">WhatsApp</a>.</p>
  <p class="form__result" id="{notice_id}" role="status" tabindex="-1" hidden></p>
</form>'''
    return f'''<section class="section request-section" id="{section_id}" aria-labelledby="{heading_id}">
  <div class="container">
    <div class="lead-form">
      {''.join(intro)}
      {form}
    </div>
  </div>
</section>'''


# Обязательные поля по префиксам форм (см. вызовы в site_pages)
REQUIRED_BY_FORM = {}


def set_form_requirements(req_map):
    REQUIRED_BY_FORM.clear()
    REQUIRED_BY_FORM.update(req_map)

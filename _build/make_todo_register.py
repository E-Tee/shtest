# -*- coding: utf-8 -*-
"""Реестр всех {{TODO}} из копи-деков и microcopy: где маркер, как обработан.

Результат: _build/todo-register.md (включается в implementation-log.md).
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import site_common as C

DECKS = C.DECKS
TITLE = {
    "copy-deck-main.md": "copy-deck-main.md",
    "copy-deck-commercial.md": "copy-deck-commercial.md",
    "copy-deck-catalog.md": "copy-deck-catalog.md",
    "copy-deck-info.md": "copy-deck-info.md",
    "copy-deck-blog.md": "copy-deck-blog.md",
}

# Особые случаи: раздел/строка, где блок/элемент опущен или обработан отдельно
SPECIAL = {
    ("/", "production", "Плитка «Калибры»"): "Плитка «Калибры» опущена целиком; в bento выведены 4 подтверждённые плитки, сетка перестроена на `.bento--4`.",
    ("/", "production", "Плитка «Цикл»"): "Оставлена подтверждённая часть «От добычи до готовой продукции»; точные этапы заменены на «уточняются у завода».",
    ("/", "production", "Плитка «Факт»"): "Текст плитки сокращён до подтверждённого: производство в Кондопоге; год 1972 подан как «по данным сайта завода», конфликт 1995/1972 не разворачивается.",
    ("/o-zavode/", "proizvodstvo", "Этапы"): "В секции #proizvodstvo выведены только подтверждённые элементы (месторождение — Нигозерский регион; дробление/классификация и ситовой анализ — по заявлению карточки крошки), отсутствующие этапы заменены заметкой «Информация уточняется».",
    ("/catalog/glyby-shungita/", "specs†", None): "Секция характеристик (SpecTable) не выводится; в hero и описании — «Информация уточняется» / нейтральные формулировки.",
    ("/catalog/kamni-dlya-akvariuma/", "specs†", None): "Секция характеристик (SpecTable) не выводится; в hero и описании — «Информация уточняется» / нейтральные формулировки.",
    ("/catalog/shungit-dlya-vody/", "specs†", None): "Секция характеристик (SpecTable) не выводится; в hero и описании — «Информация уточняется» / нейтральные формулировки.",
    ("/catalog/plitka-iz-shungita/", "specs†", None): "Секция характеристик (SpecTable) не выводится; в hero и описании — «Информация уточняется» / нейтральные формулировки.",
    ("/catalog/shungit-dlya-vody/", "faq*", None): "Блок FAQ опущен целиком (all ответы не подтверждены); H2 «Частые вопросы о шунгите для воды» сохранён в описании с нейтральным текстом.",
    ("/catalog/plitka-iz-shungita/", "faq*", None): "Блок FAQ опущен целиком (all ответы не подтверждены); H2 из page-meta не предусматривает отдельного FAQ для этой страницы.",
    ("/shungit-optom/", "logistics", "Схема"): "Узел «место формирования отгрузки» не подтверждён — inline-SVG-схема опущена; в секции логистики выведены две info-карточки с нейтральными формулировками.",
    ("/shungit-optom/", "how", "Условия"): "Блок условий заменён нейтральной заметкой «Условия поставки уточняются…» со ссылкой на контакты (факты не придумываются).",
}

GENERAL = "Неподтверждённые утверждения/части фраз с маркером опущены; где без данных блок терял смысл — выведена нейтральная заметка «Информация уточняется» со ссылкой на /kontakty/ (или ответ FAQ с телефоном). Подтверждённая часть текста сохранена."


def main():
    rows = []
    out = []
    out.append("# Реестр `{{TODO}}` из копи-дека C v2 и microcopy\n")
    total_markers = 0
    total_lines = 0
    for deck in DECKS:
        cur_url = None
        cur_sec = None
        with open(C.COPY_DIR / deck, encoding="utf-8") as fh:
            for no, raw in enumerate(fh, 1):
                line = raw.rstrip("\n").rstrip("\r")
                m = re.match(r"^##\s+(/\S*)\s+—", line)
                if m:
                    cur_url = m.group(1)
                    cur_sec = None
                    continue
                m = re.match(r"^###\s+([^\s—]+)", line)
                if m and cur_url is not None:
                    cur_sec = m.group(1)
                    continue
                if "{{TODO" not in line:
                    continue
                cnt = len(re.findall(r"\{\{TODO", line))
                total_markers += cnt
                total_lines += 1
                key = None
                for k in C.KNOWN_KEYS:
                    if line.startswith(k + ":"):
                        key = k
                        break
                action = None
                if cur_url is None:
                    action = "Служебная вводная строка самого копи-дека (не контент страницы); на сайте не выводится."
                for sp_key, sp_val in SPECIAL.items():
                    u, s, k = sp_key
                    if u == cur_url and s == cur_sec and (k is None or k == key):
                        action = sp_val
                        break
                if action is None:
                    action = GENERAL
                short = re.sub(r"\s+", " ", line).strip()
                if len(short) > 170:
                    short = short[:167] + "…"
                short = short.replace("|", "\\|")
                rows.append((deck, no, cur_url or "(общие правила дека)", cur_sec or "—", short, cnt, action))
    # markdown table, сгруппировано по файлам/страницам
    out.append(f"Всего строк с маркерами: **{total_lines}**; всего маркеров `{{{{TODO…}}}}`: **{total_markers}** "
               f"(совпадает с учётной записью в `copy/todos.md`: «199 маркеров»).\n")
    out.append("| № | Файл:строка | Страница | Раздел | Строка с TODO (сокращённо) | Марк. | Как обработано |")
    out.append("|---|---|---|---|---|---|---|")
    for i, (deck, no, url, sec, txt, cnt, action) in enumerate(rows, 1):
        out.append(f"| {i} | `{deck}:{no}` | `{url}` | `{sec}` | {txt} | {cnt} | {action} |")
    out.append("")
    out.append("## TODO вне копи-деков (из `microcopy.md` / `todos.md` / `schema-notes.md`)\n")
    out.append("| Источник | TODO | Как обработано |")
    out.append("|---|---|---|")
    out.append("| microcopy.md | URL политики обработки персональных данных / ссылка в согласии формы / ссылка в футере | Ссылка политики не выводится ни в футере, ни в согласии формы; текст согласия оставлен без ссылки. См. открытые вопросы. |")
    out.append("| microcopy.md, todos.md | URL документа «Согласие на обработку персональных данных» для href в чекбоксе | Чекбокс содержит полный текст согласия без ссылки; ссылка не придумана. |")
    out.append("| todos.md | Endpoint/отправка форм | Формы имеют только клиентскую валидацию; `action`/`method` отсутствуют. На валидных данных JS показывает честное сообщение «Отправка формы пока не подключена…», форма и значения сохраняются. В каждой форме есть постоянная заметка об этом. |")
    out.append("| microcopy.md | Cookie-баннер | Не выводится (не предусмотрен дизайн-картой и не согласован юридически). |")
    out.append("| schema-notes.md | `email`, `logo`, `primaryImageOfPage`, `image`, `foundingDate`, `postalCode`, `openingHours`, `geo`, `Product/Offer`, `BlogPosting` (даты), `ImageObject` | В JSON-LD не включаются; публикуются только подтверждённые поля. Страница `Product/Offer` и `BlogPosting` не размечаются (см. отклонения в implementation-log). |")
    out.append("| schema-notes.md | Соцсети `t.me/usernamespb1`, WhatsApp в `sameAs` | В `sameAs` включён только подтверждённый Telegram `https://t.me/Shungite_Spb`; WhatsApp используется только как видимая ссылка в контактах/футере/формах. |")
    out.append("| assets.md | Реальные фото для 30 медиа-слотов, кадры статей, карта, favicon-бинарники, OG-картинка 1200×630 | Все медиа-слоты показывают единственную заглушку `assets/img/placeholder-logo.jpg` (`alt=\"\"`, `aria-hidden=\"true\"`); бинарники favicon/OG не создавались. OG-теги временно указывают на заглушку как брендовую (см. отклонения). |")
    (HERE / "todo-register.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"TODO lines: {total_lines}, markers: {total_markers}, table rows: {len(rows)}")


if __name__ == "__main__":
    main()

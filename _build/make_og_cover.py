# -*- coding: utf-8 -*-
"""OG-обложка site 3_0 (тема A «Глубина карьера»): 1200×630 JPEG из photo-block.jpg.

Тёмный кроп, затемнение слева, янтарная линия, название завода и подпись «Шунгит · Карелия».
Запускается из build.py; при отсутствии Pillow/шрифта оставляет существующий файл (если он есть).
"""
from pathlib import Path

W, H = 1200, 630
BG = (13, 14, 15)
AMBER = (227, 168, 87)
LIGHT = (236, 234, 228)
SECONDARY = (201, 205, 209)
MUTED = (163, 168, 173)


def _font(paths, size):
    from PIL import ImageFont
    for p in paths:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return None


def make_og_cover(block_path, out_path):
    from PIL import Image, ImageDraw
    src = Image.open(block_path).convert("RGB")
    # cover-кроп под 1200×630 (3:2 → 1.905): масштаб по ширине, обрезка по высоте по центру
    scale = max(W / src.width, H / src.height)
    nw, nh = round(src.width * scale), round(src.height * scale)
    src = src.resize((nw, nh), Image.LANCZOS)
    left = (nw - W) // 2
    top = int((nh - H) * 0.5)
    img = src.crop((left, top, left + W, top + H)).convert("RGBA")

    # затемнение слева (+ лёгкое затемнение снизу) — без тяжёлого «чёрного» фона справа
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = overlay.load()
    for x in range(W):
        t = x / (W - 1)
        if t < 0.45:
            a = 0.95 + (0.80 - 0.95) * (t / 0.45)
        elif t < 0.78:
            a = 0.80 + (0.32 - 0.80) * ((t - 0.45) / 0.33)
        else:
            a = 0.32 + (0.06 - 0.32) * ((t - 0.78) / 0.22)
        for y in range(H):
            px[x, y] = (BG[0], BG[1], BG[2], int(a * 255))
    img = Image.alpha_composite(img, overlay)

    # нижняя плавная подложка для мелкой подписи
    bottom = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bottom)
    for i in range(150):
        a = int(150 * (i / 150) ** 1.4)
        bd.rectangle([0, H - 150 + i, W, H - 150 + i + 1], fill=(BG[0], BG[1], BG[2], a))
    img = Image.alpha_composite(img, bottom)

    draw = ImageDraw.Draw(img)
    fonts_bold = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\DejaVuSans-Bold.ttf"]
    fonts_reg = [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\DejaVuSans.ttf"]
    f_title = _font(fonts_bold, 62)
    f_sub = _font(fonts_reg, 26)
    f_eyebrow = _font(fonts_bold, 22)
    f_small = _font(fonts_reg, 18)

    # янтарная линия-маркер слева
    draw.rectangle([78, 118, 82, 512], fill=AMBER + (255,))
    x = 112
    if f_eyebrow:
        draw.text((x, 116), "ШУНГИТ · КАРЕЛИЯ", font=f_eyebrow, fill=AMBER + (255,))
    if f_title:
        draw.text((x - 2, 164), "Кондопожский", font=f_title, fill=LIGHT + (255,))
        draw.text((x - 2, 236), "шунгитный завод", font=f_title, fill=LIGHT + (255,))
    if f_sub:
        draw.text((x, 336), "Шунгит от производителя", font=f_sub, fill=SECONDARY + (255,))
        draw.text((x, 372), "Опт и розница · доставка по России", font=f_sub, fill=SECONDARY + (255,))
    draw.rectangle([x, 430, x + 74, 434], fill=AMBER + (255,))
    if f_small:
        draw.text((x, 454), "shungite.spb.ru", font=f_small, fill=MUTED + (255,))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "JPEG", quality=88, optimize=True, progressive=True)
    return out_path


if __name__ == "__main__":
    site = Path(__file__).resolve().parent.parent
    make_og_cover(site.parent / "reference" / "src" / "assets" / "block.jpg", site / "assets" / "img" / "og-cover.jpg")
    print("OG cover written")

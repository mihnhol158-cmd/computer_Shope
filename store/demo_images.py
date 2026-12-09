"""Generates simple illustrated product pictures for demo data (replace with real photos in Admin)."""
from io import BytesIO

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 960, 600
CYAN, BLUE, MINT = (0, 229, 255), (110, 130, 255), (78, 222, 163)


def _font(size, bold=True):
    for name in ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _background(accent):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(23 - 13 * t), int(27 - 13 * t), int(38 - 14 * t)))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W // 2 - 280, H // 2 - 220, W // 2 + 280, H // 2 + 220),
                                 fill=tuple(a // 5 for a in accent))
    return ImageChops.add(img, glow.filter(ImageFilter.GaussianBlur(90)))


def _laptop(d, cx, cy, s, ac):
    d.rounded_rectangle((cx - 250 * s, cy - 190 * s, cx + 250 * s, cy + 50 * s), 14 * s, fill=(10, 14, 24), outline=(70, 80, 96), width=4)
    d.rectangle((cx - 232 * s, cy - 172 * s, cx + 232 * s, cy + 32 * s), fill=(8, 30, 48))
    for i, w in enumerate((330, 250, 290, 180)):
        d.rounded_rectangle((cx - 200 * s, cy - 150 * s + i * 34 * s, cx - 200 * s + w * s, cy - 134 * s + i * 34 * s), 6 * s, fill=tuple(int(a * .55) for a in ac))
    d.polygon([(cx - 292 * s, cy + 60 * s), (cx + 292 * s, cy + 60 * s), (cx + 250 * s, cy + 88 * s), (cx - 250 * s, cy + 88 * s)], fill=(76, 84, 100))
    d.rounded_rectangle((cx - 50 * s, cy + 60 * s, cx + 50 * s, cy + 70 * s), 4 * s, fill=(48, 54, 66))


def _desktop(d, cx, cy, s, ac):
    d.rounded_rectangle((cx - 120 * s, cy - 215 * s, cx + 120 * s, cy + 195 * s), 16 * s, fill=(20, 24, 36), outline=(70, 80, 96), width=4)
    d.rounded_rectangle((cx - 100 * s, cy - 195 * s, cx + 100 * s, cy + 175 * s), 10 * s, fill=(10, 14, 24))
    for i in range(3):
        y = cy - 120 * s + i * 105 * s
        d.ellipse((cx - 55 * s, y - 45 * s, cx + 55 * s, y + 45 * s), outline=ac, width=max(2, int(5 * s)))
        d.ellipse((cx - 14 * s, y - 14 * s, cx + 14 * s, y + 14 * s), fill=ac)
    d.rectangle((cx + 84 * s, cy - 190 * s, cx + 92 * s, cy + 170 * s), fill=ac)


def _monitor(d, cx, cy, s, ac):
    d.rounded_rectangle((cx - 290 * s, cy - 190 * s, cx + 290 * s, cy + 80 * s), 12 * s, fill=(10, 14, 24), outline=(70, 80, 96), width=4)
    d.rectangle((cx - 276 * s, cy - 176 * s, cx + 276 * s, cy + 66 * s), fill=(8, 30, 48))
    d.polygon([(cx - 276 * s, cy + 66 * s), (cx - 60 * s, cy - 176 * s), (cx + 40 * s, cy - 176 * s), (cx - 176 * s, cy + 66 * s)], fill=tuple(int(a * .35) for a in ac))
    d.rectangle((cx - 20 * s, cy + 80 * s, cx + 20 * s, cy + 150 * s), fill=(60, 68, 82))
    d.rounded_rectangle((cx - 110 * s, cy + 148 * s, cx + 110 * s, cy + 166 * s), 6 * s, fill=(76, 84, 100))


def _component(d, cx, cy, s, ac):
    d.rounded_rectangle((cx - 250 * s, cy - 90 * s, cx + 250 * s, cy + 90 * s), 8 * s, fill=(14, 62, 52), outline=(40, 110, 90), width=3)
    for i in range(6):
        x = cx - 215 * s + i * 72 * s
        d.rounded_rectangle((x, cy - 60 * s, x + 56 * s, cy + 20 * s), 4 * s, fill=(18, 22, 30), outline=(70, 80, 96), width=2)
    d.rectangle((cx - 250 * s, cy + 42 * s, cx + 250 * s, cy + 52 * s), fill=ac)
    for i in range(36):
        x = cx - 240 * s + i * 13.4 * s
        d.rectangle((x, cy + 66 * s, x + 7 * s, cy + 90 * s), fill=(214, 178, 84))


def _accessory(d, cx, cy, s, ac):
    d.rounded_rectangle((cx - 290 * s, cy - 110 * s, cx + 290 * s, cy + 110 * s), 18 * s, fill=(20, 24, 36), outline=(70, 80, 96), width=4)
    for r in range(4):
        for c in range(12):
            x, y = cx - 262 * s + c * 44 * s, cy - 88 * s + r * 44 * s
            d.rounded_rectangle((x, y, x + 38 * s, y + 36 * s), 6 * s, fill=(34, 40, 54), outline=ac if r == 0 else (60, 68, 82), width=2)


DRAW = {"laptop": _laptop, "desktop": _desktop, "monitor": _monitor,
        "component": _component, "accessory": _accessory}


def _fit(d, text, max_w, size, bold=True):
    while size > 14:
        f = _font(size, bold)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return _font(14, bold)


def make_image(kind, brand, name, specs, variant=0):
    """kind: laptop|desktop|monitor|component|accessory; specs: [(label, value)]; variant: 0 front, 1 close-up, 2 spec card."""
    accent = [CYAN, BLUE, MINT][variant % 3]
    img = _background(accent)
    d = ImageDraw.Draw(img)
    if variant == 2:
        d.rounded_rectangle((90, 70, W - 90, H - 70), 18, fill=(23, 27, 38), outline=(59, 73, 76), width=2)
        d.text((130, 105), "SPECIFICATIONS", font=_font(20), fill=accent)
        d.text((130, 140), brand.upper(), font=_font(16, False), fill=(132, 147, 150))
        d.text((130, 166), name, font=_fit(d, name, W - 260, 34), fill=(223, 226, 241))
        y = 236
        for label, value in specs[:6]:
            d.text((130, y), label.upper(), font=_font(15), fill=(132, 147, 150))
            d.text((330, y - 3), value, font=_fit(d, value, W - 470, 24, False), fill=(223, 226, 241))
            d.line([(130, y + 36), (W - 130, y + 36)], fill=(49, 53, 64), width=1)
            y += 48
        return _png(img)
    zoom = 1.05 if kind == "desktop" else 1.45   # tall towers must stay inside the frame
    scale, cy = (1.0, 270) if variant == 0 else (zoom, 280 if kind == "desktop" else 330)
    DRAW.get(kind, _laptop)(d, W // 2, cy, scale, accent)
    d.text((60, H - 96), brand.upper(), font=_font(18, False), fill=(132, 147, 150))
    d.text((60, H - 68), name, font=_fit(d, name, W - 120, 32), fill=(223, 226, 241))
    return _png(img)


def _png(img):
    buf = BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()

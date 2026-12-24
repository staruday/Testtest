"""Etsy listing images (3000x2250, 4:3) rendered from the planner PDFs."""
import os

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = (3000, 2250)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render(pdf, i, width):
    page = pdf[i]
    scale = width / page.get_width()
    return page.render(scale=scale).to_pil().convert("RGB")


BEZEL = [(30, 30, 34)]


def tablet(page_img, w, bezel=None):
    """Generic tablet frame + soft shadow around a page image (no brand marks)."""
    bezel = bezel or BEZEL[0]
    ph = int(page_img.height * w / page_img.width)
    screen = page_img.resize((w, ph), Image.LANCZOS)
    b = max(18, w // 40)
    fw, fh = w + 2 * b, ph + 2 * b
    pad = 70
    out = Image.new("RGBA", (fw + 2 * pad, fh + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad + 10, pad + 30, pad + fw + 10, pad + fh + 30], radius=b * 2,
                                         fill=(0, 0, 0, 95))
    sh = sh.filter(ImageFilter.GaussianBlur(28))
    out.alpha_composite(sh)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([pad, pad, pad + fw, pad + fh], radius=b * 2, fill=bezel + (255,))
    out.paste(screen, (pad + b, pad + b))
    return out


def paper(page_img, w, angle=0):
    ph = int(page_img.height * w / page_img.width)
    sheet = page_img.resize((w, ph), Image.LANCZOS).convert("RGBA")
    pad = 60
    out = Image.new("RGBA", (w + 2 * pad, ph + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([pad + 8, pad + 20, pad + w + 8, pad + ph + 20], fill=(0, 0, 0, 80))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    out.alpha_composite(sheet, (pad, pad))
    return out.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else out


class Fonts:
    def __init__(self, fam, theme):
        hr, hb, hi = fam[theme["head"]]
        br, bb, bi = fam[theme["body"]]
        self.head = hb if theme.get("head_bold", True) else hr
        self.body, self.bodyb, self.bodyi = br, bb, bi

    def f(self, kind, size):
        return ImageFont.truetype(getattr(self, kind), size)


def base(theme):
    img = Image.new("RGBA", SIZE, hex2rgb(theme["bg"]) + (255,))
    return img, ImageDraw.Draw(img)


def blob(img, theme, xy, r, k, alpha=90):
    ov = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse([xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r],
                               fill=hex2rgb(theme["accents"][k % len(theme["accents"])]) + (alpha,))
    img.alpha_composite(ov)


def heading(d, F, theme, x, y, title, sub=None, size=150, anchor="la"):
    ink = hex2rgb(theme["ink"])
    soft = hex2rgb(theme["soft"])
    d.text((x, y), title, font=F.f("head", size), fill=ink, anchor=anchor)
    if sub:
        d.text((x, y + size * 1.25), sub, font=F.f("body", int(size * .36)), fill=soft, anchor=anchor)


def wrap(d, text, font, maxw):
    words, lines, line = text.split(), [], ""
    for w in words:
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) > maxw and line:
            lines.append(line)
            line = w
        else:
            line = t
    lines.append(line)
    return lines


def save(img, path):
    img.convert("RGB").save(path, "JPEG", quality=88, optimize=True)


def make_images(dig_path, print_path, idx, niche, theme, families, year, pages, outdir, variant=0):
    F = Fonts(families, theme)
    BEZEL[0] = (86, 88, 98) if theme["dark"] else (30, 30, 34)
    pdf = pdfium.PdfDocument(dig_path)
    ink, soft = hex2rgb(theme["ink"]), hex2rgb(theme["soft"])
    acc = [hex2rgb(a) for a in theme["accents"]]
    main = niche["kw"]["main"]
    first_day = idx[f"d{year}-01-04"]

    # 1 hero (3 compositions) -------------------------------------------
    img, d = base(theme)
    lines_fn = lambda fs: wrap(ImageDraw.Draw(img), main, F.f("head", fs), 1150)
    bullets = ["Fully hyperlinked", f"{pages} pages", "365 daily + 53 weekly", "Bonus A4 & Letter printables"]
    kicker_col = soft if not theme["dark"] else acc[2]
    if variant == 1:  # mirrored: tablets left, text right
        blob(img, theme, (700, 1100), 950, 1, 70)
        back = tablet(render(pdf, idx["home"], 1250), 1250)
        img.alpha_composite(back.rotate(-4, expand=True, resample=Image.BICUBIC), (40, 120))
        img.alpha_composite(tablet(render(pdf, 0, 1450), 1450), (60, 760))
        tx = 1760
    elif variant == 2:  # centered title top, three tablets fanned
        blob(img, theme, (1500, 2300), 1300, 2, 60)
        d = ImageDraw.Draw(img)
        d.text((1500, 120), f"{year} DIGITAL PLANNER", font=F.f("bodyb", 60), fill=kicker_col, anchor="ma")
        d.text((1500, 210), main, font=F.f("head", 170), fill=ink, anchor="ma")
        d.text((1500, 420), theme["name"] + "  \u00b7  " + "  \u00b7  ".join(bullets[:3]), font=F.f("body", 56),
               fill=soft, anchor="ma")
        l = tablet(render(pdf, idx["year"], 1100), 1100).rotate(6, expand=True, resample=Image.BICUBIC)
        r = tablet(render(pdf, idx[f"d{year}-01-04"], 1100), 1100).rotate(-6, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(l, (60, 800))
        img.alpha_composite(r, (1700, 800))
        img.alpha_composite(tablet(render(pdf, 0, 1400), 1400), (730, 640))
        save(img, os.path.join(outdir, "01_cover.jpg"))
        tx = None
    else:  # classic: text left, tablets right
        blob(img, theme, (2350, 1050), 980, 0, 70)
        blob(img, theme, (420, 2050), 360, 1, 80)
        back = tablet(render(pdf, idx["home"], 1250), 1250)
        img.alpha_composite(back.rotate(4, expand=True, resample=Image.BICUBIC), (1640, 120))
        img.alpha_composite(tablet(render(pdf, 0, 1500), 1500), (1290, 760))
        tx = 150
    if tx is not None:
        d = ImageDraw.Draw(img)
        d.text((tx, 260), f"{year} DIGITAL PLANNER", font=F.f("bodyb", 64), fill=kicker_col)
        fsz = 210
        lines = lines_fn(fsz)
        while fsz > 100 and (len(lines) > 2 or max(d.textlength(l, font=F.f("head", fsz)) for l in lines) > 1100):
            fsz -= 15
            lines = lines_fn(fsz)
        y = 360
        for ln in lines:
            d.text((tx - 10, y), ln, font=F.f("head", fsz), fill=ink)
            y += int(fsz * 1.1)
        d.text((tx, y + 20), theme["name"], font=F.f("bodyi", 80), fill=soft)
        y += 200
        for k, b in enumerate(bullets):
            d.ellipse([tx, y + 18, tx + 36, y + 54], fill=acc[k % len(acc)])
            d.text((tx + 70, y), b, font=F.f("body", 64), fill=ink)
            y += 110
        save(img, os.path.join(outdir, "01_cover.jpg"))

    # 2 what's inside ------------------------------------------------
    img, d = base(theme)
    heading(d, F, theme, 1500, 110, "What's inside", f"{main} \u00b7 {pages} hyperlinked pages", 140, "ma")
    ex = niche["extras"][:6]
    tw = 860
    for k, e in enumerate(ex):
        cx, ry = k % 3, k // 3
        im = tablet(render(pdf, idx[f"x{k}_1"], tw), tw)
        x0 = 110 + cx * 940
        y0 = 470 + ry * 860
        img.alpha_composite(im, (x0 - 30, y0))
        d = ImageDraw.Draw(img)
        d.text((x0 + 40 + tw / 2, y0 + im.height - 30), e["title"], font=F.f("bodyb", 58), fill=ink, anchor="ma")
    save(img, os.path.join(outdir, "02_whats_inside.jpg"))

    # 3 daily ------------------------------------------------------------
    img, d = base(theme)
    blob(img, theme, (2700, 300), 520, 2, 70)
    im = tablet(render(pdf, first_day, 1680), 1680)
    img.alpha_composite(im, (1120, 380))
    d = ImageDraw.Draw(img)
    d.text((150, 300), "365", font=F.f("head", 300), fill=ink)
    d.text((150, 640), "daily pages", font=F.f("head", 120), fill=ink)
    D = niche["daily"]
    feats = [D["one"], D["pair"][0], D["pair"][1], "Daily trackers", D["big"][0].split(" \u00b7 ")[0], "Hourly schedule"]
    y = 880
    for k, s in enumerate(feats):
        d.ellipse([155, y + 20, 185, y + 50], fill=acc[k % len(acc)])
        for j, ln in enumerate(wrap(d, s, F.f("body", 58), 800)):
            d.text((215, y + j * 66), ln, font=F.f("body", 58), fill=ink)
            y += 66 if j else 0
        y += 110
    save(img, os.path.join(outdir, "03_daily_pages.jpg"))

    # 4 monthly + weekly -------------------------------------------------
    img, d = base(theme)
    heading(d, F, theme, 1500, 110, "Monthly & weekly", "12 months \u00b7 53 weeks \u00b7 Monday start", 140, "ma")
    m = tablet(render(pdf, idx["m3"], 1320), 1320)
    w = tablet(render(pdf, idx["w10"], 1320), 1320)
    img.alpha_composite(m, (40, 500))
    img.alpha_composite(w, (1520, 500))
    d = ImageDraw.Draw(img)
    pills = [mp["pill"] for mp in niche["monthly"]]
    d.text((1500, 1720), "Plus every month: " + " \u00b7 ".join(pills), font=F.f("bodyb", 60), fill=soft, anchor="ma")
    save(img, os.path.join(outdir, "04_monthly_weekly.jpg"))

    # 5 hyperlinked -----------------------------------------------------
    img, d = base(theme)
    blob(img, theme, (300, 300), 420, 3, 70)
    im = tablet(render(pdf, idx["year"], 1600), 1600)
    img.alpha_composite(im, (1260, 420))
    d = ImageDraw.Draw(img)
    d.text((150, 300), "Fully", font=F.f("head", 170), fill=ink)
    d.text((150, 490), "hyperlinked", font=F.f("head", 170), fill=ink)
    y = 820
    for k, s in enumerate(["Tap month tabs to jump", "Top menu to every section", "Every date opens its day",
                           "Back & next arrows everywhere"]):
        d.ellipse([155, y + 20, 185, y + 50], fill=acc[k % len(acc)])
        d.text((215, y), s, font=F.f("body", 60), fill=ink)
        y += 115
    y += 60
    d.text((150, y), "Works with GoodNotes, Notability,", font=F.f("bodyi", 52), fill=soft)
    d.text((150, y + 70), "Noteshelf, Xodo & more", font=F.f("bodyi", 52), fill=soft)
    save(img, os.path.join(outdir, "05_hyperlinked.jpg"))

    # 6 printables ------------------------------------------------------
    img, d = base(theme)
    heading(d, F, theme, 1500, 110, "Bonus printables", "Undated \u00b7 A4 & US Letter \u00b7 print at home", 140, "ma")
    pp = pdfium.PdfDocument(print_path)
    picks = [0, 2, len(pp) - 2]
    for k, (pi, ang, x0) in enumerate(zip(picks, [6, 0, -6], [80, 860, 1640])):
        sheet = paper(render(pp, pi, 1250), 1250, ang)
        img.alpha_composite(sheet, (x0, 560 + (0 if k == 1 else 90)))
    save(img, os.path.join(outdir, "06_printables.jpg"))

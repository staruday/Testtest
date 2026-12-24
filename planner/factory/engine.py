"""Planner engine: draws a themed, hyperlinked planner for a niche spec.

A planner = Theme (look) x Niche (content). See themes.py and niches.py.
"""
import calendar
import datetime as dt
import os

from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(os.path.dirname(HERE), "fonts")
SYS_FONTS = "/usr/share/fonts/truetype/crosextra"

MONTHS = list(calendar.month_name)[1:]
MON3 = [m[:3] for m in MONTHS]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY1 = ["M", "T", "W", "T", "F", "S", "S"]

# ---------------------------------------------------------------- fonts
FAMILIES = {
    "Caladea": (f"{SYS_FONTS}/Caladea-Bold.ttf", f"{SYS_FONTS}/Caladea-Bold.ttf", f"{SYS_FONTS}/Caladea-Italic.ttf"),
    "Carlito": (f"{SYS_FONTS}/Carlito-Regular.ttf", f"{SYS_FONTS}/Carlito-Bold.ttf", f"{SYS_FONTS}/Carlito-Italic.ttf"),
}
_W = {"PlayfairDisplay": ("400", "700", "400italic"), "Poppins": ("400", "600", "400italic"),
      "Lora": ("400", "700", "400italic"), "Montserrat": ("400", "600", "400italic"),
      "DMSerifDisplay": ("400", "400", "400italic"), "Nunito": ("400", "700", "400italic"),
      "Cormorant": ("500", "700", "500italic"), "JosefinSans": ("400", "600", "400italic"),
      "Fraunces": ("400", "700", "400italic"), "Quicksand": ("400", "700", "400"),
      "SpaceGrotesk": ("400", "700", "400"), "Caveat": ("400", "700", "400"),
      "AbrilFatface": ("400", "400", "400"), "Raleway": ("400", "700", "400italic"),
      "LibreBaskerville": ("400", "700", "400italic"), "WorkSans": ("400", "600", "400italic")}
for fam, (r, b, i) in _W.items():
    FAMILIES[fam] = tuple(os.path.join(FONT_DIR, f"{fam}-{w}.ttf") for w in (r, b, i))

_registered = set()


def register(fam):
    if fam in _registered:
        return
    r, b, i = FAMILIES[fam]
    pdfmetrics.registerFont(TTFont(f"{fam}-R", r))
    pdfmetrics.registerFont(TTFont(f"{fam}-B", b))
    pdfmetrics.registerFont(TTFont(f"{fam}-I", i))
    _registered.add(fam)


# ---------------------------------------------------------------- theme state
class T:  # active theme, set by use_theme()
    pass


def use_theme(th):
    for k, v in th.items():
        if isinstance(v, str) and v.startswith("#"):
            v = HexColor(v)
        elif k == "accents":
            v = [HexColor(a) for a in v]
        setattr(T, k, v)
    register(th["head"])
    register(th["body"])
    T.HEAD = f"{th['head']}-B" if th.get("head_bold", True) else f"{th['head']}-R"
    T.HEADI = f"{th['head']}-I"
    T.BODY = f"{th['body']}-R"
    T.BODYB = f"{th['body']}-B"
    T.BODYI = f"{th['body']}-I"
    T.MCOL = [T.accents[i % len(T.accents)] for i in range(12)]


def tcase(s):
    return s.upper() if getattr(T, "upper_titles", False) else s


# ---------------------------------------------------------------- primitives

def txt(c, x, y, s, size=12, font=None, color=None, anchor="l", space=0):
    font = font or T.BODY
    c.setFillColor(color if color is not None else T.ink)
    c.setFont(font, size)
    if anchor != "l":
        w = pdfmetrics.stringWidth(s, font, size) + space * max(0, len(s) - 1)
        x -= w / 2 if anchor == "c" else w
    c.drawString(x, y, s, charSpace=space)


def width(s, font, size, space=0):
    return pdfmetrics.stringWidth(s, font, size) + space * max(0, len(s) - 1)


def _lum(c):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return .2126 * f(c.red) + .7152 * f(c.green) + .0722 * f(c.blue)


def readable(col):
    """Blend a colour towards the ink colour until text passes 4.5:1 on the box background."""
    bg = _lum(T.faint)
    for k in range(21):
        t = k / 20
        m = Color(*(a + (b - a) * t for a, b in zip(col.rgb(), T.ink.rgb())))
        hi, lo = max(_lum(m), bg), min(_lum(m), bg)
        if (hi + .05) / (lo + .05) >= 4.5:
            return m
    return T.ink


def label(c, x, y, s, color=None, size=8.5):
    txt(c, x, y, s.upper(), size=size, font=T.BODYB, color=readable(color if color is not None else T.soft), space=1.3)


def fit_text(c, x, y, s, maxw, size, font, color=None, anchor="l"):
    while size > 6 and width(s, font, size) > maxw:
        size -= 0.5
    txt(c, x, y, s, size=size, font=font, color=color, anchor=anchor)


def card(c, x, y, w, h, fill=None, stroke=None):
    c.setFillColor(fill if fill is not None else T.paper)
    c.setStrokeColor(stroke if stroke is not None else T.line)
    c.setLineWidth(0.8)
    r = T.radius
    if r:
        c.roundRect(x, y, w, h, r, stroke=1, fill=1)
    else:
        c.rect(x, y, w, h, stroke=1, fill=1)


def hlines(c, x, y, w, h, gap=24, color=None):
    c.setStrokeColor(color if color is not None else T.line)
    c.setLineWidth(0.6)
    yy = y + h - gap
    while yy > y + 4:
        c.line(x, yy, x + w, yy)
        yy -= gap


def dots(c, x, y, w, h, gap=18, color=None):
    c.saveState()
    c.setStrokeColor(color if color is not None else T.line_dk)
    c.setLineWidth(1.8)
    c.setLineCap(1)
    p = c.beginPath()
    xx = x + gap / 2
    while xx < x + w:
        yy = y + gap / 2
        while yy < y + h:
            p.moveTo(xx, yy)
            p.lineTo(xx + 0.01, yy)
            yy += gap
        xx += gap
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def checkbox(c, x, y, s=10.5, color=None):
    c.setStrokeColor(color if color is not None else T.soft)
    c.setLineWidth(0.9)
    c.roundRect(x, y, s, s, 2.5 if T.radius else 0, stroke=1, fill=0)


def check_lines(c, x, y_top, w, n, gap=24, items=None):
    for i in range(n):
        yy = y_top - (i + 1) * gap
        checkbox(c, x, yy + 3)
        c.setStrokeColor(T.line)
        c.setLineWidth(0.6)
        c.line(x + 17, yy, x + w, yy)
        if items and i < len(items):
            fit_text(c, x + 19, yy + 4, items[i], w - 22, 10, T.BODY, T.ink)


def circles(c, x, y, n, r=6, gap=17, color=None):
    c.setStrokeColor(color if color is not None else T.soft)
    c.setLineWidth(0.9)
    for i in range(n):
        c.circle(x + i * gap, y, r, stroke=1, fill=0)


def arrow(c, cx, cy, direction, size=7, color=None):
    c.setStrokeColor(color if color is not None else T.ink)
    c.setLineWidth(1.3)
    c.setLineCap(1)
    s = size * direction
    c.line(cx - s, cy, cx + s, cy)
    c.line(cx + s, cy, cx + s - 0.6 * s, cy + 0.55 * size)
    c.line(cx + s, cy, cx + s - 0.6 * s, cy - 0.55 * size)


def face(c, cx, cy, r, mood):
    c.setStrokeColor(T.soft)
    c.setLineWidth(0.9)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setFillColor(T.soft)
    c.circle(cx - r * 0.35, cy + r * 0.25, r * 0.1, stroke=0, fill=1)
    c.circle(cx + r * 0.35, cy + r * 0.25, r * 0.1, stroke=0, fill=1)
    my = cy - r * 0.35
    if mood == 0:
        c.line(cx - r * 0.4, my, cx + r * 0.4, my)
    else:
        p = c.beginPath()
        off = 0 if mood > 0 else -r * 0.15
        p.moveTo(cx - r * 0.42, my + off)
        p.curveTo(cx - r * 0.2, my - r * 0.3 * mood, cx + r * 0.2, my - r * 0.3 * mood, cx + r * 0.42, my + off)
        c.drawPath(p, stroke=1, fill=0)


def link(c, name, x, y, w, h):
    if name and not getattr(T, "nolinks", False):
        c.linkRect("", name, (x, y, x + w, y + h), relative=1, thickness=0)


def pill(c, x, y, w, h, s, fill, color=None, size=10, dest=None, arrow_dir=0):
    c.setFillColor(fill)
    if T.radius:
        c.roundRect(x, y, w, h, h / 2, stroke=0, fill=1)
    else:
        c.rect(x, y, w, h, stroke=0, fill=1)
    if arrow_dir:
        arrow(c, x + w / 2, y + h / 2, arrow_dir, 6, color if color is not None else T.ink)
    else:
        txt(c, x + w / 2, y + h / 2 - size * 0.35, s, size=size, font=T.BODYB,
            color=color if color is not None else T.ink, anchor="c")
    link(c, dest, x, y, w, h)


def header_strip(c, x, y, w, h, col):
    """Coloured strip on top of a card (rounded-safe)."""
    c.saveState()
    p = c.beginPath()
    if T.radius:
        p.roundRect(x, y, w, h, T.radius)
    else:
        p.rect(x, y, w, h)
    c.clipPath(p, stroke=0, fill=0)
    c.setFillColor(col)
    c.rect(x, y + h - 7, w, 7, stroke=0, fill=1)
    c.restoreState()


# ---------------------------------------------------------------- generic layouts (rect based)

def L_table(c, x, y, w, h, cols, row_h=24, check_col=None, prefill=None, col=None, title=None):
    card(c, x, y, w, h)
    top = y + h - 14
    if title:
        label(c, x + 14, top - 8, title, color=col or T.MCOL[0])
        top -= 22
    hy = top - 12
    acc = 0
    xs = []
    for lab, f in cols:
        xs.append(x + 14 + acc * (w - 28))
        label(c, xs[-1], hy, lab, size=7.8)
        acc += f
    n = int((hy - 10 - y) / row_h)
    for i in range(n):
        ry = hy - 8 - (i + 1) * row_h
        c.setStrokeColor(T.line)
        c.setLineWidth(0.6)
        c.line(x + 14, ry, x + w - 14, ry)
        if prefill and i < len(prefill):
            for j, val in enumerate(prefill[i]):
                if val:
                    fit_text(c, xs[j], ry + 7, val, (cols[j][1] * (w - 28)) - 6, 9.5, T.BODY, T.ink)
        if check_col is not None:
            checkbox(c, xs[check_col], ry + 6)
    c.setStrokeColor(T.faint)
    for sx in xs[1:]:
        c.line(sx - 6, hy - 8, sx - 6, hy - 8 - n * row_h)


def L_sections(c, x, y, w, h, items, cols=None, style="lined", gap=14):
    """items: list of (title, hint). style lined|dots|checks."""
    n = len(items)
    if cols is None:
        cols = 3 if n in (3, 6, 9) else (2 if n in (2, 4, 8) else min(n, 3))
        if w < h and cols == 3 and n > 3:
            cols = 2
    rows = (n + cols - 1) // cols
    bw = (w - (cols - 1) * gap) / cols
    bh = (h - (rows - 1) * gap) / rows
    for i, (t, hint) in enumerate(items):
        cx, ry = i % cols, i // cols
        bx = x + cx * (bw + gap)
        by = y + h - (ry + 1) * bh - ry * gap
        col = T.accents[i % len(T.accents)]
        card(c, bx, by, bw, bh)
        header_strip(c, bx, by, bw, bh, col)
        fit_text(c, bx + 14, by + bh - 32, tcase(t), bw - 28, 15, T.HEAD)
        top_off = 42
        if hint:
            fit_text(c, bx + 14, by + bh - 48, hint, bw - 28, 9, T.BODYI, T.soft)
            top_off = 58
        inner_h = bh - top_off - 6
        if style == "lined":
            hlines(c, bx + 14, by + 6, bw - 28, inner_h, gap=22)
        elif style == "dots":
            dots(c, bx + 8, by + 8, bw - 16, inner_h - 4)
        elif style == "checks":
            check_lines(c, bx + 14, by + 6 + inner_h + 4, bw - 28, max(1, int(inner_h / 22)), gap=22)


def L_checklist(c, x, y, w, h, groups, cols=None):
    """groups: list of (title, [items]); blank items padded to fill."""
    cols = cols or (3 if w > h else 2)
    gap = 14
    bw = (w - (cols - 1) * gap) / cols
    # distribute groups to columns sequentially by item count
    per_col = [[] for _ in range(cols)]
    loads = [0] * cols
    for g in groups:
        k = loads.index(min(loads))
        per_col[k].append(g)
        loads[k] += len(g[1]) + 2
    for k in range(cols):
        bx = x + k * (bw + gap)
        card(c, bx, y, bw, h)
        yy = y + h - 16
        rowg = 21
        for gi, (title, items) in enumerate(per_col[k]):
            col = T.accents[(k * 3 + gi) % len(T.accents)]
            c.setFillColor(col)
            c.circle(bx + 18, yy - 8, 4, stroke=0, fill=1)
            label(c, bx + 28, yy - 11, title, color=T.ink, size=8.5)
            yy -= 18
            for it in items:
                if yy - rowg < y + 8:
                    break
                checkbox(c, bx + 14, yy - rowg + 4)
                c.setStrokeColor(T.line)
                c.setLineWidth(0.5)
                c.line(bx + 31, yy - rowg + 1, bx + bw - 14, yy - rowg + 1)
                if it:
                    fit_text(c, bx + 33, yy - rowg + 5, it, bw - 50, 9.8, T.BODY, T.ink)
                yy -= rowg
            yy -= 8
        # pad with blank lines
        while yy - rowg > y + 8:
            checkbox(c, bx + 14, yy - rowg + 4)
            c.setStrokeColor(T.line)
            c.line(bx + 31, yy - rowg + 1, bx + bw - 14, yy - rowg + 1)
            yy -= rowg


def L_tracker(c, x, y, w, h, ncols=31, rows=10, row_label="Habit", col_labels=None, sub_labels=None,
              col=None, tip=None):
    card(c, x, y, w, h)
    name_w = min(170, w * 0.24)
    gx = x + 14 + name_w
    cell = (w - 28 - name_w) / ncols
    top = y + h - 20
    label(c, x + 14, top - 6, row_label, color=col or T.MCOL[0])
    for i in range(ncols):
        cx = gx + i * cell + cell / 2
        lab = col_labels[i] if col_labels else str(i + 1)
        fit_text(c, cx, top - 6, lab, cell - 2, 7.5, T.BODYB, T.soft, anchor="c")
        if sub_labels:
            txt(c, cx, top - 17, sub_labels[i], size=7, color=T.soft, anchor="c")
    bottom = y + (24 if tip else 10)
    row_h = (top - 28 - bottom) / rows
    rad = max(2.5, min(cell, row_h) * 0.32)
    for r in range(rows):
        ry = top - 28 - (r + 1) * row_h
        c.setStrokeColor(T.line)
        c.setLineWidth(0.6)
        c.line(x + 14, ry, x + w - 14, ry)
        for i in range(ncols):
            c.circle(gx + i * cell + cell / 2, ry + row_h / 2, rad, stroke=1, fill=0)
    if tip:
        txt(c, x + 14, y + 9, tip, size=8.5, font=T.BODYI, color=T.soft)


def L_boxes(c, x, y, w, h, n=100, cols=10, title=None, hint=None, numbered=True):
    card(c, x, y, w, h)
    top = y + h - 16
    if title:
        label(c, x + 16, top - 8, title, color=T.MCOL[2])
        if hint:
            txt(c, x + w - 16, top - 8, hint, size=9, font=T.BODYI, color=T.soft, anchor="r")
        top -= 24
    rows = (n + cols - 1) // cols
    cw = (w - 32) / cols
    rh = (top - y - 14) / rows
    s = min(cw, rh) - 6
    for i in range(n):
        cx = x + 16 + (i % cols) * cw + (cw - s) / 2
        cy = top - (i // cols + 1) * rh + (rh - s) / 2
        c.setStrokeColor(T.line_dk)
        c.setLineWidth(0.7)
        c.roundRect(cx, cy, s, s, 4 if T.radius else 0, stroke=1, fill=0)
        if numbered:
            txt(c, cx + 4, cy + s - 10, str(i + 1), size=7, color=T.soft)


def L_grid(c, x, y, w, h, col_heads, row_heads, row_head_w=70, title=None):
    card(c, x, y, w, h)
    top = y + h - 14
    if title:
        label(c, x + 14, top - 8, title, color=T.MCOL[1])
        top -= 22
    gx = x + 14 + row_head_w
    cw = (x + w - 14 - gx) / len(col_heads)
    for i, s in enumerate(col_heads):
        fit_text(c, gx + i * cw + cw / 2, top - 10, s.upper(), cw - 6, 8.5, T.BODYB, T.soft, anchor="c")
    rh = (top - 20 - y - 10) / len(row_heads)
    for r, s in enumerate(row_heads):
        ry = top - 20 - (r + 1) * rh
        c.setStrokeColor(T.line)
        c.setLineWidth(0.6)
        c.line(x + 14, ry + rh, x + w - 14, ry + rh)
        fit_text(c, x + 16, ry + rh / 2 - 3, s, row_head_w - 8, 9.5, T.BODYB, T.MCOL[r % 12])
    c.line(x + 14, y + 10, x + w - 14, y + 10)
    c.setStrokeColor(T.faint)
    for i in range(len(col_heads)):
        c.line(gx + i * cw, top - 20, gx + i * cw, y + 10)


def L_lined(c, x, y, w, h, title=None, hint=None, style="lined"):
    card(c, x, y, w, h)
    top = h
    if title:
        label(c, x + 16, y + h - 24, title, color=T.MCOL[3])
        if hint:
            txt(c, x + w - 16, y + h - 24, hint, size=9.5, font=T.BODYI, color=T.soft, anchor="r")
        top = h - 34
    if style == "dots":
        dots(c, x + 8, y + 8, w - 16, top - 12, gap=20)
    else:
        hlines(c, x + 16, y + 6, w - 32, top - 6, gap=26)


def L_brain(c, x, y, w, h):
    g = 14
    sw = min(220, w * 0.3)
    mw = w - sw - g
    card(c, x, y, mw, h)
    label(c, x + 16, y + h - 24, "Everything on my mind  \u00b7  no order, no judgment", color=T.MCOL[3])
    hlines(c, x + 16, y + 10, mw - 32, h - 40, gap=26)
    sx = x + mw + g
    sh = (h - 3 * g) / 4
    for i, (s, tip) in enumerate([("Do now", "under 10 minutes"), ("Schedule", "give it a day"),
                                  ("Ask for help", "who can do it?"), ("Let go", "not today")]):
        by = y + h - (i + 1) * sh - i * g
        card(c, sx, by, sw, sh)
        c.setFillColor(T.accents[i])
        c.roundRect(sx + 14, by + sh - 26, 10, 10, 2, stroke=0, fill=1)
        txt(c, sx + 30, by + sh - 25, tcase(s), size=13, font=T.HEAD)
        txt(c, sx + 14, by + sh - 42, tip, size=9, font=T.BODYI, color=T.soft)
        hlines(c, sx + 14, by + 4, sw - 28, sh - 50, gap=22)


def L_budget(c, x, y, w, h, col=None):
    col = col or T.MCOL[0]
    g = 14
    lw = (w - g) * 0.55
    rw = w - g - lw
    L_table(c, x, y, lw, h, [("Bill", 0.48), ("Due", 0.16), ("Amount", 0.22), ("Paid", 0.14)], check_col=3,
            col=col, title="Bills & subscriptions")
    rx = x + lw + g
    ih = 110
    card(c, rx, y + h - ih, rw, ih)
    label(c, rx + 14, y + h - 22, "Money in", color=col)
    for i, s in enumerate(["Income", "Other", "Total"]):
        ry = y + h - 50 - i * 24
        txt(c, rx + 14, ry, s, size=10.5, color=T.soft if i < 2 else T.ink, font=T.BODY if i < 2 else T.BODYB)
        c.setStrokeColor(T.line)
        c.line(rx + 80, ry - 3, rx + rw - 14, ry - 3)
    sh = h - ih - g - 90 - g
    card(c, rx, y + 90 + g, rw, sh)
    label(c, rx + 14, y + 90 + g + sh - 22, "Spending by category", color=col)
    cats = ["Groceries", "Eating out", "Transport", "Shopping", "Fun", "Health", "Impulse buys", "Other"]
    step = (sh - 40) / len(cats)
    for i, s in enumerate(cats):
        ry = y + 90 + g + sh - 44 - i * step
        txt(c, rx + 14, ry, s, size=10.5, color=T.soft)
        c.setStrokeColor(T.line)
        c.line(rx + 100, ry - 3, rx + rw - 14, ry - 3)
    card(c, rx, y, rw, 90, fill=T.faint, stroke=T.faint)
    label(c, rx + 14, y + 68, "Saved this month", color=col)
    c.setStrokeColor(T.line_dk)
    c.line(rx + 14, y + 36, rx + rw - 14, y + 36)


def L_meals(c, x, y, w, h):
    g = 14
    gw = min(230, w * 0.28)
    mw = w - gw - g
    card(c, x, y, mw, h)
    rows = ["Breakfast", "Lunch", "Dinner", "Snack"]
    head_h, lab_w = 34, 70
    colw = (mw - 20 - lab_w) / 7
    rh = (h - head_h - 14) / 4
    for i in range(7):
        txt(c, x + 10 + lab_w + i * colw + colw / 2, y + h - 22, DAYS[i][:3].upper(), size=9, font=T.BODYB,
            color=T.soft, anchor="c", space=1)
    for r, s in enumerate(rows):
        ry = y + h - head_h - (r + 1) * rh
        c.setStrokeColor(T.line)
        c.line(x + 10, ry + rh, x + mw - 10, ry + rh)
        c.saveState()
        c.translate(x + 26, ry + rh / 2)
        c.rotate(90)
        txt(c, 0, 0, s.upper(), size=8.5, font=T.BODYB, color=T.MCOL[r], anchor="c", space=1.2)
        c.restoreState()
        for i in range(7):
            c.setStrokeColor(T.faint)
            c.line(x + 10 + lab_w + i * colw, ry + 6, x + 10 + lab_w + i * colw, ry + rh - 6)
    card(c, x + mw + g, y, gw, h)
    label(c, x + mw + g + 14, y + h - 22, "Grocery list", color=T.MCOL[2])
    check_lines(c, x + mw + g + 14, y + h - 30, gw - 28, int((h - 40) / 23), gap=23)


def L_goals(c, x, y, w, h, word_label="My word for the year", tag="Not a resolution. A direction.",
            thing="Big goal", prompts=None):
    prompts = prompts or ["Why it matters to me", "First tiny step", "How I'll know I did it", "Reward"]
    g = 14
    wh = 70
    card(c, x, y + h - wh, w, wh, fill=T.faint, stroke=T.faint)
    label(c, x + 16, y + h - 24, word_label, color=T.MCOL[5])
    c.setStrokeColor(T.line_dk)
    c.line(x + 16, y + h - 54, x + w / 2, y + h - 54)
    txt(c, x + w - 16, y + h - 46, tag, size=11, font=T.HEADI, color=T.soft, anchor="r")
    gh = h - wh - g
    bw = (w - 2 * g) / 3
    for i in range(3):
        bx = x + i * (bw + g)
        card(c, bx, y, bw, gh)
        txt(c, bx + 16, y + gh - 34, tcase(f"{thing} #{i + 1}"), size=17, font=T.HEAD)
        c.setStrokeColor(T.line)
        c.line(bx + 16, y + gh - 58, bx + bw - 16, y + gh - 58)
        step = (gh - 78) / len(prompts)
        for j, p in enumerate(prompts):
            py = y + gh - 82 - j * step
            label(c, bx + 16, py, p, size=7.8)
            hlines(c, bx + 16, py - step + 8, bw - 32, step - 14, gap=22)


def L_pixels(c, x, y, w, h, year, keys):
    g = 14
    lw = 190
    gw = w - lw - g
    card(c, x, y, gw, h)
    gx = x + 40
    cw = (gw - 54) / 12
    rh = (h - 44) / 31
    for m in range(12):
        txt(c, gx + m * cw + cw / 2, y + h - 22, MON3[m].upper(), size=8.5, font=T.BODYB, color=T.soft,
            anchor="c", space=1)
        link(c, f"m{m + 1}", gx + m * cw, y + h - 30, cw, 22)
    for d in range(31):
        ry = y + h - 36 - (d + 1) * rh
        txt(c, gx - 10, ry + rh / 2 - 3, str(d + 1), size=8, color=T.soft, anchor="r")
        for m in range(12):
            if d < calendar.monthrange(year, m + 1)[1]:
                c.setStrokeColor(T.line)
                c.setFillColor(T.paper)
                c.roundRect(gx + m * cw + 3, ry + 1.5, cw - 6, rh - 3, 2, stroke=1, fill=1)
    lx = x + gw + g
    card(c, lx, y, lw, h)
    label(c, lx + 16, y + h - 24, "My colour key", color=T.MCOL[1])
    for i, s in enumerate(keys):
        ky = y + h - 56 - i * 34
        c.setFillColor(T.accents[i % len(T.accents)])
        c.roundRect(lx + 16, ky - 4, 18, 18, 4, stroke=0, fill=1)
        txt(c, lx + 44, ky + 1, s, size=11)
    for i in range(3):
        ky = y + h - 56 - (len(keys) + i) * 34
        c.setStrokeColor(T.line)
        c.roundRect(lx + 16, ky - 4, 18, 18, 4, stroke=1, fill=0)
        c.line(lx + 44, ky - 2, lx + lw - 16, ky - 2)


def render_kind(c, kind, x, y, w, h, p, month=None, year=None):
    """Dispatch a page spec kind into rect."""
    p = dict(p or {})
    if kind == "table":
        L_table(c, x, y, w, h, p["cols"], row_h=p.get("row_h", 24), check_col=p.get("check"),
                prefill=p.get("prefill"), title=p.get("label"))
    elif kind == "sections":
        L_sections(c, x, y, w, h, p["items"], cols=p.get("cols"), style=p.get("style", "lined"))
    elif kind == "checklist":
        L_checklist(c, x, y, w, h, p["groups"], cols=p.get("cols"))
    elif kind == "tracker":
        if p.get("ncols") is None and month:
            n = calendar.monthrange(year, month)[1]
            wds = [DAY1[dt.date(year, month, i + 1).weekday()] for i in range(n)]
            L_tracker(c, x, y, w, h, ncols=n, rows=p.get("rows", 10), row_label=p.get("row_label", "Habit"),
                      sub_labels=wds, tip=p.get("tip"), col=T.MCOL[month - 1])
        else:
            L_tracker(c, x, y, w, h, ncols=p.get("ncols") or 31, rows=p.get("rows", 10),
                      row_label=p.get("row_label", "Habit"), col_labels=p.get("col_labels"), tip=p.get("tip"))
    elif kind == "boxes":
        L_boxes(c, x, y, w, h, n=p.get("n", 100), cols=p.get("cols", 10), title=p.get("label"),
                hint=p.get("hint"), numbered=p.get("numbered", True))
    elif kind == "grid":
        L_grid(c, x, y, w, h, p["cols"], p["rows"], row_head_w=p.get("row_w", 80), title=p.get("label"))
    elif kind == "lined":
        L_lined(c, x, y, w, h, p.get("label"), p.get("hint"), p.get("style", "lined"))
    elif kind == "brain":
        L_brain(c, x, y, w, h)
    elif kind == "budget":
        L_budget(c, x, y, w, h, col=T.MCOL[(month or 1) - 1])
    elif kind == "meals":
        L_meals(c, x, y, w, h)
    elif kind == "goals":
        L_goals(c, x, y, w, h, **p)
    elif kind == "pixels":
        L_pixels(c, x, y, w, h, year, p.get("keys", ["great", "good", "okay", "tired", "low", "stressed"]))
    elif kind == "notes":
        card(c, x, y, w, h)
        dots(c, x + 6, y + 6, w - 12, h - 12, gap=20)
    elif kind == "split":
        # two sub-specs side by side: p = {"left": (kind, params, frac), "right": (kind, params)}
        lk, lp, frac = p["left"]
        rk, rp = p["right"]
        lw = (w - 14) * frac
        render_kind(c, lk, x, y, lw, h, lp, month, year)
        render_kind(c, rk, x + lw + 14, y, w - 14 - lw, h, rp, month, year)
    elif kind == "stack":
        tk, tp, frac = p["top"]
        bk, bp = p["bottom"]
        th = (h - 14) * frac
        render_kind(c, tk, x, y + h - th, w, th, tp, month, year)
        render_kind(c, bk, x, y, w, h - 14 - th, bp, month, year)
    else:
        raise ValueError(kind)


# ---------------------------------------------------------------- daily & weekly (niche-configurable)

def _d_one(c, x, y, w, h, D, col, strip=False):
    card(c, x, y, w, h)
    if strip:
        header_strip(c, x, y, w, h, col)
    label(c, x + 16, y + h - 26, D["one"], color=col)
    txt(c, x + 16, y + h - 42, D["one_hint"], size=10, font=T.BODYI, color=T.soft)
    c.setStrokeColor(T.line)
    c.line(x + 16, y + 20, x + w - 16, y + 20)


def _d_checks(c, x, y, w, h, lab):
    card(c, x, y, w, h)
    label(c, x + 14, y + h - 22, lab)
    n = max(2, min(8, int((h - 36) / 26)))
    check_lines(c, x + 14, y + h - 28, w - 28, n, gap=(h - 40) / n)


def _d_trackers(c, x, y, w, h, widgets):
    card(c, x, y, w, h)
    yy = y + h
    cw = w / len(widgets)
    for i, wdg in enumerate(widgets):
        wx = x + i * cw + 14
        lw = cw - 28
        if wdg == "energy":
            label(c, wx, yy - 22, "Energy")
            circles(c, wx + 6, yy - 46, 5, r=6, gap=min(16, lw / 5))
        elif wdg == "water":
            label(c, wx, yy - 22, "Water")
            circles(c, wx + 6, yy - 46, 8, r=4.5, gap=min(12.5, lw / 8), color=T.accents[0])
        elif wdg == "mood":
            label(c, wx, yy - 22, "Mood")
            for j in range(3):
                face(c, wx + 10 + j * 28, yy - 46, 9.5, j - 1)
        elif wdg in ("sleep", "steps", "spent", "gratitude", "read", "sales"):
            label(c, wx, yy - 22, {"sleep": "Sleep (hrs)", "steps": "Steps", "spent": "Spent today",
                                   "gratitude": "Grateful for", "read": "Pages read",
                                   "sales": "Sales today"}[wdg])
            c.setStrokeColor(T.line_dk)
            c.line(wx, yy - 52, wx + lw - 6, yy - 52)
        elif wdg == "nospend":
            label(c, wx, yy - 22, "No-spend day?")
            checkbox(c, wx, yy - 54, s=13)
            txt(c, wx + 20, yy - 51, "yes!", size=9.5, color=T.soft)
        elif wdg == "meds":
            label(c, wx, yy - 22, "Meds")
            checkbox(c, wx, yy - 54, s=13)
            checkbox(c, wx + 22, yy - 54, s=13)
        elif wdg == "workout":
            label(c, wx, yy - 22, "Moved my body")
            checkbox(c, wx, yy - 54, s=13)
            txt(c, wx + 20, yy - 51, "____ min", size=9.5, color=T.soft)
        elif wdg == "pray":
            label(c, wx, yy - 22, "Devotion")
            checkbox(c, wx, yy - 54, s=13)
        elif wdg == "study":
            label(c, wx, yy - 22, "Study time")
            circles(c, wx + 6, yy - 46, 6, r=5, gap=min(14, lw / 6), color=T.accents[1])
            txt(c, wx, yy - 68, "1 circle = 30 min", size=7.5, color=T.soft)
        elif wdg == "posted":
            label(c, wx, yy - 22, "Posted today")
            checkbox(c, wx, yy - 54, s=13)
            txt(c, wx + 20, yy - 51, "where: ____", size=9, color=T.soft)


def _d_big(c, x, y, w, h, big):
    if big[1] == "table":
        L_table(c, x, y, w, h, big[2], row_h=22, title=big[0])
        return
    card(c, x, y, w, h)
    label(c, x + 14, y + h - 22, big[0])
    if big[1] == "dots":
        dots(c, x + 8, y + 6, w - 16, h - 34)
    else:
        hlines(c, x + 14, y + 4, w - 28, h - 34, gap=22)


def _d_win(c, x, y, w, h, D, col):
    card(c, x, y, w, h, fill=T.faint, stroke=T.faint)
    label(c, x + 14, y + h - 22, D["win"], color=col)
    if h > 90:
        hlines(c, x + 14, y + 6, w - 28, h - 34, gap=24, color=T.line_dk)
    else:
        c.setStrokeColor(T.line_dk)
        c.line(x + 14, y + 16, x + w - 14, y + 16)


def _d_sched(c, x, y, w, h, D, col):
    card(c, x, y, w, h)
    top = y + h
    label(c, x + 14, top - 22, D.get("right", "Time blocks"), color=col)
    hours = list(range(D.get("start", 7), D.get("end", 22) + 1))
    slot = (h - 44) / len(hours)
    for i, hr in enumerate(hours):
        sy = top - 34 - i * slot
        c.setStrokeColor(T.line)
        c.setLineWidth(0.6)
        c.line(x + 46, sy - slot, x + w - 12, sy - slot)
        c.setDash(1, 3)
        c.line(x + 46, sy - slot / 2, x + w - 12, sy - slot / 2)
        c.setDash()
        h12 = hr if hr <= 12 else hr - 12
        txt(c, x + 38, sy - 14, f"{h12}{'am' if hr < 12 else 'pm'}", size=9, color=T.soft, anchor="r")


def L_daily(c, x, y, w, h, D, col):
    """Three layout families (A classic, B schedule-left, C top-bar + 3 columns)."""
    lay = getattr(T, "S", {}).get("daily", "A")
    g = 14
    oh = max(70, min(92, 0.13 * h))
    bh = max(95, min(150, 0.22 * h))
    th, win_h = 80, 52
    if lay == "A":
        lw = w * 0.56
        top = y + h
        _d_one(c, x, top - oh, lw, oh, D, col)
        yy = top - oh - g
        hw = (lw - g) / 2
        _d_checks(c, x, yy - bh, hw, bh, D["pair"][0])
        _d_checks(c, x + hw + g, yy - bh, hw, bh, D["pair"][1])
        yy -= bh + g
        _d_trackers(c, x, yy - th, lw, th, D["trackers"])
        yy -= th + g
        _d_big(c, x, y + win_h + g, lw, yy - y - win_h - g, D["big"])
        _d_win(c, x, y, lw, win_h, D, col)
        _d_sched(c, x + lw + 18, y, w - lw - 18, h, D, col)
    elif lay == "B":
        sw = w * 0.34
        _d_sched(c, x, y, sw, h, D, col)
        rx, rw = x + sw + g, w - sw - g
        top = y + h
        _d_one(c, rx, top - oh, rw, oh, D, col, strip=True)
        yy = top - oh - g
        _d_trackers(c, rx, yy - th, rw, th, D["trackers"])
        yy -= th + g
        hw = (rw - g) / 2
        _d_checks(c, rx, yy - bh, hw, bh, D["pair"][0])
        _d_checks(c, rx + hw + g, yy - bh, hw, bh, D["pair"][1])
        yy -= bh + g
        bw = rw * 0.62
        _d_big(c, rx, y, bw, yy - y, D["big"])
        _d_win(c, rx + bw + g, y, rw - bw - g, yy - y, D, col)
    else:  # C
        top = y + h
        ow = w * 0.5
        _d_one(c, x, top - oh, ow, oh, D, col, strip=True)
        _d_trackers(c, x + ow + g, top - oh, w - ow - g, oh, D["trackers"])
        ch = h - oh - g
        c1 = w * 0.29
        c3 = w * 0.33
        c2 = w - c1 - c3 - 2 * g
        hh = (ch - g) / 2
        _d_checks(c, x, y + hh + g, c1, hh, D["pair"][0])
        _d_checks(c, x, y, c1, hh, D["pair"][1])
        x2 = x + c1 + g
        _d_big(c, x2, y + win_h + g, c2, ch - win_h - g, D["big"])
        _d_win(c, x2, y, c2, win_h, D, col)
        _d_sched(c, x2 + c2 + g, y, c3, ch, D, col)


def _w_daybox(c, bx, by, bw, bh, i, W, col, days, year, compact=False):
    card(c, bx, by, bw, bh)
    txt(c, bx + 12, by + bh - 22, tcase(DAYS[i][:3] if compact else DAYS[i]), size=13, font=T.HEAD)
    if days:
        dd = days[i]
        txt(c, bx + bw - 12, by + bh - 21, f"{MON3[dd.month - 1]} {dd.day}" if not compact else str(dd.day),
            size=10, font=T.BODYB, color=readable(col), anchor="r")
        if dd.year == year:
            link(c, f"d{dd.isoformat()}", bx, by + bh - 30, bw, 30)
    c.setStrokeColor(T.line)
    c.line(bx + 12, by + bh - 30, bx + bw - 12, by + bh - 30)
    if not compact:
        label(c, bx + 12, by + bh - 46, W["day"], color=col, size=7.5)
        c.line(bx + 16 + width(W["day"].upper(), T.BODYB, 7.5, 1.3), by + bh - 50, bx + bw - 12, by + bh - 50)
        n = max(1, int((bh - 90) / 22))
        check_lines(c, bx + 12, by + bh - 54, bw - 24, n, gap=22)
        label(c, bx + 12, by + 12, W.get("foot", "energy"), size=7)
        circles(c, bx + bw - 60, by + 15, 5, r=4, gap=11)
    else:
        c.setFillColor(col)
        c.setFillAlpha(.18)
        c.rect(bx + 1, by + bh - 70, bw - 2, 34, stroke=0, fill=1)
        c.setFillAlpha(1)
        label(c, bx + 10, by + bh - 48, W["day"], color=T.ink, size=7)
        n = max(1, int((bh - 100) / 22))
        check_lines(c, bx + 10, by + bh - 74, bw - 20, n, gap=22)


def _w_focus(c, bx, by, bw, bh, W, col, side=False):
    card(c, bx, by, bw, bh, fill=T.faint, stroke=T.faint)
    a, b = W["box"]
    if side:  # two boxes side by side
        hw = bw / 2
        label(c, bx + 14, by + bh - 22, a, color=col)
        hlines(c, bx + 14, by + 6, hw - 28, bh - 30, gap=22, color=T.line_dk)
        label(c, bx + hw + 14, by + bh - 22, b, color=col)
        hlines(c, bx + hw + 14, by + 6, hw - 28, bh - 30, gap=22, color=T.line_dk)
    else:
        label(c, bx + 12, by + bh - 22, a, color=col)
        hlines(c, bx + 12, by + bh / 2 + 10, bw - 24, bh / 2 - 40, gap=22, color=T.line_dk)
        label(c, bx + 12, by + bh / 2 - 6, b, color=col)
        hlines(c, bx + 12, by + 6, bw - 24, bh / 2 - 22, gap=22, color=T.line_dk)


def L_weekly(c, x, y, w, h, W, col, days=None, year=None):
    lay = getattr(T, "S", {}).get("weekly", "grid")
    g = 12
    if lay == "grid":
        bw = (w - 3 * g) / 4
        bh = (h - g) / 2
        for i in range(8):
            cx, ry = i % 4, i // 4
            bx = x + cx * (bw + g)
            by = y + h - (ry + 1) * bh - ry * g
            if i < 7:
                _w_daybox(c, bx, by, bw, bh, i, W, col, days, year)
            else:
                _w_focus(c, bx, by, bw, bh, W, col)
    elif lay == "rows":
        lw = w * 0.72
        rh = (h - 6 * 8) / 7
        for i in range(7):
            ry = y + h - (i + 1) * rh - i * 8
            card(c, x, ry, lw, rh)
            c.saveState()
            p = c.beginPath()
            p.roundRect(x, ry, lw, rh, T.radius) if T.radius else p.rect(x, ry, lw, rh)
            c.clipPath(p, stroke=0, fill=0)
            c.setFillColor(col)
            c.setFillAlpha(.22 if i < 5 else .12)
            c.rect(x, ry, 104, rh, stroke=0, fill=1)
            c.restoreState()
            txt(c, x + 14, ry + rh - 26, tcase(DAYS[i][:3]), size=16, font=T.HEAD)
            if days:
                dd = days[i]
                txt(c, x + 14, ry + 12, f"{MON3[dd.month - 1]} {dd.day}", size=9.5, font=T.BODYB, color=T.soft)
                if dd.year == year:
                    link(c, f"d{dd.isoformat()}", x, ry, 104, rh)
            # two columns of checkboxes
            cw2 = (lw - 104 - 42) / 2
            nrow = max(1, int((rh - 10) / 22))
            for k in range(2):
                check_lines(c, x + 118 + k * (cw2 + 14), ry + rh - 4, cw2, nrow, gap=(rh - 8) / nrow)
        rx = x + lw + g + 4
        rw = w - lw - g - 4
        fh = (h - g) * 0.55
        card(c, rx, y + h - fh, rw, fh)
        label(c, rx + 14, y + h - 24, W["box"][0], color=col)
        check_lines(c, rx + 14, y + h - 30, rw - 28, int((fh - 40) / 24), gap=24)
        card(c, rx, y, rw, h - fh - g, fill=T.faint, stroke=T.faint)
        label(c, rx + 14, y + h - fh - g - 24, W["box"][1], color=col)
        hlines(c, rx + 14, y + 6, rw - 28, h - fh - g - 34, gap=22, color=T.line_dk)
    else:  # columns
        fh = 120
        cwid = (w - 6 * 8) / 7
        ch = h - fh - g
        for i in range(7):
            _w_daybox(c, x + i * (cwid + 8), y + fh + g, cwid, ch, i, W, col, days, year, compact=True)
        _w_focus(c, x, y, w, fh, W, col, side=True)


# ---------------------------------------------------------------- covers

def draw_cover_art(c, W, H, style):
    A = T.accents
    c.saveState()
    if style == "circles":
        for (cx, cy, r, i) in [(.82, .78, 190, 0), (.93, .35, 120, 1), (.7, .18, 80, 2), (.12, .9, 60, 3)]:
            c.setFillColor(A[i]); c.setFillAlpha(.45); c.circle(W * cx, H * cy, r, stroke=0, fill=1)
    elif style == "arches":
        cx, base = W * .78, 0
        for k, r in enumerate([330, 270, 210, 150, 90]):
            c.setFillColor(A[k % len(A)]); c.setFillAlpha(.9)
            c.circle(cx, base, r, stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(T.bg); c.circle(cx, base, 40, stroke=0, fill=1)
        c.setFillColor(A[4 % len(A)]); c.circle(W * .9, H * .8, 46, stroke=0, fill=1)
    elif style == "stripes":
        sw = 46
        for k in range(6):
            c.setFillColor(A[k % len(A)])
            c.rect(W * .62 + k * sw, 0, sw, H, stroke=0, fill=1)
    elif style == "frame":
        c.setStrokeColor(T.ink); c.setLineWidth(1.2)
        c.rect(30, 30, W - 60, H - 60, stroke=1, fill=0)
        c.setLineWidth(.5); c.rect(38, 38, W - 76, H - 76, stroke=1, fill=0)
        c.setFillColor(A[0]); c.rect(W * .66, 38, W * .34 - 38, H - 76, stroke=0, fill=1)
    elif style == "waves":
        for k in range(5):
            c.setFillColor(A[k % len(A)]); c.setFillAlpha(.75)
            p = c.beginPath()
            base = H * (.42 - k * .085)
            p.moveTo(0, 0); p.lineTo(0, base)
            seg = W / 3
            for s in range(3):
                x0 = s * seg
                p.curveTo(x0 + seg * .3, base + 40 - k * 6, x0 + seg * .7, base - 40 + k * 6, x0 + seg, base)
            p.lineTo(W, 0); p.close()
            c.drawPath(p, stroke=0, fill=1)
    elif style == "blocks":
        c.setFillColor(A[0]); c.rect(W * .6, H * .5, W * .2, H * .5, stroke=0, fill=1)
        c.setFillColor(A[1]); c.circle(W * .9, H * .75, W * .1, stroke=0, fill=1)
        c.setFillColor(A[2]); c.rect(W * .8, 0, W * .2, H * .5, stroke=0, fill=1)
        c.setFillColor(A[3]); c.wedge(W * .5, -W * .1, W * .7, W * .3, 0, 180, stroke=0, fill=1)
        c.setFillColor(A[4 % len(A)]); c.circle(W * .7, H * .25, 50, stroke=0, fill=1)
    elif style == "botanical":
        import math
        for (bx, by, ang, sc, i) in [(.84, .05, 100, 1.2, 0), (.94, .2, 125, .9, 1), (.74, .1, 75, .8, 2),
                                     (.88, .62, 160, .7, 3), (.95, .9, 200, .6, 0)]:
            c.saveState(); c.translate(W * bx, H * by); c.rotate(ang)
            c.setStrokeColor(A[i]); c.setFillColor(A[i]); c.setLineWidth(2.2)
            L = 320 * sc
            c.line(0, 0, L, 0)
            for j in range(1, 7):
                t = j / 7 * L
                for sgn in (1, -1):
                    p = c.beginPath(); p.moveTo(t, 0)
                    p.curveTo(t + 18 * sc, sgn * 28 * sc, t + 50 * sc, sgn * 30 * sc, t + 56 * sc, sgn * 10 * sc)
                    p.curveTo(t + 40 * sc, sgn * 4 * sc, t + 20 * sc, 0, t, 0)
                    c.setFillAlpha(.85); c.drawPath(p, stroke=0, fill=1)
            c.restoreState()
    elif style == "stars":
        import random
        rnd = random.Random(7)
        c.setFillColor(T.ink)
        for _ in range(140):
            c.setFillAlpha(rnd.uniform(.2, .9))
            c.circle(rnd.uniform(W * .45, W), rnd.uniform(0, H), rnd.uniform(.6, 2.2), stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(A[2]); c.circle(W * .8, H * .68, 110, stroke=0, fill=1)
        c.setFillColor(T.bg); c.circle(W * .8 + 45, H * .68 + 30, 100, stroke=0, fill=1)
    elif style == "sunrays":
        import math
        cx, cy = W * .78, -40
        for k in range(14):
            a0, a1 = k * 180 / 14, (k + .5) * 180 / 14
            c.setFillColor(A[k % len(A)])
            p = c.beginPath(); p.moveTo(cx, cy)
            R = 900
            p.lineTo(cx + R * math.cos(math.radians(a0)), cy + R * math.sin(math.radians(a0)))
            p.lineTo(cx + R * math.cos(math.radians(a1)), cy + R * math.sin(math.radians(a1)))
            p.close(); c.drawPath(p, stroke=0, fill=1)
        c.setFillColor(A[0]); c.circle(cx, cy, 150, stroke=0, fill=1)
    elif style == "confetti":
        import random
        rnd = random.Random(3)
        for _ in range(60):
            c.setFillColor(A[rnd.randrange(len(A))])
            x0, y0 = rnd.uniform(W * .45, W - 20), rnd.uniform(20, H - 20)
            if rnd.random() < .5:
                c.circle(x0, y0, rnd.uniform(5, 16), stroke=0, fill=1)
            else:
                c.saveState(); c.translate(x0, y0); c.rotate(rnd.uniform(0, 90))
                c.roundRect(-10, -4, 20, 8, 3, stroke=0, fill=1); c.restoreState()
    elif style == "checker":
        s = 60
        for i in range(int(W * .4 / s) + 2):
            for j in range(int(H / s) + 1):
                if (i + j) % 2 == 0:
                    c.setFillColor(A[(i // 2 + j) % 2])
                    c.rect(W * .62 + i * s, j * s, s, s, stroke=0, fill=1)
    c.restoreState()


STYLES = [
    dict(nav="right", header="underline", daily="A", weekly="grid", cover="left", side="right"),
    dict(nav="left", header="band", daily="B", weekly="rows", cover="center", side="left"),
    dict(nav="right", header="dot", daily="C", weekly="columns", cover="bottom", side="right"),
]


# ---------------------------------------------------------------- planner builder

class Planner:
    def __init__(self, path, theme, niche, year, size=(1180, 840), style=None):
        use_theme(theme)
        T.nolinks = False
        T.S = style or STYLES[0]
        self.S = T.S
        self.th, self.N, self.year = theme, niche, year
        self.c = canvas.Canvas(path, pagesize=size, pageCompression=1)
        self.c.setTitle(f"{year} {niche['title']}")
        self.c.setAuthor(theme.get("brand", "Planner"))
        self.W, self.H = size
        if self.S["nav"] == "left":
            self.L, self.R = 56 + 30, self.W - 34
        else:
            self.L, self.R = 36, self.W - 56 - 26
        self.B, self.T = 26, self.H - 50 - 22
        self._tend = self.L
        self.wk1 = dt.date(year, 1, 1) - dt.timedelta(days=dt.date(year, 1, 1).weekday())
        self.nweeks = self.week_no(dt.date(year, 12, 31))
        self.cal = calendar.Calendar(0)
        self.idx = {}
        extras = niche["extras"]
        self.nav_items = [("HOME", "home"), ("YEAR", "year")] + \
                         [(e["nav"], f"x{i}_1") for i, e in enumerate(extras) if e.get("nav")][:6] + \
                         [("NOTES", "notes_1")]

    def week_no(self, d):
        return (d - self.wk1).days // 7 + 1

    @property
    def cw(self):
        return self.R - self.L

    def page(self, key=None, outline=None, level=0, month=None):
        c = self.c
        c.setFillColor(T.bg)
        c.rect(0, 0, self.W, self.H, stroke=0, fill=1)
        if key:
            self.idx[key] = c.getPageNumber() - 1
            c.bookmarkPage(key, fit="Fit")
            if outline:
                c.addOutlineEntry(outline, key, level=level, closed=True)
        self.nav(month)

    def end(self):
        self.c.showPage()

    def nav(self, active):
        c, W, H = self.c, self.W, self.H
        left = self.S["nav"] == "left"
        tx = 0 if left else W - 56          # tab column x
        bx0 = 56 if left else 0             # top bar x
        c.setFillColor(T.paper)
        c.rect(bx0, H - 50, W - 56, 50, stroke=0, fill=1)
        c.setStrokeColor(T.line)
        c.setLineWidth(0.8)
        c.line(bx0, H - 50, bx0 + W - 56, H - 50)
        x = bx0 + 26
        for s_, dest in self.nav_items:
            w = width(s_, T.BODYB, 9, 1.2) + 20
            txt(c, x + 10, H - 30, s_, size=9, font=T.BODYB, color=T.soft, space=1.2)
            link(c, dest, x, H - 50, w, 50)
            x += w
        txt(c, bx0 + W - 56 - 22, H - 31, f"{self.year}", size=12, font=T.HEAD, color=T.ink, anchor="r", space=1.5)
        tab_h = (H - 50) / 12
        for i in range(12):
            y = H - 50 - (i + 1) * tab_h
            col = T.MCOL[i]
            if active == i + 1:
                c.setFillColor(col)
                c.rect(tx, y, 56, tab_h, stroke=0, fill=1)
                tcol = T.on_accent
            else:
                c.setFillColor(T.paper)
                c.rect(tx, y, 56, tab_h, stroke=0, fill=1)
                c.setFillColor(col)
                c.rect(tx + (51 if left else 0), y, 5, tab_h, stroke=0, fill=1)
                tcol = T.soft
            c.setStrokeColor(T.line)
            c.line(tx, y, tx + 56, y)
            txt(c, tx + 28, y + tab_h / 2 - 4, MON3[i].upper(), size=10, font=T.BODYB, color=tcol, anchor="c", space=1)
            link(c, f"m{i + 1}", tx, y, 56, tab_h)
        c.setFillColor(T.paper)
        c.rect(tx, H - 50, 56, 50, stroke=0, fill=1)
        c.setStrokeColor(T.line)
        c.line(56 if left else W - 56, 0, 56 if left else W - 56, H)
        hx, hy = tx + 28, H - 27
        c.setStrokeColor(T.soft)
        c.setLineWidth(1.2)
        p = c.beginPath()
        p.moveTo(hx - 8, hy - 1); p.lineTo(hx, hy + 7); p.lineTo(hx + 8, hy - 1)
        c.drawPath(p, stroke=1, fill=0)
        c.rect(hx - 6, hy - 9, 12, 9, stroke=1, fill=0)
        link(c, "home", tx, H - 50, 56, 50)

    def header(self, s, sub=None, col=None, size=30, maxw=None):
        c = self.c
        s = tcase(s)
        col = col if col is not None else T.MCOL[0]
        maxw = maxw or self.cw * 0.6
        st = self.S["header"]
        tx, ty = self.L, self.T - 30
        if st == "band":
            c.setFillColor(col)
            c.setFillAlpha(.22)
            if T.radius:
                c.roundRect(self.L, self.T - 48, self.cw, 54, T.radius, stroke=0, fill=1)
            else:
                c.rect(self.L, self.T - 48, self.cw, 54, stroke=0, fill=1)
            c.setFillAlpha(1)
            tx, ty = self.L + 18, self.T - 30
            size -= 2
        elif st == "dot":
            c.setFillColor(col)
            c.circle(self.L + 8, self.T - 20, 8, stroke=0, fill=1)
            tx = self.L + 28
            c.setStrokeColor(T.line_dk)
            c.setLineWidth(0.8)
            c.line(self.L, self.T - 46, self.R, self.T - 46)
        tw = width(s, T.HEAD, size)
        fit_text(c, tx, ty, s, maxw, size, T.HEAD)
        if st == "underline":
            c.setFillColor(col)
            c.roundRect(self.L, self.T - 42, min(tw, 120), 5, 2.5 if T.radius else 0, stroke=0, fill=1)
        if sub:
            txt(c, self.R - (18 if st == "band" else 0), self.T - 27, sub, size=12, font=T.BODYI, color=T.soft,
                anchor="r")
        self._tend = tx + min(tw, maxw) + 24
        return self.T - 62

    def title(self, s, sub=None, col=None):
        return self.header(s, sub, col)

    def title_end(self, s):
        return self._tend

    # ---- pages
    def cover(self):
        c, W, H, N = self.c, self.W, self.H, self.N
        c.setFillColor(T.bg)
        c.rect(0, 0, W, H, stroke=0, fill=1)
        c.bookmarkPage("cover", fit="Fit")
        self.idx["cover"] = 0
        c.addOutlineEntry("Cover", "cover", 0)
        draw_cover_art(c, W, H, T.cover)
        sub_font = T.HEADI if T.italic_sub else T.HEAD
        lay = self.S["cover"]
        if T.cover in ("sunrays", "waves") and lay != "center":
            # solid panel so the title never sits on busy artwork
            tw = min(W * .55, max(width(str(self.year), T.HEAD, 190 if lay == "bottom" else 150),
                                  width(tcase(N["title"]), sub_font, 50 if lay == "bottom" else 42),
                                  width(N["tagline"].upper(), T.BODYB, 10.5, 1.3), width(N["quote"], T.BODYI, 13)))
            c.setFillColor(T.paper)
            c.roundRect(40, 32, tw + 100, H - 64, 18 if T.radius else 0, stroke=0, fill=1)
        if lay == "center":
            pw, ph = 560, 400
            px, py = (W - pw) / 2, (H - ph) / 2
            c.setFillColor(T.paper)
            c.setFillAlpha(.94)
            if T.radius:
                c.roundRect(px, py, pw, ph, 18, stroke=0, fill=1)
            else:
                c.rect(px, py, pw, ph, stroke=0, fill=1)
            c.setFillAlpha(1)
            c.setStrokeColor(T.line_dk)
            c.setLineWidth(.8)
            c.rect(px + 14, py + 14, pw - 28, ph - 28, stroke=1, fill=0)
            txt(c, W / 2, py + ph - 70, N["tagline"].split(" \u00b7 ")[0].upper(), size=10, font=T.BODYB,
                color=T.soft, anchor="c", space=2)
            txt(c, W / 2, py + 170, str(self.year), size=120, font=T.HEAD, color=T.ink, anchor="c")
            fit_text(c, W / 2, py + 118, tcase(N["title"]), pw - 80, 38, sub_font, T.ink, anchor="c")
            c.setFillColor(T.accents[0])
            c.rect(W / 2 - 30, py + 100, 60, 3, stroke=0, fill=1)
            pill(c, W / 2 - 75, py + 40, 150, 38, "Start here", T.ink, color=T.bg, size=13, dest="home")
        elif lay == "bottom":
            label(c, 70, H - 80, N["tagline"], color=T.soft, size=10.5)
            c.setStrokeColor(T.ink)
            c.setLineWidth(1.2)
            c.line(70, H - 96, W * .5, H - 96)
            fit_text(c, 66, 250, tcase(N["title"]), W * .55, 50, sub_font, T.ink)
            txt(c, 58, 70, str(self.year), size=190, font=T.HEAD, color=T.ink)
            pill(c, 72, H - 160, 150, 38, "Start here", T.ink, color=T.bg, size=13, dest="home")
            txt(c, 72, H - 190, N["quote"], size=12, font=T.BODYI, color=T.soft)
        else:
            txt(c, 86, H * .56, str(self.year), size=150, font=T.HEAD, color=T.ink)
            fit_text(c, 92, H * .56 - 58, tcase(N["title"]), W * .5, 42, sub_font, T.ink)
            label(c, 94, H * .56 - 94, N["tagline"], color=T.soft, size=10.5)
            pill(c, 92, H * .2, 150, 40, "Start here", T.ink, color=T.bg, size=13, dest="home")
            txt(c, 92, 58, N["quote"], size=13, font=T.BODYI, color=T.soft)
        self.end()

    def home(self):
        c = self.c
        self.page("home", "Home")
        y = self.title(self.N.get("hello", "Hello, you."), "Tap anything to jump there", T.MCOL[2])
        g = 14
        lw = self.cw * 0.42
        card(c, self.L, self.B, lw, y - self.B)
        label(c, self.L + 18, y - 26, f"Months of {self.year}", color=T.MCOL[2])
        bw = (lw - 56) / 3
        bh = (y - self.B - 90) / 4
        for i in range(12):
            cx, ry = i % 3, i // 3
            bx = self.L + 18 + cx * (bw + 10)
            by = y - 44 - (ry + 1) * bh - ry * 10
            c.setFillColor(T.MCOL[i]); c.setFillAlpha(.35)
            if T.radius:
                c.roundRect(bx, by, bw, bh, 10, stroke=0, fill=1)
            else:
                c.rect(bx, by, bw, bh, stroke=0, fill=1)
            c.setFillAlpha(1)
            fit_text(c, bx + 12, by + bh - 28, tcase(MONTHS[i]), bw - 20, 16, T.HEAD)
            link(c, f"m{i + 1}", bx, by, bw, bh)
        rx = self.L + lw + g
        rw = self.R - rx
        tools = [("Year at a glance", "every date, one tap away", "year")]
        for i, e in enumerate(self.N["extras"]):
            tools.append((e["title"], e.get("sub", ""), f"x{i}_1"))
        tools.append(("Notes", "dot grid pages", "notes_1"))
        tools = tools[:10]
        rows = (len(tools) + 1) // 2
        tw = (rw - g) / 2
        th = (y - self.B - (rows - 1) * g) / rows
        for i, (s, sub, dest) in enumerate(tools):
            cx, ry = i % 2, i // 2
            bx = rx + cx * (tw + g)
            by = y - (ry + 1) * th - ry * g
            card(c, bx, by, tw, th)
            c.setFillColor(T.accents[i % len(T.accents)])
            c.circle(bx + 28, by + th / 2, 11, stroke=0, fill=1)
            fit_text(c, bx + 50, by + th / 2 + 2, tcase(s), tw - 62, 16, T.HEAD)
            fit_text(c, bx + 50, by + th / 2 - 15, sub, tw - 62, 9.5, T.BODYI, T.soft)
            link(c, dest, bx, by, tw, th)
        self.end()

    def howto(self):
        c = self.c
        self.page("howto", "How to use")
        y = self.title("How to use this planner", "There's no wrong way", T.MCOL[3])
        tips = [("Tap to travel", f"Month tabs on the {self.S['nav']}, sections on top. Tap any date to open that day."),
                ("Start small", self.N["tip"]),
                ("Make it yours", "Duplicate pages, add stickers, highlight. Open as a new notebook in your app."),
                ("Skip freely", "Missed a week? Don't backfill. Turn to today and keep going."),
                ("Review monthly", "Each month has its own tracker pages. Look back, adjust, carry on."),
                ("Celebrate", "Write one win every day. Small wins add up.")]
        g = 14
        bw = (self.cw - g) / 2
        bh = (y - self.B - 2 * g) / 3
        for i, (hd, body) in enumerate(tips):
            cx, ry = i % 2, i // 2
            bx = self.L + cx * (bw + g)
            by = y - (ry + 1) * bh - ry * g
            card(c, bx, by, bw, bh)
            txt(c, bx + 20, by + bh - 40, f"{i + 1:02d}", size=26, font=T.HEAD, color=T.accents[i % len(T.accents)])
            txt(c, bx + 70, by + bh - 36, tcase(hd), size=16, font=T.HEAD)
            words, line, ly = body.split(), "", by + bh - 58
            for wd in words:
                t = (line + " " + wd).strip()
                if width(t, T.BODY, 11.5) > bw - 90:
                    txt(c, bx + 70, ly, line, size=11.5, color=T.soft); ly -= 15; line = wd
                else:
                    line = t
            txt(c, bx + 70, ly, line, size=11.5, color=T.soft)
        self.end()

    def year_page(self):
        c = self.c
        self.page("year", "Year at a glance")
        y = self.title(f"{self.year} at a glance", "Tap a month or any date", T.MCOL[0])
        g = 14
        bw = (self.cw - 3 * g) / 4
        bh = (y - self.B - 2 * g) / 3
        for m in range(1, 13):
            cx, ry = (m - 1) % 4, (m - 1) // 4
            bx = self.L + cx * (bw + g)
            by = y - (ry + 1) * bh - ry * g
            card(c, bx, by, bw, bh)
            x0, y0, w0, h0 = bx + 14, by + 8, bw - 28, bh - 20
            txt(c, x0, y0 + h0 - 16, tcase(MONTHS[m - 1]), size=15, font=T.HEAD)
            c.setFillColor(T.MCOL[m - 1]); c.rect(x0, y0 + h0 - 24, 26, 3, stroke=0, fill=1)
            link(c, f"m{m}", x0, y0 + h0 - 26, w0, 26)
            cw = w0 / 7
            for i in range(7):
                txt(c, x0 + i * cw + cw / 2, y0 + h0 - 40, DAY1[i], size=8, font=T.BODYB, color=T.soft, anchor="c")
            rh = (h0 - 50) / 6
            for r, wk in enumerate(self.cal.monthdatescalendar(self.year, m)):
                for i, dd in enumerate(wk):
                    if dd.month != m:
                        continue
                    cx2 = x0 + i * cw + cw / 2
                    cy2 = y0 + h0 - 56 - r * rh
                    txt(c, cx2, cy2, str(dd.day), size=9.5, color=T.ink if i < 5 else T.soft, anchor="c")
                    link(c, f"d{dd.isoformat()}", cx2 - cw / 2, cy2 - 4, cw, rh)
        self.end()

    def spec_pages(self, spec, keybase, month=None, outline_level=0):
        """Render a page spec (possibly multi-page) with prev/next pills."""
        n = spec.get("count", 1)
        col = T.MCOL[(month or (spec.get("color", 2) + 1)) - 1]
        for i in range(1, n + 1):
            key = f"{keybase}_{i}"
            title = spec["title"] if month is None else f"{MONTHS[month - 1]} {spec['mtitle']}"
            self.page(key, (title if i == 1 else None), level=outline_level, month=month)
            sub = spec.get("sub", "")
            if n > 1:
                sub = f"{sub}  \u00b7  {i}/{n}" if sub else f"{i}/{n}"
            y = self.title(title, sub, col)
            nx = self.title_end(title)
            if n > 1:
                if i > 1:
                    pill(self.c, nx, self.T - 36, 34, 24, "", T.faint, dest=f"{keybase}_{i - 1}", arrow_dir=-1)
                if i < n:
                    pill(self.c, nx + 40, self.T - 36, 34, 24, "", T.faint, dest=f"{keybase}_{i + 1}", arrow_dir=1)
            render_kind(self.c, spec["kind"], self.L, self.B, self.cw, y - self.B, spec.get("p"), month, self.year)
            self.end()

    def month_page(self, m):
        c = self.c
        col = T.MCOL[m - 1]
        self.page(f"m{m}", MONTHS[m - 1], month=m)
        y = self.title(MONTHS[m - 1], str(self.year), col)
        px = self.title_end(MONTHS[m - 1])
        for j, mp in enumerate(self.N["monthly"]):
            lab = mp["pill"]
            pw = width(lab, T.BODYB, 10) + 26
            pill(c, px, self.T - 36, pw, 24, lab, T.faint, size=10, dest=f"mx{j}_{m}_1")
            px += pw + 8
        g = 14
        side_w = 230
        gw = self.cw - side_w - g
        side_left = self.S["side"] == "left"
        cl = self.L + (side_w + g if side_left else 0)
        card(c, cl, self.B, gw, y - self.B)
        wk_w = 30
        cw = (gw - wk_w - 16) / 7
        gx = cl + wk_w + 8
        for i in range(7):
            txt(c, gx + i * cw + cw / 2, y - 20, DAYS[i][:3].upper(), size=9, font=T.BODYB, color=T.soft,
                anchor="c", space=1.2)
        weeks = self.cal.monthdatescalendar(self.year, m)
        rh = (y - self.B - 36) / len(weeks)
        for r, wk in enumerate(weeks):
            ry = y - 30 - (r + 1) * rh
            wn = self.week_no(wk[0])
            c.setFillColor(T.faint)
            c.roundRect(cl + 6, ry + 4, wk_w - 4, rh - 8, 6 if T.radius else 0, stroke=0, fill=1)
            txt(c, cl + 4 + wk_w / 2, ry + rh / 2 - 3, f"W{wn}", size=8, font=T.BODYB, color=T.soft, anchor="c")
            if 1 <= wn <= self.nweeks:
                link(c, f"w{wn}", cl + 6, ry + 4, wk_w - 4, rh - 8)
            for i, dd in enumerate(wk):
                cx = gx + i * cw
                c.setStrokeColor(T.line); c.setLineWidth(0.6)
                if dd.month == m:
                    c.rect(cx, ry, cw, rh, stroke=1, fill=0)
                    txt(c, cx + 8, ry + rh - 16, str(dd.day), size=12, font=T.BODYB, color=T.ink if i < 5 else T.soft)
                    link(c, f"d{dd.isoformat()}", cx, ry, cw, rh)
                else:
                    c.setFillColor(T.bg)
                    c.rect(cx, ry, cw, rh, stroke=1, fill=1)
        sx = self.L if side_left else self.L + gw + g
        blocks = self.N["month_side"]
        by = y
        avail = y - self.B - g * (len(blocks) - 1)
        for k, s in enumerate(blocks):
            bh = avail / len(blocks)
            card(c, sx, by - bh, side_w, bh)
            label(c, sx + 14, by - 22, s, color=col if k % 2 == 0 else T.soft)
            hlines(c, sx + 14, by - bh + 4, side_w - 28, bh - 30, gap=22)
            by -= bh + g
        self.end()

    def week_page(self, wn):
        c = self.c
        start = self.wk1 + dt.timedelta(days=7 * (wn - 1))
        days = [start + dt.timedelta(days=i) for i in range(7)]
        thu = days[3]
        m = thu.month if thu.year == self.year else (1 if thu.year < self.year else 12)
        col = T.MCOL[m - 1]
        self.page(f"w{wn}", f"Week {wn}", level=1, month=m)
        end = days[-1]
        y = self.title(f"Week {wn}", f"{MON3[start.month - 1]} {start.day} \u2013 {MON3[end.month - 1]} {end.day}", col)
        nx = self.title_end(f"Week {wn}")
        if wn > 1:
            pill(c, nx, self.T - 36, 34, 24, "", T.faint, dest=f"w{wn - 1}", arrow_dir=-1)
        if wn < self.nweeks:
            pill(c, nx + 40, self.T - 36, 34, 24, "", T.faint, dest=f"w{wn + 1}", arrow_dir=1)
        L_weekly(c, self.L, self.B, self.cw, y - self.B, self.N["weekly"], col, days, self.year)
        self.end()

    def day_page(self, day):
        c = self.c
        m = day.month
        col = T.MCOL[m - 1]
        self.page(f"d{day.isoformat()}", month=m)
        head = f"{DAYS[day.weekday()]}, {MONTHS[m - 1]} {day.day}"
        self.header(head, None, col, size=28, maxw=self.cw * 0.55)
        wn = self.week_no(day)
        rx = self.R - (12 if self.S["header"] == "band" else 0)
        pd, nd = day - dt.timedelta(days=1), day + dt.timedelta(days=1)
        if nd.year == self.year:
            pill(c, rx - 34, self.T - 36, 34, 24, "", T.faint, dest=f"d{nd.isoformat()}", arrow_dir=1)
        if pd.year == self.year:
            pill(c, rx - 74, self.T - 36, 34, 24, "", T.faint, dest=f"d{pd.isoformat()}", arrow_dir=-1)
        pill(c, rx - 154, self.T - 36, 72, 24, f"Week {wn}", T.faint, size=10, dest=f"w{wn}")
        pill(c, rx - 234, self.T - 36, 72, 24, MON3[m - 1], T.faint, size=10, dest=f"m{m}")
        L_daily(c, self.L, self.B, self.cw, self.T - 62 - self.B, self.N["daily"], col)
        self.end()

    def build(self):
        self.cover()
        self.home()
        self.howto()
        self.year_page()
        for i, e in enumerate(self.N["extras"]):
            self.spec_pages(e, f"x{i}")
        done = set()
        for m in range(1, 13):
            self.month_page(m)
            for j, mp in enumerate(self.N["monthly"]):
                self.spec_pages(mp, f"mx{j}_{m}", month=m, outline_level=1)
            for day in (dt.date(self.year, m, d) for d in range(1, calendar.monthrange(self.year, m)[1] + 1)):
                wn = self.week_no(day)
                if wn not in done:
                    self.week_page(wn)
                    done.add(wn)
                self.day_page(day)
        self.spec_pages({"title": "Notes", "sub": "Dot grid", "kind": "notes", "count": 10, "color": 0}, "notes")
        self.c.save()
        return self.c.getPageNumber() - 1


# ---------------------------------------------------------------- printables

def build_printables(path, theme, niche, size, style=None):
    use_theme(theme)
    T.nolinks = True
    T.S = style or STYLES[0]
    c = canvas.Canvas(path, pagesize=size, pageCompression=1)
    c.setTitle(f"{niche['title']} printables")
    W, H = size
    m = 34
    L, R, B, Tp = m, W - m, m, H - m
    pages = [("Daily", "daily", None), ("Weekly", "weekly", None)]
    for e in niche["extras"]:
        pages.append((e["title"], e["kind"], e.get("p")))
    for mp in niche["monthly"]:
        pages.append((mp["title"], mp["kind"], mp.get("p")))
    pages.append(("Notes", "notes", None))
    for title, kind, p in pages:
        c.setFillColor(HexColor("#FFFFFF") if not T.dark else T.bg)
        c.rect(0, 0, W, H, stroke=0, fill=1)
        c.bookmarkPage(title)
        c.addOutlineEntry(title, title, 0)
        fit_text(c, L, Tp - 24, tcase(title), (R - L) * .6, 24, T.HEAD)
        c.setFillColor(T.accents[0])
        c.rect(L, Tp - 34, 90, 4, stroke=0, fill=1)
        txt(c, R, Tp - 22, "Date: ______________", size=10, font=T.BODYI, color=T.soft, anchor="r")
        y = Tp - 48
        if kind == "daily":
            L_daily(c, L, B, R - L, y - B, niche["daily"], T.accents[0])
        elif kind == "weekly":
            L_weekly(c, L, B, R - L, y - B, niche["weekly"], T.accents[0])
        else:
            q = dict(p or {})
            if kind == "tracker":
                q.setdefault("ncols", 31)
            render_kind(c, kind, L, B, R - L, y - B, q, None, 2027)
        c.showPage()
    c.save()
    return len(pages)

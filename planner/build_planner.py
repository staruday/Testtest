"""Generate the 2027 Focus Planner (ADHD-friendly).

Outputs (in planner/output/):
  - Focus_Planner_2027_Digital.pdf   hyperlinked landscape planner for GoodNotes / Notability
  - Focus_Planner_Printables_A4.pdf  undated printable inserts, A4
  - Focus_Planner_Printables_Letter.pdf  undated printable inserts, US Letter

Run:  python3 planner/build_planner.py
"""
import calendar
import datetime as dt
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

YEAR = 2027
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")

# ---------- fonts ----------
FONT_DIR = "/usr/share/fonts/truetype/crosextra"
pdfmetrics.registerFont(TTFont("Body", f"{FONT_DIR}/Carlito-Regular.ttf"))
pdfmetrics.registerFont(TTFont("BodyB", f"{FONT_DIR}/Carlito-Bold.ttf"))
pdfmetrics.registerFont(TTFont("BodyI", f"{FONT_DIR}/Carlito-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Head", f"{FONT_DIR}/Caladea-Bold.ttf"))
pdfmetrics.registerFont(TTFont("HeadI", f"{FONT_DIR}/Caladea-Italic.ttf"))

# ---------- palette (calm, low-stimulation) ----------
BG = HexColor("#FBF7F0")
PAPER = HexColor("#FFFDF9")
INK = HexColor("#2F2B36")
SOFT = HexColor("#7A7482")
LINE = HexColor("#E3DCD0")
FAINT = HexColor("#EFE9DF")
LINE_DK = HexColor("#D3C9B8")  # lines drawn on FAINT boxes
SAGE = HexColor("#8FAE9B")
CLAY = HexColor("#D98C6C")
LAV = HexColor("#A99BC9")
MUSTARD = HexColor("#E3B35C")
SKY = HexColor("#8DB3C9")
ROSE = HexColor("#D9A0A8")
MONTH_COLORS = [SKY, ROSE, SAGE, LAV, MUSTARD, CLAY, SKY, ROSE, SAGE, LAV, MUSTARD, CLAY]

MONTHS = list(calendar.month_name)[1:]
MON3 = [m[:3] for m in MONTHS]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY1 = ["M", "T", "W", "T", "F", "S", "S"]

WEEK1_START = dt.date(YEAR - 1, 12, 28)  # Monday of the week holding Jan 1
cal = calendar.Calendar(firstweekday=0)


def week_no(d):
    return (d - WEEK1_START).days // 7 + 1


N_WEEKS = week_no(dt.date(YEAR, 12, 31))

# ---------- drawing helpers ----------

def txt(c, x, y, s, size=12, font="Body", color=INK, anchor="l", space=0):
    c.setFillColor(color)
    c.setFont(font, size)
    if anchor == "c":
        w = pdfmetrics.stringWidth(s, font, size) + space * (len(s) - 1)
        x -= w / 2
    elif anchor == "r":
        w = pdfmetrics.stringWidth(s, font, size) + space * (len(s) - 1)
        x -= w
    c.drawString(x, y, s, charSpace=space)


def label(c, x, y, s, color=SOFT, size=9):
    txt(c, x, y, s.upper(), size=size, font="BodyB", color=color, space=1.4)


def card(c, x, y, w, h, fill=PAPER, stroke=LINE, r=10):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, r, stroke=1, fill=1)


def lines(c, x, y, w, h, gap=24, color=LINE, top_pad=0):
    c.setStrokeColor(color)
    c.setLineWidth(0.6)
    yy = y + h - top_pad - gap
    while yy > y + 4:
        c.line(x, yy, x + w, yy)
        yy -= gap


def dots(c, x, y, w, h, gap=18, color=LINE_DK):
    """Dot grid drawn as zero-length round-capped strokes (tiny file size)."""
    c.saveState()
    c.setStrokeColor(color)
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


def checkbox(c, x, y, s=11, color=SOFT):
    c.setStrokeColor(color)
    c.setLineWidth(0.9)
    c.roundRect(x, y, s, s, 2.5, stroke=1, fill=0)


def check_lines(c, x, y, w, n, gap=24, color=SOFT):
    """n checkbox rows from top y downward."""
    for i in range(n):
        yy = y - (i + 1) * gap
        checkbox(c, x, yy + 3, color=color)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(x + 18, yy, x + w, yy)


def circles(c, x, y, n, r=6, gap=17, color=SOFT, fill_first=0, fill_color=None):
    c.setStrokeColor(color)
    c.setLineWidth(0.9)
    for i in range(n):
        if i < fill_first and fill_color is not None:
            c.setFillColor(fill_color)
            c.circle(x + i * gap, y, r, stroke=1, fill=1)
        else:
            c.circle(x + i * gap, y, r, stroke=1, fill=0)


def face(c, cx, cy, r, mood):
    """Simple line face: mood -1 sad, 0 neutral, 1 happy."""
    c.setStrokeColor(SOFT)
    c.setLineWidth(0.9)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setFillColor(SOFT)
    c.circle(cx - r * 0.35, cy + r * 0.25, r * 0.1, stroke=0, fill=1)
    c.circle(cx + r * 0.35, cy + r * 0.25, r * 0.1, stroke=0, fill=1)
    my = cy - r * 0.35
    if mood == 0:
        c.line(cx - r * 0.4, my, cx + r * 0.4, my)
    else:
        p = c.beginPath()
        p.moveTo(cx - r * 0.42, my + (0 if mood > 0 else -r * 0.15))
        p.curveTo(cx - r * 0.2, my - r * 0.3 * mood, cx + r * 0.2, my - r * 0.3 * mood,
                  cx + r * 0.42, my + (0 if mood > 0 else -r * 0.15))
        c.drawPath(p, stroke=1, fill=0)


def link(c, name, x, y, w, h):
    if name:
        c.linkRect("", name, (x, y, x + w, y + h), relative=1, thickness=0)


def pill(c, x, y, w, h, s, fill, color=INK, size=10, dest=None, font="BodyB"):
    c.setFillColor(fill)
    c.setStrokeColor(fill)
    c.roundRect(x, y, w, h, h / 2, stroke=0, fill=1)
    txt(c, x + w / 2, y + h / 2 - size * 0.35, s, size=size, font=font, color=color, anchor="c")
    link(c, dest, x, y, w, h)


# ---------- page frame ----------

class Doc:
    """Wraps a canvas with geometry for digital (nav) or printable (plain) pages."""

    def __init__(self, path, size, digital):
        self.c = canvas.Canvas(path, pagesize=size, pageCompression=1)
        self.c.setTitle(f"Focus Planner {YEAR}")
        self.c.setAuthor("Focus Planner")
        self.W, self.H = size
        self.digital = digital
        if digital:
            self.L, self.R, self.B, self.T = 36, self.W - 56 - 26, 26, self.H - 50 - 22
        else:
            m = 36
            self.L, self.R, self.B, self.T = m, self.W - m, m, self.H - m

    @property
    def cw(self):
        return self.R - self.L

    @property
    def ch(self):
        return self.T - self.B

    def page(self, key=None, outline=None, level=0, month=None):
        c = self.c
        c.setFillColor(BG)
        c.rect(0, 0, self.W, self.H, stroke=0, fill=1)
        if key:
            c.bookmarkPage(key, fit="Fit")
            if outline:
                c.addOutlineEntry(outline, key, level=level, closed=True)
        if self.digital:
            self.nav(month)

    def end(self):
        self.c.showPage()

    def nav(self, active_month):
        c, W, H = self.c, self.W, self.H
        # top bar
        c.setFillColor(PAPER)
        c.rect(0, H - 50, W - 56, 50, stroke=0, fill=1)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.8)
        c.line(0, H - 50, W - 56, H - 50)
        items = [("HOME", "home"), ("YEAR", "year"), ("GOALS", "goals"), ("BRAIN DUMP", "brain1"),
                 ("DOPAMINE MENU", "dopamine"), ("MOOD", "pixels"), ("MEALS", "meals1"),
                 ("NOTES", "notes1")]
        x = 36
        for s, dest in items:
            w = pdfmetrics.stringWidth(s, "BodyB", 9.5) + 1.4 * (len(s) - 1) + 22
            txt(c, x + 11, H - 30, s, size=9.5, font="BodyB", color=SOFT, space=1.4)
            link(c, dest, x, H - 50, w, 50)
            x += w
        txt(c, W - 56 - 26, H - 31, f"FOCUS {YEAR}", size=11, font="Head", color=INK, anchor="r", space=1.5)
        # month tabs
        tab_h = (H - 50) / 12
        for i in range(12):
            y = H - 50 - (i + 1) * tab_h
            col = MONTH_COLORS[i]
            if active_month == i + 1:
                c.setFillColor(col)
                c.rect(W - 56, y, 56, tab_h, stroke=0, fill=1)
                tcol = INK
            else:
                c.setFillColor(PAPER)
                c.rect(W - 56, y, 56, tab_h, stroke=0, fill=1)
                c.setFillColor(col)
                c.rect(W - 56, y, 5, tab_h, stroke=0, fill=1)
                tcol = SOFT
            c.setStrokeColor(LINE)
            c.line(W - 56, y, W, y)
            txt(c, W - 28, y + tab_h / 2 - 4, MON3[i].upper(), size=10, font="BodyB", color=tcol,
                anchor="c", space=1)
            link(c, f"m{i + 1}", W - 56, y, 56, tab_h)
        c.setFillColor(PAPER)
        c.rect(W - 56, H - 50, 56, 50, stroke=0, fill=1)
        c.setStrokeColor(LINE)
        c.line(W - 56, 0, W - 56, H)
        txt(c, W - 28, H - 31, "\u2302", size=16, font="Body", color=SOFT, anchor="c")
        link(c, "home", W - 56, H - 50, 56, 50)

    def title(self, s, sub=None, color=None):
        c = self.c
        txt(c, self.L, self.T - 30, s, size=30, font="Head", color=INK)
        if color:
            c.setFillColor(color)
            w = pdfmetrics.stringWidth(s, "Head", 30)
            c.roundRect(self.L, self.T - 42, min(w, 120), 5, 2.5, stroke=0, fill=1)
        if sub:
            txt(c, self.R, self.T - 26, sub, size=12, font="BodyI", color=SOFT, anchor="r")
        return self.T - 58  # y below title


# ---------- shared undated layouts (used in digital + printables) ----------

def layout_daily(d, x, y, w, h, date=None, mcol=SAGE):
    """Daily ADHD page body inside rect. Two columns: tasks | schedule."""
    c = d.c
    gap = 18
    lw = w * 0.56
    rw = w - lw - gap
    top = y + h
    # LEFT COLUMN
    # one thing
    oh = max(70, min(92, 0.13 * h))
    card(c, x, top - oh, lw, oh)
    label(c, x + 16, top - 24, "Today's ONE thing", color=mcol)
    txt(c, x + 16, top - 40, "If only this gets done, today counts.", size=10, font="BodyI", color=SOFT)
    c.setStrokeColor(LINE)
    c.line(x + 16, top - oh + 22, x + lw - 16, top - oh + 22)
    yy = top - oh - 12
    # also + tiny tasks side by side
    bh = max(95, min(150, 0.22 * h))
    nrows = 4 if bh >= 140 else 3
    rgap = (bh - 40) / nrows
    hw = (lw - 12) / 2
    card(c, x, yy - bh, hw, bh)
    label(c, x + 14, yy - 22, "Also, if I can")
    check_lines(c, x + 14, yy - 28, hw - 28, nrows, gap=rgap)
    card(c, x + hw + 12, yy - bh, hw, bh)
    label(c, x + hw + 26, yy - 22, "Tiny tasks  \u00b7  under 5 min")
    check_lines(c, x + hw + 26, yy - 28, hw - 28, nrows, gap=rgap)
    yy -= bh + 12
    # trackers row
    th = 84
    card(c, x, yy - th, lw, th)
    col_w = lw / 3
    label(c, x + 14, yy - 22, "Energy")
    circles(c, x + 20, yy - 46, 5, r=6.5, gap=18)
    txt(c, x + 14, yy - 70, "low", size=8.5, color=SOFT)
    txt(c, x + 14 + 4 * 18 + 12, yy - 70, "high", size=8.5, color=SOFT, anchor="r")
    label(c, x + col_w + 8, yy - 22, "Water")
    circles(c, x + col_w + 14, yy - 46, 8, r=5, gap=14, color=SKY)
    label(c, x + 2 * col_w + 4, yy - 22, "Mood")
    for i in range(3):
        face(c, x + 2 * col_w + 14 + i * 30, yy - 46, 10, i - 1)
    checkbox(c, x + 2 * col_w + 4, yy - 74)
    txt(c, x + 2 * col_w + 20, yy - 72, "meds / vitamins", size=9, color=SOFT)
    yy -= th + 12
    # brain dump fills remaining
    win_h = 52
    bd_h = yy - y - win_h - 12
    card(c, x, y + win_h + 12, lw, bd_h)
    label(c, x + 14, y + win_h + 12 + bd_h - 22, "Brain dump  \u00b7  get it out of your head")
    dots(c, x + 8, y + win_h + 18, lw - 16, bd_h - 40)
    card(c, x, y, lw, win_h, fill=FAINT, stroke=FAINT)
    label(c, x + 14, y + win_h - 22, "One win today", color=mcol)
    c.setStrokeColor(LINE_DK)
    c.line(x + 14, y + 16, x + lw - 14, y + 16)
    # RIGHT COLUMN: time blocks
    rx = x + lw + gap
    card(c, rx, y, rw, h)
    label(c, rx + 14, top - 22, "Time blocks", color=mcol)
    hours = list(range(7, 23))
    slot = (h - 44) / len(hours)
    for i, hr in enumerate(hours):
        yy = top - 34 - i * slot
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(rx + 46, yy - slot, rx + rw - 12, yy - slot)
        c.setDash(1, 3)
        c.line(rx + 46, yy - slot / 2, rx + rw - 12, yy - slot / 2)
        c.setDash()
        h12 = hr if hr <= 12 else hr - 12
        txt(c, rx + 38, yy - 14, f"{h12}{'am' if hr < 12 else 'pm'}", size=9, color=SOFT, anchor="r")


def layout_weekly_box(d, x, y, w, h, title, sub=None, dest=None, mcol=SAGE):
    c = d.c
    card(c, x, y, w, h)
    txt(c, x + 12, y + h - 22, title, size=13, font="Head", color=INK)
    if sub:
        txt(c, x + w - 12, y + h - 21, sub, size=10, font="BodyB", color=mcol, anchor="r")
    link(c, dest, x, y + h - 30, w, 30)
    c.setStrokeColor(LINE)
    c.line(x + 12, y + h - 30, x + w - 12, y + h - 30)
    label(c, x + 12, y + h - 46, "must-do", color=mcol, size=8)
    c.line(x + 62, y + h - 50, x + w - 12, y + h - 50)
    n = max(1, int((h - 90) / 22))
    check_lines(c, x + 12, y + h - 54, w - 24, n, gap=22)
    label(c, x + 12, y + 12, "energy", size=7.5)
    circles(c, x + 56, y + 15, 5, r=4, gap=11)


def layout_weekly(d, x, y, w, h, days=None, mcol=SAGE):
    """4 + 4 grid: 7 days + weekly focus/wins box."""
    c = d.c
    g = 12
    bw = (w - 3 * g) / 4
    bh = (h - g) / 2
    for i in range(8):
        col, row = i % 4, i // 4
        bx = x + col * (bw + g)
        by = y + h - (row + 1) * bh - row * g
        if i < 7:
            if days:
                dd = days[i]
                in_year = dd.year == YEAR
                dest = f"d{dd.isoformat()}" if in_year else None
                layout_weekly_box(d, bx, by, bw, bh, DAYS[i], f"{MON3[dd.month - 1]} {dd.day}", dest, mcol)
            else:
                layout_weekly_box(d, bx, by, bw, bh, DAYS[i], "____", None, mcol)
        else:
            card(c, bx, by, bw, bh, fill=FAINT, stroke=FAINT)
            label(c, bx + 12, by + bh - 22, "This week's focus", color=mcol)
            lines(c, bx + 12, by + bh / 2 + 10, bw - 24, bh / 2 - 40, gap=22, color=LINE_DK)
            label(c, bx + 12, by + bh / 2 - 6, "Wins  \u00b7  big or small", color=mcol)
            lines(c, bx + 12, by + 6, bw - 24, bh / 2 - 22, gap=22, color=LINE_DK)


def layout_habits(d, x, y, w, h, ndays=31, mcol=SAGE, weekdays=None):
    c = d.c
    card(c, x, y, w, h)
    rows = 10
    name_w = min(170, w * 0.26)
    grid_x = x + 14 + name_w
    cell = (w - 28 - name_w) / ndays
    top = y + h - 20
    label(c, x + 14, top - 6, "Habit", color=mcol)
    for i in range(ndays):
        cx = grid_x + i * cell + cell / 2
        txt(c, cx, top - 6, str(i + 1), size=7.5, font="BodyB", color=SOFT, anchor="c")
        if weekdays:
            txt(c, cx, top - 18, DAY1[weekdays[i]], size=7, color=SOFT, anchor="c")
    row_h = (h - 64) / rows
    for r in range(rows):
        ry = top - 30 - (r + 1) * row_h
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(x + 14, ry, x + w - 14, ry)
        rad = min(cell, row_h) * 0.32
        c.setStrokeColor(FAINT if r % 2 else LINE)
        for i in range(ndays):
            cx = grid_x + i * cell + cell / 2
            c.setStrokeColor(LINE)
            c.circle(cx, ry + row_h / 2, rad, stroke=1, fill=0)
    txt(c, x + 14, y + 10, "Tip: track 3\u20135 habits max. Missing a day is data, not failure.",
        size=9, font="BodyI", color=SOFT)


def layout_budget(d, x, y, w, h, mcol=SAGE):
    c = d.c
    g = 14
    lw = (w - g) * 0.55
    rw = w - g - lw
    # bills table
    card(c, x, y, lw, h)
    label(c, x + 14, y + h - 22, "Bills & subscriptions", color=mcol)
    cols = [("Bill", 0), ("Due", 0.48), ("Amount", 0.64), ("Paid", 0.86)]
    hy = y + h - 44
    for s, f in cols:
        label(c, x + 14 + f * (lw - 28), hy, s, size=8)
    n = int((h - 70) / 24)
    for i in range(n):
        ry = hy - 10 - (i + 1) * 24
        c.setStrokeColor(LINE)
        c.line(x + 14, ry, x + lw - 14, ry)
        checkbox(c, x + 14 + 0.88 * (lw - 28), ry + 6)
    # right: income, spending, savings
    rx = x + lw + g
    ih = 110
    card(c, rx, y + h - ih, rw, ih)
    label(c, rx + 14, y + h - 22, "Money in", color=mcol)
    for i, s in enumerate(["Income", "Other", "Total"]):
        ry = y + h - 50 - i * 24
        txt(c, rx + 14, ry, s, size=10.5, color=SOFT if i < 2 else INK, font="Body" if i < 2 else "BodyB")
        c.setStrokeColor(LINE)
        c.line(rx + 80, ry - 3, rx + rw - 14, ry - 3)
    sh = h - ih - g - 90 - g
    card(c, rx, y + 90 + g, rw, sh)
    label(c, rx + 14, y + 90 + g + sh - 22, "Spending by category", color=mcol)
    cats = ["Groceries", "Eating out", "Transport", "Shopping", "Fun", "Health", "Impulse buys", "Other"]
    step = (sh - 40) / len(cats)
    for i, s in enumerate(cats):
        ry = y + 90 + g + sh - 44 - i * step
        txt(c, rx + 14, ry, s, size=10.5, color=SOFT)
        c.setStrokeColor(LINE)
        c.line(rx + 100, ry - 3, rx + rw - 14, ry - 3)
    card(c, rx, y, rw, 90, fill=FAINT, stroke=FAINT)
    label(c, rx + 14, y + 68, "Saved this month", color=mcol)
    c.setStrokeColor(LINE_DK)
    c.line(rx + 14, y + 36, rx + rw - 14, y + 36)
    txt(c, rx + 14, y + 14, "Future me says thanks.", size=9, font="BodyI", color=SOFT)


def layout_brain_dump(d, x, y, w, h):
    c = d.c
    g = 14
    sw = min(220, w * 0.3)
    mw = w - sw - g
    card(c, x, y, mw, h)
    label(c, x + 16, y + h - 24, "Everything on my mind  \u00b7  no order, no judgment", color=LAV)
    lines(c, x + 16, y + 10, mw - 32, h - 40, gap=26)
    sx = x + mw + g
    sh = (h - 3 * g) / 4
    for i, (s, tip, col) in enumerate([
            ("Do now", "under 10 minutes", SAGE), ("Schedule", "give it a day", SKY),
            ("Ask for help", "who can do it?", MUSTARD), ("Let go", "not my problem today", ROSE)]):
        by = y + h - (i + 1) * sh - i * g
        card(c, sx, by, sw, sh)
        c.setFillColor(col)
        c.roundRect(sx + 14, by + sh - 26, 10, 10, 2, stroke=0, fill=1)
        txt(c, sx + 30, by + sh - 25, s, size=13, font="Head")
        txt(c, sx + 14, by + sh - 42, tip, size=9, font="BodyI", color=SOFT)
        lines(c, sx + 14, by + 4, sw - 28, sh - 50, gap=22)


def layout_dopamine(d, x, y, w, h):
    c = d.c
    g = 14
    secs = [("Starters", "quick hits \u00b7 5\u201310 min", "a song, stretch, step outside", SAGE),
            ("Mains", "deeper joy \u00b7 30+ min", "walk, hobby, call a friend", SKY),
            ("Sides", "pair with boring tasks", "podcast, fidget, nice drink", MUSTARD),
            ("Desserts", "enjoy with care", "scrolling, games, binge TV", ROSE),
            ("Specials", "rare treats", "concert, day trip, new book", LAV),
            ("Emergency", "when everything is too much", "cold water, lie down, breathe", CLAY)]
    cols = 3 if w > h else 2
    rows = 2 if cols == 3 else 3
    bw = (w - (cols - 1) * g) / cols
    bh = (h - (rows - 1) * g) / rows
    for i, (s, sub, ex, col) in enumerate(secs):
        cx, ry = i % cols, i // cols
        bx = x + cx * (bw + g)
        by = y + h - (ry + 1) * bh - ry * g
        card(c, bx, by, bw, bh)
        c.setFillColor(col)
        c.roundRect(bx, by + bh - 8, bw, 8, 4, stroke=0, fill=1)
        txt(c, bx + 16, by + bh - 36, s, size=18, font="Head")
        txt(c, bx + 16, by + bh - 52, sub, size=10, font="BodyB", color=SOFT)
        txt(c, bx + 16, by + bh - 66, "e.g. " + ex, size=9, font="BodyI", color=SOFT)
        lines(c, bx + 16, by + 8, bw - 32, bh - 80, gap=24)


def layout_meals(d, x, y, w, h):
    c = d.c
    g = 14
    gw = min(230, w * 0.28)
    mw = w - gw - g
    card(c, x, y, mw, h)
    rows = ["Breakfast", "Lunch", "Dinner", "Snack"]
    head_h = 34
    lab_w = 70
    colw = (mw - 20 - lab_w) / 7
    rh = (h - head_h - 14) / 4
    for i in range(7):
        txt(c, x + 10 + lab_w + i * colw + colw / 2, y + h - 22, DAYS[i][:3].upper(), size=9,
            font="BodyB", color=SOFT, anchor="c", space=1)
    for r, s in enumerate(rows):
        ry = y + h - head_h - (r + 1) * rh
        c.setStrokeColor(LINE)
        c.line(x + 10, ry + rh, x + mw - 10, ry + rh)
        c.saveState()
        c.translate(x + 26, ry + rh / 2)
        c.rotate(90)
        txt(c, 0, 0, s.upper(), size=8.5, font="BodyB", color=SAGE, anchor="c", space=1.2)
        c.restoreState()
        for i in range(0, 7):
            c.setStrokeColor(FAINT)
            c.line(x + 10 + lab_w + i * colw, ry + 6, x + 10 + lab_w + i * colw, ry + rh - 6)
    card(c, x + mw + g, y, gw, h)
    label(c, x + mw + g + 14, y + h - 22, "Grocery list", color=SAGE)
    n = int((h - 40) / 23)
    check_lines(c, x + mw + g + 14, y + h - 30, gw - 28, n, gap=23)


def layout_goals(d, x, y, w, h):
    c = d.c
    g = 14
    wh = 70
    card(c, x, y + h - wh, w, wh, fill=FAINT, stroke=FAINT)
    label(c, x + 16, y + h - 24, "My word for the year", color=CLAY)
    c.setStrokeColor(LINE_DK)
    c.line(x + 16, y + h - 54, x + w / 2, y + h - 54)
    txt(c, x + w - 16, y + h - 46, "Not a resolution. A direction.", size=11, font="HeadI", color=SOFT,
        anchor="r")
    gh = h - wh - g
    cols = 3 if w > h else 1
    if cols == 3:
        bw = (w - 2 * g) / 3
        bh = gh
    else:
        bw = w
        bh = (gh - 2 * g) / 3
    for i in range(3):
        bx = x + (i * (bw + g) if cols == 3 else 0)
        by = y + (0 if cols == 3 else gh - (i + 1) * bh - i * g)
        card(c, bx, by, bw, bh)
        txt(c, bx + 16, by + bh - 34, f"Big thing #{i + 1}", size=18, font="Head")
        c.setStrokeColor(LINE)
        c.line(bx + 16, by + bh - 60, bx + bw - 16, by + bh - 60)
        prompts = ["Why it matters to me", "First tiny step (so small it feels silly)", "How I'll know I did it",
                   "Reward when I get there"]
        if cols == 3:
            step = (bh - 80) / len(prompts)
            for j, p in enumerate(prompts):
                py = by + bh - 84 - j * step
                label(c, bx + 16, py, p, size=8)
                lines(c, bx + 16, py - step + 8, bw - 32, step - 14, gap=22)
        else:
            pw = (bw - 32 - 3 * 10) / 4
            for j, p in enumerate(prompts):
                px = bx + 16 + j * (pw + 10)
                label(c, px, by + bh - 80, p.split(" (")[0], size=7.5)
                lines(c, px, by + 8, pw, bh - 94, gap=20)


def layout_notes(d, x, y, w, h):
    card(d.c, x, y, w, h)
    dots(d.c, x + 6, y + 6, w - 12, h - 12, gap=20)


# ---------- digital-only pages ----------

def page_cover(d):
    c, W, H = d.c, d.W, d.H
    c.setFillColor(BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.bookmarkPage("cover", fit="Fit")
    c.addOutlineEntry("Cover", "cover", 0)
    # soft shapes
    for (cx, cy, r, col) in [(W * 0.82, H * 0.78, 190, SAGE), (W * 0.93, H * 0.35, 120, ROSE),
                             (W * 0.7, H * 0.18, 80, MUSTARD), (W * 0.12, H * 0.9, 60, LAV)]:
        c.setFillColor(col)
        c.setFillAlpha(0.35)
        c.circle(cx, cy, r, stroke=0, fill=1)
    c.setFillAlpha(1)
    txt(c, 90, H * 0.56, str(YEAR), size=150, font="Head", color=INK)
    txt(c, 96, H * 0.56 - 56, "Focus Planner", size=40, font="HeadI", color=INK)
    label(c, 98, H * 0.56 - 92, "ADHD-friendly  \u00b7  hyperlinked  \u00b7  undated extras", color=SOFT, size=11)
    pill(c, 96, H * 0.22, 150, 40, "Start here  \u2192", INK, color=PAPER, size=13, dest="home")
    txt(c, 96, 60, "One thing at a time is still a thing.", size=13, font="BodyI", color=SOFT)
    d.end()


def page_home(d):
    c = d.c
    d.page("home", "Home")
    y = d.title("Hello, you.", "Tap anything to jump there", color=SAGE)
    g = 14
    # left: month buttons grid
    lw = d.cw * 0.42
    card(c, d.L, d.B, lw, y - d.B)
    label(c, d.L + 18, y - 26, f"Months of {YEAR}", color=SAGE)
    bw = (lw - 36 - 2 * 10) / 3
    bh = (y - d.B - 60 - 3 * 10) / 4
    for i in range(12):
        col, row = i % 3, i // 3
        bx = d.L + 18 + col * (bw + 10)
        by = y - 44 - (row + 1) * bh - row * 10
        c.setFillColor(MONTH_COLORS[i])
        c.setFillAlpha(0.35)
        c.roundRect(bx, by, bw, bh, 10, stroke=0, fill=1)
        c.setFillAlpha(1)
        txt(c, bx + 14, by + bh - 28, MONTHS[i], size=16, font="Head")
        txt(c, bx + 14, by + 14, f"{calendar.monthrange(YEAR, i + 1)[1]} days", size=9, color=SOFT)
        link(c, f"m{i + 1}", bx, by, bw, bh)
    # right: tool cards
    rx = d.L + lw + g
    rw = d.R - rx
    tools = [("Year at a glance", "every day, one tap away", "year", SKY),
             ("Big goals", "3 things, tiny steps", "goals", CLAY),
             ("Brain dump", "empty your head", "brain1", LAV),
             ("Dopamine menu", "what helps me reset", "dopamine", MUSTARD),
             ("Year in pixels", "mood & energy", "pixels", ROSE),
             ("Meal planner", "+ grocery lists", "meals1", SAGE),
             ("Notes", "dot grid pages", "notes1", SKY),
             ("How to use", "start gently", "howto", LAV)]
    cols = 2
    tw = (rw - g) / cols
    th = (y - d.B - 3 * g) / 4
    for i, (s, sub, dest, col) in enumerate(tools):
        cx, ry = i % cols, i // cols
        bx = rx + cx * (tw + g)
        by = y - (ry + 1) * th - ry * g
        card(c, bx, by, tw, th)
        c.setFillColor(col)
        c.circle(bx + 30, by + th / 2, 12, stroke=0, fill=1)
        txt(c, bx + 54, by + th / 2 + 2, s, size=17, font="Head")
        txt(c, bx + 54, by + th / 2 - 16, sub, size=10, font="BodyI", color=SOFT)
        link(c, dest, bx, by, tw, th)
    d.end()


def page_howto(d):
    c = d.c
    d.page("howto", "How to use")
    y = d.title("How to use this planner", "There's no wrong way", color=LAV)
    tips = [
        ("Tap to travel", "Month tabs on the right, tools on top. Dates on calendars open that day's page."),
        ("Pick ONE thing", "Each daily page starts with a single must-do. Everything else is a bonus."),
        ("Dump, then sort", "Overwhelmed? Write everything in the Brain Dump, then sort into four boxes."),
        ("Track lightly", "3\u20135 habits max. Gaps are normal. Restart on any day, not just Mondays."),
        ("Use your menu", "When you're stuck or bored, open your Dopamine Menu instead of your phone."),
        ("Skip freely", "Missed a week? Don't backfill. Turn to today and carry on."),
        ("Make it yours", "Add stickers, highlight, duplicate pages. In GoodNotes: open as a new notebook."),
        ("Celebrate", "Write one win every day. Tiny wins count the most."),
    ]
    g = 14
    bw = (d.cw - g) / 2
    bh = (y - d.B - 3 * g) / 4
    for i, (h, b) in enumerate(tips):
        cx, ry = i % 2, i // 2
        bx = d.L + cx * (bw + g)
        by = y - (ry + 1) * bh - ry * g
        card(c, bx, by, bw, bh)
        txt(c, bx + 20, by + bh - 36, f"{i + 1:02d}", size=24, font="Head", color=MONTH_COLORS[i])
        txt(c, bx + 66, by + bh - 34, h, size=16, font="Head")
        # wrap body
        words, line, ly = b.split(), "", by + bh - 54
        for wd in words:
            t = (line + " " + wd).strip()
            if pdfmetrics.stringWidth(t, "Body", 11.5) > bw - 90:
                txt(c, bx + 66, ly, line, size=11.5, color=SOFT)
                ly -= 15
                line = wd
            else:
                line = t
        txt(c, bx + 66, ly, line, size=11.5, color=SOFT)
    d.end()


def mini_month(c, x, y, w, h, m):
    txt(c, x, y + h - 16, MONTHS[m - 1], size=15, font="Head")
    c.setFillColor(MONTH_COLORS[m - 1])
    c.roundRect(x, y + h - 24, 26, 3, 1.5, stroke=0, fill=1)
    link(c, f"m{m}", x, y + h - 26, w, 26)
    cw = w / 7
    for i in range(7):
        txt(c, x + i * cw + cw / 2, y + h - 40, DAY1[i], size=8, font="BodyB", color=SOFT, anchor="c")
    weeks = cal.monthdatescalendar(YEAR, m)
    rh = (h - 50) / 6
    for r, wk in enumerate(weeks):
        for i, dd in enumerate(wk):
            if dd.month != m:
                continue
            cx = x + i * cw + cw / 2
            cy = y + h - 56 - r * rh
            txt(c, cx, cy, str(dd.day), size=9.5, color=INK if i < 5 else SOFT, anchor="c")
            link(c, f"d{dd.isoformat()}", cx - cw / 2, cy - 4, cw, rh)


def page_year(d):
    c = d.c
    d.page("year", "Year at a glance")
    y = d.title(f"{YEAR} at a glance", "Tap a month or any date", color=SKY)
    g = 14
    bw = (d.cw - 3 * g) / 4
    bh = (y - d.B - 2 * g) / 3
    for m in range(1, 13):
        cx, ry = (m - 1) % 4, (m - 1) // 4
        bx = d.L + cx * (bw + g)
        by = y - (ry + 1) * bh - ry * g
        card(c, bx, by, bw, bh)
        mini_month(c, bx + 14, by + 8, bw - 28, bh - 20, m)
    d.end()


def page_goals(d):
    d.page("goals", "Big goals")
    y = d.title(f"Big things for {YEAR}", "Small steps, every time", color=CLAY)
    layout_goals(d, d.L, d.B, d.cw, y - d.B)
    d.end()


def page_pixels(d):
    c = d.c
    d.page("pixels", "Year in pixels")
    y = d.title("Year in pixels", "Colour one square a day", color=ROSE)
    g = 14
    legend_w = 190
    gw = d.cw - legend_w - g
    card(c, d.L, d.B, gw, y - d.B)
    gx = d.L + 40
    cw = (gw - 54) / 12
    rh = (y - d.B - 44) / 31
    for m in range(12):
        txt(c, gx + m * cw + cw / 2, y - 22, MON3[m].upper(), size=8.5, font="BodyB", color=SOFT,
            anchor="c", space=1)
        link(c, f"m{m + 1}", gx + m * cw, y - 30, cw, 22)
    for dday in range(31):
        ry = y - 36 - (dday + 1) * rh
        txt(c, gx - 10, ry + rh / 2 - 3, str(dday + 1), size=8, color=SOFT, anchor="r")
        for m in range(12):
            if dday < calendar.monthrange(YEAR, m + 1)[1]:
                c.setStrokeColor(LINE)
                c.setFillColor(PAPER)
                c.roundRect(gx + m * cw + 3, ry + 1.5, cw - 6, rh - 3, 2, stroke=1, fill=1)
    lx = d.L + gw + g
    card(c, lx, d.B, legend_w, y - d.B)
    label(c, lx + 16, y - 24, "My colour key", color=ROSE)
    keys = [(SAGE, "calm / good"), (SKY, "productive"), (MUSTARD, "energised"), (LAV, "tired"),
            (ROSE, "anxious"), (CLAY, "frustrated"), (SOFT, "low")]
    for i, (col, s) in enumerate(keys):
        ky = y - 56 - i * 34
        c.setFillColor(col)
        c.roundRect(lx + 16, ky - 4, 18, 18, 4, stroke=0, fill=1)
        txt(c, lx + 44, ky + 1, s, size=11, color=INK)
    label(c, lx + 16, y - 56 - 7 * 34 - 4, "Your own")
    for i in range(3):
        ky = y - 56 - (8 + i) * 34
        c.setStrokeColor(LINE)
        c.roundRect(lx + 16, ky - 4, 18, 18, 4, stroke=1, fill=0)
        c.line(lx + 44, ky - 2, lx + legend_w - 16, ky - 2)
    d.end()


def page_month(d, m):
    c = d.c
    col = MONTH_COLORS[m - 1]
    d.page(f"m{m}", MONTHS[m - 1], month=m)
    y = d.title(MONTHS[m - 1], str(YEAR), color=col)
    # subnav pills
    px = d.L + pdfmetrics.stringWidth(MONTHS[m - 1], "Head", 30) + 24
    pill(c, px, d.T - 36, 70, 24, "Habits", FAINT, size=10, dest=f"mh{m}")
    pill(c, px + 78, d.T - 36, 70, 24, "Budget", FAINT, size=10, dest=f"mb{m}")
    g = 14
    side_w = 230
    gw = d.cw - side_w - g
    card(c, d.L, d.B, gw, y - d.B)
    wk_w = 30
    cw = (gw - wk_w - 16) / 7
    gx = d.L + wk_w + 8
    for i in range(7):
        txt(c, gx + i * cw + cw / 2, y - 20, DAYS[i][:3].upper(), size=9, font="BodyB", color=SOFT,
            anchor="c", space=1.2)
    weeks = cal.monthdatescalendar(YEAR, m)
    rh = (y - d.B - 36) / len(weeks)
    for r, wk in enumerate(weeks):
        ry = y - 30 - (r + 1) * rh
        wn = week_no(wk[0])
        c.setFillColor(FAINT)
        c.roundRect(d.L + 6, ry + 4, wk_w - 4, rh - 8, 6, stroke=0, fill=1)
        txt(c, d.L + 4 + wk_w / 2, ry + rh / 2 - 3, f"W{wn}", size=8, font="BodyB", color=SOFT, anchor="c")
        link(c, f"w{wn}", d.L + 6, ry + 4, wk_w - 4, rh - 8)
        for i, dd in enumerate(wk):
            cx = gx + i * cw
            c.setStrokeColor(LINE)
            c.setLineWidth(0.6)
            c.rect(cx, ry, cw, rh, stroke=1, fill=0)
            if dd.month == m:
                txt(c, cx + 8, ry + rh - 16, str(dd.day), size=12, font="BodyB",
                    color=INK if i < 5 else SOFT)
                link(c, f"d{dd.isoformat()}", cx, ry, cw, rh)
            else:
                c.setFillColor(BG)
                c.rect(cx + 0.5, ry + 0.5, cw - 1, rh - 1, stroke=0, fill=1)
    # side panel
    sx = d.L + gw + g
    blocks = [("This month's focus", 0.26), ("Don't forget", 0.30), ("Birthdays & bills", 0.24),
              ("Last month's wins", 0.20)]
    by = y
    avail = y - d.B - g * (len(blocks) - 1)
    for s, f in blocks:
        bh = avail * f
        card(c, sx, by - bh, side_w, bh)
        label(c, sx + 14, by - 22, s, color=col if s != "Don't forget" else SOFT)
        lines(c, sx + 14, by - bh + 4, side_w - 28, bh - 30, gap=22)
        by -= bh + g
    d.end()


def page_month_habits(d, m):
    col = MONTH_COLORS[m - 1]
    d.page(f"mh{m}", f"{MONTHS[m - 1]} habits", level=1, month=m)
    y = d.title(f"{MONTHS[m - 1]} habits", "Fill a dot when you do it", color=col)
    n = calendar.monthrange(YEAR, m)[1]
    wds = [dt.date(YEAR, m, i + 1).weekday() for i in range(n)]
    layout_habits(d, d.L, d.B, d.cw, y - d.B, ndays=n, mcol=col, weekdays=wds)
    d.end()


def page_month_budget(d, m):
    col = MONTH_COLORS[m - 1]
    d.page(f"mb{m}", f"{MONTHS[m - 1]} budget", level=1, month=m)
    y = d.title(f"{MONTHS[m - 1]} money", "Notice, don't judge", color=col)
    layout_budget(d, d.L, d.B, d.cw, y - d.B, mcol=col)
    d.end()


def page_week(d, wn):
    c = d.c
    start = WEEK1_START + dt.timedelta(days=7 * (wn - 1))
    days = [start + dt.timedelta(days=i) for i in range(7)]
    ref = next(dd for dd in days if dd.year == YEAR)
    m = ref.month if ref.year == YEAR else 12
    # month of the Thursday decides the tab, clamped to the year
    thu = days[3]
    m = thu.month if thu.year == YEAR else (1 if thu.year < YEAR else 12)
    col = MONTH_COLORS[m - 1]
    d.page(f"w{wn}", f"Week {wn}", level=1, month=m)
    end = days[-1]
    sub = f"{MON3[start.month - 1]} {start.day} \u2013 {MON3[end.month - 1]} {end.day}"
    y = d.title(f"Week {wn}", sub, color=col)
    # prev/next
    nx = d.L + pdfmetrics.stringWidth(f"Week {wn}", "Head", 30) + 24
    if wn > 1:
        pill(c, nx, d.T - 36, 34, 24, "\u2190", FAINT, size=12, dest=f"w{wn - 1}")
    if wn < N_WEEKS:
        pill(c, nx + 40, d.T - 36, 34, 24, "\u2192", FAINT, size=12, dest=f"w{wn + 1}")
    layout_weekly(d, d.L, d.B, d.cw, y - d.B, days=days, mcol=col)
    d.end()


def page_day(d, day):
    c = d.c
    m = day.month
    col = MONTH_COLORS[m - 1]
    d.page(f"d{day.isoformat()}", month=m)
    head = f"{DAYS[day.weekday()]}, {MONTHS[m - 1]} {day.day}"
    txt(c, d.L, d.T - 30, head, size=28, font="Head")
    c.setFillColor(col)
    c.roundRect(d.L, d.T - 42, 120, 5, 2.5, stroke=0, fill=1)
    # nav pills right
    wn = week_no(day)
    rx = d.R
    prev_d, next_d = day - dt.timedelta(days=1), day + dt.timedelta(days=1)
    if next_d.year == YEAR:
        pill(c, rx - 34, d.T - 36, 34, 24, "\u2192", FAINT, size=12, dest=f"d{next_d.isoformat()}")
    if prev_d.year == YEAR:
        pill(c, rx - 74, d.T - 36, 34, 24, "\u2190", FAINT, size=12, dest=f"d{prev_d.isoformat()}")
    pill(c, rx - 154, d.T - 36, 72, 24, f"Week {wn}", FAINT, size=10, dest=f"w{wn}")
    pill(c, rx - 234, d.T - 36, 72, 24, MON3[m - 1], FAINT, size=10, dest=f"m{m}")
    txt(c, rx - 246, d.T - 28, f"day {day.timetuple().tm_yday} of {366 if calendar.isleap(YEAR) else 365}",
        size=10, font="BodyI", color=SOFT, anchor="r")
    layout_daily(d, d.L, d.B, d.cw, d.T - 58 - d.B, mcol=col)
    d.end()


def simple_pages(d, prefix, title, sub, n, fn, outline, color):
    for i in range(1, n + 1):
        d.page(f"{prefix}{i}", outline if i == 1 else None)
        if i > 1:
            d.c.addOutlineEntry(f"{outline} {i}", f"{prefix}{i}", level=1)
        t = title if n == 1 else f"{title}"
        y = d.title(t, f"{sub}  \u00b7  {i}/{n}" if n > 1 else sub, color=color)
        if n > 1:
            nx = d.L + pdfmetrics.stringWidth(t, "Head", 30) + 24
            if i > 1:
                pill(d.c, nx, d.T - 36, 34, 24, "\u2190", FAINT, size=12, dest=f"{prefix}{i - 1}")
            if i < n:
                pill(d.c, nx + 40, d.T - 36, 34, 24, "\u2192", FAINT, size=12, dest=f"{prefix}{i + 1}")
        fn(d, d.L, d.B, d.cw, y - d.B)
        d.end()


def build_digital(path):
    size = (1180, 840)  # landscape, ~iPad ratio
    d = Doc(path, size, digital=True)
    page_cover(d)
    page_home(d)
    page_howto(d)
    page_year(d)
    page_goals(d)
    page_pixels(d)
    d.page("dopamine", "Dopamine menu")
    y = d.title("My dopamine menu", "Pick from here before picking up your phone", color=MUSTARD)
    layout_dopamine(d, d.L, d.B, d.cw, y - d.B)
    d.end()
    simple_pages(d, "brain", "Brain dump", "Write it all, sort it after", 6, layout_brain_dump, "Brain dump", LAV)
    simple_pages(d, "meals", "Meal planner", "Plan loosely, shop once", 6, layout_meals, "Meal planner", SAGE)
    # months, each followed by its weeks and days
    done_weeks = set()
    for m in range(1, 13):
        page_month(d, m)
        page_month_habits(d, m)
        page_month_budget(d, m)
        for day in (dt.date(YEAR, m, i) for i in range(1, calendar.monthrange(YEAR, m)[1] + 1)):
            wn = week_no(day)
            if wn not in done_weeks:
                page_week(d, wn)
                done_weeks.add(wn)
            page_day(d, day)
    simple_pages(d, "notes", "Notes", "Dot grid", 10, layout_notes, "Notes", SKY)
    d.c.save()
    return d.c.getPageNumber() - 1


def build_printables(path, size):
    d = Doc(path, size, digital=False)
    c = d.c

    def head(title, sub, color):
        txt(c, d.L, d.T - 24, title, size=24, font="Head")
        c.setFillColor(color)
        c.roundRect(d.L, d.T - 34, 90, 4, 2, stroke=0, fill=1)
        txt(c, d.R, d.T - 22, sub, size=10, font="BodyI", color=SOFT, anchor="r")
        return d.T - 48

    pages = [
        ("Daily focus", "Date: ______________", SAGE, lambda y: layout_daily(d, d.L, d.B, d.cw, y - d.B)),
        ("My week", "Week of: ______________", SKY,
         lambda y: layout_weekly(d, d.L, d.B, d.cw, y - d.B)),
        ("Habit tracker", "Month: ______________", SAGE,
         lambda y: layout_habits(d, d.L, d.B, d.cw, y - d.B)),
        ("Monthly money", "Month: ______________", MUSTARD,
         lambda y: layout_budget(d, d.L, d.B, d.cw, y - d.B)),
        ("Brain dump", "Write it all, sort it after", LAV,
         lambda y: layout_brain_dump(d, d.L, d.B, d.cw, y - d.B)),
        ("Dopamine menu", "What helps me reset", MUSTARD,
         lambda y: layout_dopamine(d, d.L, d.B, d.cw, y - d.B)),
        ("Meal planner", "Week of: ______________", SAGE,
         lambda y: layout_meals(d, d.L, d.B, d.cw, y - d.B)),
        ("Big goals", "Small steps, every time", CLAY,
         lambda y: layout_goals(d, d.L, d.B, d.cw, y - d.B)),
        ("Notes", "", SKY, lambda y: layout_notes(d, d.L, d.B, d.cw, y - d.B)),
    ]
    for t, sub, col, fn in pages:
        c.setFillColor(HexColor("#FFFFFF"))
        c.rect(0, 0, d.W, d.H, stroke=0, fill=1)
        c.bookmarkPage(t)
        c.addOutlineEntry(t, t, 0)
        fn(head(t, sub, col))
        c.showPage()
    c.save()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = build_digital(os.path.join(OUT, f"Focus_Planner_{YEAR}_Digital.pdf"))
    print("digital pages:", n)
    # printables: weekly/meals/habits/budget/brain/dopamine read better landscape; use landscape pages
    from reportlab.lib.pagesizes import landscape
    build_printables(os.path.join(OUT, "Focus_Planner_Printables_A4.pdf"), landscape(A4))
    build_printables(os.path.join(OUT, "Focus_Planner_Printables_Letter.pdf"), landscape(LETTER))
    print("done")

"""Build every planner in the catalog: PDFs + Etsy images + listing text.

    python3 planner/factory/build_all.py              # all
    python3 planner/factory/build_all.py adhd budget  # only some niches
Output: planner/dist/<NN>_<niche>_<theme>/
"""
import csv
import json
import os
import sys
import zipfile
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reportlab.lib.pagesizes import A4, LETTER, landscape  # noqa: E402

from engine import FAMILIES, STYLES, Planner, build_printables  # noqa: E402
from mockups import make_images  # noqa: E402
from niches import NICHES  # noqa: E402
from themes import THEMES  # noqa: E402

YEAR = 2027
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

THEME_TAGS = {
    "sage": ["sage green planner", "aesthetic planner"], "boho": ["boho planner", "terracotta planner"],
    "pastel": ["pastel planner", "cute planner"], "dark": ["dark mode planner", "black planner"],
    "minimal": ["minimalist planner", "simple planner"], "ocean": ["blue planner", "coastal planner"],
    "blush": ["pink planner", "feminine planner"], "neutral": ["neutral planner", "beige planner"],
    "lavender": ["purple planner", "lavender planner"], "forest": ["green planner", "botanical planner"],
    "retro": ["retro planner", "70s planner"], "citrus": ["colorful planner", "bright planner"],
    "cute": ["cute planner", "kawaii planner"],
}


def catalog():
    items = []
    for nk, n in NICHES.items():
        for si, tk in enumerate(n["themes"]):
            items.append((nk, tk, si))
    return items


def listing(n, t, tk, pages, sku):
    kw = n["kw"]
    main = kw["main"]
    tname = t["name"]
    title = (f"{YEAR} {main}, {tname} Digital Planner, Hyperlinked GoodNotes & Notability Planner, "
             f"{n['extras'][0]['title'].title()}, Printable A4 Letter")
    if len(title) > 140:
        title = f"{YEAR} {main}, {tname} Digital Planner, Hyperlinked GoodNotes Notability Planner, Printable A4 Letter"
    title = title[:140]
    tags = list(dict.fromkeys(kw["tags"][:11] + THEME_TAGS[tk]))
    for extra in ["digital planner", "ipad planner", "2027 planner"]:
        if len(tags) >= 13:
            break
        if extra not in tags:
            tags.append(extra)
    tags = [x for x in tags if len(x) <= 20][:13]
    extras = "\n".join(f"\u2022 {e['title']}" + (f" ({e['count']} pages)" if e.get("count", 1) > 1 else "")
                       for e in n["extras"])
    monthly = ", ".join(m["title"].lower() for m in n["monthly"])
    desc = f"""{main.upper()} {YEAR} \u2013 {tname.upper()} DIGITAL PLANNER

{kw['hook']} Fully hyperlinked: tap the month tabs, top menu or any date to jump straight there.

\u2726 WHAT'S INSIDE ({pages} pages)
\u2022 Cover, home dashboard and how-to-use page
\u2022 {YEAR} year at a glance (every date is clickable)
{extras}
\u2022 12 monthly calendars (Monday start) with {monthly}
\u2022 53 weekly pages
\u2022 365 daily pages: {n['daily']['one'].lower()}, {n['daily']['pair'][0].lower()}, {n['daily']['pair'][1].lower()}, daily trackers, notes and an hourly schedule
\u2022 10 dot-grid notes pages

\u2726 BONUS PRINTABLES
Undated printable versions of the key pages in A4 and US Letter.

\u2726 WORKS WITH
GoodNotes, Notability, Noteshelf, Xodo, Samsung Notes, PDF Expert and most PDF annotation apps on iPad, Android tablets and computers. Best used with a stylus.

\u2726 FILES YOU GET
1. {main} {YEAR} digital planner (PDF, landscape)
2. Printables A4 (PDF)
3. Printables US Letter (PDF)

\u2726 HOW TO USE
1. Download the files after purchase (on a computer or via the Etsy app).
2. Open your note-taking app and import the planner PDF.
3. Start writing! Tap any tab or date to navigate.

\u2726 PLEASE NOTE
\u2022 This is a digital product. No physical item will be shipped.
\u2022 Colours may look slightly different depending on your screen.
\u2022 For personal use only. Please don't resell or share the files.
\u2022 Designed by us with the help of digital design tools, including AI.

Questions? Send us a message, we're happy to help!
"""
    return {"sku": sku, "title": title, "tags": tags, "description": desc, "price_usd": 8.99}


def build_one(job):
    i, nk, tk, si = job
    style = STYLES[si]
    n, t = NICHES[nk], THEMES[tk]
    sku = f"{i:02d}_{nk}_{tk}"
    out = os.path.join(DIST, sku)
    os.makedirs(os.path.join(out, "images"), exist_ok=True)
    base = f"{n['kw']['main'].replace(' ', '_')}_{YEAR}_{t['name'].split()[0]}"
    dig = os.path.join(out, f"{base}_Digital_Planner.pdf")
    pl = Planner(dig, t, n, YEAR, style=style)
    pages = pl.build()
    a4 = os.path.join(out, f"{base}_Printables_A4.pdf")
    lt = os.path.join(out, f"{base}_Printables_Letter.pdf")
    build_printables(a4, t, n, landscape(A4), style)
    build_printables(lt, t, n, landscape(LETTER), style)
    info = listing(n, t, tk, pages, sku)
    make_images(dig, a4, pl.idx, n, t, FAMILIES, YEAR, pages, os.path.join(out, "images"), si)
    with open(os.path.join(out, "listing.txt"), "w") as f:
        f.write(f"TITLE ({len(info['title'])}/140):\n{info['title']}\n\n")
        f.write("TAGS (13):\n" + ", ".join(info["tags"]) + "\n\n")
        f.write(f"SUGGESTED PRICE: ${info['price_usd']}\n\n")
        f.write("DESCRIPTION:\n" + info["description"])
    with open(os.path.join(out, "listing.json"), "w") as f:
        json.dump(info, f, indent=2)
    zp = os.path.join(DIST, f"{sku}.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(out):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.join(sku, os.path.relpath(full, out)))
    return sku, pages, info


if __name__ == "__main__":
    only = set(sys.argv[1:])
    jobs = [(i + 1, nk, tk, si) for i, (nk, tk, si) in enumerate(catalog()) if not only or nk in only]
    os.makedirs(DIST, exist_ok=True)
    with Pool(4) as pool:
        results = pool.map(build_one, jobs)
    with open(os.path.join(DIST, "all_listings.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku", "title", "price_usd", "tags", "pages", "description"])
        for sku, pages, info in results:
            w.writerow([sku, info["title"], info["price_usd"], ", ".join(info["tags"]), pages, info["description"]])
    for sku, pages, _ in results:
        print(sku, pages)
    print("built", len(results))

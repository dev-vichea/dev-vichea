"""Render the profile's three SVGs from the public stats used by the README."""

from collections import defaultdict
from html import escape
from itertools import accumulate
from math import sin
from pathlib import Path
from random import Random
import sys
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

USER = "dev-vichea"
STATS = "https://github-readme-stats.shion.dev/api"
CREAM = "#fff0d9"
LILAC = "#e5baff"
PINK = "#ff96bd"
GOLD = "#ffd282"
MINT = "#7ce7d3"
INK = "#150e25"


def read_svg(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; dev-vichea GitHub profile)"})
    with urlopen(request, timeout=30) as response:
        return ET.fromstring(response.read(512_000))


def number(value):
    return int(value.strip().replace(",", ""))


def public_stats():
    root = read_svg(f"{STATS}?username={USER}&include_all_commits=true&hide_rank=true&hide=issues,contribs&number_format=long")
    fields = {el.get("data-testid"): el.text for el in root.iter()}
    return [number(fields[key]) for key in ("stars", "commits", "prs")]


def languages():
    root = read_svg(f"{STATS}/top-langs/?username={USER}&layout=compact&langs_count=6")
    result = []
    for item in root.findall(".//*[@data-testid='lang-name']"):
        name, share = item.text.strip().rsplit(" ", 1)
        result.append((name, float(share.removesuffix("%"))))
    if not 1 <= len(result) <= 6 or abs(sum(share for _, share in result) - 100) > 0.1:
        raise ValueError("Incomplete language summary")
    return result


def streaks():
    root = read_svg(f"https://streak-stats.demolab.com/?user={USER}")
    # The order of text elements inside the current streak ring differs from the other columns.
    columns = {}
    for group in root.findall(".//{*}g"):
        texts = ["".join(el.itertext()).strip() for el in group.findall("./{*}g/{*}text")]
        if len(texts) == 3:
            label = next((text for text in texts if text in ("Total Contributions", "Current Streak", "Longest Streak")), None)
            if label:
                count = next(text for text in texts if text.replace(",", "").isdigit())
                columns[label] = number(count)
    return [columns[name] for name in ("Total Contributions", "Current Streak", "Longest Streak")]


def rect(x, y, width, height, fill, radius=0):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>'


def text(x, y, value, size=15, fill="#f5e9ff", anchor="start", weight=600):
    return (f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="{fill}">{escape(str(value))}</text>')


# Five-bit rows for the arcade lettering.
FONT = {
    "0":[14,17,19,21,25,17,14], "1":[4,12,4,4,4,4,14], "2":[14,17,1,2,4,8,31],
    "3":[30,1,1,14,1,1,30], "4":[2,6,10,18,31,2,2], "5":[31,16,16,30,1,1,30],
    "6":[14,16,16,30,17,17,14], "7":[31,1,2,4,8,8,8], "8":[14,17,17,14,17,17,14],
    "9":[14,17,17,15,1,1,14], "A":[14,17,17,31,17,17,17], "B":[30,17,17,30,17,17,30],
    "C":[15,16,16,16,16,16,15], "D":[30,17,17,17,17,17,30], "E":[31,16,16,30,16,16,31],
    "F":[31,16,16,30,16,16,16], "G":[15,16,16,23,17,17,15], "H":[17,17,17,31,17,17,17],
    "I":[31,4,4,4,4,4,31], "K":[17,18,20,24,20,18,17], "L":[16,16,16,16,16,16,31],
    "M":[17,27,21,21,17,17,17], "N":[17,25,25,21,19,19,17], "O":[14,17,17,17,17,17,14],
    "P":[30,17,17,30,16,16,16], "R":[30,17,17,30,20,18,17], "S":[15,16,16,14,1,1,30],
    "T":[31,4,4,4,4,4,4], "U":[17,17,17,17,17,17,14], "V":[17,17,17,17,17,10,4],
    "Y":[17,17,10,4,4,4,4], " ":[],
}


def pixels(x, y, rows, colors, scale=2):
    runs = defaultdict(list)
    for j, row in enumerate(rows):
        for i, key in enumerate(row):
            if key in colors:
                runs[colors[key]].append(f"M{i} {j}h1v1h-1Z")
    paths = "".join(f'<path fill="{color}" d="{"".join(parts)}"/>' for color, parts in runs.items())
    return f'<g transform="translate({x} {y}) scale({scale})" shape-rendering="crispEdges">{paths}</g>'


def arcade(x, y, value, color, scale=2, anchor="start"):
    value = str(value)
    width = (6 * len(value) - 1) * scale
    x -= {"start": 0, "middle": width // 2, "end": width}[anchor]
    rows = ["0".join(f"{FONT[c][j]:05b}" if c != " " else "00000" for c in value) for j in range(7)]
    return pixels(x, y, rows, {"1": color}, scale)


def card(title, width, height, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">
<title>{escape(title)}</title>
<defs>
  <linearGradient id="sky" x2="0" y2="1">
    <stop stop-color="#130d25"/><stop offset=".54" stop-color="#392052"/><stop offset="1" stop-color="#a24d85"/>
  </linearGradient>
  <radialGradient id="glow"><stop stop-color="#ff9755" stop-opacity=".48"/><stop offset="1" stop-color="#fc678b" stop-opacity="0"/></radialGradient>
  <clipPath id="frame">{rect(0,0,width,height,"white",12)}</clipPath>
</defs>
<g clip-path="url(#frame)">
{rect(0,0,width,height,"url(#sky)")}
{"".join(body)}
</g>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="11" stroke="#9364a9" stroke-width="2" fill="none"/>
</svg>
'''


def stars(width, height, seed, clear_areas):
    rng = Random(seed)
    parts = []
    for _ in range(width * height // 360):
        x, y = rng.randrange(5, width - 5), rng.randrange(5, height - 5)
        if any(left <= x <= right and top <= y <= bottom for left, top, right, bottom in clear_areas):
            continue
        parts.append(rect(x, y, 2, 2, rng.choice(["#794d95", "#52356b", "#a66ea1"])))
    return "".join(parts)


def sparkle(x, y, color):
    return pixels(x, y, ["..x..", "..x..", "xxwxx", "..x..", "..x.."], {"x":color, "w":CREAM})


def heading(title, seed):
    body = [stars(360, 54, seed, [(14, 16, 220, 41)]), rect(0, 56, 360, 170, INK)]
    body.append(arcade(20, 22, title, CREAM))
    body.append(sparkle(330, 14, PINK))
    body.append(sparkle(309, 31, LILAC))
    body.append(rect(0, 54, 360, 2, "#704684"))
    return body


ICONS = [
    [".....y.....", "....ywy....", "....ywy....", "yyyywwwyyyy", ".ywwwwwwwy.", "..oyyyyyo..",
     "...yyyyy...", "..oyyyyyo..", "..yyy.yyy..", "..yo...oy..", "..o.....o.."],
    ["...ppppp...", "..pllllld..", ".plwwllldd.", "plwwllllddd", "plll...lddd",
     "plll...lddd", "plll...lddd", "plllllldddd", ".plllldddd.", "..plldddd..", "...ddddd..."],
    ["..mm...mm..", ".mwwm.mwwm.", ".mwwm.mwwm.", "..mm...mm..", "..mm...mm..",
     "..mm...mm..", "..mmmmmmm..", "..mm.......", ".mwwm......", ".mwwm......", "..mm......."]
]


def activity_card(counts):
    labels = ["Stars earned", "Commits", "Pull requests"]
    colors = {"y": GOLD, "w": CREAM, "o":"#f18a54", "p":"#b879ed", "d":"#8048be", "l":LILAC, "m":MINT}
    body = heading("PUBLIC ACTIVITY", 3)
    for i, (title, count) in enumerate(zip(labels, counts)):
        top = 67 + 46 * i
        body += [rect(14, top, 332, 40, "#241737", 6), pixels(25, top+9, ICONS[i], colors)]
        body.append(text(61, top+26, title, 17))
        body.append(arcade(331, top+10, count, [GOLD,LILAC,MINT][i], 3, "end"))
    return card(", ".join(f"{name} {n}" for name,n in zip(labels,counts)), 360, 212, body)


def language_card(items):
    body = heading("TOP LANGUAGES", 8)
    shades = [LILAC, GOLD, MINT, PINK, "#8eabff", "#ff9267"]
    # Round cumulative boundaries so the segments always fill the meter.
    boundaries = [round(p * .4) for p in accumulate(p for _, p in items)]
    for i in range(40):
        index = next(j for j, end in enumerate(boundaries) if end > i)
        body.append(rect(21 + 8*i, 74, 6, 17, shades[index]))
    for i, (name, share) in enumerate(items):
        col, row = divmod(i, 3)
        x, y = 20 + col*166, 123 + row*32
        body.append(pixels(x, y-11, [".xx.", "xxxx", "xxxx", ".xx."], {"x":shades[i]}, 3))
        body.append(text(x+18, y, name, min(15, 158 / len(name))))
        body.append(text(x+151, y, f"{share:.1f}%", 14, shades[i], "end"))
    return card(", ".join(f"{name} {share}%" for name,share in items), 360, 212, body)


def landscape(compact):
    centers = [130, 360, 590]
    clear = [(x-94, 20, x+94, 45) for x in centers]
    clear.extend((x-85, 50, x+90, 100) for x in centers)
    if compact:
        clear.append((180, 19, 540, 100))
    body = [stars(720, 164, 42, clear)]
    for x,y in [(33,41),(237,29),(472,52),(682,20),(114,112),(400,9),(538,108)]:
        if not compact or y < 13 or y > 100:
            body.append(sparkle(x, y, LILAC))
    rng = Random(2)
    for layer, color in enumerate(("#633975","#432658","#271638")):
        for x in range(0,720,6):
            height = 52 - layer*12 + 13*sin(x*.034 + layer*3) + 4*sin(x*.11)
            body.append(rect(x, 200 - round(height/3)*3, 6, 72, color))
    for x in list(range(0, 302, 15)) + list(range(423, 720, 15)):
        h = rng.randint(6,12) + (10 if x<48 or x>677 else 0)
        for y in range(h):
            w = 1 + 2 * (int(y*.27) + y%4//2)
            body.append(rect(x-2*w, 187-4*(h-y), 4*w, 4, INK))
    body.append(rect(0, 174, 720, 25, INK))
    # Pines on both sides of the clearing.
    for x, h in [(21,17), (57,10), (251,12), (276,9), (437,10), (462,14), (662,9), (695,18)]:
        for j in range(h):
            half = (j // 5 + j % 5 // 2) * 4
            body.append(rect(x-half, 164-(h-j)*4, 2*half+4, 4, INK))
        body.append(rect(x-2, 163, 7, 16, INK))
    return body


FIRE = [
    ".........r.........",
    ".........rr........",
    "........ror........",
    ".....r..roor.......",
    ".....rrrooor...r...",
    "....rooooyorr..r...",
    "....rooyyyyor.rr...",
    "...rooyyyyyyrror...",
    "..rrooyywyyooooor..",
    "..rooyywwwyyoooor..",
    "..rooywwwwwyyooyr..",
    "...royywwwyyyoyr...",
    "....rooyyyyyyor....",
    ".....rrooooorr.....",
    "..bbbbbbbbbbbbbbb..",
    ".blllbbbbbbboooobb.",
    "..bbbbbbbbbbbbbbb..",
]


def streak_card(values, compact=False):
    body = landscape(compact)
    body.append('<circle cx="360" cy="143" r="76" fill="url(#glow)"/>')
    cat = [
        ".p......p......",
        ".pp....pp......",
        ".pbbbbbbp......",
        "pbbbbbbbbp.....",
        "pbbybbybbp.....",
        ".bbbbbbbb....p.",
        "..bbbbbb....bp.",
        "..bbbbbbb...b..",
        ".bbbbbbbbb.bb..",
        ".bbbbbbbbbbb...",
        ".bb.bb.bbb.....",
    ]
    body.append(pixels(284, 144, cat, {"p": LILAC, "b": INK, "y": GOLD}, 3))
    body.append(pixels(322, 105, FIRE, {"r":"#f45265", "o":"#ff903a", "y":GOLD,
                                         "w":"#fff9c6", "b":"#542139", "l":"#b75d50"}, 4))
    for x,y in [(326,126),(346,106),(376,100),(393,124),(408,148)]:
        body.append(rect(x,y,4,4,GOLD))
    if compact:
        body = ['<g transform="translate(-180 0)">', *body, '</g>']
    labels = ["TOTAL", "CURRENT", "BEST"] if compact else ["CONTRIBUTIONS", "CURRENT STREAK", "BEST STREAK"]
    for i,(title, value) in enumerate(zip(labels, values)):
        center = 65 + 115*i if compact else 130 + 230*i
        body.append(arcade(center, 26, title, [LILAC,GOLD,LILAC][i], 2, "middle"))
        scale = min(3, 100 // (len(str(value))*6)) if compact else min(6, 180 // (len(str(value))*6))
        body.append(arcade(center, 55, value, CREAM, scale, "middle"))
        if compact:
            body.append(text(center, 94, "day streak" if i else "contributions", 13, "#f7c9ea", "middle"))
        elif i:
            unit = "day" if value == 1 else "days"
            body.append(text(center+len(str(value))*18+6, 93, unit, 16, "#f7c9ea"))
    current, best = (f"{n} day" if n == 1 else f"{n} days" for n in values[1:])
    title = f"{values[0]} contributions, current streak {current}, longest streak {best}"
    return card(title, 360 if compact else 720, 198, body)


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    streak_values = streaks()
    cards = {
        "activity": activity_card(public_stats()),
        "languages": language_card(languages()),
        "streaks": streak_card(streak_values),
        "streaks-mobile": streak_card(streak_values, compact=True),
    }
    for name, svg in cards.items():
        ET.fromstring(svg)
        (destination / f"{name}.svg").write_text(svg, encoding="utf-8")

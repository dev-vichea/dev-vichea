"""Render the profile cards and calendar from public GitHub activity."""

from collections import defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from itertools import accumulate
from math import ceil, sin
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


class ContributionTable(HTMLParser):
    """Pair the public calendar's dated cells with their accessible counts."""

    def __init__(self):
        super().__init__()
        self.cells = {}
        self.days = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        elif tag == "tool-tip":
            self.tooltip = self.cells.get(attrs.get("for"))

    def handle_data(self, data):
        if self.tooltip and "contribution" in data:
            day, level = self.tooltip
            value = data.split()[0]
            count = 0 if value == "No" else number(value)
            if level not in range(5) or (count == 0) != (level == 0):
                raise ValueError(f"Invalid contribution level on {day}")
            self.days[day] = (count, level)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None


def contributions():
    url = f"https://github.com/users/{USER}/contributions"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; dev-vichea GitHub profile)",
                                    "Accept-Language": "en-US"})
    table = ContributionTable()
    with urlopen(request, timeout=30) as response:
        table.feed(response.read().decode())
    days = table.days
    if (len(days) != len(table.cells) or not 364 <= len(days) <= 372
            or (max(days) - min(days)).days + 1 != len(days)):
        raise ValueError("Incomplete GitHub contribution calendar")
    return days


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


def card(title, width, height, body, padding=0):
    outer_width, outer_height = width + 2*padding, height + 2*padding
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-padding} {-padding} {outer_width} {outer_height}" width="{outer_width}" height="{outer_height}" role="img">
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


LEVELS = ["#352347", "#7851af", "#b579ec", "#ff94c5", "#ffdc8b"]
GRID_X = 55
PITCH = 14
TOP_GRID = 93
BOTTOM_GRID = 225


def snake_route(food, columns, compact):
    """Sweep each week once, turning at the outermost occupied row of either adjacent week."""
    path = []

    def move_to(x, y):
        if not path:
            path.append((x, y))
            return
        x0, y0 = path[-1]
        steps = ceil((abs(x-x0) + abs(y-y0)) / PITCH)
        for i in range(1, steps+1):
            path.append((round(x0 + (x-x0)*i/steps), round(y0 + (y-y0)*i/steps)))

    for top in ([TOP_GRID, BOTTOM_GRID] if compact else [TOP_GRID]):
        weeks = defaultdict(list)
        for x, y in food.values():
            if top <= y < top + 7*PITCH:
                weeks[x].append(y)
        # Add gentle turns across long gaps where there is no food.
        for col in range(0, columns, 5):
            x = GRID_X + 6 + col*PITCH
            if x not in weeks:
                weeks[x].append(top + 6 + (2 if col % 2 else 4)*PITCH)
        right = GRID_X + 6 + (columns-1)*PITCH
        if right not in weeks:
            weeks[right].append(top + 6 + 3*PITCH)

        order = sorted(weeks, reverse=not compact or top == BOTTOM_GRID)
        entry = min(weeks[order[0]])
        if path:
            # Connect the two mobile grids outside the last column and its month label.
            move_to(right + PITCH, path[-1][1])
            move_to(right + PITCH, entry)
        move_to(order[0], entry)
        for i, x in enumerate(order):
            neighbor = weeks[order[i+1]] if i+1 < len(order) else []
            turn = min if i % 2 else max
            move_to(x, path[-1][1])
            move_to(x, turn(weeks[x] + neighbor))
    return path


def snake_animation(food, columns, compact):
    """Animate SVG transforms only. The unstyled and reduced-motion views show all days."""
    if not food:
        return ""
    path = snake_route(food, columns, compact)
    arrivals = {point: i for i, point in enumerate(path)}
    step = 0.125
    tail = ["#f3c4ff", "#e5a9ff", "#d68cff", "#c075fa", "#ac57ef", "#9543d8", "#8037b8", "#6e329b"]
    restore = len(path) + len(tail) + 2
    cycle = restore + 28
    duration = cycle * step

    def at(frame):
        return f"{100 * frame / cycle:.4f}%"

    motion = []
    turns = []
    direction = None
    for i, (x, y) in enumerate(path, start=1):
        moment = at(i)
        if i == 1:
            moment = "0%," + moment
        elif i == len(path):
            moment += ",100%"
        motion.append(f"{moment}{{transform:translate({x}px,{y}px)}}")
        if i < len(path):
            nx, ny = path[i]
            if nx != x:
                angle = 0 if nx > x else 180
            else:
                angle = 90 if ny > y else 270
            if angle != direction:
                turns.append(f"{moment}{{transform:rotate({angle}deg)}}")
                direction = angle

    css = [
        ".snake,.spark{display:none}",
        "@media (prefers-reduced-motion: no-preference){",
        ".snake,.spark{display:inline;opacity:0}",
        "@keyframes crawl{" + "".join(motion) + "}",
        f"@keyframes visible{{0%{{opacity:0}}{at(1)},{at(len(path))}{{opacity:1}}{at(len(path)+1)},100%{{opacity:0}}}}",
        "@keyframes turn{" + "".join(turns) + "}",
        f".snake{{animation:crawl {duration}s linear infinite,visible {duration}s linear infinite}}",
        f".face{{animation:turn {duration}s steps(1,end) infinite}}",
        f"@keyframes pop{{0%{{opacity:0;transform:scale(.5)}}{at(1)}{{opacity:1}}"
        f"{at(3)},100%{{opacity:0;transform:scale(1.6)}}}}",
    ]
    overlay = []
    for day, (x, y) in food.items():
        frame = arrivals[x, y] + 1
        refill = restore + 10*x/(72 + columns*PITCH)
        key = f"bite{frame}"
        css.extend([
            f"@keyframes {key}{{0%,{at(frame-.5)}{{opacity:1}}{at(frame)},{at(refill)}{{opacity:0}}"
            f"{at(refill+3)},100%{{opacity:1}}}}",
            f"#day-{day}{{animation:{key} {duration}s linear infinite}}",
        ])
        overlay.append(f'<g transform="translate({x} {y})"><g class="spark" '
                       f'style="animation:pop {duration}s linear {frame*step}s infinite">'
                       + rect(-8,-8,2,2,PINK) + rect(6,-8,2,2,GOLD)
                       + rect(-8,6,2,2,LILAC) + rect(6,6,2,2,PINK) + "</g></g>")
    css.append("}")
    for i in range(len(tail), 0, -1):
        size = 14 - 2*((i-1)//2)
        offset = -size//2
        tile = rect(offset, offset, size, size, tail[i-1], 3)
        tile += rect(offset+2, offset+2, size-4, 2, "#ffddfa", 1)
        overlay.append(f'<g class="snake" style="animation-delay:{i*step}s">{tile}</g>')
    face = pixels(-9, -9, [
        "..vvvvvv.....",
        ".vllwwwlv....",
        "vlwwbblwwv...",
        "vlwwbblwwv..t",
        "vllwwwwllvtt.",
        "vllwbblwwv..t",
        "vllwbblwwv...",
        ".vllllllv....",
        "..vvvvvv.....",
    ], {"v":"#7726b3", "l":"#e094ff", "w":"#ffe2ff", "b":INK, "t":PINK}, 2)
    overlay.append(f'<g class="snake"><g class="face">{face}</g></g>')
    return "<style>" + "\n".join(css) + "</style>" + "".join(overlay)


def calendar_grid(days, start, weeks, top, food):
    # Each column starts on Sunday, including partial weeks at the edges.
    body = []
    left, step = GRID_X, PITCH
    first_visible = max(start, min(days))
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        body.append(text(46, top + row*step + 10, label, 12, "#d6bfec", "end"))
    last_label = -4
    for col in range(weeks):
        x = left + col*step
        sunday = start + timedelta(weeks=col)
        for row in range(7):
            day = sunday + timedelta(days=row)
            if day not in days:
                continue
            month_start = day.day == 1 or (day == first_visible and day.day <= 14)
            if month_start and col - last_label >= 3 and col < weeks - 1:
                body.append(text(x, top - 9, day.strftime("%b"), 12, "#f2d8fb"))
                last_label = col
            count, level = days[day]
            y = top + row*step
            body.append(f'<g><title>{day} · {count}</title>')
            body.append(rect(x, y, 11, 11, LEVELS[0], 2))
            if level:
                food[day] = (x+6, y+6)
                body.append(f'<g id="day-{day}">')
                body.append(rect(x, y, 11, 11, LEVELS[level], 2))
                body.append(f'<path d="M{x+2} {y+2}h5" stroke="#fff" stroke-opacity=".45"/>')
                body.append("</g>")
            body.append("</g>")
    return "".join(body)


def calendar_card(days, compact=False, animated=False):
    first, last = min(days), max(days)
    sunday = first - timedelta(days=(first.weekday()+1) % 7)
    weeks = (last - sunday).days // 7 + 1
    columns = (weeks + 1)//2 if compact else weeks
    width = 72 + 14*columns
    height = 404 if compact else 254
    total = sum(count for count, _ in days.values())
    active = sum(count > 0 for count, _ in days.values())
    peak = max(days, key=lambda day: (days[day][0], day))
    span = f"{first:%b %d, %Y} – {last:%b %d, %Y}"
    clear = [(10,10,185,46), (width-185,10,width,46), (width//2-106,18,width//2+106,41)]
    body = [stars(width, 54, 23, clear),
            arcade(20, 21, "CONTRIBUTIONS", CREAM),
            text(width-20, 35, f"{total:,} in the last year", 16, GOLD, "end"),
            rect(0, 54, width, 2, "#83509a"), rect(0, 56, width, height-56, INK)]
    if not compact:
        body.extend([sparkle(215, 30, PINK), sparkle(width-230, 32, LILAC),
                     text(width//2, 34, span, 14, "#e5c6ff", "middle")])
        for i, color in enumerate([PINK, "#c980ce", "#aa65bc", "#764491", "#553169"]):
            body.append(rect(225 + 8*i, 31 - 4*i, 8, 3, color))
    food = {}
    body.append(calendar_grid(days, sunday, columns, TOP_GRID, food))
    if compact:
        body.append(calendar_grid(days, sunday+timedelta(weeks=columns), weeks-columns, BOTTOM_GRID, food))
    if animated:
        body.append(snake_animation(food, columns, compact))
    footer = 354 if compact else height - 20
    body.append(sparkle(20, footer-10, GOLD))
    summary = f"{active} active days"
    if total:
        summary += f"   ·   Peak of {days[peak][0]} on {peak:%b %d}"
    body.append(text(39, footer, summary, 14, "#f0dcff"))
    if compact:
        body.append(text(20, height-20, span, 12, "#dcc2ec"))
    legend = width-151
    body.append(text(legend-9, height-20, "Less", 13, LILAC, "end"))
    for level, color in enumerate(LEVELS):
        body.append(rect(legend + level*16, height-31, 13, 13, color, 2))
    body.append(text(legend+86, height-20, "More", 13, LILAC))
    return card(f"{total} contributions · {span} · {summary}", width, height, body)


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
    return card(", ".join(f"{name} {n}" for name,n in zip(labels,counts)), 360, 212, body, padding=3)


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
    return card(", ".join(f"{name} {share}%" for name,share in items), 360, 212, body, padding=3)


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
    labels = ["ALL TIME", "CURRENT", "BEST"] if compact else ["ALL TIME", "CURRENT STREAK", "BEST STREAK"]
    for i,(title, value) in enumerate(zip(labels, values)):
        center = 65 + 115*i if compact else 130 + 230*i
        body.append(arcade(center, 26, title, [LILAC,GOLD,LILAC][i], 2, "middle"))
        scale = min(3, 100 // (len(str(value))*6)) if compact else min(6, 180 // (len(str(value))*6))
        body.append(arcade(center, 55, value, CREAM, scale, "middle"))
        if compact:
            body.append(text(center, 94, "day streak" if i else "contributions", 13, "#f7c9ea", "middle"))
        elif i == 0:
            body.append(text(center, 109, "contributions", 15, "#f7c9ea", "middle"))
        else:
            unit = "day" if value == 1 else "days"
            body.append(text(center+len(str(value))*18+6, 93, unit, 16, "#f7c9ea"))
    current, best = (f"{n} day" if n == 1 else f"{n} days" for n in values[1:])
    title = f"{values[0]} contributions, current streak {current}, longest streak {best}"
    return card(title, 360 if compact else 720, 198, body)


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    streak_values = streaks()
    days = contributions()
    cards = {
        "activity": activity_card(public_stats()),
        "languages": language_card(languages()),
        "streaks": streak_card(streak_values),
        "streaks-mobile": streak_card(streak_values, compact=True),
        "calendar": calendar_card(days),
        "calendar-mobile": calendar_card(days, compact=True),
        "snake": calendar_card(days, animated=True),
        "snake-mobile": calendar_card(days, compact=True, animated=True),
    }
    for name, svg in cards.items():
        ET.fromstring(svg)
        (destination / f"{name}.svg").write_text(svg, encoding="utf-8")

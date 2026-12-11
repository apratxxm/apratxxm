"""Build apratxxm profile README panels (SVG) from GitHub data."""
import base64, hashlib, io, json, os, re, urllib.request, datetime as dt
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.environ.get("OUT_DIR", os.path.join(ROOT, "..", "..", "assets"))
os.makedirs(OUT, exist_ok=True)
QUERY = 'query{user(login:"apratxxm"){name bio location createdAt followers{totalCount} repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount nodes{name description stargazerCount isFork primaryLanguage{name color} languages(first:5,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}} bg:repository(name:"branchglance"){releases(first:1,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName isPrerelease}}} contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'

def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("set GITHUB_TOKEN")
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": QUERY}).encode(),
                                 headers={"Authorization": "bearer " + token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit("GraphQL error: %s" % body["errors"])
    return body["data"]["user"]

U = fetch()
_rel = (U.get("bg") or {}).get("releases", {}).get("nodes") or []
BG_TAG = (_rel[0]["tagName"] + (" alpha" if _rel[0]["isPrerelease"] or _rel[0]["tagName"].startswith("v0.") else "")) if _rel else "alpha"
C = U["contributionsCollection"]
DAYS = [d for w in C["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
WEEKS = C["contributionCalendar"]["weeks"]
REPOS = {r["name"]: r for r in U["repositories"]["nodes"]}

# ---------- palette ----------
BG = "#05070b"; CARD = "#06080e"; LINE = "#2b3650"; INK = "#ffffff"; DIM = "#b9c4d6"; FAINT = "#4b5563"
GREEN = "#4ade80"; PHOS = "#86efac"; PHOS_DIM = "#2f6b45"; CYAN = "#22d3ee"; GOLD = "#facc15"; AMBER = "#f59e0b"
WOOD = "#6b4428"; WOOD_D = "#4a2e1a"; WOOD_L = "#8a5a35"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

# ---------- 5x7 pixel font ----------
G = {
"A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110",
"C":"01110 10001 10000 10000 10000 10001 01110","D":"11110 10001 10001 10001 10001 10001 11110",
"E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
"G":"01110 10001 10000 10111 10001 10001 01111","H":"10001 10001 10001 11111 10001 10001 10001",
"I":"01110 00100 00100 00100 00100 00100 01110","J":"00111 00010 00010 00010 00010 10010 01100",
"K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
"M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 10001 11001 10101 10011 10001 10001",
"O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
"Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
"S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
"U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
"W":"10001 10001 10001 10101 10101 10101 01010","X":"10001 10001 01010 00100 01010 10001 10001",
"Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
"0":"01110 10011 10101 10101 10101 11001 01110","1":"00100 01100 00100 00100 00100 00100 01110",
"2":"01110 10001 00001 00010 00100 01000 11111","3":"11110 00001 00001 01110 00001 00001 11110",
"4":"00010 00110 01010 10010 11111 00010 00010","5":"11111 10000 11110 00001 00001 10001 01110",
"6":"00110 01000 10000 11110 10001 10001 01110","7":"11111 00001 00010 00100 01000 01000 01000",
"8":"01110 10001 10001 01110 10001 10001 01110","9":"01110 10001 10001 01111 00001 00010 01100",
" ":"00000 00000 00000 00000 00000 00000 00000",">":"11000 01100 00110 00011 00110 01100 11000",
".":"00000 00000 00000 00000 00000 01100 01100","%":"11001 11010 00010 00100 01000 01011 10011",
"-":"00000 00000 00000 01110 00000 00000 00000","/":"00001 00010 00010 00100 01000 01000 10000",
"·":"00000 00000 00000 00100 00000 00000 00000",":":"00000 01100 01100 00000 01100 01100 00000",
"@":"01110 10001 10111 10101 10111 10000 01110","+":"00000 00100 00100 11111 00100 00100 00000",
"'":"00100 00100 01000 00000 00000 00000 00000","→":"00000 00100 00010 11111 00010 00100 00000",
",":"00000 00000 00000 00000 00110 00100 01000","*":"00000 10101 01110 11111 01110 10101 00000","_":"00000 00000 00000 00000 00000 00000 11111","$":"00100 01111 10100 01110 00101 11110 00100",
}

def pw(s, px):  # pixel text width
    return len(s) * 6 * px - px

def ptext(s, x, y, px, fill, extra=""):
    d = []
    for i, ch in enumerate(s.upper()):
        rows = G.get(ch, G[" "]).split()
        for r, row in enumerate(rows):
            c = 0
            while c < 5:
                if row[c] == "1":
                    run = 1
                    while c + run < 5 and row[c + run] == "1":
                        run += 1
                    d.append(f"M{x + (i*6 + c)*px} {y + r*px}h{run*px}v{px}h-{run*px}z")
                    c += run
                else:
                    c += 1
    return f'<path d="{"".join(d)}" fill="{fill}" shape-rendering="crispEdges" {extra}/>'

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def wrap(s, n):
    out, cur = [], ""
    for w in s.split():
        if len(cur) + len(w) + (1 if cur else 0) > n:
            out.append(cur); cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    return out + ([cur] if cur else [])

def svg(w, h, body, label, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><style>.s{{font-family:{SANS}}}{style}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n')

def save(name, s):
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(s)

def card(w, h, fill=CARD):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="{fill}" stroke="{LINE}"/>'

# The whole type scale. Pixel: 2 titles, 3 sections and stats, 4 headline numbers. Sans: the three below.
NAME, LEAD, BODY, NOTE = 46, 30, 20, 18
PAD, PAD_M = 32, 24      # inside every panel: desktop, phone
WIDE, SLIM = 840, 420    # every panel is drawn twice, so phone text is never a shrunken desktop

def t(x, y, s, size=None, fill=DIM, w=400, anchor="start"):
    return f'<text x="{x:g}" y="{y:g}" class="s" font-size="{size or NOTE}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>'

def size(m):
    global NAME, LEAD, BODY, NOTE
    NAME, LEAD, BODY, NOTE = (34, 27, 20, 18) if m else (46, 30, 20, 18)
    return (SLIM, PAD_M) if m else (WIDE, PAD)

def fn(name, m):
    return f"{name}-m.svg" if m else f"{name}.svg"

def kfmt(n):
    return f"{n/1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)

GL = '<filter id="gl" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="7"/></filter>'

def glow(shape, o=.75):
    """The same shape blurred underneath itself."""
    return f'<g filter="url(#gl)" opacity="{o}">{shape}</g>{shape}'

# ---------- stats ----------
counts = [d["contributionCount"] for d in DAYS]
today = DAYS[-1]
best = cur = run = 0
for c in counts:
    run = run + 1 if c else 0
    best = max(best, run)
i = len(counts) - 1
if counts[i] == 0:
    i -= 1
while i >= 0 and counts[i]:
    cur += 1; i -= 1
_lang = {}
for _r in REPOS.values():
    if _r["isFork"]:
        continue
    for _e in _r["languages"]["edges"]:
        _n = _e["node"]["name"]; _c, _sz = _lang.get(_n, (_e["node"]["color"] or "#8b949e", 0))
        _lang[_n] = (_c, _sz + _e["size"])
_tot = sum(v[1] for v in _lang.values()) or 1
LANG_PILLS = [(f"{n} {max(1, round(sz * 100 / _tot))}%", c) for n, (c, sz) in sorted(_lang.items(), key=lambda kv: -kv[1][1])[:4]]
TOTAL = C["contributionCalendar"]["totalContributions"]
COMMITS = C["totalCommitContributions"]; PRS = C["totalPullRequestContributions"]
STARS = sum(r["stargazerCount"] for r in REPOS.values() if not r["isFork"])
NREPOS = sum(1 for r in REPOS.values() if not r["isFork"] and r["name"] != "apratxxm")
ACTIVE = sum(1 for c in counts if c)
BUSIEST = max(counts)
LAST30 = sum(counts[-30:])
STAMP = dt.date.fromisoformat(today["date"]).strftime("%b %d, %Y")

# ================= 1. HERO: pixel room + Legion monitor =================
def sig_path_d(grid, ox, oy, cell):
    d = []
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            if row[c] == "1":
                k = c
                while k < len(row) and row[k] == "1":
                    k += 1
                d.append(f"M{ox+c*cell:g} {oy+r*cell:g}h{(k-c)*cell:g}v{cell:g}h-{(k-c)*cell:g}z")
                c = k
            else:
                c += 1
    return "".join(d)

LOGO_IN = ('<rect x="12" y="9" width="22" height="22" rx="4" fill="#0A66C2"/><rect x="16" y="17" width="3" height="10" fill="#fff"/><rect x="16" y="12.5" width="3" height="3" fill="#fff"/>'
           '<path d="M21 17h3v1.4c.6-1 1.6-1.6 3-1.6 2.2 0 3 1.4 3 3.6V27h-3v-5.8c0-1.2-.4-1.8-1.4-1.8s-1.6.7-1.6 1.9V27h-3z" fill="#fff"/>')
LOGO_MAIL = f'<rect x="12" y="12" width="22" height="16" rx="2" fill="none" stroke="{INK}" stroke-width="2"/><path d="M13 13l10 8 10-8" fill="none" stroke="{INK}" stroke-width="2"/>'
LOGO_CV = f'<path d="M15 9h11l6 6v16H15z" fill="none" stroke="{INK}" stroke-width="2"/><path d="M19 19h9M19 23h9M19 27h6" stroke="{INK}" stroke-width="2"/>'

def chip(x, y, w, label, logo):
    """A 48 px link button. With no label (phones) it is just the logo."""
    out = f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="46" rx="10" fill="{CARD}" stroke="{INK}" stroke-width="2"/><g transform="translate({x+(6 if label else w/2-23)},{y+4})">{logo}</g>'
    return out + (t(x + 54, y + 31, label, BODY, INK, 700) if label else "")

def hero():
    W, H, RH = 840, 562, 400
    FLOOR = 346
    b = [f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
         f'<filter id="ng" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="3"/></filter><filter id="ng2" x="-40%" y="-80%" width="180%" height="260%"><feGaussianBlur stdDeviation="14"/></filter>'
         f'<filter id="rgb" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'
         f'<linearGradient id="gloss" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".05"/><stop offset=".4" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
         '']
    # wall
    b.append(f'<rect width="{W}" height="{RH}" fill="#1b2233"/>')
    b += [f'<rect x="{x}" y="0" width="22" height="{FLOOR}" fill="#1f2740"/>' for x in range(0, W, 44)]
    b.append(f'<rect width="{W}" height="{FLOOR}" fill="#02030a" opacity=".5"/>')
    # small window, left
    wx, wy, ww, wh = 56, 86, 112, 96
    b.append(f'<rect x="{wx-6}" y="{wy-6}" width="{ww+12}" height="{wh+12}" fill="#111622"/><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#24304d"/>')
    for x, y in [(66, 96), (140, 100), (152, 150), (84, 160), (118, 132)]:
        b.append(f'<rect x="{x}" y="{y}" width="2" height="2" fill="#c7d2fe"/>')
    b.append(f'<rect x="134" y="104" width="14" height="14" fill="#fef3c7"/><rect x="139" y="104" width="9" height="9" fill="#24304d"/>')
    b.append(f'<rect x="{wx+ww//2-2}" y="{wy}" width="4" height="{wh}" fill="#111622"/><rect x="{wx}" y="{wy+wh//2-2}" width="{ww}" height="4" fill="#111622"/>')
    b.append(f'<rect x="{wx-14}" y="{wy+wh+6}" width="{ww+28}" height="8" fill="{WOOD_L}"/><rect x="{wx-14}" y="{wy+wh+14}" width="{ww+28}" height="3" fill="{WOOD_D}"/>')
    # plant on the sill
    py = wy + wh + 6
    b.append(f'<rect x="66" y="{py-18}" width="20" height="18" fill="#b45f3c"/><rect x="64" y="{py-20}" width="24" height="4" fill="#c2703f"/>')
    b.append(f'<rect x="74" y="{py-44}" width="4" height="24" fill="#22c55e"/><rect x="78" y="{py-38}" width="10" height="4" fill="#22c55e"/><rect x="64" y="{py-32}" width="10" height="4" fill="#16a34a"/><rect x="78" y="{py-48}" width="8" height="4" fill="#16a34a"/>')
    # clock, poster, bookshelf (right wall)
    b.append('<rect x="726" y="40" width="44" height="44" rx="22" fill="#111622"/><rect x="730" y="44" width="36" height="36" rx="18" fill="#f5ecd7"/>')
    b.append('<rect x="747" y="50" width="3" height="13" fill="#1b2233"/><rect x="747" y="61" width="11" height="3" fill="#1b2233"/>')
    b.append('<rect x="604" y="58" width="52" height="56" fill="#111622"/><rect x="608" y="62" width="44" height="48" fill="#0B0B0D"/>')
    mark = ["PPPPPPPP...", "PPPPPPPP...", "...........", "LLLLLLLLLLL", "LLLLLLLLLLL", "LL.PPPPPPPP", "LL..PPPPPPP", "...........", "PPPPPPPPP..", "PPPPPPP...."]
    for rr, row in enumerate(mark):
        for cc, ch in enumerate(row):
            if ch != ".":
                b.append(f'<rect x="{610+cc*4}" y="{66+rr*4}" width="4" height="4" fill="{"#B9ADF5" if ch == "L" else "#F2F0EA"}"/>')
    books = [("#3572A5", 46, 18), ("#3572A5", 40, 14), ("#f1e05a", 34, 12), ("#3178c6", 38, 12), ("#e34c26", 30, 11), ("#663399", 36, 11), ("#F05138", 28, 10)]
    x = 664
    for col, h, w in books:
        b.append(f'<rect x="{x}" y="{156-h}" width="{w}" height="{h}" fill="{col}"/><rect x="{x}" y="{156-h+6}" width="{w}" height="3" fill="#000" fill-opacity=".25"/>')
        x += w + 3
    b.append(f'<rect x="{x+6}" y="140" width="16" height="8" fill="{GOLD}"/><rect x="{x+10}" y="148" width="8" height="4" fill="#ca8a04"/><rect x="{x+6}" y="152" width="16" height="4" fill="#ca8a04"/>')
    b.append(f'<rect x="652" y="156" width="160" height="8" fill="{WOOD_L}"/><rect x="652" y="164" width="160" height="3" fill="{WOOD_D}"/>')
    # floor: two plank lanes
    b.append(f'<rect y="{FLOOR}" width="{W}" height="{RH-FLOOR}" fill="#3a2618"/>')
    b += [f'<rect x="0" y="{y}" width="{W}" height="3" fill="#2b1b11"/>' for y in (FLOOR, FLOOR + 27)]
    b += [f'<rect x="{x}" y="{y}" width="3" height="24" fill="#2b1b11"/>' for y, xs in ((FLOOR + 3, (140, 420, 700)), (FLOOR + 30, (280, 560))) for x in xs]
    b.append(f'<rect y="{FLOOR}" width="{W}" height="{RH-FLOOR}" fill="#02030a" opacity=".45"/>')
    # floor lamp
    b.append(f'<rect x="196" y="150" width="40" height="20" fill="#fcd34d"/><rect x="214" y="170" width="4" height="{FLOOR-176}" fill="#475569"/><rect x="202" y="{FLOOR-6}" width="28" height="6" fill="#475569"/>')
    # desk
    DY = 302
    b.append(f'<rect x="250" y="{DY}" width="530" height="9" fill="{WOOD_L}"/><rect x="250" y="{DY+9}" width="530" height="4" fill="{WOOD_D}"/>')
    b += [f'<rect x="{x}" y="{DY+13}" width="9" height="{FLOOR-DY-13}" fill="{WOOD_D}"/>' for x in (262, 762)]
    # turn the lights off, then let the lamp, the monitor, the laptop and the neon light the room
    pools = [("lamp", 216, 165, 230, "#ffb347", .62), ("mon", 420, 190, 300, "#6f4bff", .5), ("lap", 690, 250, 150, "#ff7a3c", .3), ("neon", 420, 60, 230, "#9b7bff", .45), ("moon", 112, 130, 120, "#6fa8ff", .3)]
    for n, x, y, r, c, o in pools:
        b.append(f'<radialGradient id="p{n}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}"><stop stop-color="{c}" stop-opacity="{o}"/><stop offset=".45" stop-color="{c}" stop-opacity="{o*.35:.2f}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
                 f'<rect width="{W}" height="{RH}" fill="url(#p{n})" style="mix-blend-mode:screen"/>')
    b.append('<rect x="196" y="150" width="40" height="20" fill="#ffe9a8"/><rect x="196" y="150" width="40" height="20" fill="#ffc94d" filter="url(#ng2)"/>')
    for k, (x, y) in enumerate(((180, 210), (236, 232), (204, 262), (252, 196), (168, 250), (226, 288), (262, 250), (190, 310))):
        b.append(f'<rect x="{x}" y="{y}" width="3" height="3" fill="#ffd98a" class="du" style="animation-delay:-{k*.9:.1f}s"/>')
    # pixel neon signature
    mode = os.environ.get("SIGN", "neon")
    sig_px = os.path.join(SRC, "signature_px.txt")
    if mode == "neon" and os.path.exists(sig_px):
        grid = open(sig_px).read().split()
        cell = 2.3; gw_ = len(grid[0]) * cell
        ox, oy = 420 - gw_ / 2, 9
        d = sig_path_d(grid, ox, oy, cell)
        steps = 24
        vals = ";".join(str(round((gw_ + 8) * i / steps)) for i in range(steps + 1))
        b.append(f'<clipPath id="wr"><rect x="{ox-4:g}" y="0" width="{gw_+8:g}" height="{RH}"><animate attributeName="width" values="{vals}" dur="2.4s" begin="0s" fill="freeze" calcMode="discrete"/></rect></clipPath>')
        b.append(f'<g clip-path="url(#wr)" class="nf"><path d="{d}" fill="#8f7ff0" filter="url(#ng)" opacity="1"/><path d="{d}" fill="#7a5cff" filter="url(#ng2)"/><path d="{d}" fill="#b9a8ff" filter="url(#ng)"/><path d="{d}" fill="#ffffff" shape-rendering="crispEdges"/></g>')
    else:
        name = "APRATIM PANDEY"; px = 3; nw = pw(name, px); nx = 420 - nw // 2
        b.append(f'<rect x="{nx-16}" y="30" width="{nw+32}" height="41" fill="#111622"/><rect x="{nx-12}" y="34" width="{nw+24}" height="33" fill="#f5ecd7"/>')
        b.append(ptext(name, nx, 40, px, "#1b2233"))
    # Legion monitor: RGB rear glow, thin bezel, chin, slim neck, wide base
    mx, my, mw, mh = 270, 120, 300, 162
    b.append(f'<rect x="{mx+20}" y="{my+20}" width="{mw-40}" height="{mh-30}" rx="20" fill="#8f7ff0" opacity="1" filter="url(#rgb)" class="rgb"/>')
    b.append(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="4" fill="#0b0b0f" stroke="#26262e" stroke-width="2"/>')
    sx, sy, sw, sh = mx + 5, my + 5, mw - 10, mh - 20
    b.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="#0d1117"/>')
    b.append(ptext("LEGION", mx + mw // 2 - pw("LEGION", 1) // 2, my + mh - 11, 1, "#4b4b57"))
    # stand
    b.append(f'<rect x="{mx+mw//2-9}" y="{my+mh}" width="18" height="{DY-my-mh-4}" fill="#2a2a33"/><rect x="{mx+mw//2-3}" y="{my+mh+6}" width="6" height="10" fill="#0b0b0f"/>')
    b.append(f'<path d="M{mx+mw//2-58} {DY}L{mx+mw//2-46} {DY-5}H{mx+mw//2+46}L{mx+mw//2+58} {DY}Z" fill="#1c1c22"/>')
    # monitor screen: stats
    for k, (lab, val) in enumerate((("CONTRIBS", f"{TOTAL:,}"), ("REPOS", str(NREPOS)))):
        cx = sx + sw // 2; cy = sy + 14 + k * 64
        b.append(ptext(val, cx - pw(val, 4) // 2, cy, 4, INK))
        b.append(ptext(lab, cx - pw(lab, 2) // 2, cy + 34, 2, DIM))
    b.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#gloss)"/>')
    # mug on desk
    b.append(f'<rect x="566" y="{DY-16}" width="14" height="16" fill="#e5e7eb"/><rect x="580" y="{DY-12}" width="4" height="8" fill="none" stroke="#e5e7eb" stroke-width="2"/>')
    b.append(f'<g class="st"><rect x="570" y="{DY-26}" width="2" height="7" fill="#e5e7eb" fill-opacity=".5"/><rect x="575" y="{DY-30}" width="2" height="8" fill="#e5e7eb" fill-opacity=".5"/></g>')
    # laptop: Claude Code terminal with the Branchglance widget pinned on top
    lx, ly, lw, lh = 614, 198, 150, 94
    b.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="4" fill="#18181b" stroke="#3f3f46" stroke-width="2"/>')
    b.append(f'<rect x="{lx-14}" y="{DY-5}" width="{lw+28}" height="5" fill="#52525b"/><rect x="{lx+lw//2-14}" y="{DY-5}" width="28" height="2" fill="#71717a"/>')
    tx_, ty_, tw_, th_ = lx + 4, ly + 4, lw - 8, lh - 8
    b.append(f'<rect x="{tx_}" y="{ty_}" width="{tw_}" height="{th_}" fill="#141413"/>')
    CL = "#D97757"
    b.append(f'<rect x="{tx_+4}" y="{ty_+5}" width="84" height="18" fill="none" stroke="{CL}" stroke-width="1.5"/>')
    b.append(ptext("* CLAUDE CODE", tx_ + 9, ty_ + 11, 1, CL))
    for k, wdt in enumerate((80, 60, 72, 44)):
        b.append(f'<rect x="{tx_+6}" y="{ty_+30+k*8}" width="{wdt}" height="3" fill="#57534e"/>')
    b.append(f'<rect x="{tx_+4}" y="{ty_+th_-16}" width="{tw_-8}" height="12" fill="none" stroke="#57534e"/>')
    b.append(ptext(">", tx_ + 8, ty_ + th_ - 13, 1, "#a8a29e"))
    b.append(f'<rect x="{tx_+16}" y="{ty_+th_-13}" width="4" height="7" fill="#e7e5e4" class="bl"/>')
    gx_, gy_ = tx_ + tw_ - 46, ty_ + 4
    b.append(f'<rect x="{gx_}" y="{gy_}" width="44" height="40" rx="2" fill="#0B0B0D" stroke="#B9ADF5" stroke-opacity=".7"/>')
    b.append(f'<rect x="{gx_+4}" y="{gy_+4}" width="18" height="2" fill="#6366f1"/><rect x="{gx_+27}" y="{gy_+4}" width="12" height="2" fill="#f97316"/>')
    for k, (dot, bar) in enumerate(((GREEN, 26), (AMBER, 18), (GREEN, 28), ("#818cf8", 22))):
        yy = gy_ + 10 + k * 7
        b.append(f'<rect x="{gx_+4}" y="{yy}" width="3" height="3" fill="{dot}" class="{"bl" if dot == AMBER else ""}"/><rect x="{gx_+10}" y="{yy}" width="{bar}" height="3" fill="#3f3f46"/>')
    # sleeping dog
    dx, dy = 668, FLOOR
    DOG, EAR, BELLY = "#b7793f", "#6b3f1d", "#f3e2c7"
    b.append(f'<rect x="{dx}" y="{dy-18}" width="50" height="18" fill="{DOG}"/><rect x="{dx+6}" y="{dy-6}" width="34" height="6" fill="{BELLY}"/>')
    b.append(f'<rect x="{dx+46}" y="{dy-22}" width="22" height="18" fill="{DOG}"/><rect x="{dx+64}" y="{dy-14}" width="8" height="8" fill="{BELLY}"/><rect x="{dx+70}" y="{dy-12}" width="3" height="3" fill="#1c1917"/>')
    b.append(f'<rect x="{dx+48}" y="{dy-22}" width="7" height="16" fill="{EAR}"/><rect x="{dx+58}" y="{dy-15}" width="5" height="2" fill="#1c1917"/>')
    b.append(f'<rect x="{dx-10}" y="{dy-16}" width="12" height="4" fill="{DOG}" class="tw"/><rect x="{dx+8}" y="{dy-3}" width="10" height="3" fill="{DOG}"/><rect x="{dx+36}" y="{dy-3}" width="10" height="3" fill="{DOG}"/>')
    b.append(f'<g class="zz">{ptext("Z", dx+70, dy-44, 2, "#94a3b8")}{ptext("Z", dx+84, dy-56, 1, "#94a3b8")}</g>')
    b.append(f'<rect y="{RH-2}" width="{W}" height="2" fill="#2b1b11"/>')
    room = "".join(b)
    style = ("@keyframes du{0%{transform:translateY(8px);opacity:0}50%{opacity:.8}100%{transform:translateY(-22px);opacity:0}}.du{animation:du 7s linear infinite}@keyframes bl{50%{opacity:.15}}.bl{animation:bl 1.2s steps(1) infinite}"
             "@keyframes zz{0%{transform:translate(0,6px);opacity:0}40%{opacity:1}100%{transform:translate(6px,-8px);opacity:0}}.zz{animation:zz 3s ease-in-out infinite}"
             "@keyframes st{0%{transform:translateY(4px);opacity:0}50%{opacity:1}100%{transform:translateY(-6px);opacity:0}}.st{animation:st 2.4s ease-in-out infinite}"
             "@keyframes tw{50%{transform:translateY(-2px)}}.tw{animation:tw 1.6s steps(1) infinite}"
             "@keyframes rgb{0%,100%{fill:#8f7ff0}33%{fill:#22d3ee}66%{fill:#f472b6}}.rgb{animation:rgb 9s linear infinite}"
             "@keyframes nf{0%,91%,93%,95%,100%{opacity:1}92%,94%{opacity:.55}}.nf{animation:nf 6s 3s infinite}")
    for m in (False, True):
        w, pad = size(m)
        rh = 290 if m else RH          # the phone gets a closer crop of the room
        view = "240 0 580 400" if m else f"0 0 {W} {RH}"
        lines = (["Applied AI engineer.", "I fine-tune models, build", "LLM tools and measure", "whether they work."] if m else
                 ["Applied AI engineer. I fine-tune models, build", "LLM tools and measure whether they work."])
        c = [t(pad, 58 if m else 70, "Apratim Pandey", NAME, INK, 800)]
        y = 102 if m else 114
        c += [t(pad, y + k * 32, l, 22 if m else 24, INK) for k, l in enumerate(lines)]
        y += len(lines) * 32 + 8
        c += [t(pad, y, "Open to AI/ML and software roles", BODY, GREEN, 700), t(pad, y + 30, "CS at Manipal Jaipur, class of 2027", BODY)]
        ih = y + 30 + pad              # the intro ends here and the room starts
        h = ih + rh
        bw = 56 if m else 164
        by = [24, 92, 160] if m else [32, 100, 168]
        bx = w - pad - bw
        c += [chip(bx, by[0], bw, "" if m else "Resume", t(17, 26, "CV", BODY, INK, 700, "start").replace('x="17"', 'x="23" text-anchor="middle"').replace(' text-anchor="start"', "") if m else LOGO_CV),
              chip(bx, by[1], bw, "" if m else "LinkedIn", LOGO_IN), chip(bx, by[2], bw, "" if m else "Email", LOGO_MAIL)]
        frame = f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="none" stroke="{LINE}"/>'
        base = f'<rect width="{w}" height="{h}" rx="12" fill="{CARD}"/>'
        lx = w * 3 // 4
        y1, y2 = by[1] - 10, by[2] - 10
        room_svg = f'<clipPath id="o"><rect width="{w}" height="{h}" rx="12"/></clipPath><g clip-path="url(#o)"><svg y="{ih}" width="{w}" height="{rh}" viewBox="{view}">{room}</svg></g>'
        for name, box, body, label, st in (
            ("hero-name", (0, 0, lx, y1), None, "Apratim Pandey", ""), ("hero-resume", (lx, 0, w - lx, y1), None, "Resume", ""),
            ("hero-pitch", (0, y1, lx, y2 - y1), None, " ".join(lines), ""), ("hero-linkedin", (lx, y1, w - lx, y2 - y1), None, "LinkedIn", ""),
            ("hero-roles", (0, y2, lx, ih - y2), None, "Open to AI/ML and software roles. CS at Manipal Jaipur, class of 2027.", ""), ("hero-email", (lx, y2, w - lx, ih - y2), None, "Email", ""),
            ("hero", (0, ih, w, rh), base + room_svg + frame, f"Pixel room with a monitor showing {TOTAL:,} contributions and {NREPOS} repos.", style)):
            one = svg(box[2], box[3], body or base + "".join(c) + frame, label, st)
            save(fn(name, m), one.replace(f'viewBox="0 0 {box[2]} {box[3]}"', 'viewBox="%d %d %d %d" preserveAspectRatio="none"' % box, 1))


# ================= 3. SIGNAL RUN =================
def stat(x, y, val, lab, px, fill=INK):
    out = ptext(val, round(x), y, px, fill)
    for k, l in enumerate(lab.split("|")):
        out += t(x, y + px * 7 + 30 + k * 23, l)
    return out

def H0(y, m, pad):
    return y + (28 + 53 if m else 35 + 30) + pad

def signal(m):
    W, pad = size(m)
    weeks = WEEKS[-26:]
    cs = 11 if m else 22
    step = (W - 2 * pad - cs) / (len(weeks) - 1); run_s = 7.0
    head, gy = heading("FLIGHT PATH", m, "last 6 months")
    ch = 11 if m else 13; sv = ch + (4.5 if m else 5)
    gw = W - 2 * pad; k = .8 if m else 1.5
    lv = {"NONE": "#131a27", "FIRST_QUARTILE": "#0f6b3a", "SECOND_QUARTILE": "#16a34a", "THIRD_QUARTILE": "#34d36b", "FOURTH_QUARTILE": "#7dffa5"}
    cells = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            r = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            x = pad + wi * step; y = gy + r * sv
            on = d["contributionLevel"] != "NONE"
            cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{ch}" rx="2" fill="{lv[d["contributionLevel"]]}"' + (f' class="e" style="animation-delay:{run_s*(x-pad)/gw:.2f}s"/>' if on else '/>'))
    grid_b = gy + 6 * sv + ch
    sy = gy + 3 * sv + ch / 2 - 7.5 * k
    ship = (f'<g transform="scale({k})"><path d="M0 0h6v3h6v3h6v6h-6v3h-6v3H0v-3h3v-3H0V3h3V0z" fill="{CYAN}"/>'
            f'<path d="M9 6h6v6H9z" fill="#fff"/><path d="M-6 6h6v6h-6z" fill="{AMBER}" class="fl"/><path d="M22 6.500h26v2H22z" fill="#fff" class="fl"/><path d="M18 5h34v5H18z" fill="{CYAN}" opacity=".35" class="fl"/></g>')
    y = round(grid_b + 32); col = gw / 3
    stats = [(str(LAST30), "contribs|in 30 days" if m else "contributions in 30 days", INK), (str(PRS), "pull|requests" if m else "pull requests in a year", INK), (str(BUSIEST), "hi-score|in a day" if m else "hi-score in one day", GOLD)]
    import random
    rnd = random.Random(7)
    stars = "".join(f'<rect x="{rnd.randrange(8, W-8)}" y="{rnd.randrange(8, int(y+90))}" width="2" height="2" fill="#fff" opacity="{rnd.choice((.15,.25,.45))}"/>' for _ in range(40 if m else 110))
    b = [stars, head] + cells + [f'<g class="ship" style="transform:translate({pad-24*k:.1f}px,{sy:.1f}px)">{ship}</g>']
    b += [stat(pad + i * col, y, v, l, 4 if m else 5, f) for i, (v, l, f) in enumerate(stats)]
    H = H0(y, m, pad)
    style = (f"@keyframes fly{{from{{transform:translate({pad-24*k:.1f}px,{sy:.1f}px)}}to{{transform:translate({W-pad+6*k:.1f}px,{sy:.1f}px)}}}}.ship{{animation:fly {run_s}s linear infinite}}"
             f"@keyframes eat{{0%{{opacity:1}}1%,9%{{opacity:.15}}16%,100%{{opacity:1}}}}.e{{animation:eat {run_s}s linear infinite}}@keyframes fl{{50%{{opacity:.3}}}}.fl{{animation:fl .2s steps(1) infinite}}")
    save(fn("signal", m), svg(W, H, card(W, H) + "".join(b), f"Flight path: a pixel ship flies over the last 6 months of contributions. {LAST30} in the last 30 days, {PRS} pull requests, {BUSIEST} on the best day.", style))

# ================= 4. section headers =================
def heading(label, m, note=""):
    """Returns the heading and the y where the panel's content starts."""
    W, pad = size(m); px = 3 if m else 4
    b = ptext("> " + label, pad, pad + 4, px, GREEN)
    if note:
        b += t(W - pad, pad + 4 + 7 * px - 2, note, anchor="end")
    return b, pad + 4 + 7 * px + (30 if m else 36)

def arrow(x, y, col=DIM):
    """A north-east pixel arrow: this panel is a link."""
    return f'<path d="M{x+4} {y}h12v12h-3v-7h-2v2h-2v2h-2v2h-2v2h-2v2h-3v-3h2v-2h2v-2h2v-2h2v-2h2v-1h-6z" fill="{col}" shape-rendering="crispEdges"/>'

# ================= 5. project cards =================
# 12x12 icons, one per project, each a picture of what it does
ICONS = {
 "SoundCanvas": ("#fbbf24", "............ ......##.... ......##.... ...##.##.... ...##.##.##. ...##.##.##. ##.##.##.##. ##.##.##.##. ##.##.##.##. ##.##.##.##. ##.##.##.##. ............"),
 "Fever Dream": ("#fb7185", "............ ............ ..########.. .##########. ###.####.### ##...###..## ###.####.### ############ ####....#### ###......### .##......##. ............"),
}

def icon(repo, x, y, px):
    col, rows = ICONS[repo]
    d = "".join(f"M{x+c*px:g} {y+r*px:g}h{px}v{px}h-{px}z" for r, row in enumerate(rows.split()) for c, ch in enumerate(row) if ch == "#")
    return col, f'<path d="{d}" fill="{col}" shape-rendering="crispEdges"/>'

def pcard(name, title, desc, m, right=False, tech=""):
    """A public repo gets an arrow. Work that is not public says so and gets no link."""
    size(m)
    full, gap, pad = (210, 6, 15) if m else (420, 8, 28)
    W = full - gap; px = 3 if m else 4; isz = px * 12
    H = 264 if m else 222
    r = REPOS.get(title)
    col, ic = icon(title, pad, pad, px)
    y = pad + isz + 36
    b = [card(W, H), ic, t(pad, y, title, BODY, INK, 700)]
    meta = tech or (r["primaryLanguage"] or {}).get("name", "")
    if r:
        b.append(arrow(W - pad - 17, pad + 4, INK))
    b.append(t(pad, H - pad, meta if r else ("not public yet" if m else meta + ", not public yet")))
    b += [t(pad, y + 28 + j * 24, l, NOTE, "#e3e9f2") for j, l in enumerate(wrap(desc, 21 if m else 42))]
    save(fn(name, m), svg(full, H + 2 * gap, f'<g transform="translate({gap if right else 0},0)">' + "".join(b) + "</g>", f"{title}: {desc}"))

LAV = "#B9ADF5"; PAPER = "#F2F0EA"

def brand_inner(path):
    t = open(os.path.join(SRC, path), encoding="utf-8").read()
    return t

def icon_tile(x, y, size):
    t = brand_inner("icon-tile.svg")
    inner = t[t.index(">", t.index("<svg")) + 1: t.rindex("</svg>")]
    inner = re.sub(r"<title>.*?</title>", "", inner)
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 196.4694 196.4694">{inner}</svg>'

def lockup(x, y, h):
    """Mark and name on one line. No tile: it is black on black, so it only reads as a stray gap."""
    inner = re.search(r"<g .*?</g>", brand_inner("icon-tile.svg"), re.S).group(0)
    mw = h * 196.4694 / 169.2452
    wh = h * .91; cap = wh * 178 / 228      # the letters above the baseline, centred on the mark
    return (f'<svg x="{x}" y="{y}" width="{mw:.1f}" height="{h}" viewBox="0 0 196.4694 169.2452">{inner}</svg>'
            + wordmark(x + mw + 12, round(y + (h - cap) / 2, 1), wh)[0])

def wordmark(x, y, h):
    t = brand_inner("wordmark.svg")
    path = re.search(r"<path .*?/>", t, re.S).group(0)
    w = h * 1609 / 228
    return f'<svg x="{x}" y="{y}" width="{w:.1f}" height="{h}" viewBox="0 0 1609 228">{path}</svg>', w

# Branchglance's README images sit on a wallpaper. Cut to the app itself; an unknown size is used whole.
CROP = {("widget.png", (1920, 1240)): (233, 0, 1687, 1092), ("widget.png", (912, 702)): (36, 36, 876, 665)}

def mat(im):
    """The box inside a plain-coloured frame around a screenshot, or None. Keeps a resized screenshot from showing its frame."""
    W, H = im.size
    px, c = im.load(), im.getpixel((6, H // 2))
    def run(at, n):
        k = 6
        while k < n // 4 and at(k) == c:
            k += 1
        return k
    l, r = run(lambda k: px[k, H // 2], W), run(lambda k: px[W - 1 - k, H // 2], W)
    u, d = run(lambda k: px[W // 2, k], H), run(lambda k: px[W // 2, H - 1 - k], H)
    return (l, u, W - r, H - d) if min(l, r, u, d) > 12 and max(l, r, u, d) < min(W, H) // 8 else None

def shot(fname, w, h, crop_h_ratio):
    live = {"widget.png": "docs/images/widget.png"}.get(fname)
    im = None
    if live:
        try:
            with urllib.request.urlopen("https://raw.githubusercontent.com/apratxxm/branchglance/master/" + live, timeout=30) as resp:
                im = Image.open(io.BytesIO(resp.read())).convert("RGB")
        except Exception as exc:
            print("screenshot fallback:", fname, exc)
    if im is None:
        im = Image.open(os.path.join(SRC, fname)).convert("RGB")
    box = CROP.get((fname, im.size)) or mat(im)
    if box:
        im = im.crop(box)
    ch = int(im.width * crop_h_ratio)
    im = im.crop((0, 0, im.width, min(ch, im.height))).resize((int(w * 1.8), int(h * 1.8)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=82, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()

def film(x, y, w, h):
    """Branchglance's own README animation, fetched live and placed over the screenshot slot. Returns (svg, css), or None to keep the still."""
    try:
        with urllib.request.urlopen("https://raw.githubusercontent.com/apratxxm/branchglance/master/docs/images/widget.svg", timeout=30) as resp:
            src = resp.read().decode("utf-8")
        head, css, body = re.fullmatch(r'(<svg [^>]*>)<style>(.*?)</style>(.*)</svg>\s*', src, re.S).groups()
        vw, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', head).groups())
        if re.search(r'<script|<foreignObject|\bon\w+=|href="(?!data:image/)|<style', body, re.I) or re.search(r'url\(|@import', css):
            raise ValueError("unexpected content")
    except Exception as exc:
        print("animation fallback:", exc)
        return None
    mat = 24                                       # plain frame around the widget, left out here
    body = re.sub(r'^<rect [^>]*/>', "", body)     # and its background
    k = w / (vw - 2 * mat)
    # Start on the open widget, so the first thing seen isn't an empty box.
    css += ".film *{animation-delay:-2s!important}.still{display:none}@media (prefers-reduced-motion:reduce){.film{display:none}.still{display:inline}}"
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{CARD}"/><g clip-path="url(#ic)"><svg class="film" x="{x-mat*k:g}" y="{y+h/2-vh*k/2:g}" width="{vw*k:g}" height="{vh*k:g}" viewBox="0 0 {vw:g} {vh:g}">{body}</svg></g>', css)

def button(x, y, w, label):
    return (f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="42" rx="9" fill="{CARD}" stroke="{INK}" stroke-width="2"/>'
            + t(x + 18, y + 28, label, NOTE, INK, 700) + arrow(x + w - 36, y + 14, INK))

def featured(m):
    W, pad = size(m)
    r = REPOS["branchglance"]
    head, top = heading("PROJECTS", m)
    ic = 34
    b = [lockup(pad, top, ic)]
    y = top + ic + (42 if m else 48)
    for l in wrap("An always-on-top widget that shows every Codex and Claude Code agent, which ones need you, and how much usage limit is left.", 37 if m else 26):
        b.append(t(pad, y, l, BODY, INK)); y += 27
    iw = W - 2 * pad if m else 480      # about the widget's real size
    ih = round(iw * .751); ix = W - pad - iw; iy = y + 4 if m else top
    by = iy + ih + 20 if m else iy + ih - 44
    meta = f"{BG_TAG}, {r['stargazerCount']} stars"
    if m:
        b += [button(pad, by, 216, "View on GitHub"), t(pad, by + 72, meta)]
        H = by + 72 + pad
    else:
        b += [t(pad, by - 16, meta), button(pad, by, 230, "View on GitHub")]
        H = iy + ih + pad
    a = shot("widget.png", iw, ih, ih / iw)
    mov = film(ix, iy, iw, ih)
    b.append(f'<clipPath id="ic"><rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="8"/></clipPath>{mov[0] if mov else ""}<image class="still" x="{ix}" y="{iy}" width="{iw}" height="{ih}" href="data:image/jpeg;base64,{a}" clip-path="url(#ic)"/>'
             f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="8" fill="none" stroke="{LINE}"/>')
    light = (f'<filter id="bl" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="26"/></filter><clipPath id="pc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12"/></clipPath>'
             f'<g clip-path="url(#pc)"><g filter="url(#bl)"><rect x="{ix}" y="{iy}" width="{iw//2}" height="{ih}" rx="20" fill="#5b4dff" opacity=".75"/><rect x="{ix+iw//2}" y="{iy}" width="{iw//2}" height="{ih}" rx="20" fill="#ff7a2f" opacity=".6"/></g></g>')
    save(fn("branchglance", m), svg(W, H, card(W, H) + light + head + "".join(b), "Projects. Branchglance, live agent visibility for Codex and Claude Code. Screenshot of the agent tree.", mov[1] if mov else ""))

# ================= 6. experience HUD =================
def experience(m):
    W, pad = size(m)
    head, y = heading("EXPERIENCE", m)
    b = [head]
    def job(y, name, role, dates, line):
        out = [t(pad, y + 22, name, LEAD, INK, 700), t(pad, y + 54, role, BODY)]
        out.append(t(W - pad, y + 22, dates, NOTE, DIM, anchor="end"))
        y += 94
        for l in [l for part in line for l in wrap(part, 36 if m else 84)]:
            out.append(t(pad, y, l, BODY, INK)); y += 28
        return out, y
    o, y = job(y, "HDFC Life", "Generative AI intern", "Jun to Aug 2025", ("Built the intent classifier for an internal chatbot with a fine-tuned Sentence-BERT.",
        "7 overlapping intents, 2,900 real queries. Fixed labels that were 20–40% wrong."))
    b += o
    y += 14; cw = (W - 2 * pad) / 3; px = 7
    for k, (a, z, lab, lo, hi) in enumerate((("44%", "71%", "Top-1 accuracy", .44, .71), ("76%", "96.8%", "Top-3 accuracy", .76, .968), ("0.17", "0.84", "Rarest-class F1", .17, .84))):
        x = pad if m else round(pad + k * cw)
        bw = (W - 2 * pad) if m else round(cw - 34)
        b.append(ptext(z, x, y, px, INK))
        n = 20; sw = bw / n; by = y + 7 * px + 20
        lit = "".join(f'<rect x="{x+i*sw:.1f}" y="{by}" width="{sw-3:.1f}" height="16" fill="{GREEN}"/>' for i in range(n) if lo <= (i + .5) / n < hi)
        b += [f'<rect x="{x+i*sw:.1f}" y="{by}" width="{sw-3:.1f}" height="16" fill="{"#2c8a53" if (i + .5) / n < lo else "#161d2b"}"/>' for i in range(n) if not lo <= (i + .5) / n < hi]
        b += [glow(lit, .9), t(x, by + 46, lab, NOTE, INK, 600), t(x, by + 71, "up from " + a)]
        if m and k < 2: y += 7 * px + 20 + 71 + 40
    b.insert(0, GL)
    H = by + 71 + pad
    save(fn("experience", m), svg(W, H, card(W, H) + "".join(b), "Experience. HDFC Life, Generative AI intern, June to August 2025: top-1 accuracy 44% to 71%, top-3 76% to 96.8%, rarest-class F1 0.17 to 0.84."))

hero()

def bust_cache():
    """Version each README image by content hash so browsers and GitHub fetch changed panels."""
    readme = os.path.join(ROOT, "..", "..", "README.md")
    if not os.path.exists(readme):
        return
    text = open(readme, encoding="utf-8").read()
    def repl(m):
        name = m.group(2)
        f = os.path.join(OUT, name)
        if not os.path.exists(f):
            return m.group(0)
        v = hashlib.sha1(open(f, "rb").read()).hexdigest()[:8]
        return f'{m.group(1)}="assets/{name}?v={v}"'
    new = re.sub(r'(src|srcset)="assets/([\w.-]+\.svg)(?:\?v=[0-9a-f]+)?"', repl, text)
    if new != text:
        open(readme, "w", encoding="utf-8", newline=chr(10)).write(new)

for m in (False, True):
    experience(m); featured(m); signal(m)
    pcard("p-soundcanvas", "SoundCanvas", "Type a feeling and AI music follows it live, on a laptop GPU.", m, tech="PyTorch")
    pcard("p-feverdream", "Fever Dream", "A playable world model: a 33M diffusion transformer draws every frame.", m, True, tech="PyTorch")
print("ok", TOTAL, COMMITS, PRS, cur, best, STARS, NREPOS)
bust_cache()

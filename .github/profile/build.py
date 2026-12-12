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


# ================= BLUEPRINT =================
# White line drawings on blueprint blue. Colour only appears inside screens, where real products show.
BLUE = "#0b2a6f"; SCREEN = "#06143a"; INK = "#ffffff"; DIM = "#cdd8f6"; EDGE = 'stroke="#fff" stroke-opacity=".55"'
CARD = "#0a0f1c"                      # backing behind the Branchglance animation
WIDE, SLIM = 840, 420
# Phone panels are drawn 420 wide but shown about 326 wide, so phone sizes are 1.28x to land at 18 px or more.
DISPLAY, TITLE, BODY, NOTE = 44, 26, 20, 18

def size(m):
    global DISPLAY, TITLE, BODY, NOTE
    DISPLAY, TITLE, BODY, NOTE = (36, 30, 23, 23) if m else (44, 26, 20, 18)
    return (SLIM, 24) if m else (WIDE, 32)

def cpl(px, m, bold=False):
    """Characters per line that fit px of width at body size."""
    return int(px / ((BODY if m else BODY) * (.56 if bold else .5)))

def t(x, y, s, size=None, fill=DIM, w=400, anchor="start", ls=0):
    sp = f' letter-spacing="{ls}"' if ls else ""
    return f'<text x="{x:g}" y="{y:g}" class="s" font-size="{size or NOTE}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}"{sp}>{esc(s)}</text>'

def wrap3(s, n):
    """Wrap so the last line keeps at least three words: narrow the measure a little before accepting an orphan."""
    for k in range(n, n - 9, -1):
        ls = wrap(s, k)
        if len(ls) == 1 or len(ls[-1].split()) >= 3:
            return ls
    return wrap(s, n)

def sheet(w, h, x=0, y=0):
    """A blueprint panel: blue lit a little brighter in the middle, a fine grid, one thin white edge."""
    return ('<defs><radialGradient id="bg" cx=".5" cy=".42" r=".75"><stop stop-color="#12398f"/><stop offset="1" stop-color="#0a2766"/></radialGradient>'
            '<pattern id="gr" width="80" height="80" patternUnits="userSpaceOnUse">'
            '<path d="M16 0V80M32 0V80M48 0V80M64 0V80M0 16H80M0 32H80M0 48H80M0 64H80" stroke="#fff" stroke-opacity=".04"/>'
            '<path d="M80 0H0V80" fill="none" stroke="#fff" stroke-opacity=".1"/></pattern></defs>'
            f'<rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="4" fill="url(#bg)"/><rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="4" fill="url(#gr)"/>')

def edge(w, h, x=0, y=0):
    return f'<rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="4" fill="none" {EDGE}/>'

GL = '<filter id="gl" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>'
def glow(shape, o=.7):
    return f'<g filter="url(#gl)" opacity="{o}">{shape}</g>{shape}'

# Two line weights, as on a real drawing: bold outlines, hairline detail.
L = 'fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
LT = 'fill="none" stroke="#fff" stroke-width="1" stroke-opacity=".55" stroke-linecap="round"'
SOLID = 'fill="#0d2f78" stroke="#fff" stroke-width="2" stroke-linejoin="round"'

HICON = {
    "EXPERIENCE": '<rect x="2" y="8" width="24" height="16" rx="2"/><path d="M10 8V5h8v3M2 15h24"/>',
    "PROJECTS": '<path d="M14 2l11 6v12l-11 6-11-6V8z"/><path d="M3 8l11 6 11-6M14 14v12"/>',
    "FLIGHT PATH": '<path d="M2 14l23-10-6 20-5-7z"/><path d="M14 17l11-13"/>',
}

def heading(label, m, note=""):
    """Icon, a short rule, then the section title in wide capitals. Returns it and the y where content starts."""
    W, pad = size(m)
    y = pad
    b = f'<g transform="translate({pad},{y})" {L}>{HICON[label]}</g><path d="M{pad+42} {y-2}v32" {LT}/>' + t(pad + 56, y + 22, label, BODY, INK, 600, ls=4)
    if note and not m:
        b += t(W - pad, y + 22, note, anchor="end")
        return b, y + 28 + 38
    if note:
        b += t(pad, y + 64, note)
        return b, y + 64 + 26
    return b, y + 28 + (30 if m else 38)

def arrow(x, y, col=INK):
    return f'<path d="M{x} {y+14}L{x+14} {y}M{x+4} {y}h10v10" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'

def button(x, y, w, label):
    return (f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="46" rx="3" fill="{INK}" stroke="#fff" stroke-width="2"/>'
            + t(x + 18, y + 31, label, NOTE, BLUE, 700) + arrow(x + w - 34, y + 16, BLUE))

# ---------- 1. intro + the room ----------
def logo_in(c):
    return (f'<rect x="12" y="9" width="22" height="22" rx="3" fill="none" stroke="{c}" stroke-width="2"/><rect x="16.5" y="18" width="3" height="9" fill="{c}"/><rect x="16.5" y="13" width="3" height="3" fill="{c}"/>'
            f'<path d="M22 18h3v1.4c.6-1 1.6-1.6 3-1.6 2.2 0 2.5 1.4 2.5 3.6V27h-3v-5.6c0-1-.3-1.6-1.2-1.6s-1.3.7-1.3 1.7V27h-3z" fill="{c}"/>')
def logo_mail(c):
    return f'<rect x="12" y="12" width="22" height="16" rx="2" fill="none" stroke="{c}" stroke-width="2"/><path d="M13 13l10 8 10-8" fill="none" stroke="{c}" stroke-width="2"/>'
def logo_cv(c):
    return f'<path d="M15 9h11l6 6v16H15z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/><path d="M19 19h9M19 23h9M19 27h6" stroke="{c}" stroke-width="2"/>'

def chip(x, y, w, label, logo, primary=False):
    """A 48 px link button. Phones get the logo alone."""
    fg, bg = (BLUE, INK) if primary else (INK, "#0d2f78")
    out = f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="46" rx="3" fill="{bg}" stroke="#fff" stroke-width="2"/>'
    if label:
        return out + f'<g transform="translate({x+6},{y+4})">{logo(fg)}</g>' + t(x + 54, y + 31, label, 20, fg, 700)
    return out + f'<g transform="translate({x+w/2-23},{y+4})">{logo(fg)}</g>'

def chains(g):
    on = lambda r, c: 0 <= r < len(g) and 0 <= c < len(g[0]) and g[r][c] == "1"
    adj = {}
    def link(a, b):
        adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    for r in range(len(g)):
        for c in range(len(g[0])):
            if not on(r, c): continue
            adj.setdefault((r, c), set())
            if on(r, c + 1): link((r, c), (r, c + 1))
            if on(r + 1, c): link((r, c), (r + 1, c))
            if on(r + 1, c + 1) and not on(r, c + 1) and not on(r + 1, c): link((r, c), (r + 1, c + 1))
            if on(r + 1, c - 1) and not on(r, c - 1) and not on(r + 1, c): link((r, c), (r + 1, c - 1))
    used, out = set(), []
    def walk(a, b):
        path = [a, b]; used.add(frozenset((a, b)))
        while len(adj[b]) == 2:
            n = [x for x in adj[b] if frozenset((b, x)) not in used]
            if not n: break
            a, b = b, n[0]; used.add(frozenset((a, b))); path.append(b)
        return path
    for v in adj:
        if len(adj[v]) != 2:
            for n in adj[v]:
                if frozenset((v, n)) not in used: out.append(walk(v, n))
            if not adj[v]: out.append([v])
    for v in adj:
        for n in adj[v]:
            if frozenset((v, n)) not in used: out.append(walk(v, n))
    return out

def simplify(p, eps=.9):
    """Ramer-Douglas-Peucker: drop the grid's one-pixel steps before rounding."""
    if len(p) < 3: return p
    if p[0] == p[-1] or len(p) > 4 and abs(p[0][0] - p[-1][0]) + abs(p[0][1] - p[-1][1]) < 1e-6:
        h = len(p) // 2                      # a closed loop: simplify each half
        return simplify(p[:h + 1], eps)[:-1] + simplify(p[h:], eps)
    (x1, y1), (x2, y2) = p[0], p[-1]
    L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5 or 1
    dist = [abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / L for x, y in p[1:-1]]
    i = max(range(len(dist)), key=dist.__getitem__)
    if dist[i] <= eps: return [p[0], p[-1]]
    return simplify(p[:i + 2], eps)[:-1] + simplify(p[i + 1:], eps)

def chaikin(p, k=3):
    for _ in range(k):
        if len(p) < 3: return p
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [(.75*a[0]+.25*b[0], .75*a[1]+.25*b[1]), (.25*a[0]+.75*b[0], .25*a[1]+.75*b[1])]
        q.append(p[-1]); p = q
    return p

def thin(g):
    """Zhang-Suen thinning: strokes become one pixel wide, so they join into long chains."""
    H, W = len(g), len(g[0])
    a = [[1 if ch == "1" else 0 for ch in row] for row in g]
    P = lambda r, c: a[r][c] if 0 <= r < H and 0 <= c < W else 0
    changed = True
    while changed:
        changed = False
        for step in (0, 1):
            kill = []
            for r in range(H):
                for c in range(W):
                    if not a[r][c]: continue
                    n = [P(r-1,c), P(r-1,c+1), P(r,c+1), P(r+1,c+1), P(r+1,c), P(r+1,c-1), P(r,c-1), P(r-1,c-1)]
                    b = sum(n); tr = sum(1 for i in range(8) if n[i] == 0 and n[(i+1) % 8] == 1)
                    if 2 <= b <= 6 and tr == 1 and (n[0]*n[2]*n[4] == 0 if step == 0 else n[0]*n[2]*n[6] == 0) and (n[2]*n[4]*n[6] == 0 if step == 0 else n[0]*n[4]*n[6] == 0):
                        kill.append((r, c))
            for r, c in kill: a[r][c] = 0
            changed |= bool(kill)
    return ["".join("1" if v else "0" for v in row) for row in a]

def signature(cx, top, cell):
    """The signature as smooth strokes: the source grid thinned to one pixel, joined into chains, then rounded."""
    p = os.path.join(SRC, "signature_px.txt")
    if not os.path.exists(p):
        return "", 0
    g = thin(open(p).read().split())
    ox = cx - len(g[0]) * cell / 2
    d = []
    for c in chains(g):
        q = chaikin(simplify([(ox + (x + .5) * cell, top + (y + .5) * cell) for y, x in c], .8 * cell), 4)
        if len(q) > 1:
            d.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q))
    return "".join(d), len(g[0]) * cell

def room(m):
    """The room as a drawing. It rests slightly exploded, with leader lines, and assembles and opens again on a slow loop."""
    W, FLOOR, DY = 840, 346, 302
    parts, css, lead = [], [], []
    def part(body, dx, dy, ax, ay):
        k = len(parts)
        parts.append(f'<g opacity=".28">{body}</g><g class="x{k}">{body}</g>')
        e = "cubic-bezier(.45,0,.2,1)"
        if m:   # phones rest assembled, so the still frame is clean
            css.append(f"@keyframes x{k}{{0%,45%{{transform:none}}62%,78%{{transform:translate({dx}px,{dy}px)}}95%,100%{{transform:none}}}}.x{k}{{animation:x{k} 11s {e} infinite}}"
                       f"@keyframes y{k}{{0%,48%{{opacity:0}}62%,78%{{opacity:.75}}92%,100%{{opacity:0}}}}.y{k}{{opacity:0;animation:y{k} 11s {e} infinite}}")
        else:
            css.append(f"@keyframes x{k}{{0%,10%{{transform:translate({dx}px,{dy}px)}}32%,70%{{transform:none}}92%,100%{{transform:translate({dx}px,{dy}px)}}}}.x{k}{{animation:x{k} 11s {e} infinite}}"
                       f"@keyframes y{k}{{0%,10%{{opacity:.75}}28%,74%{{opacity:0}}92%,100%{{opacity:.75}}}}.y{k}{{opacity:0;animation:y{k} 11s {e} infinite}}")
        lead.append(f'<g class="y{k}" fill="none" stroke="#fff" stroke-width="1.25"><path d="M{ax+dx} {ay+dy}L{ax} {ay}" stroke-dasharray="2 4"/><circle cx="{ax+dx}" cy="{ay+dy}" r="3"/><circle cx="{ax}" cy="{ay}" r="3"/></g>')
    b = [f'<path d="M0 {FLOOR}H{W}" {L}/><path d="M0 {FLOOR-8}H{W}" {LT}/>']
    # dimension lines: desk width and monitor height, hairline with tick ends
    b.append(f'<g fill="none" stroke="#fff" stroke-width="1" stroke-opacity=".4"><path d="M250 {FLOOR+14}H810M250 {FLOOR+8}v12M810 {FLOOR+8}v12"/><path d="M290 128V282M284 128h12M284 282h12"/></g>')
    # window with the moon, mullions drawn with their thickness
    b.append(f'<rect x="50" y="80" width="124" height="108" {SOLID}/><rect x="58" y="88" width="108" height="92" {LT}/>'
             f'<path d="M108 88v92M116 88v92M58 130h108M58 138h108" {LT}/><path d="M146 100a10 10 0 1 0 8 16a8 8 0 1 1-8-16z" {L}/>'
             + "".join(f'<path d="M{x-3} {y}h6M{x} {y-3}v6" {LT}/>' for x, y in ((72, 104), (92, 160), (150, 162), (80, 120)))
             + f'<rect x="38" y="190" width="148" height="8" {SOLID}/><path d="M42 194h140" {LT}/>')
    # clock with its twelve marks
    part(f'<circle cx="748" cy="62" r="22" {SOLID}/>' + "".join(f'<path d="M{748+17*math.sin(a):.1f} {62-17*math.cos(a):.1f}L{748+14*math.sin(a):.1f} {62-14*math.cos(a):.1f}" {LT}/>' for a in [i * math.pi / 6 for i in range(12)])
         + f'<path d="M748 50v12h9" {L}/>', 44, 0, 748, 62)
    # bookshelf: books with spine bands, a small trophy
    books = "".join(f'<rect x="{x}" y="{156-h}" width="{w}" height="{h}" {SOLID}/><path d="M{x+3} {156-h+7}h{w-6}M{x+3} {156-h+11}h{w-6}M{x+3} {150}h{w-6}" {LT}/>'
                    for x, h, w in ((668, 46, 18), (689, 40, 14), (706, 34, 12), (721, 38, 12), (736, 30, 11), (750, 36, 11), (764, 28, 10)))
    part(books + f'<path d="M784 140h16v6h-16zM788 146h8v4h-8zM784 150h16v6h-16z" {SOLID}/>', 0, -22, 732, 136)
    b.append(f'<rect x="652" y="156" width="164" height="8" {SOLID}/><path d="M660 164l6 10M808 164l-6 10" {LT}/>')
    # floor lamp: the shade lifts off its pole; its light is a dashed cone
    b.append(f'<path d="M200 252L150 {FLOOR}M232 252L300 {FLOOR}" fill="none" stroke="#fff" stroke-opacity=".3" stroke-dasharray="3 6" stroke-width="1"/>'
             f'<path d="M216 172V{FLOOR-6}" {L}/><path d="M200 {FLOOR}h32l-4-6h-24z" {SOLID}/>')
    part(f'<path d="M198 150h36l6 22h-48z" {SOLID}/><path d="M206 151l-3 20M216 151v20M226 151l3 20" {LT}/>', 0, -40, 216, 172)
    # desk
    b.append(f'<rect x="250" y="{DY}" width="560" height="10" {SOLID}/><path d="M254 {DY+5}h552" {LT}/>'
             f'<rect x="262" y="{DY+10}" width="9" height="{FLOOR-DY-10}" {SOLID}/><rect x="790" y="{DY+10}" width="9" height="{FLOOR-DY-10}" {SOLID}/>')
    # plant on the desk
    part(f'<path d="M264 {DY-20}h22l-3 20h-16z" {SOLID}/><path d="M266 {DY-16}h18" {LT}/><path d="M275 {DY-20}c0-12 2-24-2-36M275 {DY-34}c6-6 12-6 16-4M274 {DY-44}c-6-4-12-3-15 0M275 {DY-54}c4-6 9-8 13-6" {L}/>', 0, -40, 275, DY - 20)
    # monitor: the one number in the room
    mx, my, mw, mh = 304, 128, 300, 154
    cx = mx + mw / 2
    # stars lead: the only gold in the room (it's on a screen) and the one glow left after the signature went.
    ns, ls_, cs_ = (64, 34, 26) if m else (48, 24, 20)
    by_ = my + (80 if m else 70)
    R = ns * .36                                    # star outer radius, about the digits' cap height
    nw = len(str(STARS)) * ns * .58; lw_ = len("stars") * ls_ * .4
    gw_ = 2 * R + 12 + nw + ls_ * .3 + lw_          # star, gap, number, a space, "stars"
    x0 = cx - gw_ / 2
    scx, scy = x0 + R, by_ - ns * .35               # star centred on the digits' middle
    pts = " ".join(f"{scx+(R if i % 2 == 0 else R*.45)*math.sin(i*math.pi/5):.1f},{scy-(R if i % 2 == 0 else R*.45)*math.cos(i*math.pi/5):.1f}" for i in range(10))
    star = f'<polygon points="{pts}" fill="#fcd34d" stroke="#fcd34d" stroke-width="2" stroke-linejoin="round"/>'
    sparks = "".join(f'<path class="tw" style="animation-delay:{d}s" d="M{scx+dx:.1f} {scy+dy-q:.1f}v{2*q}M{scx+dx-q:.1f} {scy+dy:.1f}h{2*q}" stroke="#fde68a" stroke-width="2" stroke-linecap="round"/>'
                     for dx, dy, q, d in ((R * 1.15, -R * 1.0, 4, 0), (-R * 1.2, -R * .55, 3, .9), (R * .9, R * 1.05, 3, 1.7)))
    xn = x0 + 2 * R + 12 + nw
    num = (f'<g filter="url(#sg)">{star}</g>{star}{sparks}'
           + t(xn, by_, str(STARS), ns, INK, 700, "end") + t(xn + ls_ * .3, by_, "stars", ls_, DIM)
           + t(cx, my + (124 if m else 108), f"{TOTAL:,} contributions", cs_, DIM, 400, "middle"))
    b.append(f'<path d="M{cx-9} {my+mh}h18l4 {DY-my-mh-4}h-26z" {SOLID}/><path d="M{cx-58} {DY}l10-5h96l10 5z" {SOLID}/>')
    part(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="5" {SOLID}/><rect x="{mx+8}" y="{my+8}" width="{mw-16}" height="{mh-24}" fill="{SCREEN}" stroke="#fff" stroke-opacity=".55"/>'
         + num + f'<path d="M{cx-12} {my+mh-8}h24" {LT}/>', 0, -30, cx, my + mh)
    # mug
    part(f'<path d="M616 {DY-18}h16v18h-16z" {SOLID}/><path d="M632 {DY-14}h4v8h-4" {L}/><path d="M619 {DY-14}h10" {LT}/><g class="st"><path d="M621 {DY-24}c-3-4 3-6 0-10M627 {DY-24}c-3-4 3-6 0-10" {LT}/></g>', 0, -30, 624, DY - 9)
    # laptop: Claude Code with a tiny Branchglance pinned on top, in real colours because it's a screen
    lx, ly, lw, lh = 650, 198, 150, 94
    tx, ty, tw, th = lx + 6, ly + 6, lw - 12, lh - 12
    CL = "#D97757"
    b.append(f'<path d="M{lx-14} {DY}h{lw+28}l-6-6h-{lw+16}z" {SOLID}/><path d="M{lx-4} {DY-3}h{lw+8}" {LT}/>')
    b.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="5" {SOLID}/><rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="#141413"/>'
         f'<rect x="{tx+5}" y="{ty+6}" width="62" height="12" fill="none" stroke="{CL}" stroke-width="1.5"/><path d="M{tx+10} {ty+12}h6M{tx+20} {ty+12}h40" stroke="{CL}" stroke-width="2"/>'
         + "".join(f'<path d="M{tx+6} {ty+28+k*8}h{wd}" stroke="#78716c" stroke-width="2.5"/>' for k, wd in enumerate((64, 48, 58, 36)))
         + f'<rect x="{tx+6}" y="{ty+th-14}" width="{tw-12}" height="10" fill="none" stroke="#57534e"/><rect x="{tx+12}" y="{ty+th-12}" width="4" height="6" fill="#e7e5e4" class="bl"/>'
         f'<rect x="{tx+tw-44}" y="{ty+4}" width="40" height="36" rx="2" fill="#0B0B0D" stroke="#B9ADF5"/>'
         f'<path d="M{tx+tw-40} {ty+10}h16" stroke="#6366f1" stroke-width="2"/><path d="M{tx+tw-20} {ty+10}h12" stroke="#f97316" stroke-width="2"/>'
         + "".join(f'<rect x="{tx+tw-40}" y="{ty+17+k*6}" width="3" height="3" fill="{c}"/><path d="M{tx+tw-34} {ty+18.5+k*6}h{wd}" stroke="#52525b" stroke-width="2"/>' for k, (c, wd) in enumerate((("#4ade80", 24), ("#facc15", 18), ("#4ade80", 26), ("#818cf8", 20)))))
    # the dog, curled up asleep under the desk
    b.append(f'<g transform="translate(-44 {FLOOR*.15:g}) scale(.85)">'
             f'<path d="M716 {FLOOR}c0-24 22-36 46-34c20 2 30 16 30 34z" {SOLID}/><path d="M770 {FLOOR-4}c10-6 12-18 2-26" {L}/>'
             f'<path d="M694 {FLOOR}c-2-14 6-22 18-22c10 0 16 8 16 16v6z" {SOLID}/><path d="M702 {FLOOR-20}l-6-10l12 5" {SOLID}/>'
             f'<path d="M708 {FLOOR-10}q3 2 6 0" {L}/><path d="M692 {FLOOR-6}h-4" {L}/><path d="M724 {FLOOR}h16M744 {FLOOR-16}c8-4 18-4 24 2" {LT}/>'
             f'<g class="zz" {L}><path d="M700 {FLOOR-46}h8l-8 9h8"/><path d="M712 {FLOOR-58}h5l-5 6h5" stroke-width="1.5"/></g></g>')
    # signature on the wall above the monitor
    d, sw = "", 0                                 # signature retired (user, 2026-12-12)
    sig = ""
    if d:
        vals = ";".join(str(round((sw + 8) * i / 24)) for i in range(25))
        sig = (f'<clipPath id="wr"><rect x="{cx-sw/2-4:g}" y="0" width="{sw+8:g}" height="130"><animate attributeName="width" values="{vals}" dur="2.4s" begin="0s" fill="freeze"/></rect></clipPath>'
               f'<filter id="ng" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>'
               f'<g clip-path="url(#wr)" fill="none" stroke-linecap="round" stroke-linejoin="round">' + ("" if m else f'<path d="{d}" stroke="#9fc0ff" stroke-width="3" filter="url(#ng)" opacity=".6"/>') + f'<path d="{d}" stroke="#fff" stroke-width="{3 if m else 2.2}"/></g>')
    sig += '<filter id="sg" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="5"/></filter>'
    style = ("".join(css) + "@keyframes tw{0%,62%,100%{opacity:0;transform:scale(.4)}74%{opacity:1;transform:scale(1)}86%{opacity:0}}.tw{opacity:0;transform-box:fill-box;transform-origin:center;animation:tw 2.6s ease-in-out infinite}"
             "@keyframes bl{50%{opacity:.15}}.bl{animation:bl 1.2s steps(1) infinite}"
             "@keyframes zz{0%{transform:translate(0,6px);opacity:0}40%{opacity:1}100%{transform:translate(6px,-8px);opacity:0}}.zz{animation:zz 3s ease-in-out infinite}"
             "@keyframes st{0%{transform:translateY(3px);opacity:0}50%{opacity:1}100%{transform:translateY(-5px);opacity:0}}.st{animation:st 2.6s ease-in-out infinite}")
    return "".join(b) + "".join(lead) + "".join(parts) + sig, style

def hero():
    for m in (False, True):
        w, pad = size(m)
        art, style = room(m)
        view = (188, 34, 652, 338) if m else (0, 34, 840, 338)
        rh = round(w * view[3] / view[2])
        if m:
            lines = ["Applied AI engineer.", "I fine-tune models, build", "LLM tools and measure", "whether they work."]
            c = [t(pad, 58, "Apratim Pandey", DISPLAY, INK, 700)]
            y, lh = 100, 30
        else:
            lines = ["Applied AI engineer. I fine-tune models, build", "LLM tools and measure whether they work."]
            c = [t(pad, 72, "Apratim Pandey", DISPLAY, INK, 700)]
            y, lh = 118, 34
        c += [t(pad, y + k * lh, l, BODY if m else TITLE, INK) for k, l in enumerate(lines)]
        y += len(lines) * lh + 12
        for l in (wrap("Open to AI/ML and software roles", 18) if m else ["Open to AI/ML and software roles"]):
            c.append(t(pad, y, l, BODY, INK, 700)); y += 30
        for l in (wrap("CS at Manipal Jaipur, class of 2027", 21) if m else ["CS at Manipal Jaipur, class of 2027"]):
            c.append(t(pad, y, l, BODY, DIM)); y += 30
        ih = y - 30 + (14 if m else 18)
        h = ih + rh
        bw = 56 if m else 164
        by = [24, 92, 160] if m else [32, 100, 168]
        bx = w - pad - bw
        c += [chip(bx, by[0], bw, "" if m else "Resume", logo_cv, True), chip(bx, by[1], bw, "" if m else "LinkedIn", logo_in), chip(bx, by[2], bw, "" if m else "Email", logo_mail)]
        base = sheet(w, h)
        frame = edge(w, h)
        lx = w * 3 // 4
        y1, y2 = by[1] - 10, by[2] - 10
        room_svg = (f'<clipPath id="o"><rect width="{w}" height="{h}" rx="4"/></clipPath><g clip-path="url(#o)">'
                    f'<svg y="{ih}" width="{w}" height="{rh}" viewBox="{" ".join(map(str, view))}">{art}</svg></g>')
        for name, box, body, label, st in (
            ("hero-name", (0, 0, lx, y1), None, "Apratim Pandey", ""), ("hero-resume", (lx, 0, w - lx, y1), None, "Resume", ""),
            ("hero-pitch", (0, y1, lx, y2 - y1), None, " ".join(lines), ""), ("hero-linkedin", (lx, y1, w - lx, y2 - y1), None, "LinkedIn", ""),
            ("hero-roles", (0, y2, lx, ih - y2), None, "Open to AI/ML and software roles. CS at Manipal Jaipur, class of 2027.", ""), ("hero-email", (lx, y2, w - lx, ih - y2), None, "Email", ""),
            ("hero", (0, ih, w, rh), base + room_svg + frame, f"A blueprint drawing of a desk, a lamp, a sleeping dog and a monitor showing {STARS} GitHub stars and {TOTAL:,} contributions.", style)):
            one = svg(box[2], box[3], body or base + "".join(c) + frame, label, st)
            save(fn(name, m), one.replace(f'viewBox="0 0 {box[2]} {box[3]}"', 'viewBox="%d %d %d %d" preserveAspectRatio="none"' % box, 1))

# ---------- 2. experience ----------
HATCH = '<pattern id="ht" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="#fff" stroke-opacity=".55" stroke-width="1.5"/></pattern>'

def gauge(x, y, w, lo, hi, end):
    """Before is hatched, the gain is solid white, on a ruler from 0 to its end value."""
    h = 16
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#fff" stroke-opacity=".6"/>',
           f'<rect x="{x}" y="{y}" width="{w*lo:.1f}" height="{h}" fill="url(#ht)"/>']
    out += [f'<path d="M{x+w*i/10:.1f} {y+h+3}v{8 if i % 5 == 0 else 4}" stroke="#fff" stroke-opacity=".6" stroke-width="1"/>' for i in range(11)]
    return "".join(out) + glow(f'<rect x="{x+w*lo:.1f}" y="{y}" width="{w*(hi-lo):.1f}" height="{h}" fill="#fff"/>', .6)

def rich(x, y, line, bold, size=None):
    """One line of body text where **marked** words are bold white. Returns it and whether bold carries on."""
    out = []
    for k, seg in enumerate(line.split("**")):
        if k:
            bold = not bold
        if seg:
            out.append(f'<tspan font-weight="{700 if bold else 400}">{esc(seg)}</tspan>')
    return f'<text x="{x:g}" y="{y:g}" class="s" font-size="{size or BODY}" fill="{INK}" xml:space="preserve">{"".join(out)}</text>', bold

def job(b, y, W, pad, m, name, when, role, lines):
    b += [t(pad, y + 24, name, TITLE, INK, 700), t(W - pad, y + 24, when, NOTE, DIM, anchor="end"), t(pad, y + 56, role, NOTE, DIM)]
    y += 98
    for part in lines:
        bold = False
        for l in wrap3(part, 33 if m else 96):
            el, bold = rich(pad, y, l, bold); b.append(el); y += 30 if m else 28
        y += 14 if m else 10
    return y - (14 if m else 10)

def experience(m):
    W, pad = size(m)
    head, y = heading("EXPERIENCE", m)
    b = [head]
    y = job(b, y, W, pad, m, "Visotonics", "Jun to Aug 2026", "Founder's Office intern, tech", (
        "Rebuilt visotonics.com, a 3D site, with a multi-agent Claude Code workflow.",
        "Built **8** Three.js scenes and cut homepage 3D build time from **2.4 s** to **0.5 s**.",
        "Built a Supabase partner portal with admin approval, row-level security and NDAs."))
    y += 12
    b.append(f'<path d="M{pad} {y:g}H{W-pad}" {LT}/>')
    y = job(b, y + 16, W, pad, m, "HDFC Life", "Jun to Aug 2025", "Generative AI intern", (
        "Built a Dense Passage Retrieval classifier for **2,900** underwriting queries across **7** overlapping intents: top-1 accuracy from **44%** (zero-shot) to **71%**, top-3 from **76%** to **96.8%**.",
        "Caught a fine-tuned model scoring **96.7%** in triplet validation but **41%** on unseen queries, then rebuilt training with MultipleNegativesRankingLoss and a retrieval-based evaluator.",
        "Raised rarest-class F1 from **0.17** to **0.84** with active learning on **1,200+** hand-relabelled queries and targeted oversampling.",
        "Kept **70%** accuracy when trained on **under half** the data, and presented the results to VP and HR leadership."))
    y += 24
    cw = (W - 2 * pad) / 3
    for k, (a, z, lab, lo, hi, end) in enumerate((("44%", "71%", "Top-1 accuracy", .44, .71, "100%"), ("76%", "96.8%", "Top-3 accuracy", .76, .968, "100%"), ("0.17", "0.84", "Rarest-class F1", .17, .84, "1"))):
        x = pad if m else round(pad + k * cw)
        bw = (W - 2 * pad) if m else round(cw - 34)
        b.append(t(x, y + 36, z, DISPLAY, INK, 700))
        gy = y + 56
        b.append(gauge(x, gy, bw, lo, hi, end))
        lg = 30 if m else 26
        b += [t(x, gy + 28 + lg, lab, NOTE, INK, 700), t(x, gy + 28 + 2 * lg, "up from " + a, NOTE, DIM)]
        if m and k < 2:
            y += 50 + 28 + 2 * lg + 44
    H = gy + 28 + 2 * lg + pad
    save(fn("experience", m), svg(W, H, sheet(W, H) + f"<defs>{GL}{HATCH}</defs>" + "".join(b) + edge(W, H),
         "Experience. Visotonics, Founder's Office intern, June to August 2026: rebuilt visotonics.com with a multi-agent Claude Code workflow; built 8 Three.js scenes and cut 3D build time from 2.4 s to 0.5 s; built a Supabase partner portal with admin approval, row-level security and NDA signing. HDFC Life, Generative AI intern, June to August 2025: fine-tuned Sentence-BERT on 2,900 underwriting queries across 7 intents; top-1 accuracy 44% to 71%, top-3 76% to 96.8%, rarest-class F1 0.17 to 0.84; caught a 96.7% validation score that fell to 41% on unseen queries; hand-relabelled 1,200+ queries; still 70% accurate on under half the data."))

# ---------- 3. projects ----------
FILM_W, FILM_H = 480, 391                      # desktop: the widget film, drawn bottom-right next to the button
FILM_TOP = 24                                  # space above the widget, under the heading
FILM_ROW = FILM_TOP + FILM_H + 16              # desktop film row (assets/branchglance-float.webp is 840 x FILM_ROW)
VIDEO_H_M = 684                                # phones: full-width copy (branchglance-float-m.webp, 840 x 684) so the widget stays readable

def featured(m):
    """Branchglance as three touching images: heading (SVG), the film row (WebP from the launch video), then a foot (SVG).
    Desktop: copy and button in a narrow left column baked into the film row, the widget film on the right.
    Phones: heading, copy, film full width, button. The version and stars sit in the heading, live, never baked."""
    W, pad = size(m)
    r = REPOS["branchglance"]
    meta = f"{BG_TAG}, {r['stargazerCount']} stars"
    head, top = heading("PROJECTS", m, meta)
    ic = 34
    desc = wrap3("An always-on-top widget that shows every Codex and Claude Code agent, which ones need you, and how much usage limit is left.", 31 if m else 29)
    lh = 30 if m else 28
    if m:
        ht = round(top + ic + 44 + (len(desc) - 1) * lh + 14)
        vh = VIDEO_H_M * W / WIDE
        hf = 16 + 46 + pad
        y0 = top                                         # lockup y
        by = ht + vh + 16                                # button in the foot
    else:
        ht = pad + 28 + 18                               # heading only
        vh = FILM_ROW
        hf = 8
        block = ic + 44 + (len(desc) - 1) * lh + 30 + 46
        y0 = round(ht + FILM_TOP + (FILM_H - block) / 2) # copy column centred on the widget
        by = y0 + block - 46
    H = round(ht + vh + hf)
    b = [head, lockup(pad, y0, ic)]
    y = y0 + ic + 44
    for l in desc:
        b.append(t(pad, y, l, BODY, INK)); y += lh
    b.append(button(pad, by, 250 if m else 230, "View on GitHub"))
    body = sheet(W, H) + "".join(b) + edge(W, H)
    def cut(y0, h, label):
        one = svg(W, round(h), body, label)
        return one.replace(f'viewBox="0 0 {W} {round(h)}"', f'viewBox="0 {y0:g} {W} {round(h)}" preserveAspectRatio="none"', 1)
    save(fn("branchglance", m), cut(0, ht, f"Projects. Branchglance, {meta}: an always-on-top widget that shows every Codex and Claude Code agent, which ones need you, and how much usage limit is left."))
    save(fn("branchglance-foot", m), cut(ht + vh, H - ht - vh, "View Branchglance on GitHub."))
    if os.environ.get("FILM_BG"):                        # local only: the backdrop the film is laid on, for xvid/pack3.py
        open(os.environ["FILM_BG"] + ("-m" if m else "") + ".svg", "w", encoding="utf-8").write(cut(ht, vh, "film backdrop"))
    print("featured geometry", W, H, ht, round(vh))

PICON = {
    "SoundCanvas": '<path d="M4 34V24M13 34V12M22 34V4M31 34V16M40 34V26"/><path d="M0 38h44" stroke-opacity=".55" stroke-width="1"/>',
    "Fever Dream": '<path d="M10 10h24c6 0 9 5 9 11v6c0 5-3 8-7 8-3 0-5-2-7-5H15c-2 3-4 5-7 5-4 0-7-3-7-8v-6c0-6 3-11 9-11z"/><path d="M12 17v10M7 22h10"/><circle cx="31" cy="19" r="1.5"/><circle cx="36" cy="24" r="1.5"/>',
}
CARDS = (("SoundCanvas", "Type a feeling and AI music follows it live, on a laptop GPU."),
         ("Fever Dream", "A playable world model: a 33M diffusion transformer draws every frame."))

def cards(m):
    """The two projects that aren't public yet, side by side on desktop and stacked on phones. No links."""
    W, pad = size(m)
    gap = 16
    cw = W if m else (W - gap) // 2
    lines = [wrap3(d, 31 if m else 41) for _, d in CARDS]
    ch = pad + 44 + 38 + 30 + (max(len(l) for l in lines) - 1) * (30 if m else 26) + pad
    b = []
    for k, ((title, _), ls) in enumerate(zip(CARDS, lines)):
        x, y = (0, k * (ch + gap)) if m else (k * (cw + gap), 0)
        y0 = y + pad + 44 + 38
        b += [sheet(cw, ch, x, y), f'<g transform="translate({x+pad},{y+pad})" {L}>{PICON[title]}</g>', t(x + pad, y0, title, BODY, INK, 700)]
        b += [t(x + pad, y0 + 30 + j * (30 if m else 26), l, NOTE, INK) for j, l in enumerate(ls)]
        b += [t(x + cw - pad, y + pad + 22, "not public yet", anchor="end"), edge(cw, ch, x, y)]
    H = 2 * ch + gap if m else ch
    save(fn("cards", m), svg(W, H, "".join(b), " ".join(f"{a}: {d} Not public yet." for a, d in CARDS)))

# ---------- 4. flight path ----------
def stat(x, y, val, lab):
    l1, _, l2 = lab.partition("|")
    out = t(x, y + 40, val, DISPLAY, INK, 700) + t(x, y + 72, l1, NOTE, DIM)
    return out + (t(x, y + 100, l2, NOTE, DIM) if l2 else "")

def signal(m):
    W, pad = size(m)
    weeks = WEEKS[-26:]
    cs = 11 if m else 22
    step = (W - 2 * pad - cs) / (len(weeks) - 1); run_s = 7.0
    head, gy = heading("FLIGHT PATH", m, "last 6 months")
    ch = 11 if m else 13; sv = ch + (4.5 if m else 5)
    gw = W - 2 * pad; k = .8 if m else 1.4
    op = {"FIRST_QUARTILE": .3, "SECOND_QUARTILE": .55, "THIRD_QUARTILE": .8, "FOURTH_QUARTILE": 1}
    cells = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            r = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            x = pad + wi * step; yy = gy + r * sv
            lv = d["contributionLevel"]
            if lv == "NONE":
                cells.append(f'<rect x="{x+.5:.1f}" y="{yy+.5:.1f}" width="{cs-1}" height="{ch-1}" fill="none" stroke="#fff" stroke-opacity=".22"/>')
            else:
                cells.append(f'<rect x="{x:.1f}" y="{yy:.1f}" width="{cs}" height="{ch}" fill="#fff" fill-opacity="{op[lv]}" class="e" style="animation-delay:{run_s*(x-pad)/gw:.2f}s"/>')
    grid_b = gy + 6 * sv + ch
    sy = gy + 3 * sv + ch / 2 - 9 * k
    ship = (f'<g transform="scale({k})"><path d="M-40 9H-4" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1.5" stroke-dasharray="2 4"/>'
            f'<path d="M0 3h12l10 6-10 6H0l4-6z" fill="#0d2f78" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/><path d="M6 3l4-3h4l-2 3M6 15l4 3h4l-2-3" fill="none" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<circle cx="14" cy="9" r="1.8" fill="#fff"/></g>')
    days = [d for w in weeks for d in w["contributionDays"]]
    w30 = next(wi for wi, w in enumerate(weeks) if any(d is days[-30] for d in w["contributionDays"]))
    x1, x2, dy_ = pad + w30 * step, pad + (len(weeks) - 1) * step + cs, grid_b + 12
    dim30 = f'<g fill="none" stroke="#fff" stroke-width="1" stroke-opacity=".6"><path d="M{x1:.1f} {dy_:.1f}H{x2:.1f}M{x1:.1f} {dy_-5:.1f}v10M{x2:.1f} {dy_-5:.1f}v10"/></g>'
    y = round(grid_b + 30); col = gw / 3
    stats = [(str(LAST30), "contributions in 30 days")]
    clip = f'<clipPath id="sc"><rect x="1" y="0" width="{W-2}" height="{grid_b+20}"/></clipPath>'
    b = [head, dim30] + cells + [f'{clip}<g clip-path="url(#sc)"><g class="ship" style="transform:translate({pad-23*k:.1f}px,{sy:.1f}px)">{ship}</g></g>']
    v, l = stats[0]
    b += [t(pad, y + 36, v, DISPLAY, INK, 700), t(pad + len(v) * DISPLAY * .6 + 14, y + 33, l, NOTE if m else BODY, DIM)]
    H = y + 48 + pad
    style = (f"@keyframes fly{{from{{transform:translate({pad-23*k:.1f}px,{sy:.1f}px)}}to{{transform:translate({W-pad+6*k:.1f}px,{sy:.1f}px)}}}}.ship{{animation:fly {run_s}s linear infinite}}"
             f"@keyframes eat{{0%{{opacity:1}}2%,10%{{opacity:.12}}22%,100%{{opacity:1}}}}.e{{animation:eat {run_s}s linear infinite}}")
    save(fn("signal", m), svg(W, H, sheet(W, H) + "".join(b) + edge(W, H), f"Flight path: a drawn ship flies over the last 6 months of contributions. {LAST30} in the last 30 days.", style))

import math
hero()
for m in (False, True):
    experience(m); featured(m); signal(m); cards(m)
print("ok", TOTAL, PRS, NREPOS)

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
    new = re.sub(r'(src|srcset)="assets/([\w.-]+\.(?:svg|webp))(?:\?v=[0-9a-f]+)?"', repl, text)
    if new != text:
        open(readme, "w", encoding="utf-8", newline=chr(10)).write(new)

bust_cache()

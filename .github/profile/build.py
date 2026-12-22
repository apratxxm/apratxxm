"""Build apratxxm profile README panels (SVG) from GitHub data."""
import base64, hashlib, io, json, math, os, random, re, urllib.request, datetime as dt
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
    if 'class="d"' in body:                       # images can't load web fonts, so the few letters used travel inside the file
        style = FACE + style
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><style>.s{{font-family:{SANS}}}{style}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n')

def save(name, s):
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(s)

FACE = "@font-face{font-family:Manrope;font-weight:800;src:url(data:font/woff2;base64,%s)}.d{font-family:Manrope,%s}" % (
    base64.b64encode(open(os.path.join(SRC, "Manrope.woff2"), "rb").read()).decode(), SANS)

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
NAME, DISPLAY, TITLE, BODY, NOTE = 56, 44, 26, 20, 20

def size(m):
    global NAME, DISPLAY, TITLE, BODY, NOTE
    NAME, DISPLAY, TITLE, BODY, NOTE = (46, 36, 30, 23, 23) if m else (56, 44, 26, 20, 20)
    return (SLIM, 24) if m else (WIDE, 32)

def cpl(px, m, bold=False):
    """Characters per line that fit px of width at body size."""
    return int(px / ((BODY if m else BODY) * (.56 if bold else .5)))

def t(x, y, s, size=None, fill=DIM, w=400, anchor="start", ls=0, f="s"):
    sp = f' letter-spacing="{ls}"' if ls else ""
    return f'<text x="{x:g}" y="{y:g}" class="{f}" font-size="{size or NOTE}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}"{sp}>{esc(s)}</text>'

def wrap3(s, n):
    """Wrap so the last line keeps at least three words: narrow the measure a little before accepting an orphan."""
    for k in range(n, n - 9, -1):
        ls = wrap(s, k)
        if len(ls) == 1 or len(ls[-1].split()) >= 3:
            return ls
    return wrap(s, n)

NEXT = {}                                           # desktop, phone: the section below, as (how it is lit, its grid start, its light start)

def melt(w, h, lit, dy, f=200):
    """The last `f` px turn into the light of the section below, so the page has no breaks."""
    return (f'<defs><radialGradient id="bn" gradientUnits="userSpaceOnUse" cx=".5" cy=".42" r=".75" gradientTransform="translate(0,{h+dy:g}) scale({w},{lit:g})"><stop stop-color="#12398f"/><stop offset="1" stop-color="#0a2766"/></radialGradient>'
            '<linearGradient id="mg" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            f'<mask id="mm" maskUnits="userSpaceOnUse" x="0" y="{h-f:g}" width="{w}" height="{f}"><rect y="{h-f:g}" width="{w}" height="{f}" fill="url(#mg)"/></mask></defs><rect y="{h-f:g}" width="{w}" height="{f}" fill="url(#bn)" mask="url(#mm)"/>')

def sheet(w, h, lit=None, dy=0, g=None, nxt=None):
    """One stretch of the blueprint: blue lit a little brighter in the middle of its first `lit` px, and a fine grid."""
    lit = lit or h
    g = dy if g is None else g                       # where the grid starts, so its lines run on into the next section
    return (f'<defs><radialGradient id="bg" gradientUnits="userSpaceOnUse" cx=".5" cy=".42" r=".75" gradientTransform="translate(0,{dy}) scale({w},{lit})"><stop stop-color="#12398f"/><stop offset="1" stop-color="#0a2766"/></radialGradient>'
            f'<pattern id="gr" width="80" height="80" patternUnits="userSpaceOnUse" patternTransform="translate(0,{g%80:g})">'
            '<path d="M16 0V80M32 0V80M48 0V80M64 0V80M0 16H80M0 32H80M0 48H80M0 64H80" stroke="#fff" stroke-opacity=".04"/>'
            '<path d="M80 0H0V80" fill="none" stroke="#fff" stroke-opacity=".1"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#bg)"/>{melt(w, h, *nxt[::2]) if nxt else ""}<rect width="{w}" height="{h}" fill="url(#gr)"/>')

LAST = []                                           # desktop, phone: how Projects was lit

def edge(w, h, first=False, last=False):
    """The sheet's outline. The page is one long sheet, so inner edges are left open; a ruler runs along the very top and bottom."""
    def ruler(y, s):
        return "".join(f'<path d="M{x+.5} {y}v{s*(12 if x % 80 == 0 else 6)}" stroke="#fff" stroke-opacity=".5"/>' for x in range(16, w - 8, 16))
    out = [f'<path d="M.5 0V{h}M{w-.5} 0V{h}" {EDGE}/>']
    if first:
        out.append(f'<path d="M0 .5H{w}" {EDGE}/>' + ruler(0, 1))
    if last:
        out.append(f'<path d="M0 {h-.5}H{w}" {EDGE}/>' + ruler(h, -1))
    return "".join(out)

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
}

def heading(label, m, note=""):
    """Icon, a short rule, then the section title in wide capitals. Returns it and the y where content starts."""
    W, pad = size(m)
    y = pad
    b = f'<g transform="translate({pad},{y})" {L}>{HICON[label]}</g><path d="M{pad+42} {y-2}v32" {LT}/>' + t(pad + 56, y + 22, label, BODY, INK, 800, ls=3, f="d")
    if note:
        b += t(W - pad, y + 22, note, anchor="end")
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

LAMP = {False: (102, 1.06), True: (190, .9)}         # where the lamp stands in the room and how big it is
VIEW = {False: (0, 28, 840, 510), True: (142, 28, 688, 510)}

def aim(m, ih):
    """The lamp's head, its tilt and its beam, all in room units. The beam is aimed at the name, which sits `ih` page px above the room."""
    W, (vx, vy, vw, _) = size(m)[0], VIEW[m]
    u = vw / W
    page = lambda x, y: (vx + x * u, vy + (y - ih) * u)
    (lx, sc), DY = LAMP[m], 372
    hx, hy = lx + 5 * sc, DY - 60 * sc              # the joint the head turns on
    l_, r_ = page(-34 if not m else -14, -20), page(606 if not m else 316, -20)
    a = math.atan2((l_[0] + r_[0]) / 2 - hx, hy - l_[1])
    at = lambda x, y: (hx + sc * (-x * math.cos(a) + y * math.sin(a)), hy + sc * (-x * math.sin(a) - y * math.cos(a)))
    return 180 + math.degrees(a), at(18, 27), at(-18, 27), l_, r_

def beam(m, ih):
    _, p, q, l_, r_ = aim(m, ih)
    mid = lambda a, b, k=.5: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    c, d = mid(p, q), mid(l_, r_)
    P_ = lambda *k: "M" + "L".join("%.1f %.1f" % z for z in k) + "z"
    return (f'<g class="on"><linearGradient id="lb" gradientUnits="userSpaceOnUse" x1="{c[0]:.1f}" y1="{c[1]:.1f}" x2="{d[0]:.1f}" y2="{d[1]:.1f}"><stop stop-color="#ffdc94" stop-opacity=".55"/><stop offset=".3" stop-color="#ffd488" stop-opacity=".2"/><stop offset="1" stop-color="#ffd488" stop-opacity=".12"/></linearGradient>'
            f'<filter id="lf" filterUnits="userSpaceOnUse" x="-200" y="-900" width="1200" height="1500"><feGaussianBlur stdDeviation="3"/></filter>'
            f'<g filter="url(#lf)" fill="url(#lb)"><path d="{P_(p, l_, r_, q)}"/><path d="{P_(mid(p, q, .2), mid(l_, r_, .16), mid(l_, r_, .84), mid(p, q, .8))}" opacity=".5"/></g></g>')

def gold(x, y, r):
    """The gold GitHub star, on the monitor and beside the star count in Projects."""
    pts = " ".join(f"{x+(r if i % 2 == 0 else r*.45)*math.sin(i*math.pi/5):.1f},{y-(r if i % 2 == 0 else r*.45)*math.cos(i*math.pi/5):.1f}" for i in range(10))
    return f'<polygon points="{pts}" fill="#fcd34d" stroke="#fcd34d" stroke-width="1.5" stroke-linejoin="round"/>'

ON = "@keyframes on{from{opacity:0}}.on{animation:on 2.4s ease-in-out 1.75s both}"

def room(m, ih):
    """The desk as a drawing: Legion R27qe Gen2 monitor, LOQ laptop on a stand, lamp, camera, iced coffee, dog. Every piece is thrown in from a random
    spot and slams into place in about 1.8 s, then the screens fade up slowly. Without motion it is simply the finished room.
    Phones see x 142 to 830, so the window and desk edge move in to stay whole."""
    W, FLOOR, DY = 840, 512, 372
    rnd = random.Random(11)
    out, css = [], []
    def part(*bodies):
        """Each body flies in on its own path: a wild start, a wrong turn, an overshoot, home."""
        for body in bodies:
            k = len(css)
            a, far = rnd.uniform(0, 2 * math.pi), rnd.uniform(280, 620)
            spin = rnd.choice((-1, 1)) * rnd.uniform(140, 520)
            x1, y1, x2, y2 = rnd.uniform(-190, 190), rnd.uniform(-120, 120), rnd.uniform(-16, 16), rnd.uniform(-14, 14)
            css.append(f"@keyframes p{k}{{0%{{transform:translate({far*math.cos(a):.0f}px,{far*.6*math.sin(a):.0f}px) rotate({spin:.0f}deg);opacity:0}}10%{{opacity:1}}"
                       f"48%{{transform:translate({x1:.0f}px,{y1:.0f}px) rotate({spin*.22:.0f}deg)}}74%{{transform:translate({x2:.0f}px,{y2:.0f}px) rotate({-spin*.03:.0f}deg)}}88%{{transform:translate({-x2*.3:.0f}px,{-y2*.3:.0f}px)}}100%{{transform:none;opacity:1}}}}"
                       f".p{k}{{animation:p{k} {rnd.uniform(.75, 1.05):.2f}s linear {.2+rnd.uniform(0, .55):.2f}s both}}")
            out.append(f'<g class="p p{k}">{body}</g>')
    b = out.append
    x0, x1 = (156 if m else 56), 816                # the desk
    b(f'<path d="M0 {FLOOR}H{W}" {L}/><path d="M0 {FLOOR-8}H{W}" {LT}/>')
    b(f'<path d="M{x0} {FLOOR+14}H{x1}M{x0} {FLOOR+8}v12M{x1} {FLOOR+8}v12" fill="none" stroke="#fff" stroke-opacity=".4"/>')
    # the window: a city at night
    wx, wy, ww, wh = (164 if m else 40), 44, (288 if m else 330), 216
    gx, gy, gw, gh = wx + 9, wy + 9, ww - 18, wh - 18
    base = gy + gh
    sky, lit, x = "", "", gx
    for w, h in ((26, 58), (20, 84), (32, 46), (24, 104), (16, 66), (34, 78), (22, 52), (28, 120), (20, 72), (30, 60), (24, 92), (36, 50)):
        w = min(w, gx + gw - x)
        if w < 8:
            break
        sky += f"M{x} {base}v{-h}h{w}V{base}"
        for r in range(int(h // 13)):
            for q in range(int((w - 6) // 8)):
                if rnd.random() < .3:
                    lit += f'<rect x="{x+5+q*8}" y="{base-h+7+r*13}" width="4" height="6"/>'
        x += w
    stars = [(.07, .16), (.2, .36), (.42, .1), (.57, .2), (.9, .4)]
    moon = (gx + gw * (.2 if m else .76), gy + 38)
    part(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" {SOLID}/><rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="#0a2358" stroke="#fff" stroke-opacity=".55"/>'
         f'<path d="{sky}" {LT}/><g fill="#fff" fill-opacity=".85">{lit}</g><path d="M{moon[0]:.0f} {moon[1]-15}a15 15 0 1 0 12 24a12 12 0 1 1 -12 -24z" {SOLID}/>'
         + "".join(f'<path d="M{gx+gw*u-3:.0f} {gy+gh*v:.0f}h6M{gx+gw*u:.0f} {gy+gh*v-3:.0f}v6" {LT}/>' for u, v in stars)
         + "".join(f'<path d="M{gx+gw*q/3-3:.0f} {gy}v{gh}m6 0v{-gh}" {LT}/>' for q in (1, 2)),
         f'<rect x="{wx-12}" y="{wy+wh}" width="{ww+24}" height="9" {SOLID}/>')
    # shelf, then its books one by one, then the trophy
    S = 136
    part(f'<rect x="652" y="{S}" width="164" height="8" {SOLID}/><path d="M660 {S+8}v11l10-11M808 {S+8}v11l-10-11" {LT}/>')
    part(*[f'<g{r}><rect x="{x}" y="{S-h}" width="{w}" height="{h}" {SOLID}/><path d="M{x+3} {S-h+7}h{w-6}M{x+3} {S-h+11}h{w-6}M{x+3} {S-6}h{w-6}" {LT}/></g>'
           for x, h, w, r in ((664, 46, 18, ""), (683, 40, 14, ""), (698, 34, 12, ""), (711, 40, 12, ""), (724, 31, 11, ""), (737, 38, 11, f' transform="rotate(-9 748 {S})"'))])
    part(f'<path d="M774 {S-32}h20v8c0 8-5 12-10 12s-10-4-10-12z" {SOLID}/><path d="M774 {S-29}h-6c0 8 3 10 7 10M794 {S-29}h6c0 8-3 10-7 10" {L}/><path d="M784 {S-12}v6M776 {S}h16v-5h-16z" {SOLID}/>')
    # desk
    part(*[f'<rect x="{x}" y="{DY+10}" width="10" height="{FLOOR-DY-10}" {SOLID}/>' for x in (x0 + 14, x1 - 24)],
         f'<rect x="{x0}" y="{DY}" width="{x1-x0}" height="10" {SOLID}/><path d="M{x0+4} {DY+5}h{x1-x0-8}" {LT}/>')
    # left of the monitor: the Pixar lamp, a camera on a GorillaPod, iced coffee
    c, q = (258, 314) if m else (212, 296)
    lx, sc_ = LAMP[m]
    g_ = f'transform="translate({lx},{DY}) scale({sc_})"'
    tilt = aim(m, ih)[0]
    b(beam(m, ih))
    rod = lambda x1, y1, x2, y2, o: f'<path d="M{x1-o} {y1}L{x2-o} {y2}M{x1+o} {y1}L{x2+o} {y2}" {L}/>'
    part(f'<g {g_}><path d="M-19 0v-3c0-4 8-6 19-6s19 2 19 6v3z" {SOLID}/><path d="M-4-9v-5h8v5" {SOLID}/></g>',
         f'<g {g_}>{rod(0, -13, -30, -36, 3)}</g>',
         f'<g {g_}>{rod(-30, -37, 3, -59, 3)}<circle cx="-30" cy="-36" r="5" {SOLID}/></g>',
         f'<g {g_}><g transform="translate(5,-60) rotate({tilt:.1f})"><path d="M-6-9h12v9h-12z" {SOLID}/><path d="M-8 0h16c2 9 11 14 13 28h-42c2-14 11-19 13-28z" {SOLID}/><path d="M-6 5c-2 7-8 11-10 18M-21 24h42" {LT}/></g></g>')
    b(f'<g class="on" {g_}><path transform="translate(5,-60) rotate({tilt:.1f})" d="M-13 29h26a13 9 0 0 1-26 0z" fill="#ffe2a8"/></g>')
    # a Sony ZV-E10 II with its 16-50, in millimetres: flat top, deep grip, no viewfinder hump. Turned towards whoever sits at the desk: w across the body, h up, d out through the lens
    u_, ya, by_ = (.58 if m else .64), math.radians(34), DY - 47
    Q = lambda w, h, d: "%.1f %.1f" % (c - 6 + u_ * (w * math.cos(ya) + d * math.sin(ya)), by_ - u_ * h)
    quad = lambda *p: "M" + "L".join(Q(*k) for k in p) + "z"
    def block(w1, w2, h1, h2, d1, d2):              # side first, then the front
        return f'<path d="{quad((w1, h1, d1), (w1, h2, d1), (w1, h2, d2), (w1, h1, d2))}" {SOLID}/><path d="{quad((w1, h1, d2), (w1, h2, d2), (w2, h2, d2), (w2, h1, d2))}" {SOLID}/>'
    def ring(d, r, a_=SOLID):
        x, y = Q(12, 28, d).split()
        return f'<ellipse cx="{x}" cy="{y}" rx="{r*u_*math.cos(ya):.1f}" ry="{r*u_:.1f}" {a_}/>'
    def barrel(d1, d2, r):
        (xa, y), (xb, _) = Q(12, 28, d1).split(), Q(12, 28, d2).split()
        y = float(y); k = r * u_
        return ring(d1, r) + f'<path d="M{xa} {y-k:.1f}H{xb}V{y+k:.1f}H{xa}z" fill="#0d2f78"/><path d="M{xa} {y-k:.1f}H{xb}M{xa} {y+k:.1f}H{xb}" {L}/>' + ring(d2, r)
    # GorillaPod: three legs of ball joints, each bent its own way
    def leg(p, n):
        (ax, ay), (bx_, by2), (cx_, cy_), (dx, dy_) = p
        o = ""
        for i in range(n):
            v = i / (n - 1); z = 1 - v
            X = z**3 * ax + 3 * z * z * v * bx_ + 3 * z * v * v * cx_ + v**3 * dx
            Y_ = z**3 * ay + 3 * z * z * v * by2 + 3 * z * v * v * cy_ + v**3 * dy_
            o += f'<circle cx="{c+X:.1f}" cy="{DY+Y_:.1f}" r="{6.2 if m else 6.8}" {SOLID}/>'
        return o
    hgt = DY - by_
    part(leg(((2, 8 - hgt), (12, 4 - hgt * .7), (-5, -hgt * .3), (4, -7)), 4),
         leg(((-4, 8 - hgt), (-34, 6 - hgt), (-16, -hgt * .35), (-31, -7)), 5),
         leg(((6, 8 - hgt), (36, 12 - hgt), (16, -hgt * .3), (34, -7)), 5))
    def dial(w1, w2, h1, h2, d):                    # a round control on the top plate, seen edge on
        return f'<path d="{quad((w1, h1, d), (w1, h2, d), (w2, h2, d), (w2, h1, d))}" {SOLID}/>'
    def mark(w, h, d, txt, fs):                     # lettering lying on the front plate
        x, y = Q(w, h, d).split()
        return f'<text transform="translate({x},{y}) scale({math.cos(ya):.3f},1)" class="s" font-size="{fs*u_:.1f}" font-weight="700" fill="#fff">{txt}</text>'
    part(f'<g transform="rotate(-5 {c} {by_})"><path d="M{c-9} {by_-1}h18v7h-18z" {SOLID}/>' + dial(-26, -8, 68, 72, 0) + dial(16, 38, 68, 71, 0) + block(-60, 60, 0, 68, -18, 18)
         + dial(-54, -34, 62, 71, 22) + dial(-49, -39, 71, 75, 22) + block(-62, -29, 0, 63, -14, 38)
         + f'<path d="{"".join(f"M{Q(-59, h_, 38)}L{Q(-32, h_, 38)}" for h_ in range(6, 56, 7))}M{Q(-29, 56, 18)}L{Q(60, 56, 18)}" {LT}/>' + mark(-13, 59.5, 18, "SONY", 10) + mark(49, 59.5, 18, "α", 12)
         + barrel(18, 26, 29) + barrel(26, 48, 27.5) + ring(48, 23, LT) + ring(48, 17.5, LT) + ring(48, 12, f'fill="{SCREEN}" stroke="#fff" stroke-width="1.4"')
         + '<ellipse cx="%s" cy="%s" rx="1.6" ry="2.2" fill="#8fd0ff"/>' % tuple(Q(8, 33, 48).split()) + '</g>')
    cube = lambda x, y, r: f'<rect x="{x-5.5}" y="{y-5.5}" width="11" height="11" rx="1.5" transform="rotate({r} {x} {y})" fill="#0d2f78" stroke="#fff" stroke-width="1.4"/>'
    part(f'<path d="M{q+1} {DY-8}L{q+8} {DY-74}" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/>',
         f'<path d="M{q-17} {DY-58}h34l-5 58h-24z" {SOLID}/><path d="M{q-15} {DY-46}h30l-4 44h-22z" fill="#fff" fill-opacity=".34"/><path d="M{q-15} {DY-46}h30" {LT}/>'
         + cube(q - 7, DY - 41, 14) + cube(q + 6, DY - 36, -20) + cube(q - 3, DY - 25, 38))
    # Lenovo Legion R27qe Gen2, drawn from its spec sheet and photos: 613 x 368 mm head, slim column with a blue cable slot, low splayed feet
    mx, my, mw, mh = 336, 128, 294, 177
    cx, mb = mx + mw / 2, my + mh
    part(f'<path d="M{cx+62} {mb-2}c4 26-20 34-48 31" fill="none" stroke="#fff" stroke-width="2"/>',
         f'<path d="M{cx-15} {DY-15}L{cx-122} {DY-4}l-3 4h34L{cx} {DY-7}l91 7h34l-3-4L{cx+15} {DY-15}z" {SOLID}/><path d="M{cx-20} {DY-10}L{cx-104} {DY-2}M{cx+20} {DY-10}L{cx+104} {DY-2}" {LT}/>',
         f'<path d="M{cx-13} {mb-2}h26l5 {DY-mb-7}h-36z" {SOLID}/><path d="M{cx-9} {mb+3}l-4 {DY-mb-16}M{cx+9} {mb+3}l4 {DY-mb-16}" {LT}/><rect x="{cx-5}" y="{mb+9}" width="10" height="18" rx="3" {LT}/>')
    sx, sy, sw, sh = mx + 4, my + 4, mw - 8, mh - 21
    logo = "M167 0.5 177.5 0.2 188.5 3.2 196.5 8.2 203.8 15.5 203.5 16.9 190.5 24 189.5 23.9 185.5 20.2 179.5 17.3 173.5 16.5 166.5 17.3 161.5 19.4 157.5 22.1 154.4 25.5 152 29.5 150 36.5 150.3 43.5 153 50.5 158.5 56.9 163.5 60 170.5 61.9 176.5 61.7 184.5 58.7 189.5 54.5 191.9 51.5 193.2 48.5 168.5 48.1 167.8 46.5 168 33.5 173.5 33.1 207.5 33.2 210.2 34.5 211.5 36.5 211.8 41.5 210.7 48.5 208.8 54.5 205.5 60.4 201.6 65.5 197.3 69.5 192.5 73 186.5 75.9 178.5 77.9 166.5 77.9 158.5 75.9 152.5 72.8 145.5 67.1 140.1 60.5 136.5 53.5 134.4 46.5 133.7 39.5 134.3 31.5 137.4 22.5 142.3 14.5 147.5 9.1 153.5 5 159.5 2.3zM287.8 0.5 298.5 0.2 309.5 3.3 317.5 8.1 324.9 15.5 325.1 16.5 324.5 17 311.5 24.1 304.5 19 299.5 17.1 293.5 16.3 287.5 17.2 282.5 19.3 276.5 23.9 265.5 17.7 262.8 15.5 266.5 11.2 272.5 6.3 280.5 2.4zM352.4 0.5 355.5 1 358.6 3.5 396.5 46.4 396.9 1.5 397.5 1 412.5 1 412.9 1.5 413 73.5 412.5 74.9 407.1 77.5 403.5 77.1 401 75.5 362.5 31.5 362 32.5 361.9 76.5 346.1 76.5 345.9 6.5 347.9 2.5zM0.1 1.5 1.5 1 15.5 1 16.5 1.5 16.5 60.5 17.5 61.5 54.5 61.7 54.5 76.4 5.5 76.7 2.5 76 0.9 74.5 0.1 71.5zM68.9 1.5 71.5 1 120.5 1 121.2 1.5 121.3 14.5 120.5 16 83.5 16 82.5 16.5 82.4 17.5 82.4 29.5 82.5 30.5 83.5 31 120.5 30.9 121.3 32.5 121.2 45.5 87.5 45.9 83.5 45.9 82.4 46.5 82.7 61.5 120.5 61.9 121.3 62.5 121.3 75.5 120.8 76.5 70.5 76.6 67.8 75.5 66.4 73.5 66.1 5.5 67.3 2.5zM225.1 1.5 226.5 1 240.5 1 241.4 1.5 241.2 76.5 225.1 76.5zM257.8 24.5 258.5 24.2 271.5 31.9 272 32.5 271.1 37.5 271.2 42.5 274 50.5 276 53.5 280.5 57.8 288.7 61.5 289.1 76.5 288.9 77.5 287.5 77.9 279.5 75.8 270.5 70.7 263.1 63.5 259.2 57.5 256.1 49.5 254.9 41.5 255.2 32.5zM328.3 25.5 329.5 24.9 330.7 26.5 331.9 30.5 332.8 38.5 331.8 48.5 328.9 56.5 324.5 63.3 318.5 69.5 310.5 74.6 302.5 77.3 299.5 77.9 298.4 77.5 298.5 62.1 307.4 57.5 312.9 51.5 315.9 44.5 316.5 39.5 315.9 32.5z"     # Lenovo's own artwork, 413 x 78
    lk = mw * .066 / 413                            # printed 6.6% as wide as the monitor, measured on photos of the real one
    part(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="4" {SOLID}/><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{SCREEN}" stroke="#fff" stroke-opacity=".55"/>'
         f'<path transform="translate({cx-206.5*lk:.2f},{mb-8.5-39*lk:.2f}) scale({lk:.5f})" d="{logo}" fill="#fff" fill-rule="evenodd"/>')
    # on it: a year of contributions, week by week, and the stars
    ns, ls_, p_ = (58, 39, 14) if m else (44, 20, 20)
    yn, yl = (sy + 53, sy + 95) if m else (sy + 52, sy + 82)
    nst = sum(.42 if q == '1' else .6 for q in str(STARS)) * ls_
    R = ls_ * .42
    scx, scy = sx + sw - p_ - nst - R - ls_ * .28, yn - ls_ * .36
    star = gold(scx, scy, R)
    tot, run__ = [0], 0                             # the year adding up to that number, week by week
    for w in WEEKS:
        run__ += sum(d["contributionCount"] for d in w["contributionDays"]); tot.append(run__)
    bh, bb = (38 if m else 46), sy + sh - (10 if m else 14)
    gx1, gx2 = sx + p_, sx + sw - p_ - 4
    line = "L".join(f"{gx1+(gx2-gx1)*i/(len(tot)-1):.1f} {bb-2-bh*v/max(run__, 1):.1f}" for i, v in enumerate(tot))
    bars = (f'<linearGradient id="yr" x2="0" y2="1"><stop stop-color="#7cc0ff" stop-opacity=".5"/><stop offset="1" stop-color="#7cc0ff" stop-opacity=".04"/></linearGradient><path d="M{line}V{bb}H{gx1}z" fill="url(#yr)"/>'
            f'<path d="M{line}" fill="none" stroke="#7cc0ff" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="{gx2}" cy="{bb-2-bh}" r="4.5" fill="#fff"/>')
    b(f'<g class="on">' + t(sx + p_, yn, f"{TOTAL:,}", ns, INK, 800, f="d") + t(sx + p_, yl, "contributions" if m else "contributions in a year", ls_, DIM)
      + f'<g filter="url(#sg)">{star}</g>{star}' + t(sx + sw - p_, yn, str(STARS), ls_, INK, 800, "end", f="d") + bars + '</g>')
    # Lenovo LOQ on a folding stand, placed in millimetres and seen through one camera, so nothing on it can warp.
    # Lid upright and touching the monitor; keyboard tilted; two thin strips under it, one each side of the trackpad.
    U, YAW, TILT, LIFT, FAR = .46, math.radians(29), math.radians(30), 22, 1900
    BW, BD, LH = 360, 262, 236                      # LOQ 15APH8: width, depth, lid height
    def at3(x, y, z):                               # x along the hinge, y up from the desk, z towards the viewer
        X, Z = x * math.cos(YAW) - z * math.sin(YAW), z * math.cos(YAW) + x * math.sin(YAW)
        k = FAR / (FAR - Z)
        return X * k * U, y * k * U
    ox = mx + mw + 1 - at3(0, 0, 0)[0]
    P = lambda x, y, z: "%.1f %.1f" % (ox + at3(x, y, z)[0], DY - at3(x, y, z)[1])
    HY = LIFT + BD * math.sin(TILT)                 # hinge height
    lid = lambda u, v: P(BW * u, HY + LH * (1 - v), 0)
    deck = lambda u, v, up=0: P(BW * u, HY - BD * v * math.sin(TILT) + up * math.cos(TILT), BD * v * math.cos(TILT) + up * math.sin(TILT))
    poly = lambda *p: "M" + "L".join(p) + "z"
    box = lambda u, v, w_, h_: poly(lid(u, v), lid(u + w_, v), lid(u + w_, v + h_), lid(u, v + h_))
    bar = lambda u, v, w_: f"M{lid(u, v)}L{lid(u+w_, v)}"
    BZ = 'fill="#0d2f78" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"'
    ZF = BD * math.cos(TILT)                        # front edge
    strips, hooks = [], []
    for s0 in (.156, .568):                         # trackpad runs .214 to .549
        a_, b_ = BW * s0, BW * s0 + 14
        flat = lambda pts: f'<path d="{poly(*[P(b_, y, z) for y, z in pts])}" {BZ}/>'
        base_ = flat([(0, ZF + 10), (15, ZF + 10), (15, -176), (0, -176)])
        holes = "".join('<circle cx="%s" cy="%s" r="1.500" fill="#fff"/>' % tuple(P(b_, 7.500, z).split()) for z in (-164, -146, -104, -86))
        arm = flat([(8, ZF), (18, ZF), (HY - 18, -6), (HY - 32, -6)])
        lever = flat([(HY - 24, -4), (HY - 30, 18), (7, -114), (7, -134)])
        strips.append(base_ + holes + arm + lever)
        e_ = s0 + 14 / BW
        hooks.append(f'<path d="{poly(P(a_, 0, ZF + 10), deck(s0, 1.012, 9), deck(s0, .955, 9), deck(e_, .955, 9), deck(e_, 1.012, 9), P(b_, 0, ZF + 10))}" {BZ}/><path d="M{deck(s0, 1.012, 9)}L{deck(e_, 1.012, 9)}" {LT}/>')
    part(*strips)
    # keyboard, trackpad and badges measured off a straight-down photo of the LOQ 15APH8, in that photo's pixels
    D = lambda x, y: deck((x - 184) / 1332, (y + 67) / 915)
    rect = lambda x1, y1, x2, y2: poly(D(x1, y1), D(x2, y1), D(x2, y2), D(x1, y2))
    disc = lambda x, y, r: poly(*[D(x + r * math.cos(k * math.pi / 8), y + r * math.sin(k * math.pi / 8)) for k in range(16)])
    run = lambda x, st, w_, n: [(x + st * k, x + st * k + w_) for k in range(n)]
    pad4 = [(1244, 1295), (1302, 1353), (1361, 1411), (1419, 1470)]
    keys = "".join(rect(a_, y, b_, y2) for y, y2, row in (
        (68, 107, [(230, 291)] + run(302, 62.4, 52, 12) + [(1048, 1103), (1111, 1164), (1173, 1235)] + pad4),
        (116, 176, [(230, 280)] + run(288, 71, 63, 12) + [(1137, 1235)] + pad4),
        (186, 245, [(230, 314)] + run(322, 70.8, 62, 13) + pad4[:3]), (186, 314, pad4[3:]),
        (255, 314, [(230, 334)] + run(343, 70.7, 62, 11) + [(1120, 1235)] + pad4[:3]),
        (324, 383, [(230, 370)] + run(379, 70.4, 62, 10) + [(1091, 1235)] + pad4[:3]), (324, 453, pad4[3:]),
        (394, 453, [(230, 298), (308, 370), (380, 441), (450, 512), (521, 864), (873, 935), (944, 1006), (1091, 1159), (1244, 1352), (1361, 1411)]),
        (462, 513, [(1014, 1082), (1091, 1159), (1167, 1235)])) for a_, b_ in row)
    # the two stickers on the right palm rest: AMD Ryzen 7000 and GeForce RTX 4060
    decals = (f'<path d="{rect(1262, 610, 1346, 692)}" fill="#4b5058" stroke="#e5e7eb" stroke-width=".7"/><path d="{disc(1304, 651, 25)}" fill="none" stroke="#f26522" stroke-width="1.5"/><path d="M{D(1274, 651)}L{D(1334, 651)}" stroke="#fff" stroke-width="1.3"/>'
              f'<path d="{rect(1356, 610, 1440, 692)}" fill="#0b0b0b" stroke="#e5e7eb" stroke-width=".7"/><path d="{rect(1360, 614, 1436, 656)}" fill="#76b900"/><path d="M{D(1370, 675)}L{D(1426, 675)}" stroke="#fff" stroke-width="1.2"/>')
    part(f'<path d="{poly(deck(0, 1), deck(1, 1), deck(1, 0), deck(1, 0, -17), deck(1, 1, -17), deck(0, 1, -17))}" {SOLID}/><path d="{poly(deck(0, 0), deck(1, 0), deck(1, 1), deck(0, 1))}" {SOLID}/><path d="M{deck(1, 1)}L{deck(1, 1, -17)}" {L}/>'
         f'<path d="{rect(469, 540, 915, 818)}" {LT}/><path d="{keys}" fill="#fff" fill-opacity=".62"/><path d="{disc(849, 28, 17)}" {LT}/><path d="{rect(1466, 650, 1508, 783)}" fill="#fff" fill-opacity=".55"/>{decals}',
         *hooks)
    # on the laptop: T3 Code, laid out on a 160 x 100 board and put through the same camera as the lid
    CL = "#D97757"
    A = lambda x, y: lid(.025 + .95 * x / 160, .045 + .87 * y / 100)
    R_ = lambda x, y, w_, h_, f_, x_="": f'<path d="{poly(A(x, y), A(x + w_, y), A(x + w_, y + h_), A(x, y + h_))}" fill="{f_}" {x_}/>'
    def star_(x, y, r=2.6):                         # Claude's mark, small
        return '<path d="' + "".join(f"M{A(x - r*math.cos(k*math.pi/4), y - r*math.sin(k*math.pi/4))}L{A(x + r*math.cos(k*math.pi/4), y + r*math.sin(k*math.pi/4))}" for k in range(4)) + f'" stroke="{CL}" stroke-width=".9"/>'
    def word(x, y, body_, fs):
        o_, i_, j_ = ([float(q_) for q_ in A(*q).split()] for q in ((x, y), (x + 40, y), (x, y + 40)))
        mtx = " ".join(f"{(k_[d_]-o_[d_])/40:.4f}" for k_ in (i_, j_) for d_ in (0, 1))
        return f'<text transform="matrix({mtx} {o_[0]} {o_[1]})" class="s" font-size="{fs}" fill="#fafafa">{body_}</text>'
    ui = R_(0, 0, 160, 100, "#0a0a0a") + R_(0, 0, 47, 100, "#111113") + f'<path d="M{A(47, 0)}V{A(47, 100).split()[1]}" stroke="#2e2e33" stroke-width=".8"/>'
    ui += word(4, 13, '<tspan font-weight="800">T3</tspan><tspan fill="#a1a1aa"> Code</tspan>', 10.5)
    for k, (col_, w1_, w2_) in enumerate((("#7c9cff", 27, 18), ("#f59e0b", 22, 24), ("#f472b6", 29, 15), ("#4ade80", 24, 20))):
        y = 22 + k * 18.5
        ui += (R_(1.5, y - 2, 44, 16.5, "#2a2a2e") if k == 0 else "") + R_(4, y + 1, 4, 4.5, col_) + R_(10.5, y + 1.8, w1_, 3, "#e4e4e7") + R_(4, y + 9, w2_, 2.4, "#6b6b74") + star_(41, y + 10)
    ui += R_(53, 6, 4, 4.5, "#7c9cff") + R_(59.5, 6.8, 15, 3, "#6b6b74") + R_(78, 6.8, 34, 3, "#e4e4e7")
    ui += R_(70, 17, 42, 10, "#26262a") + R_(74, 20.6, 34, 3, "#d4d4d8")
    ui += star_(56, 37) + R_(62, 35.6, 26, 3, "#e4e4e7") + "".join(R_(53, 44 + k * 6.5, w_, 2.8, "#85858f") for k, w_ in enumerate((56, 48, 53, 30)))
    ui += R_(118, 17, 37, 50, "#161618", 'stroke="#33333a" stroke-width=".7"') + "".join(R_(122, 22 + k * 11, 4, 4.5, col_) + R_(129, 23 + k * 11, w_, 3, "#b4b4bd") for k, (col_, w_) in enumerate(((CL, 20), ("#4ade80", 16), ("#60a5fa", 21), (CL, 14))))
    ui += R_(53, 76, 102, 18, "#18181b", 'stroke="#3f3f46" stroke-width=".8"') + R_(57, 80, 1.6, 5, "#fafafa", 'class="bl"') + R_(60, 81, 36, 2.8, "#6b6b74") + star_(120, 89) + R_(125, 87.5, 15, 3, "#d4d4d8") + R_(145, 85, 7, 7, "#fafafa")
    part(f'<path d="{box(0, 0, 1, 1)}" {SOLID}/>{ui}<path d="{bar(.12, 1, .18)}{bar(.7, 1, .18)}" stroke="#fff" stroke-width="3.500" stroke-linecap="round"/>')
    # sticky notes round the monitor, one of them bridging onto the laptop
    def note(x, y, r, col, seed):
        g = random.Random(seed); ink = ""
        for k in range(3):
            xx, yy = -9, -5 + k * 6.500
            ink += f"M{xx} {yy}"
            while xx < (9 if k < 2 else 2):
                d_ = g.uniform(2, 3.600); ink += f"q{d_/2:.1f} {g.choice((-3.200, 3.200, -2))} {d_:.1f} 0"; xx += d_
        return (f'<g transform="translate({x:g},{y:g}) rotate({r})"><path d="M-14-14h28v21l-7 7h-21z" fill="{col}"/><path d="M14 7l-7 7v-7z" fill="#06143a" fill-opacity=".35"/>'
                f'<path d="{ink}" fill="none" stroke="#1b2340" stroke-width="1.300" stroke-linecap="round"/></g>')
    YE, PK, MT = "#fde68a", "#f9a8d4", "#99f6e4"
    part(*[note(*n) for n in ((mx - 3, my + 52, -7, YE, 3), (mx - 7, my + 88, 6, PK, 4), (mx + 40, mb + 7, 4, MT, 5), (mx + 74, mb + 9, -6, YE, 6), (mx + mw - 52, my + 5, -5, PK, 7), (mx + mw + 1, my + 26, 7, YE, 8), (mx + mw + (6 if m else 1), my + 126, -4, MT, 9))])
    # the dog, asleep on its cushion
    Y = FLOOR - 3
    b('<g transform="translate(-160,0)">')
    ra, rb = FLOOR - 13, FLOOR + 10                 # the rug lies on the floor, a little longer than the dog
    fringe = "".join(f"M{388-u*24:.1f} {ra+(rb-ra)*u:.1f}l-9 2M{612+u*24:.1f} {ra+(rb-ra)*u:.1f}l9 2" for u in (.04, .23, .42, .61, .8, .97))
    zig = "M392 %gl" % (rb - 5) + " ".join("%g %g" % (9, -5 if i % 2 == 0 else 5) for i in range(24))
    part(f'<path d="{fringe}" {L}/><path d="M388 {ra}H612L636 {rb}H364z" {SOLID}/><path d="M394 {ra+4}H606L621 {rb-10}H379z" {LT}/><path d="{zig}" {LT}/>',
         f'<g class="br"><path d="M462 {Y}c-4-40 28-60 62-57c36 3 56 28 54 57z" {SOLID}/><path d="M522 {Y}c-2-20 12-32 30-28M530 {Y-46}c12 0 22 5 28 13M504 {Y-10}c4-10 4-18 0-26" {LT}/></g>'
         f'<path d="M576 {Y-2}c16-4 18-24 4-34c-1 10-6 14-12 16" {SOLID}/>'
         f'<path d="M414 {Y}c-7-9-2-17 8-19c3-13 13-20 26-20c18 0 28 14 28 39z" {SOLID}/><path d="M448 {Y-36}c14-5 26 6 24 26c-12 2-22-8-24-26z" {SOLID}/>'
         f'<path d="M430 {Y-17}q5 4 10 0" {L}/><circle cx="416" cy="{Y-12}" r="3.2" fill="#fff"/><path d="M422 {Y-4}q8 2 14-2" {LT}/><path d="M462 {Y}h36c4 0 4-8-2-8h-26" {SOLID}/>')
    b(f'<g class="on"><g class="zz" {L}><path d="M426 {Y-54}h9l-9 10h9"/><path d="M441 {Y-72}h7l-7 8h7" stroke-width="1.6"/></g></g></g>')
    b('<filter id="sg" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>')
    style = ("".join(css) + ".p,.br{transform-box:fill-box;transform-origin:center}"
             + ON +
             "@keyframes bl{50%{opacity:.15}}.bl{animation:bl 1.2s steps(1) infinite}"
             "@keyframes br{50%{transform:scaleY(1.035)}}.br{transform-origin:bottom;animation:br 4s ease-in-out infinite}"
             "@keyframes zz{0%{transform:translate(0,6px);opacity:0}40%{opacity:1}100%{transform:translate(6px,-8px);opacity:0}}.zz{animation:zz 3s ease-in-out infinite}")
    return "".join(out), style

def hero():
    for m in (False, True):
        w, pad = size(m)
        view = VIEW[m]
        rh = round(w * view[3] / view[2])
        if m:
            by, gap = [28, 88, 148], 10
            c = [t(pad, 64, "Apratim", NAME, INK, 800, f="d"), t(pad, 118, "Pandey", NAME, INK, 800, f="d")]
            lines = ["Applied AI engineer.", "I fine-tune models, build", "LLM tools and measure", "whether they work."]
            rows, y, lh = [("Open to AI/ML and", INK, 700), ("software roles", INK, 700), ("CSE (AI/ML) at Manipal", DIM, 400), ("University Jaipur,", DIM, 400), ("class of 2027", DIM, 400)], 178, 34
        else:                                       # name tops out level with the first button; the last line sits level with the last one's foot
            by, gap = [44, 128, 212], 12
            c = [t(pad - 2, 84, "Apratim Pandey", NAME, INK, 800, f="d")]
            lines = ["Applied AI engineer. I fine-tune models, build", "LLM tools and measure whether they work."]
            rows, y, lh = [("Open to AI/ML and software roles", INK, 700), ("CSE (AI/ML) at Manipal University Jaipur, class of 2027", DIM, 400)], 145, 35
        c += [t(pad, y + k * lh, l, BODY if m else TITLE, INK) for k, l in enumerate(lines)]
        y += (len(lines) - 1) * lh + (54 if m else 48)
        c += [t(pad, y + k * 32, l, BODY, f_, w_) for k, (l, f_, w_) in enumerate(rows)]
        y += (len(rows) - 1) * 32
        ih = y + (36 if m else 40)
        h = ih + rh
        art, style = room(m, ih)
        k_ = w / view[2]                            # the same beam, carried on up through the text above the room
        shine = f'<g transform="translate({-view[0]*k_:.3f},{ih-view[1]*k_:.3f}) scale({k_:.5f})">{beam(m, ih)}</g>'
        c += [f'<g class="on">{x.replace(INK, "#fff0c9")}</g>' for x in c[:2 if m else 1]]
        bw = 56 if m else 164
        bx = w - pad - bw
        c += [chip(bx, by[0], bw, "" if m else "Resume", logo_cv, True), chip(bx, by[1], bw, "" if m else "LinkedIn", logo_in), chip(bx, by[2], bw, "" if m else "Email", logo_mail)]
        base = sheet(w, h, g=h + NEXT[m][1], nxt=NEXT[m])
        frame = edge(w, h, first=True)
        lx = w * 3 // 4
        y1, y2 = by[1] - gap, by[2] - gap
        room_svg = f'<svg y="{ih}" width="{w}" height="{rh}" viewBox="{" ".join(map(str, view))}">{art}</svg>'
        # while the pieces fly, they sink into the blue at the foot of the drawing instead of being cut off by it
        dusk = (f'<mask id="dk" maskUnits="userSpaceOnUse" x="0" y="{h-44}" width="{w}" height="44"><rect y="{h-44}" width="{w}" height="44" fill="url(#dg)"/></mask><linearGradient id="dg" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".8" stop-color="#fff"/></linearGradient>'
                f'<g class="dk" opacity="0"><rect y="{h-44}" width="{w}" height="44" fill="url(#bn)" mask="url(#dk)"/></g>')
        style += "@keyframes dk{0%,65%{opacity:1}100%{opacity:0}}.dk{animation:dk 2s linear both}"
        for name, box, body, label, st in (
            ("hero-name", (0, 0, lx, y1), None, "Apratim Pandey", ""), ("hero-resume", (lx, 0, w - lx, y1), None, "Resume", ""),
            ("hero-pitch", (0, y1, lx, y2 - y1), None, " ".join(lines), ""), ("hero-linkedin", (lx, y1, w - lx, y2 - y1), None, "LinkedIn", ""),
            ("hero-roles", (0, y2, lx, ih - y2), None, "Open to AI/ML and software roles. CSE (AI/ML) at Manipal University Jaipur, class of 2027.", ""), ("hero-email", (lx, y2, w - lx, ih - y2), None, "Email", ""),
            ("hero", (0, ih, w, rh), base + room_svg + dusk + frame, f"A blueprint drawing of a desk by a city window: a Legion monitor showing {TOTAL:,} contributions and {STARS} GitHub stars, a Lenovo LOQ laptop running T3 Code on a folding stand right beside it, sticky notes, a Pixar-style lamp, a Sony ZV-E10 II on a bendy tripod, iced coffee and a sleeping dog.", style)):
            one = svg(box[2], box[3], body or base + shine + "".join(c) + frame, label, st or ON)
            save(fn(name, m), one.replace(f'viewBox="0 0 {box[2]} {box[3]}"', 'viewBox="%d %d %d %d" preserveAspectRatio="none"' % box, 1))

# ---------- 2. experience ----------
HATCH = '<pattern id="ht" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="#fff" stroke-opacity=".55" stroke-width="1.5"/></pattern>'

def gauge(x, y, w, lo, hi):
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
            out.append(f'<tspan font-weight="{700 if bold else 400}">{esc(seg.replace("~", " "))}</tspan>')
    return f'<text x="{x:g}" y="{y:g}" class="s" font-size="{size or BODY}" fill="{INK}" xml:space="preserve">{"".join(out)}</text>', bold

def job(b, y, W, pad, m, name, when, role):
    b += [t(pad, y + 24, name, TITLE, INK, 800, f="d"), t(W - pad, y + 24, when, NOTE, DIM, anchor="end"), t(pad, y + (56 if m else 53), role, NOTE, DIM)]
    return y + (104 if m else 99)

def points(b, y, pad, m, lines):
    """Bullets. Returns the last baseline."""
    for part in lines:
        bold = False
        for l in wrap3(part, 33 if m else 86):
            el, bold = rich(pad, y, l, bold); b.append(el); y += 30 if m else 28
        y += 18 if m else 16
    return y - (48 if m else 44)

GAINS = (("44%", "71%", "Top-1 accuracy", .44, .71), ("76%", "96.8%", "Top-3 accuracy", .76, .968), ("0.17", "0.84", "Rarest-class F1", .17, .84))

def experience(m):
    W, pad = size(m)
    head, y = heading("EXPERIENCE", m)
    b = [head]
    y = job(b, y, W, pad, m, "Visotonics", "Jun to Aug 2026", "Founder's Office intern, tech")
    y = points(b, y, pad, m, (
        "Rebuilt visotonics.com in 3D with a multi-agent Claude Code workflow.",
        "Built **8** Three.js scenes; homepage 3D build time **2.4~s**~→~**0.5~s**.",
        "Supabase partner portal: admin approval, row-level security,~NDAs."))
    y += 38
    b.append(f'<path d="M{pad} {y:g}H{W-pad}" {LT}/>')
    y = job(b, y + 30, W, pad, m, "HDFC Life", "Jun to Aug 2025", "Generative AI intern")
    if m:                                        # one row per result: name and numbers over the bar
        y -= 6
        for a, z, lab, lo, hi in GAINS:
            b += [t(pad, y + 12, lab, NOTE, INK, 700), t(W - pad, y + 12, z, TITLE, INK, 800, "end", f="d"),
                  gauge(pad, y + 28, W - 2 * pad, lo, hi), t(pad, y + 80, "up from " + a, NOTE, DIM)]
            y += 128
        y += 8
    else:
        gap = 32; bw = (W - 2 * pad - 2 * gap) / 3
        for k, (a, z, lab, lo, hi) in enumerate(GAINS):
            x = pad + k * (bw + gap)
            b += [t(x, y + 26, z, DISPLAY, INK, 800, f="d"), gauge(x, y + 44, bw, lo, hi),
                  t(x, y + 98, lab, NOTE, INK, 700), t(x, y + 126, "up from " + a, NOTE, DIM)]
        y += 176
    y = points(b, y, pad, m, (
        "Fine-tuned Sentence-BERT on **2,900** underwriting queries, **7** overlapping~intents.",
        "Caught a misleading metric: **96.7%** in validation was **41%** on unseen queries. Retrained with MultipleNegativesRankingLoss and a retrieval-based~evaluator.",
        "Traced weak results to bad labels, then hand-relabelled **1,200+** queries.",
        "Held **70%** accuracy on under half the data; presented to VP and HR leadership."))
    H = round(y + 10 + pad)
    below, g = NEXT[m], H + NEXT[m][1]
    NEXT[m] = (H, g % 80, 0)
    save(fn("experience", m), svg(W, H, sheet(W, H, g=g, nxt=below) + f"<defs>{GL}{HATCH}</defs>" + "".join(b) + edge(W, H),
         "Experience. Visotonics, Founder's Office intern, June to August 2026: rebuilt visotonics.com with a multi-agent Claude Code workflow; built 8 Three.js scenes and cut 3D build time from 2.4 s to 0.5 s; built a Supabase partner portal with admin approval, row-level security and NDA signing. HDFC Life, Generative AI intern, June to August 2025: fine-tuned Sentence-BERT on 2,900 underwriting queries across 7 intents; top-1 accuracy 44% to 71%, top-3 76% to 96.8%, rarest-class F1 0.17 to 0.84; caught a 96.7% validation score that fell to 41% on unseen queries; hand-relabelled 1,200+ queries; still 70% accurate on under half the data."))

# ---------- 3. projects ----------
FILM_W, FILM_H = 480, 391                      # desktop: the widget film, drawn bottom-right next to the button
FILM_TOP = 24                                  # space above the widget, under the heading
FILM_ROW = FILM_TOP + FILM_H + 16              # desktop film row (assets/branchglance-float.webp is 840 x FILM_ROW)
VIDEO_H_M = 684                                # phones: full-width copy (branchglance-float-m.webp, 840 x 684) so the widget stays readable

def fetch_commits():
    """Every commit on Branchglance's default branch as (day, login), oldest first."""
    out, cur = [], None
    while True:
        q = ('query($c:String){repository(owner:"apratxxm",name:"branchglance"){releases(first:100,orderBy:{field:CREATED_AT,direction:ASC}){totalCount nodes{tagName publishedAt releaseAssets(first:20){nodes{name downloadUrl}}}} '
             'defaultBranchRef{target{... on Commit{history(first:100,after:$c){pageInfo{hasNextPage endCursor} nodes{committedDate author{user{login}}}}}}}}}')
        req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": {"c": cur}}).encode(),
                                     headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
        if body.get("errors"):
            raise SystemExit("GraphQL error: %s" % body["errors"])
        r = body["data"]["repository"]; h = r["defaultBranchRef"]["target"]["history"]
        out += [(dt.date.fromisoformat(n["committedDate"][:10]), ((n["author"] or {}).get("user") or {}).get("login")) for n in h["nodes"]]
        cur = h["pageInfo"]["endCursor"]
        if not h["pageInfo"]["hasNextPage"]:
            rel = [(n["tagName"], dt.date.fromisoformat(n["publishedAt"][:10])) for n in r["releases"]["nodes"] if n["publishedAt"]]
            exe = [a["downloadUrl"] for n in r["releases"]["nodes"] if n["publishedAt"] for a in n["releaseAssets"]["nodes"] if a["name"] == "BranchglanceSetup.exe"]
            return sorted(out, key=lambda c: c[0]), (exe or ["https://github.com/apratxxm/branchglance/releases"])[-1], rel

BGC, INSTALL, BG_REL = fetch_commits()

def releases(x, y, w, m):
    """Branchglance as a small git graph: work on the upper line merges into main at every release. Wider gaps took more commits. y is main."""
    rel = BG_REL[-6:]
    prev = [BGC[0][0] - dt.timedelta(days=1)] + [d for _, d in BG_REL]
    prev = prev[len(BG_REL) - len(rel):]
    size_ = [math.sqrt(max(1, sum(a < d <= b for d, _ in BGC))) for a, (_, b) in zip(prev, rel)]
    low = 28 if not m else 36                       # room for the curve out and back
    free = w - 9 - low * len(rel)
    xs = [x + 3]
    for s in size_:
        xs.append(xs[-1] + low + free * s / sum(size_))
    up_, r = (14, 18) if m else (12, 14)                                 # work runs on the thin upper line and merges down into main at each release
    out = f'<path d="M{xs[0]:.1f} {y}H{xs[-1]:.1f}" {L}/><path d="M{xs[0]:.1f} {y}c{r/2} 0 {r/2} {-up_} {r} {-up_}H{xs[-1]-r:.1f}" {LT}/>'
    out += "".join(f'<path d="M{q-r:.1f} {y-up_}c{r/2} 0 {r/2} {up_} {r} {up_}" {LT}/>' for q in xs[1:])
    out += f'<circle cx="{xs[0]:.1f}" cy="{y}" r="3" fill="#fff"/>'
    out += "".join(f'<circle cx="{q:.1f}" cy="{y}" r="4.500" fill="#0d2f78" stroke="#fff" stroke-width="2"/>' for q in xs[1:-1])
    # a pulse of light runs along main and sets off the latest release, which always glows a little
    run_ = xs[-1] - xs[0]
    out += (f'<filter id="gd" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter><path class="go" d="M{xs[0]:.1f} {y}H{xs[-1]:.1f}" fill="none" stroke="#8fd0ff" stroke-width="4" stroke-linecap="round" stroke-dasharray="16 {run_+40:.0f}" stroke-dashoffset="18"/>'
            f'<circle class="gl" cx="{xs[-1]:.1f}" cy="{y}" r="9" fill="#8fd0ff" filter="url(#gd)"/><circle class="rg" cx="{xs[-1]:.1f}" cy="{y}" r="6" fill="none" stroke="#8fd0ff" stroke-width="1.5" opacity="0"/><circle cx="{xs[-1]:.1f}" cy="{y}" r="6" fill="#fff"/>')
    global PULSE
    PULSE = (f"@keyframes go{{0%{{stroke-dashoffset:18}}55%,100%{{stroke-dashoffset:{-run_-2:.0f}}}}}.go{{animation:go 3.6s ease-in infinite}}"
             ".gl,.rg{transform-box:fill-box;transform-origin:center}.gl{opacity:.75;animation:gl 3.6s ease-out infinite}@keyframes gl{0%,50%{opacity:.6;transform:scale(1)}60%{opacity:1;transform:scale(1.5)}100%{opacity:.6;transform:scale(1)}}"
             ".rg{animation:rg 3.6s ease-out infinite}@keyframes rg{0%,54%{opacity:0;transform:scale(1)}56%{opacity:.9}90%,100%{opacity:0;transform:scale(2.5)}}")
    short = lambda v: (v[:-2] if v.endswith(".0") and v.count(".") == 2 else v) + (" alpha" if "alpha" in BG_TAG else "")
    out += t(x, y + (40 if m else 36), f"{len(BGC):,} commits", NOTE, DIM) + t(x + w, y + (40 if m else 36), short(rel[-1][0]), NOTE, INK, 700, "end")
    return out

def tally(x, y, n, top, low):
    """A big number with its two-line label beside it, like the results in Experience. y is the number's foot."""
    x2 = x + len(str(n)) * 34 + 12
    return t(x - NAME * .05, y, str(n), NAME, INK, 800, f="d") + t(x2, y - 28, top, NOTE, INK, 700) + t(x2, y, low, NOTE, DIM)

def featured(m):
    """Branchglance as three touching images: heading (SVG), the film row (WebP from the launch video), then a foot (SVG).
    Desktop: copy and button in a narrow left column baked into the film row, the widget film on the right.
    Phones: heading, copy, film full width, button. The version and stars sit in the heading, live, never baked."""
    W, pad = size(m)
    r = REPOS["branchglance"]
    meta = f"{BG_TAG}, {r['stargazerCount']} stars"
    head, top = heading("PROJECTS", m, f"{r['stargazerCount']} stars")
    head += gold(W - pad - (.54 * len(str(r["stargazerCount"])) + 2.28) * NOTE - 18, pad + 22 - NOTE * .36, NOTE * .42)
    ic = 34
    desc = wrap3("An always-on-top widget that shows every Codex and Claude Code agent, which ones need you, and how much usage limit is left.", 31 if m else 29)
    lh = 30 if m else 28
    if m:
        ht = round(pad + 90 + ic + 44 + (len(desc) - 1) * lh + 14)   # as baked into the film; the live layout below is taller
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
    lit = round(ht + vh + hf)                        # the film's backdrop was baked for a card this tall,
    up = 184 if m else 112                           # so the row above the film moves everything down by this much
    dy_ = 0 if m else up                             # on desktop the film covers these; they are drawn for its backdrop only
    b = [head, lockup(pad, y0 + dy_, ic)]
    y = y0 + dy_ + ic + 44
    for l in desc:
        b.append(t(pad, y, l, BODY, INK)); y += lh
    # one row above the film: the release graph on the left, install on the right
    cutx = W * 65 // 100
    weeks_ = max(1, round((BG_REL[-1][1] - BGC[0][0]).days / 7))
    head_ = f"{len(BG_REL)} releases in {weeks_} weeks"
    gw = (W - 2 * pad - 66) / 3                      # desktop: a third of the row, as in Experience
    if m:                                            # phones: the graph across the full width, then the count and the button
        gy = y - lh + 58
        rs = gy + 68
        b += [releases(pad, gy, W - 2 * pad, m), tally(pad, rs + 57, len(BG_REL), "releases", f"in {weeks_} weeks")]
        ib, iw, il = rs + 12, W - pad - cutx, "Install"
    else:
        rs = ht + 8
        b += [releases(pad + gw - 26, rs + 28, gw + 14, m), tally(pad, rs + 64, len(BG_REL), "releases", f"in {weeks_} weeks")]
        ib, iw, il = rs + 20, 250, "Install for Windows"
    ix = W - pad - iw
    b.append(f'<rect x="{ix+1}" y="{ib+1}" width="{iw-2}" height="46" rx="3" fill="{INK}" stroke="#fff" stroke-width="2"/>' + t(ix + 16, ib + 32, il, NOTE, BLUE, 700)
             + f'<path d="M{W-pad-23} {ib+14}v13m-6-6l6 6 6-6M{W-pad-31} {ib+33}h16" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(button(pad, by + up, 250 if m else 230, "View on GitHub"))
    ht += up
    H = lit + up + (0 if m else 24)                  # an image under 24 px tall leaves a gap on GitHub, whose lines are that high
    # the film's compression washes out the fine grid, so the grid fades back in under it instead of starting on a hard line
    gf = 60 if m else H - ht - vh
    fade = (f'<linearGradient id="fo" x2="0" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="fm"><rect y="{ht+vh:g}" width="{W}" height="{gf:g}" fill="url(#fo)"/></mask>'
            f'<rect y="{ht+vh:g}" width="{W}" height="{gf:g}" fill="url(#bg)" mask="url(#fm)"/>')
    c0 = (gy - 26 if m else rs) - 4                  # no grid behind the release graph: its thin curves need a plain ground
    ga = ht - c0 + 50
    fade += (f'<mask id="fa"><rect y="{ht-ga:g}" width="{W}" height="{ga}" fill="url(#fb)"/></mask><linearGradient id="fb" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset="{50/ga:.3f}" stop-color="#fff"/></linearGradient>'
             f'<rect y="{ht-ga:g}" width="{W}" height="{ga}" fill="url(#bg)" mask="url(#fa)"/>')
    if m:                                            # the film's halo reaches its last row on phones: let it die away above and below
        fade += f'<radialGradient id="hl" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate({W/2:g},{ht+vh:g}) scale({W*.62:g},44)"><stop stop-color="#ff6482" stop-opacity=".065"/><stop offset="1" stop-color="#ff6482" stop-opacity="0"/></radialGradient><rect y="{ht+vh:g}" width="{W}" height="44" fill="url(#hl)"/>'
        fade += f'<radialGradient id="hu" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate({W/2:g},{ht:g}) scale({W*.62:g},56)"><stop stop-color="#8988ff" stop-opacity=".075"/><stop offset="1" stop-color="#8988ff" stop-opacity="0"/></radialGradient><rect y="{ht-56:g}" width="{W}" height="56" fill="url(#hu)"/>'
    body = sheet(W, H, lit, up) + fade + "".join(b) + edge(W, H)
    NEXT[m] = (lit, up, up)
    global LAST
    LAST = LAST + [(lit, up - H)]                    # so the contributions grid carries on with the same light and grid
    def cut(y0, h, label, x0=0, w=None):
        w = w or W
        one = svg(w, round(h), body, label, PULSE if label[:4] in ('Bran', 'Inst', 'Proj') else "")
        return one.replace(f'viewBox="0 0 {w} {round(h)}"', f'viewBox="{x0} {y0:g} {w} {round(h)}" preserveAspectRatio="none"', 1)
    save(fn("branchglance-weeks", m), cut(rs, ht - rs, f"Branchglance: {head_}, {len(BGC):,} commits, now at {BG_REL[-1][0]}.", 0, cutx))
    save(fn("branchglance-install", m), cut(rs, ht - rs, "Install Branchglance for Windows", cutx, W - cutx))
    save(fn("branchglance", m), cut(0, rs, f"Projects. Branchglance, {meta}: an always-on-top widget that shows every Codex and Claude Code agent, which ones need you, and how much usage limit is left."))
    save(fn("branchglance-foot", m), cut(ht + vh, H - ht - vh, "View Branchglance on GitHub."))
    if os.environ.get("FILM_BG"):                        # local only: the backdrop the film is laid on, for xvid/pack3.py
        open(os.environ["FILM_BG"] + ("-m" if m else "") + ".svg", "w", encoding="utf-8").write(cut(ht, vh, "film backdrop"))
    print("featured geometry", W, H, ht, round(vh))

# ---------- 4. flight path ----------
def stat(x, y, val, lab):
    l1, _, l2 = lab.partition("|")
    out = t(x, y + 40, val, DISPLAY, INK, 700) + t(x, y + 72, l1, NOTE, DIM)
    return out + (t(x, y + 100, l2, NOTE, DIM) if l2 else "")

# Clawd, Claude Code's mascot, on its own pixel grid: 16 wide, legs drawn apart so they can shuffle
CLAWD = "M2 0H14V4H16V6H14V8H2V6H0V4H2z"
CLAY = "#D97757"

def signal(m):
    """Six months of contributions with Clawd stumbling across them: it hops from column to column along the top edges of the busiest days,
    trips now and then, and every square it lands on glows clay for a moment."""
    W, pad = size(m)
    weeks = WEEKS[-26:]
    cs = 11 if m else 24
    step = (W - 2 * pad - cs) / (len(weeks) - 1)
    gy = 26 if m else 28                           # no heading: it runs on from Projects
    ch = 11 if m else 17; sv = ch + (3.5 if m else 6)
    k = 1.5 if m else 2.2                          # Clawd's pixel
    gy += round(6 * k)                              # headroom for the top row
    op = {"NONE": 0, "FIRST_QUARTILE": .3, "SECOND_QUARTILE": .55, "THIRD_QUARTILE": .8, "FOURTH_QUARTILE": 1}
    # where it lands: the busiest day within two rows of the last landing; quiet weeks zigzag
    rows, r = [], 3
    for i, w in enumerate(weeks):
        lv = {dt.date.fromisoformat(d["date"]).isoweekday() % 7: op[d["contributionLevel"]] for d in w["contributionDays"]}
        near = [q for q in lv if 0 < abs(q - r) <= 2] or list(lv)
        r = max(near, key=lambda q: (lv[q], (q > r) == (i % 2 == 0), -abs(q - 3)))
        rows.append(r)
    run_s, n = 15.0, len(weeks) + 2                 # one hop per column, plus walking on and off
    cells = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            q = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            x, yy, o = pad + wi * step, gy + q * sv, op[d["contributionLevel"]]
            cells.append(f'<rect x="{x:.1f}" y="{yy:.1f}" width="{cs}" height="{ch}" fill="#fff" fill-opacity="{o}"/>' if o else
                         f'<rect x="{x+.5:.1f}" y="{yy+.5:.1f}" width="{cs-1}" height="{ch-1}" fill="none" stroke="#fff" stroke-opacity=".22"/>')
            if q == rows[wi]:
                cells.append(f'<rect x="{x:.1f}" y="{yy:.1f}" width="{cs}" height="{ch}" fill="{CLAY}" class="lit" style="animation-delay:{run_s*(wi+1)/n:.2f}s"/>')
    grid_b = gy + 6 * sv + ch
    at = lambda i: (pad + i * step + cs / 2, gy + rows[min(max(i, 0), len(rows) - 1)] * sv)
    pose = lambda x, y, a=0, sx=1, sy=1: f"transform:translate({x:.1f}px,{y:.1f}px) rotate({a}deg) scale({sx},{sy})"
    frames = []
    for i in range(-1, len(weeks) + 1):
        (x, y), p = at(i), 100 * (i + 1) / n
        x += -20 if i < 0 else 20 if i == len(weeks) else 0
        trip = i % 7 == 4                           # lands badly, tips over the edge, scrambles upright
        lean = 38 if trip else (9 if i % 2 else -9)
        frames.append(f"{p:.2f}%{{{pose(x, y, lean, 1.1, .82)};animation-timing-function:ease-out}}")
        if i < len(weeks):
            if trip:
                frames.append(f"{p+100/n*.28:.2f}%{{{pose(x+3, y, -16)}}}")
            frames.append(f"{p+100/n*.42:.2f}%{{{pose(x, y, 0)};animation-timing-function:ease-out}}")
            x2, y2 = at(i + 1)
            spin = 14 if y2 > y else -14
            frames.append(f"{p+100/n*.72:.2f}%{{{pose((x+x2)/2, min(y, y2)-sv*.55, spin, .94, 1.08)};animation-timing-function:ease-in}}")
    body = f'<path d="{CLAWD}"/>'
    legs = lambda xs, c: f'<g class="{c}">' + "".join(f'<rect x="{x}" y="8" width="1.4" height="3"/>' for x in xs) + '</g>'
    eyes = '<path d="M4 2h1v2h-1zM11 2h1v2h-1z" fill="#141413"/>'
    clawd = f'<g transform="scale({k}) translate(-8,-11)" fill="{CLAY}"><path d="M2 0H14V4H16V6H14V11H2V6H0V4H2z" fill="#0b2a6b" stroke="#0b2a6b" stroke-width="1.6" fill-opacity=".9"/>{body}{eyes}{legs((2.6, 9.6), "l1")}{legs((5, 12), "l2")}</g>'
    best = max(range(6, len(weeks) - 1), key=lambda i: sum(d["contributionCount"] for d in weeks[i]["contributionDays"]))
    clip = f'<clipPath id="sc"><rect x="1" y="0" width="{W-2}" height="{grid_b+20}"/></clipPath>'
    b = cells + [f'{clip}<g clip-path="url(#sc)"><g class="cw" style="{pose(*at(best))}">{clawd}</g></g>']
    b.append(t(pad, grid_b + (44 if m else 46), "GitHub contributions, day by day", NOTE, DIM))
    H = round(grid_b + (44 if m else 46) + pad)
    style = (f"@keyframes cw{{{''.join(frames)}}}.cw{{animation:cw {run_s}s linear infinite}}"
             f".lit{{opacity:0;animation:lit {run_s}s linear infinite}}@keyframes lit{{0%{{opacity:.7}}4%{{opacity:.6}}16%,100%{{opacity:0}}}}"
             "@keyframes lg{50%{transform:translateY(-1px)}}.l1,.l2{animation:lg .3s steps(1) infinite}.l2{animation-delay:.15s}")
    save(fn("signal", m), svg(W, H, sheet(W, H, *LAST[m]) + "".join(b) + edge(W, H, last=True), "Clawd, the Claude Code mascot, stumbles across the last 6 months of contributions.", style))

for m in (False, True):                              # bottom up: each section ends in the light of the one below
    featured(m); signal(m); experience(m)
hero()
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
    new = re.sub(r'<a href="[^"]*">(?=<picture><source [^>]*branchglance-install)', f'<a href="{INSTALL}">', new)
    if new != text:
        open(readme, "w", encoding="utf-8", newline=chr(10)).write(new)

bust_cache()

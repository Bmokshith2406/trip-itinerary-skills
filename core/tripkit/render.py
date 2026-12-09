"""The three printed designs. Each takes a Trip and returns one standalone HTML document.

timetable  compact A4 sheets, a table per day: time, stop, drive to get here, stay, buffer.
journal    cover with a road map, then two days a page: a day bar, a stop rail, large photographs.
onepage    a single A4 page to share: every day in a line, the map, and a box for one reader.
"""
import base64, io, math, os
from .core import T, dur

MOON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor"/></svg>'
PLANE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15.5v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V8.5l-8 5v2l8-2.5V18l-2 1.5V21l3.5-1 3.5 1v-1.5L13 18v-5z" fill="currentColor"/></svg>'
TRAIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3l2 3h-2.4l-1.4-2H8.800l-1.400 2H5l2-3a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3zm-1 4v4h12V7zm2 9.500a1.300 1.300 0 1 0 0-2.600 1.300 1.300 0 0 0 0 2.600zm8 0a1.300 1.300 0 1 0 0-2.600 1.300 1.300 0 0 0 0 2.600z" fill="currentColor"/></svg>'.replace("00 ", " ").replace("00z", "z")
CAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 11l1.6-4.2A2 2 0 0 1 8.5 5.5h7a2 2 0 0 1 1.9 1.3L19 11m-14 0h14a2 2 0 0 1 2 2v3.5H3V13a2 2 0 0 1 2-2zm1.5 5.5V18m11-1.5V18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICONS = {"moon": MOON, "plane": PLANE, "train": TRAIN, "car": CAR}
OPT = '<span class="opt">Optional</span>'
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Barlow+Semi+Condensed:wght@500;600;700&family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">'
HERE = os.path.dirname(os.path.abspath(__file__))


def css(name):
    return open(os.path.join(HERE, "css", name + ".css")).read()


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class R:
    """State shared by the renderers for one trip."""

    def __init__(self, trip):
        self.t, self.d = trip, trip.d
        self.sched, self.warnings = trip.schedule()
        self._img = {}
        self.km = round(sum(s["km"] for s in self.sched))
        self.drive = sum(s["drive"] for s in self.sched)
        self.buffer = sum(s["buffer"] for s in self.sched)

    # ---- small pieces ----
    def region_css(self):
        rules = "".join(f".rg-{k}{{--c:{v['color']}}}" for k, v in self.t.regions.items())
        accent = self.d.get("accent") or list(self.t.regions.values())[-1]["color"]
        return rules + f":root{{--accent:{accent}}}"

    def rname(self, key):
        return self.t.regions[key]["name"]

    def img(self, key, mw=1000):
        if (key, mw) not in self._img:
            from PIL import Image
            path = self.t.p("photos", f"{key}.jpg")
            if not os.path.exists(path):
                raise SystemExit(f"photo \"{key}\" is used but photos/{key}.jpg is missing. Run photos-fetch.")
            im = Image.open(path).convert("RGB")
            if im.width > mw:
                im = im.resize((mw, round(im.height * mw / im.width)), Image.LANCZOS)
            b = io.BytesIO()
            im.save(b, "JPEG", quality=85, optimize=True)
            self._img[(key, mw)] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
        return self._img[(key, mw)]

    def pos(self, key):
        return self.d.get("photos", {}).get(key, {}).get("position", "50% 50%")

    def figure(self, ph, cls="ph", mw=1000):
        k = ph["key"]
        return f'<figure class="{cls}"><img src="{self.img(k, mw)}" alt="{esc(ph["caption"])}" style="object-position:{self.pos(k)}"><figcaption>{esc(ph["caption"])}{" " + OPT if ph.get("optional") else ""}</figcaption></figure>'

    def place(self, row):
        txt = esc(row["place"]) + (" " + OPT if row.get("optional") else "")
        return (ICONS[row["icon"]] if row.get("icon") else "") + txt

    def credits(self):
        names = []
        for c in self.t.credits.values():
            a = c.get("artist", "").strip()
            if a and a not in names and not c.get("own"):
                names.append(a)
        if not names:
            return ""
        return "Photographs from Wikimedia Commons, used under their Creative Commons licences: " + ", ".join(names) + ". Road distances and the route map from OpenStreetMap."

    def key(self, extra=""):
        return '<p class="key">' + "".join(f'<span class="rg-{k}">{esc(v["name"])}</span>' for k, v in self.t.regions.items()) + extra + "</p>"

    def facts(self):
        nights = sum(s["nights"] for s in self.d.get("stays", []))
        noun = self.d.get("region_noun", "regions")
        return len(self.sched), nights, len(self.t.regions), noun

    def span(self, a, b):
        """'Days 3 to 6 · 20–23 December' for a run of days."""
        A, B = self.sched[a], self.sched[b]
        days = f"Day {A['n']}" if a == b else (f"Days {A['n']} and {B['n']}" if b - a == 1 else f"Days {A['n']} to {B['n']}")
        dates = f"{A['d']} {A['month']}" if a == b else (f"{A['d']}–{B['d']} {B['month']}" if A["month"] == B["month"] else f"{A['d']} {A['mon']} – {B['d']} {B['mon']}")
        return f"{days} · {dates}"

    def route_strip(self):
        r = self.d.get("route", [])
        li = "".join(f'<li class="rg-{s["region"]}"><span class="node num">{s["nights"]}</span><b>{esc(s["place"])}</b><span>{esc(s["dates"])}</span></li>' for s in r)
        end = self.d.get("route_end")
        if end:
            li += f'<li class="end"><span class="node">{ICONS[end.get("icon", "plane")]}</span><b>{esc(end["place"])}</b><span>{esc(end["dates"])}</span></li>'
        return f'<ol class="route" style="grid-template-columns:repeat({len(r) + (1 if end else 0)},1fr)">{li}</ol>'

    def stays(self):
        st = self.d.get("stays", [])
        if not st:
            return ""
        nights = sum(s["nights"] for s in st)
        cells = "".join(f'<div class="stay rg-{s["region"]}"><b class="num">{s["nights"]}</b><div><strong>{esc(s["place"])}</strong><span>{"night" if s["nights"] == 1 else "nights"} · {esc(s["dates"])}</span></div></div>' for s in st)
        return f'<section class="stays"><p class="eyebrow">Where we sleep · {nights} nights</p><div class="staygrid" style="grid-template-columns:repeat({len(st)},1fr)">{cells}</div></section>'

    def bars(self):
        mx = max(s["drive"] for s in self.sched) or 1
        return "".join(f'<div class="bar rg-{s["region"]}"><span class="bd num">{s["wd"]} {s["d"]}</span><span class="bt"><i style="width:{s["drive"] / mx * 100:.1f}%"></i></span><span class="bv num"><b>{dur(s["drive"])}</b> · {round(s["km"])} km</span><span class="bo num">{s["start"]}–{s["end"]}</span></div>' for s in self.sched)

    def two(self):
        checks = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in self.d.get("checks", []))
        method = self.d.get("method", "")
        left = f'<div><p class="eyebrow">Time on the road, day by day</p><div class="bars">{self.bars()}</div><p class="tot num"><b>{self.km:,} km</b> by road · <b>{dur(self.drive)}</b> driving · <b>{dur(self.buffer)}</b> of buffer</p>' + (f'<p class="method"><b>How the times were worked out.</b> {esc(method)}</p>' if method else "") + "</div>"
        right = f'<div><p class="eyebrow">Check before you go</p><ol class="check">{checks}</ol></div>' if checks else "<div></div>"
        return f'<section class="two">{left}{right}</section>'

    def highs(self):
        h = self.d.get("highs", [])
        if not h:
            return ""
        cells = "".join(f'<div><b>{esc(x["value"])}<small> {esc(x.get("unit", ""))}</small></b><span>{esc(x["label"])}</span></div>' for x in h)
        return f'<section class="highs"><p class="eyebrow">{esc(self.d.get("highs_title", "The high points"))}</p><div class="hg num" style="grid-template-columns:repeat({len(h)},1fr)">{cells}</div></section>'

    def tickets(self, compact=False):
        tr = self.d.get("transport")
        if not tr:
            return ""
        out = ""
        for L in tr["legs"]:
            icon = ICONS[L.get("icon", "plane")]
            if compact:
                out += f'<div class="tk"><div class="tkh"><span><b>{esc(L["tag"])}</b> · {esc(L["date"])}</span><span>{esc(L.get("carrier", ""))} <b>{esc(L.get("no", ""))}</b></span></div><div class="tkr"><div><b class="num">{L["dep"]}</b><span>{esc(L["from_code"])} · {esc(L["from"])}</span></div><div class="mid"><i></i>{icon}<i></i><span>{esc(L.get("duration", ""))}</span></div><div class="r"><b class="num">{L["arr"]}</b><span>{esc(L["to_code"])} · {esc(L["to"])}</span></div></div></div>'
            else:
                out += f'<div class="tk"><div class="tkh"><span><b>{esc(L["tag"])}</b> · {esc(L["date"])}</span><span>{esc(L.get("carrier", ""))} <b>{esc(L.get("no", ""))}</b></span></div><div class="tkr"><div><b class="num">{L["dep"]}</b><strong>{esc(L["from_code"])}</strong><span>{esc(L["from"])}</span><em>{esc(L.get("from_sub", ""))}</em></div><div class="mid"><i></i>{icon}<i></i><span>{esc(L.get("duration", ""))}</span></div><div class="r"><b class="num">{L["arr"]}</b><strong>{esc(L["to_code"])}</strong><span>{esc(L["to"])}</span><em>{esc(L.get("to_sub", ""))}</em></div></div></div>'
        return out

    def ref(self):
        tr = self.d["transport"]
        return f'<p class="pnr">{esc(tr.get("ref_label", ""))} <b>{esc(tr["ref"])}</b></p>' if tr.get("ref") else "<p></p>"

    # ---- map ----
    def map(self):
        """A road map drawn from real road shapes: night stops as numbered discs, other places as small rings."""
        m = self.d.get("map")
        if not m:
            return ""
        P, G = self.t.places, self.t.roads.get("geom", {})
        lines = []
        for leg in m.get("legs", []):
            k = f"{leg['from']}>{leg['to']}"
            co = G.get(k) if not leg.get("straight") else None
            if not co:
                co = [[P[leg["from"]][1], P[leg["from"]][0]], [P[leg["to"]][1], P[leg["to"]][0]]]
            lines.append((leg, co))
        pts = [c for _, co in lines for c in co] + [[P[n["at"]][1], P[n["at"]][0]] for n in m.get("nodes", [])] + [[c["lon"], c["lat"]] for c in m.get("context", [])]
        if m.get("bounds"):
            w, s, e, n = m["bounds"]
        else:
            w, e = min(p[0] for p in pts), max(p[0] for p in pts)
            s, n = min(p[1] for p in pts), max(p[1] for p in pts)
            px, py = (e - w) * 0.16 + 0.05, (n - s) * 0.06 + 0.03
            w, e, s, n = w - px, e + px, s - py, n + py
        k = math.cos(math.radians((s + n) / 2))
        sc = 86 / ((e - w) * k)  # the type sizes in the CSS assume a drawing about 86 units wide
        X = lambda lon, lat: ((lon - w) * k * sc, (n - lat) * sc)
        path = lambda co: "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in (X(*c) for c in co))
        svg = "".join(f'<path class="ret" d="{path(co)}"/>' for leg, co in lines if leg.get("style") == "return")
        svg += "".join(f'<path class="rd rg-{leg["region"]}{" dash" if leg.get("style") == "dash" else ""}" d="{path(co)}"/>' for leg, co in lines if leg.get("style") != "return")
        for nd in m.get("nodes", []):
            x, y = X(P[nd["at"]][1], P[nd["at"]][0])
            dx, dy, an = nd.get("dx", 3.6), nd.get("dy", 1), nd.get("anchor", "start")
            if nd.get("nights"):
                svg += f'<circle class="nd rg-{nd["region"]}" cx="{x:.1f}" cy="{y:.1f}" r="2.7"/><text class="nn" x="{x:.1f}" y="{y + 1.05:.1f}">{nd["nights"]}</text><text class="lb" x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{an}">{esc(nd["label"])}</text>'
                svg += f'<text class="lsub" x="{x + dx:.1f}" y="{y + dy + 2.9:.1f}" text-anchor="{an}">{nd["nights"]} night{"" if nd["nights"] == 1 else "s"}</text>'
            else:
                svg += f'<circle class="sm rg-{nd["region"]}" cx="{x:.1f}" cy="{y:.1f}" r="1.1"/><text class="ls" x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{an}">{esc(nd["label"])}</text>'
        for c in m.get("context", []):
            x, y = X(c["lon"], c["lat"])
            svg += f'<text class="ctx" x="{x:.1f}" y="{y:.1f}">{esc(c["text"])}</text>'
        skm = m.get("scale_km", 50)
        sx, sy = (e - w) * k * sc * 0.66, (n - s) * sc - 3
        if m.get("scale_at"):
            sx, sy = X(*m["scale_at"])
        svg += f'<path class="scale" d="M{sx:.1f} {sy:.1f} h{skm / 111 * sc:.1f}"/><text class="lsub" x="{sx:.1f}" y="{sy - 1.2:.1f}">{skm} km</text>'
        return f'<svg class="map" viewBox="0 0 {(e - w) * k * sc:.1f} {(n - s) * sc:.1f}" role="img" aria-label="Route map">{svg}</svg>'

    def map_key(self):
        has_ret = any(l.get("style") == "return" for l in self.d.get("map", {}).get("legs", []))
        return self.key(f'<span class="retk">{esc(self.d["map"].get("return_label", "Road back"))}</span>' if has_ret else "")

    def doc(self, style, title, body):
        return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
{FONTS}
<style>{css(style)}{self.region_css()}</style></head><body>
<div class="toolbar"><button type="button" onclick="window.print()">Print or save as PDF</button></div>
{body}
</body></html>'''


# ---------------------------------------------------------------- timetable
def _tt_day(r, s):
    tr, pending = "", ""
    for row in s["rows"]:
        if row["kind"] == "leg":
            pending = row["label"]
            continue
        small = f'<small>{esc(row["note"])}</small>' if row["note"] else ""
        buf = f'<i>+{row["buffer"]}</i>' if row["buffer"] else ""
        tr += f'<tr class="{row["cls"]}"><td class="t num">{row["time"]}</td><td class="p"><span>{r.place(row)}</span>{small}</td><td class="dr num">{pending}</td><td class="s num">{dur(row["stay"]) if row["stay"] else ""}</td><td class="b num">{buf}</td></tr>'
        pending = ""
    photos = [p for p in s["day"].get("photos", []) if not p.get("extra")]
    ph = "".join(r.figure(p, mw=820) for p in photos)
    return f'''<article class="day rg-{s["region"]}{" nophoto" if not ph else ""}">
<div class="date"><span class="wd">{s["wd"]}</span><b class="num">{s["d"]}</b><span class="mo">{s["mon"]}</span></div>
<div class="body"><div class="dhead"><div><p class="eyebrow">Day {s["n"]} · {esc(r.rname(s["region"]))}</p><h3>{esc(s["day"]["head"])}</h3></div>
<p class="stats num"><span><b>{round(s["km"])} km</b> on the road</span><span><b>{dur(s["drive"])}</b> driving</span><span><b>{dur(s["buffer"])}</b> buffer</span></p></div>
<table class="tl"><thead><tr><th>Time</th><th>Stop</th><th>Drive to get here</th><th>Stay</th><th>Buffer</th></tr></thead><tbody>{tr}</tbody></table></div>
{"<div class='photos'>" + ph + "</div>" if ph else ""}
</article>'''


def _tt_height(s):
    stops = [x for x in s["rows"] if x["kind"] == "stop"]
    notes = sum(1 + len(x["note"]) // 62 for x in stops if x["note"])
    return max(40, 17 + len(stops) * 5.2 + notes * 3.0)


def timetable(trip):
    r = R(trip)
    d = r.d
    days = [_tt_day(r, s) for s in r.sched]
    heights = [_tt_height(s) for s in r.sched]
    tail_h = 28 + max(len(r.sched) * 4.4 + 44, sum(4.4 + 3.4 * (1 + len(b) // 75) for a, b in d.get("checks", []))) + 10
    first_cap = 279 - (17 + 42 + 30 + 13) - (46 if d.get("transport") else 0)
    pages = d.get("layout", {}).get("timetable", {}).get("pages")
    if not pages:  # pack days into pages by estimated height; override with layout.timetable.pages if the fit check fails
        pages, cur, used, cap = [], [], 0, first_cap
        for i, h in enumerate(heights):
            if cur and used + h > cap:
                pages.append(cur)
                cur, used, cap = [], 0, 262
            cur.append(i)
            used += h
        pages.append(cur)
        if used + tail_h > (first_cap if len(pages) == 1 else 262):
            pages.append([])
    total = len(pages)
    foot = lambda n: f'<footer class="foot"><span>{esc(d.get("short_title", d["title"]))} <i>· {esc(d.get("footer_note", "Times are a plan worked out from road distances. Confirm on the ground."))}</i></span><span>{n} / {total}</span></footer>'
    nd, nn, nr, noun = r.facts()
    out = ""
    for n, idx in enumerate(pages, 1):
        body = ""
        if n == 1:
            body += f'''<header class="mast"><div><p class="eyebrow">{esc(d.get("eyebrow", ""))}</p><h1>{esc(d["title"])}</h1></div>
<div class="when"><b>{esc(d["dates_label"])}</b><span>{nd} days · {nn} nights · {nr} {noun}</span></div></header>
<figure class="hero"><img src="{r.img(d["hero"]["photo"], 1920)}" alt="{esc(d["hero"]["caption"])}" style="object-position:{r.pos(d["hero"]["photo"])}"><figcaption>{esc(d["hero"]["caption"])}</figcaption></figure>
<div class="routewrap"><div class="rhead"><p class="eyebrow">The route · nights at each stop</p>{r.key()}</div>{r.route_strip()}</div>'''
            if d.get("transport"):
                tr = d["transport"]
                lines = "".join(f"<span><b>{esc(a)}</b> {esc(b)}</span>" for a, b in tr.get("lines", []))
                body += f'<section class="flights"><div class="rhead"><p class="eyebrow">{esc(tr["title"])}</p>{r.ref()}</div><div class="tks">{r.tickets()}</div><p class="pax">{lines}</p></section>'
            body += '<p class="how"><b>How to read a day.</b> Each row is one stop: when you arrive and leave, the drive that gets you there, how long you stay, and the spare time added on top. Every stop has its own buffer.</p>'
        else:
            label = r.span(idx[0], idx[-1]) if idx else "The trip in numbers"
            body += f'<header class="mast slim"><p class="eyebrow">{esc(d.get("eyebrow", ""))}</p><div class="when"><span>{label}</span></div></header>'
        last = n == total
        if idx:
            body += f'<div class="days{" last" if last else ""}">{"".join(days[i] for i in idx)}</div>'
        if last:
            body += r.stays() + r.two() + f'<p class="credits">{esc(r.credits())}</p>'
        out += f'<section class="page"><div class="inner">{body}{foot(n)}</div></section>'
    return r.doc("timetable", d["title"], out), r


# ---------------------------------------------------------------- journal
def _legend():
    return '<p class="lg"><span class="stay">At a stop</span><span class="buf">Buffer</span><span class="drive">Driving</span></p>'


def _j_day(r, s):
    g0, g1 = (T(x) for x in r.d.get("window", ["05:00", "21:00"]))
    pct = lambda t: f"{(t - g0) / (g1 - g0) * 100:.2f}%"
    wid = lambda a, b: f"{(b - a) / (g1 - g0) * 100:.2f}%"
    li = ""
    for row in s["rows"]:
        if row["kind"] == "leg":
            li += f'<li class="leg"><span>{CAR}{row["label"]} drive</span></li>'
        else:
            small = f'<small>{esc(row["note"])}</small>' if row["note"] else ""
            li += f'<li class="stop {row["cls"]}"><time class="num">{row["time"]}</time><i class="dot"></i><div class="pl"><b>{r.place(row)}</b>{small}</div><span class="stay num">{dur(row["stay"]) if row["stay"] else ""}</span><span class="buf num">{"+" + str(row["buffer"]) if row["buffer"] else ""}</span></li>'
    bars = "".join(f'<i class="{k}" style="left:{pct(max(a, g0))};width:{wid(max(a, g0), min(b, g1))}"></i>' for k, a, b in s["segs"] if min(b, g1) > max(a, g0))
    ticks = "".join(f'<span style="left:{pct(h * 60)}">{h:02d}</span>' for h in range(g0 // 60 + 1, g1 // 60, 2))
    sun = T(r.d["sunset"]) if r.d.get("sunset") else None
    sunmark = f'<em style="left:{pct(sun)}"></em>' if sun else ""
    sunlabel = f'<span class="sun" style="left:{pct(sun)}">sunset</span>' if sun else ""
    photos = s["day"].get("photos", [])
    ph = "".join(r.figure(p) for p in photos)
    return f'''<article class="day rg-{s["region"]}{" nophoto" if not ph else ""}">
<header class="dh"><div class="dn"><b class="num">{s["d"]}</b><span>{s["wd"]}<br>{s["mon"]}</span></div>
<div class="dt"><p class="eyebrow">Day {s["n"]:02d} · {esc(r.rname(s["region"]))}</p><h3>{esc(s["day"]["head"])}</h3></div>
<dl class="ds num"><div><dt>On the road</dt><dd>{round(s["km"])}<small> km</small></dd></div><div><dt>Driving</dt><dd>{dur(s["drive"])}</dd></div><div><dt>Buffer</dt><dd>{dur(s["buffer"])}</dd></div><div><dt>Out</dt><dd>{s["start"]}<small> to </small>{s["end"]}</dd></div></dl></header>
<div class="gantt"><div class="track">{bars}{sunmark}</div><div class="ticks num">{ticks}{sunlabel}</div></div>
<div class="db"><ol class="tl"><li class="th"><span>Time</span><span></span><span>Stop</span><span>Stay</span><span>Buffer</span></li>{li}</ol>
{"<div class='photos n" + str(len(photos)) + "'>" + ph + "</div>" if ph else ""}</div>
</article>'''


def _j_height(s):
    stops = [x for x in s["rows"] if x["kind"] == "stop"]
    legs = [x for x in s["rows"] if x["kind"] == "leg"]
    notes = sum(1 + len(x["note"]) // 60 for x in stops if x["note"])
    return 36 + len(stops) * 6.4 + len(legs) * 4.3 + notes * 3.2


def journal(trip):
    r = R(trip)
    d = r.d
    days = [_j_day(r, s) for s in r.sched]
    per = d.get("layout", {}).get("journal", {}).get("per_page", 2)
    groups = d.get("layout", {}).get("journal", {}).get("pages") or [list(range(i, min(i + per, len(days)))) for i in range(0, len(days), per)]
    tail = r.stays() + r.highs()
    spare = 262 - sum(_j_height(r.sched[i]) for i in groups[-1])
    tail_on_days = spare >= 78  # stays and high points ride on the last day page when it has room
    total = len(groups) + 2
    foot = lambda n, note=True: f'<footer class="foot{"" if note else " cf"}"><span>{esc(d["title"])}' + (f' <i>· {esc(d.get("footer_note", "Times are a plan worked out from road distances. Confirm on the ground."))}</i>' if note else "") + f'</span><span class="num">{n:02d} / {total:02d}</span></footer>'
    page = lambda n, inner, label: f'<section class="page"><div class="inner"><header class="mast"><p class="eyebrow">{esc(d.get("eyebrow", ""))}</p><p class="pl2">{label}</p>{_legend()}</header>{inner}{foot(n)}</div></section>'
    nd, nn, nr, noun = r.facts()
    side = f'<dl class="big num"><div><dd>{nd}</dd><dt>days</dt></div><div><dd>{nn}</dd><dt>nights</dt></div><div><dd>{nr}</dd><dt>{noun}</dt></div><div><dd>{r.km:,}</dd><dt>km by road</dt></div></dl>'
    if d.get("transport"):
        tr = d["transport"]
        lines = "".join(f'<p class="pax"><b>{esc(a)}</b>{esc(b)}</p>' for a, b in tr.get("lines", []))
        side += f'<div class="fl"><div class="rhead"><p class="eyebrow">{esc(tr["title"])}</p>{r.ref()}</div>{r.tickets(compact=True)}{lines}</div>'
    w0, w1 = r.d.get("window", ["05:00", "21:00"])
    side += f'<div class="howto"><p class="eyebrow">How to read a day</p><p>Each stop shows when you arrive and leave, how long you stay and the spare time added on top. The line between two stops is the drive. The bar under each day\'s title shows the whole day from {w0} to {w1}.</p>{_legend()}</div>'
    hero = d["hero"]
    cover = f'''<section class="page cover"><figure class="chero"><img src="{r.img(hero["photo"], 1920)}" alt="{esc(hero["caption"])}" style="object-position:{r.pos(hero["photo"])}">
<div class="ct"><p class="eyebrow">{esc(d.get("eyebrow", ""))}</p><h1>{d.get("title_html") or esc(d["title"])}</h1><p class="cd num">{esc(d["dates_label"])}</p></div><figcaption>{esc(hero["caption"])}</figcaption></figure>
<div class="cbody"><div class="cmap"><p class="eyebrow">The route</p>{r.map()}{r.map_key() if d.get("map") else ""}</div><div class="cside">{side}</div></div>{foot(1, False)}</section>'''
    out = cover
    for n, idx in enumerate(groups, 2):
        extra = tail if (tail_on_days and n == len(groups) + 1) else ""
        out += page(n, f'<div class="days">{"".join(days[i] for i in idx)}</div>{extra}', r.span(idx[0], idx[-1]))
    closing = d.get("closing")
    fig = r.figure({"key": closing["photo"], "caption": closing["caption"]}, cls="closing", mw=1920) if closing else ""
    out += page(total, ("" if tail_on_days else tail) + r.two() + fig + f'<p class="credits">{esc(r.credits())}</p>', "The trip in numbers · checks")
    return r.doc("journal", d["title"], out), r


# ---------------------------------------------------------------- one page
def onepage(trip):
    r = R(trip)
    d = r.d
    sh = d.get("share", {})
    box = sh.get("box")
    hl = box.get("region") if box else None
    rows = ""
    for s in r.sched:
        day = s["day"]
        summary = day.get("summary") or " · ".join(x["place"] for x in s["rows"] if x["kind"] == "stop" and not x["cls"])
        night = (MOON + f"<b>{esc(day['night'])}</b>") if day.get("night") else (ICONS[day.get("last", {}).get("icon", "plane")] + f"<b>{esc(day.get('share_end', ''))}</b>")
        rows += f'''<li class="rg-{s["region"]}{" hl" if s["region"] == hl else ""}"><div class="d"><b class="num">{s["d"]}</b><span>{s["wd"]}</span></div><div class="w"><b>{esc(day.get("share_head", day["head"]))}</b><span>{esc(summary)}</span></div>
<div class="n num">{night}<span>{s["start"]} to {s["end"]}</span></div></li>'''
    right = f'<div class="cmap"><p class="eyebrow">The route</p>{r.map()}{r.key()}</div>' if d.get("map") else ""
    if box:
        items = "".join(f'<li><b>{esc(i["when"])}<i>{esc(i["where"])}</i></b><span>{esc(i["text"])}</span></li>' for i in box["items"])
        right += f'<div class="sharebox rg-{hl}"><p class="eyebrow">{esc(box["title"])}</p><ol>{items}</ol></div>'
    if d.get("transport"):
        tr = d["transport"]
        legs = "".join(f'<p><b>{esc(L["date"])} · {esc(L.get("no", ""))}</b>{esc(L["from"])} {L["dep"]} → {esc(L["to"])} {L["arr"]}</p>' for L in tr["legs"])
        right += f'<div class="fl2 num"><p class="eyebrow">{esc(tr["title"].split(" · ")[0])}{" · " + esc(tr["legs"][0].get("carrier", "")) if tr["legs"][0].get("carrier") else ""}</p>{legs}</div>'
    hero = d["hero"]
    hc = trip.credits.get(hero["photo"], {})
    credit = (f'Photo: {hc.get("artist", "")}, Wikimedia Commons, {hc.get("license", "")}' if hc.get("artist") and not hc.get("own") else "") + (" · Map: OpenStreetMap" if d.get("map") else "")
    title = sh.get("title", d["title"])
    nd = len(r.sched)
    body = f'''<section class="page one"><figure class="chero"><img src="{r.img(hero["photo"], 1920)}" alt="{esc(hero["caption"])}" style="object-position:{r.pos(hero["photo"])}">
<div class="ct"><p class="eyebrow">{esc(sh.get("eyebrow", d.get("eyebrow", "")))}</p><h1>{esc(title)}</h1><p class="cd num">{esc(d["dates_label"])} · {nd} days</p></div><figcaption>{esc(hero["caption"])}</figcaption></figure>
<div class="obody"><div class="left"><p class="eyebrow">Day by day <em>night stay · when we are out</em></p><ol class="list">{rows}</ol></div><div class="right">{right}</div></div>
<footer class="foot cf"><span>{esc(title)} <i>· {esc(sh.get("footer", "Times are our plan and may shift a little on the day."))}</i></span><span><i>{esc(credit)}</i></span></footer></section>'''
    return r.doc("onepage", title, body), r


STYLES = {"timetable": timetable, "journal": journal, "onepage": onepage}

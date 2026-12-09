"""Find, check and download photographs from Wikimedia Commons, keeping the credit each licence requires."""
import html, os, re, time, urllib.parse
from .core import fetch, get_json

API = "https://commons.wikimedia.org/w/api.php?"


def _strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def search(trip, items, per=6):
    """items: {key: "search words"}. Saves candidates and one contact sheet per key for a human or Claude to look at.

    Looking matters: a search for a place often returns the wrong place, a bird, or a map.
    """
    from PIL import Image, ImageDraw
    cand = {}
    path = trip.p("photos", "_candidates.json")
    os.makedirs(trip.p("photos", "_sheets"), exist_ok=True)
    if os.path.exists(path):
        import json
        cand = json.load(open(path))
    for key, q in items.items():
        d = get_json(API + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 10, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 640}))
        time.sleep(1.5)
        res = []
        for pg in sorted((d or {}).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
            ii = pg["imageinfo"][0]
            m = ii.get("extmetadata", {})
            if ii["width"] < 1200:
                continue
            res.append({"title": pg["title"], "thumb": ii["thumburl"], "w": ii["width"], "h": ii["height"], "license": m.get("LicenseShortName", {}).get("value", ""), "artist": _strip(m.get("Artist", {}).get("value", ""))[:120]})
        cand[key] = res[:per]
        thumbs = []
        for i, r in enumerate(cand[key]):
            f = trip.p("photos", "_sheets", f"{key}_{i}.jpg")
            fetch(r["thumb"], out=f, tries=3)
            try:
                im = Image.open(f).convert("RGB")
                im.thumbnail((400, 300))
                thumbs.append((i, im))
            except Exception:
                pass
        if thumbs:
            sheet = Image.new("RGB", (1200, ((len(thumbs) + 2) // 3) * 320), "white")
            draw = ImageDraw.Draw(sheet)
            for n, (i, im) in enumerate(thumbs):
                x, y = (n % 3) * 400, (n // 3) * 320
                sheet.paste(im, (x, y))
                draw.text((x + 4, y + 302), f"{key} #{i}", fill="black")
            sheet.save(trip.p("photos", "_sheets", f"{key}.jpg"), quality=80)
        print(f"\n{key}: {len(cand[key])} candidates, sheet photos/_sheets/{key}.jpg")
        for i, r in enumerate(cand[key]):
            print(f"  #{i} {r['title']} | {r['license']} | {r['artist']} | {r['w']}x{r['h']}")
    trip.save(os.path.join("photos", "_candidates.json"), cand)


def fetch_chosen(trip, redo=False):
    """Download every photo named in trip.json "photos" by its Commons file title, and record who to credit."""
    from PIL import Image
    os.makedirs(trip.p("photos"), exist_ok=True)
    big = {trip.d.get("hero", {}).get("photo"), trip.d.get("closing", {}).get("photo")}
    for key, spec in trip.d.get("photos", {}).items():
        dest = trip.p("photos", f"{key}.jpg")
        if spec.get("file"):  # the traveller's own photograph
            trip.credits[key] = {"artist": spec.get("credit", ""), "license": spec.get("license", ""), "own": True}
            if not os.path.exists(dest):
                Image.open(os.path.join(trip.dir, spec["file"])).convert("RGB").save(dest, quality=90)
            continue
        if os.path.exists(dest) and key in trip.credits and not redo:
            continue
        width = 1920 if key in big else 1280
        d = get_json(API + urllib.parse.urlencode({"action": "query", "format": "json", "titles": spec["commons"], "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": width}))
        time.sleep(1.5)
        try:
            ii = next(iter(d["query"]["pages"].values()))["imageinfo"][0]
        except Exception:
            print(f"{key}: \"{spec['commons']}\" not found on Commons")
            continue
        ok = False
        for attempt in range(5):
            fetch(ii.get("thumburl") or ii["url"], out=dest, tries=1)
            try:
                Image.open(dest).verify()
                ok = True
                break
            except Exception:
                time.sleep(6 * (attempt + 1))
        m = ii.get("extmetadata", {})
        trip.credits[key] = {"title": spec["commons"], "artist": _strip(m.get("Artist", {}).get("value", "")), "license": m.get("LicenseShortName", {}).get("value", ""), "page": ii.get("descriptionurl", "")}
        print(f"{key}: {'saved' if ok else 'FAILED'} | {trip.credits[key]['artist']} | {trip.credits[key]['license']}")
    trip.save(os.path.join("photos", "credits.json"), trip.credits)

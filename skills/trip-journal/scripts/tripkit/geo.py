"""Place coordinates (OpenStreetMap Nominatim) and road distances and shapes (OSRM)."""
import time, urllib.parse
from .core import get_json, haversine


def geocode(trip, items):
    """items: {KEY: "query|fallback query"}. Writes places.json as {KEY: [lat, lon, name found]}."""
    for key, queries in items.items():
        found = None
        for q in queries.split("|"):
            r = get_json("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q.strip(), "format": "json", "limit": 1}), tries=2)
            time.sleep(1.1)  # Nominatim allows one request a second
            if r:
                found = [float(r[0]["lat"]), float(r[0]["lon"]), r[0]["display_name"][:90]]
                break
        if found:
            trip.places[key] = found
            print(f"{key}: {found[0]:.4f}, {found[1]:.4f}  {found[2]}")
        else:
            print(f"{key}: NOT FOUND. Add it to places.json by hand as [lat, lon, \"name\"].")
    trip.save("places.json", trip.places)


def _pairs(trip):
    pairs = []
    for day in trip.d["days"]:
        prev = day.get("from")
        for s in day["stops"]:
            if prev and s.get("at") and prev != s["at"]:
                pairs.append((prev, s["at"], False))
            prev = s.get("at")
    for leg in trip.d.get("map", {}).get("legs", []):
        if not leg.get("straight"):
            pairs.append((leg["from"], leg["to"], True))
    merged = {}
    for a, b, shape in pairs:  # one request per pair, with the road shape if any map leg wants it
        merged[(a, b)] = merged.get((a, b), False) or shape
    return [(a, b, shape) for (a, b), shape in merged.items()]


def roads(trip, redo=False):
    """Measure every drive between two stops that have an "at" key, and fetch the road shape for map legs."""
    km, geom = trip.roads.setdefault("km", {}), trip.roads.setdefault("geom", {})
    for a, b, want_shape in _pairs(trip):
        k = f"{a}>{b}"
        if not redo and k in km and (not want_shape or k in geom):
            continue
        if a not in trip.places or b not in trip.places:
            print(f"{k}: missing coordinates. Run geocode for {a if a not in trip.places else b} first.")
            continue
        pa, pb = trip.places[a], trip.places[b]
        r = get_json(f"https://router.project-osrm.org/route/v1/driving/{pa[1]},{pa[0]};{pb[1]},{pb[0]}?overview=full&geometries=geojson", tries=3)
        time.sleep(1)
        crow = haversine(pa, pb)
        try:
            route = r["routes"][0]
        except Exception:
            print(f"{k}: no route found (straight line {crow:.0f} km). Give the stop \"km\" by hand and mark it \"approx\": true.")
            continue
        dist = route["distance"] / 1000
        flag = ""
        if crow > 2 and dist > 4 * crow:
            flag = "  <-- SUSPICIOUS: far longer than the straight line. The map may not know this road; check and set km by hand."
        km[k] = {"km": round(dist, 1), "map_minutes": round(route["duration"] / 60), "straight_km": round(crow, 1), "suspicious": bool(flag)}
        if want_shape and not flag:
            co = route["geometry"]["coordinates"]
            step = max(1, len(co) // 220)
            geom[k] = [[round(x, 4), round(y, 4)] for x, y in co[::step] + [co[-1]]]
        print(f"{k}: {dist:.1f} km (map says {route['duration'] / 60:.0f} min; do not trust that time in hills){flag}")
    trip.save("roads.json", trip.roads)

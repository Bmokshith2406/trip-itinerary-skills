"""Shared helpers: loading a trip folder, small time maths, network fetches, and the day schedule."""
import datetime, json, math, os, subprocess, time

UA = "trip-itinerary-kit/1.0 (personal itinerary builder)"


def fetch(url, out=None, tries=5, pause=6):
    """GET a URL with curl (the system curl has working certificates everywhere; Python's often do not)."""
    for attempt in range(tries):
        cmd = ["curl", "-sSL", "-A", UA, "--max-time", "60", url]
        if out:
            cmd[1:1] = ["-o", out]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode == 0 and (out or r.stdout):
            return True if out else r.stdout.decode("utf-8", "replace")
        time.sleep(pause * (attempt + 1))
    return None


def get_json(url, tries=5):
    for attempt in range(tries):
        raw = fetch(url, tries=1)
        try:
            return json.loads(raw)
        except Exception:
            time.sleep(6 * (attempt + 1))  # public map and photo services rate-limit; wait and retry
    return None


def T(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def hm(t):
    return f"{t // 60:02d}:{t % 60:02d}"


def dur(m):
    if m < 60:
        return f"{m} min"
    return f"{m // 60} h" + (f" {m % 60:02d}" if m % 60 else "")


def drive_minutes(km, speed):
    return max(5, round(km / speed * 60 / 5) * 5)


def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def _load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


class Trip:
    """A trip folder: trip.json (written by hand or by Claude), plus caches the commands fill in."""

    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        self.d = json.load(open(os.path.join(self.dir, "trip.json")))
        self.places = _load(self.p("places.json"), {})
        self.roads = _load(self.p("roads.json"), {"km": {}, "geom": {}})
        self.credits = _load(self.p("photos", "credits.json"), {})
        self.regions = self.d["regions"]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def save(self, name, data):
        os.makedirs(os.path.dirname(self.p(name)) or self.dir, exist_ok=True)
        json.dump(data, open(self.p(name), "w"), indent=1, ensure_ascii=False)

    # ---- schedule -------------------------------------------------------
    def schedule(self):
        """Work out every arrival and leaving time from the start time, the drives, the stays and the buffers.

        Times are never typed in by hand: they are derived, so a changed distance or stay moves the whole day.
        """
        speeds = self.d.get("speeds", {})
        sunset = T(self.d.get("sunset", "17:30"))
        out, warnings = [], []
        for n, day in enumerate(self.d["days"], 1):
            date = datetime.date.fromisoformat(day["date"])
            t = T(day["start"])
            rows, segs, km_total, drive_total, buf_total = [], [], 0.0, 0, 0
            first = day.get("first") or {"place": "Leave"}
            fs, fb = first.get("stay", 0), first.get("buffer", 0)
            if fs:
                rows.append(dict(kind="stop", time=f"{hm(t)}–{hm(t + fs + fb)}", place=first["place"], note=first.get("note", ""), stay=fs, buffer=fb, cls=""))
                segs += [("stay", t, t + fs), ("buf", t + fs, t + fs + fb)]
                t += fs + fb
                buf_total += fb
            else:
                rows.append(dict(kind="stop", time=hm(t), place=first["place"], note=first.get("note", ""), stay=0, buffer=0, cls="start"))
            prev = day.get("from")
            stops = day["stops"]
            for i, s in enumerate(stops):
                km = s.get("km")
                if km is None and prev and s.get("at"):
                    km = self.roads["km"].get(f"{prev}>{s['at']}", {}).get("km")
                if km is None:
                    raise SystemExit(f"{day['date']}: no distance for the drive to \"{s['place']}\". Give it \"km\", or give both stops an \"at\" place key and run the roads command.")
                if "minutes" in s:
                    minutes = s["minutes"]
                else:
                    speed = s.get("speed") or speeds.get(s.get("road", "default")) or speeds.get("default")
                    if not speed:
                        raise SystemExit(f"{day['date']}: no speed for the drive to \"{s['place']}\". Give the stop \"speed\", \"minutes\" or a \"road\" named in trip.speeds.")
                    minutes = drive_minutes(km, speed)
                if km or minutes:
                    label = ("about " if s.get("approx") else "") + f"{km:g} km · {dur(minutes)}"
                    rows.append(dict(kind="leg", km=km, minutes=minutes, label=label))
                    segs.append(("drive", t, t + minutes))
                km_total += km
                drive_total += minutes
                t += minutes
                last_stop = i == len(stops) - 1 and day.get("night")
                if last_stop:
                    rows.append(dict(kind="stop", time=hm(t), place=f"Night in {day['night']}", note=s.get("note", ""), stay=0, buffer=0, cls="end", icon="moon"))
                    if minutes >= 45 and t > sunset + 15:
                        warnings.append(f"{day['date']}: the last drive ({dur(minutes)}) ends at {hm(t)}, after sunset ({hm(sunset)}).")
                else:
                    stay, buf = s.get("stay", 0), s.get("buffer", 0)
                    if stay and not buf:
                        warnings.append(f"{day['date']}: \"{s['place']}\" has no buffer.")
                    rows.append(dict(kind="stop", time=f"{hm(t)}–{hm(t + stay + buf)}", place=s["place"], note=s.get("note", ""), stay=stay, buffer=buf, cls="", optional=s.get("optional", False)))
                    segs += [("stay", t, t + stay), ("buf", t + stay, t + stay + buf)]
                    t += stay + buf
                    buf_total += buf
                prev = s.get("at")
            last = day.get("last")
            if last:
                if hm(t) != last["time"]:
                    raise SystemExit(f"{day['date']}: the day ends at {hm(t)} but \"last\" (a fixed departure) is {last['time']}. Adjust the start, stays or buffers until they agree.")
                rows.append(dict(kind="stop", time=last["time"], place=last["text"], note=last.get("note", ""), stay=0, buffer=0, cls="end", icon=last.get("icon", "plane")))
            out.append(dict(n=n, day=day, date=date, d=date.day, wd=date.strftime("%a"), mon=date.strftime("%b"), month=date.strftime("%B"),
                            region=day["region"], rows=rows, segs=segs, km=km_total, drive=drive_total, buffer=buf_total, start=day["start"], end=hm(t)))
        return out, warnings

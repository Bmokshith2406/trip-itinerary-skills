#!/usr/bin/env python3
"""Build a printed trip itinerary from a trip folder (trip.json plus photos).

  trip.py geocode  DIR KEY="place name|fallback name" ...   look up coordinates -> places.json
  trip.py roads    DIR [--redo]                             measure drives and fetch map road shapes -> roads.json
  trip.py schedule DIR                                      print every day's computed times, and warnings
  trip.py photos-search DIR key="search words" ...          candidates + contact sheets in photos/_sheets
  trip.py photos-fetch  DIR [--redo]                        download the photos named in trip.json, with credits
  trip.py build    DIR --style timetable|journal|onepage [--name NAME] [--image]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tripkit.core import Trip, dur
from tripkit import geo, photos, render, chrome


def kv(args):
    out = {}
    for a in args:
        if "=" not in a:
            raise SystemExit(f'expected KEY="words", got: {a}')
        k, v = a.split("=", 1)
        out[k] = v
    return out


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        raise SystemExit(__doc__)
    cmd, folder, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    trip = Trip(folder)
    if cmd == "geocode":
        geo.geocode(trip, kv(rest))
    elif cmd == "roads":
        geo.roads(trip, redo="--redo" in rest)
    elif cmd == "photos-search":
        photos.search(trip, kv(rest))
    elif cmd == "photos-fetch":
        photos.fetch_chosen(trip, redo="--redo" in rest)
    elif cmd == "schedule":
        sched, warnings = trip.schedule()
        for s in sched:
            print(f"\n{s['wd']} {s['d']} {s['mon']}  {s['day']['head']}  |  {round(s['km'])} km, {dur(s['drive'])} driving, {dur(s['buffer'])} buffer, {s['start']} to {s['end']}")
            for r in s["rows"]:
                if r["kind"] == "leg":
                    print(f"      . {r['label']} drive")
                else:
                    print(f"  {r['time']:<12} {r['place']}" + (f"  [stay {dur(r['stay'])}, buffer {r['buffer']}]" if r["stay"] else "") + (f"  ({r['note']})" if r["note"] else ""))
        print("\nTotals:", round(sum(s["km"] for s in sched)), "km,", dur(sum(s["drive"] for s in sched)), "driving,", dur(sum(s["buffer"] for s in sched)), "buffer")
        print("\nWarnings:" if warnings else "\nNo warnings.")
        for w in warnings:
            print("  -", w)
    elif cmd == "build":
        style = rest[rest.index("--style") + 1] if "--style" in rest else None
        if style not in render.STYLES:
            raise SystemExit("give --style timetable, journal or onepage")
        name = rest[rest.index("--name") + 1] if "--name" in rest else f"{trip.d.get('file_name', 'Trip Itinerary')} - {style}"
        out = trip.p("out")
        os.makedirs(os.path.join(out, "preview"), exist_ok=True)
        html, r = render.STYLES[style](trip)
        hp, pp = os.path.join(out, name + ".html"), os.path.join(out, name + ".pdf")
        open(hp, "w").write(html)
        fit = chrome.check(hp)
        pages = chrome.pdf(hp, pp)
        shots = chrome.previews(hp, os.path.join(out, "preview", name.replace(" ", "-")), fit["pages"] or pages, scale=3 if "--image" in rest else 2)
        problems = list(fit["problems"])
        if pages != fit["pages"]:
            problems.append(f"the PDF has {pages} pages but the design has {fit['pages']}")
        need = {"Fraunces", "Figtree"} - set(fit["fonts"])
        if need:
            problems.append("web fonts did not load (" + ", ".join(sorted(need)) + "); the PDF is using fallback fonts. Check the network and rebuild.")
        print(f"{hp}\n{pp}\npreviews: {os.path.dirname(shots[0])}/ ({len(shots)} pages)")
        for w in r.warnings:
            print("note:", w)
        print("FIT: ok" if not problems else "FIT: FAIL\n  - " + "\n  - ".join(problems))
        sys.exit(1 if problems else 0)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

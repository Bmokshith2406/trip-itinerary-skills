---
name: trip-journal
description: Build the premium, magazine-style printable trip itinerary (about eight A4 pages) as HTML and PDF: a full-bleed cover photo with the title, a route map drawn from real road shapes, flight or train tickets, then two days per page with a big date, a 05:00 to 21:00 day bar showing stops, buffers and driving with sunset marked, a stop-by-stop rail with the drive between stops, and large photographs of the actual places; it closes with nights, headline figures, a road-time chart and a check-before-you-go list. Use this whenever the user asks for the best-looking, premium, beautiful, detailed or 'best of the best' itinerary, a travel journal or trip booklet, or wants a map and big photos with their timings. Use trip-timetable for a compact version and trip-one-pager for a single page to share.
---

# Trip journal

The showpiece version of a trip plan: a cover with a real road map, then two days a page, each with a bar for the whole day, a rail of stops with the drives between them, and large photographs. About eight A4 pages for a twelve-day trip.

## What this design is

- **Cover**: the hero photograph edge to edge with the title on it; below, the route map, four headline numbers (days, nights, regions, km by road), the tickets, and a short "how to read a day".
- **Day pages, two days each**: a large date, the day's totals, a day bar from 05:00 to 21:00 (stops in the region's colour, buffers in gold, driving hatched, sunset as a dashed line), then stops down a rail with the drive written between them, and one to three photographs.
- **Closing pages**: nights per place and the trip's headline figures (altitudes, a long crossing, whatever defines it), the road-time chart, the check list, a wide closing photograph, credits.

This design carries more photographs, so find more: aim for two or three per day and a strong hero and closing image. The cover lives or dies by the hero photo: choose the most characteristic view of the whole trip, wide, with calm space in the lower left for the title, and set its `position` so the subject sits clear of the text.

The map needs care. After the first build, open the cover preview and look for labels on top of each other or on the road; nudge `dx`, `dy` and `anchor`, drop minor places from tight clusters, and set `bounds` if a label is clipped. Where the map has no road (a border track), draw that leg `"straight": true, "style": "dash"`.

Days with no photographs take only the height they need, and the nights and headline figures move up to sit under them when there is room.

## How to work

Work in a folder for this trip (ask where, or use a new folder beside the user's other trip files; never inside a code repository, since it will hold names and booking details). Everything is driven by one file, `trip.json`.

1. **Read the plan the user gave you.** Keep their places, order and wording. Note what is fixed: flights, trains, booked slots, festival dates.
2. **Start `trip.json` from the example.** Copy `examples/north-east-2026/trip.json` and replace its contents. `references/trip-json.md` explains every field; read it before writing the file.
3. **Locate places and measure roads**: `geocode`, then `roads`. Use the measured distances, and choose realistic speeds yourself, because map drive times are badly optimistic in hills.
4. **Look up what constrains each day**: opening hours, midday closures, last boats, safari slots, permits, whether a road or pass is open that month, sunset.
5. **Build each day** with a stay and a buffer at every stop, plus the meals, check-ins and gates a real day has. Run `schedule` and read the warnings.
6. **Choose photographs by looking at them**: `photos-search`, open the contact sheets, pick, `photos-fetch`.
7. **Build, then open every preview image** and fix what you see before telling the user it is done.

`references/playbook.md` has the detail behind each step: speed tables, what to search for, how to handle a stop that cannot work on its day, photo pitfalls. Read it the first time you use this skill in a session; it is where the hard-won lessons are.

```bash
python3 scripts/trip.py geocode DIR KEY="place name|fallback name" ...
python3 scripts/trip.py roads DIR
python3 scripts/trip.py schedule DIR
python3 scripts/trip.py photos-search DIR key="search words" ...
python3 scripts/trip.py photos-fetch DIR
python3 scripts/trip.py build DIR --style journal
```

Run these from this skill's folder, or give the full path to `scripts/trip.py`. The build needs Google Chrome, the Python package Pillow (`pip install pillow`) and a network connection for the fonts. It writes `DIR/out/<name>.html` and `.pdf`, preview images in `DIR/out/preview/`, and prints `FIT: ok` or a list of what does not fit.

## What to tell the user

Lead with where the files are and what they contain. Then, plainly:

- anything you changed from their plan (a stop moved to another day, a reordered list) and why;
- what is booked, what is measured, and what is your estimate;
- what they should confirm before travelling (it is also printed under "Check before you go");
- places that have no photograph.

The traveller will act on these times, so an estimate dressed up as a fact is the one way this document can let them down.

## Files in this skill

- `scripts/trip.py`: the commands above. `scripts/tripkit/` is the engine behind them (schedule, map distances, photo sourcing, the page designs, PDF and fit check).
- `references/trip-json.md`: every field of `trip.json`.
- `references/playbook.md`: how to research and build a schedule that holds up.
- `examples/north-east-2026/`: a complete twelve-day trip to copy from. Run `photos-fetch` on a copy of it, then `build`, to see the design.

---
name: trip-timetable
description: Build a compact, printable A4 trip itinerary (about four pages) as HTML and PDF: a table for every day with arrival and leaving times, the drive to each stop in km and minutes, how long to stay and a separate buffer, plus a hero photo, route strip, flight or train tickets, photos of the actual places, a road-time chart and a check-before-you-go list. Use this whenever the user wants a trip, tour, holiday, road trip or vacation plan turned into a day-by-day schedule with timings, a printable itinerary, a travel timetable, or 'place by place timings with buffer', even if they only paste a rough list of dates and places. Prefer this style when they want it concise, dense or quick to print; use trip-journal for the larger premium version and trip-one-pager for a single page to send to family.
---

# Trip timetable

Turns a rough trip plan into a compact printed schedule: every stop of every day with its arrival and leaving time, the drive that gets there, the stay, and the spare time added on top. About four A4 pages for a twelve-day trip.

## What this design is

- **Page 1**: title and dates, a header photograph, a strip of stops with the nights at each, the flight or train tickets, then the first days.
- **Day blocks**: a date tile, the day's totals (km, driving, buffer), a table with one row per stop (time, stop and note, drive to get here, stay, buffer) and a narrow column of photographs.
- **Last page**: nights per place, a bar chart of driving per day, how the times were worked out, the check-before-you-go list, photo credits.

Colour means one thing: the region a day belongs to. Gold means buffer.

Days are packed into pages automatically. If a page fails the fit check or looks lopsided, set `layout.timetable.pages` in `trip.json`. The photo column is narrow, so mark second-choice photos `"extra": true` and they are left to the journal design.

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
python3 scripts/trip.py build DIR --style timetable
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

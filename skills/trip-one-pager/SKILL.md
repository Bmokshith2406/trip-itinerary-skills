---
name: trip-one-pager
description: Build a single A4 page (PDF plus a PNG image ready for WhatsApp) that summarises a whole trip for someone else: a header photo with the title, every day on one line with the main places, night stay and rough hours, a small route map, the flights or trains, and a highlighted box written for the reader, such as 'When we are in Assam' with the days and free hours near them. Use this whenever the user wants a one-pager, a summary, a quick overview, or something to send or forward to family, a relative, friends, a host or a driver about their trip, tour or holiday, even if they just say 'give me one page I can send'. It leaves out booking references and baggage. Use trip-timetable or trip-journal for the full stop-by-stop itinerary.
---

# Trip one-pager

One A4 page that tells someone else where you will be and when: the whole trip at a glance, with a box written for that reader. It comes out as a PDF and as an image to send in a chat.

## What this design is

- **Header**: the hero photograph with a friendly title ("Our North East trip"), first names and dates.
- **Day by day**: one line per day with a short heading, the main places, the night stay and roughly when the travellers are out. Days in the reader's region are tinted.
- **Right column**: the route map, a box written for the reader, and the flights or trains with numbers and times.

## Write it for the reader

Ask, or work out from the conversation, who it is for and what they need from it. An aunt who lives on the route wants to know which days you are nearby and when you are free; a driver wants start times and night stops; a parent wants where you sleep each night and the flight numbers. Put that in `share.box`, with a title that names it ("When we are in Assam"), and set `box.region` so those days are tinted. If you do not know where the reader is, cover every day in their region and offer to add a line once you know the town.

Because this page gets forwarded, it leaves out the booking reference and baggage and should use first names in `share.eyebrow`. Keep each day's `summary` to one line of main places; this page is for orientation, and the stop-by-stop detail belongs in the other two designs.

If the trip already has a `trip.json` from the timetable or journal, reuse it: add `share`, and a `share_head` and `summary` per day, then build. If it does not, you still need the schedule, because the "out from … to …" hours and the free times in the box come from it; follow the steps above, though one hero photo is enough here.

The build's `--image` flag makes the preview a high-resolution PNG at `out/preview/`, which is the file to send in a chat.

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
python3 scripts/trip.py build DIR --style onepage --image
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

# Trip itinerary skills

Three Claude skills that turn a rough trip plan (dates, places, night stays) into a printed itinerary with real timings: every stop's arrival and leaving time, the drive to it measured along the road, how long to stay, and a separate buffer.

| Skill | What it makes | Pages |
| --- | --- | --- |
| [`trip-timetable`](skills/trip-timetable/SKILL.md) | The compact version: a table per day, tickets, a road-time chart and a check list. | About 4 for twelve days |
| [`trip-journal`](skills/trip-journal/SKILL.md) | The premium version: cover photo, a road map, two days a page with a day bar, a stop rail and large photos. | About 8 for twelve days |
| [`trip-one-pager`](skills/trip-one-pager/SKILL.md) | One page to send to family: every day on a line, the map, and a box written for the reader. PDF and PNG. | 1 |

All three are built from the same `trip.json`, so one trip can be printed in all three designs.

## Install

```bash
git clone https://github.com/Bmokshith2406/trip-itinerary-skills.git
cd trip-itinerary-skills && ./install.sh
```

This copies the three skills into `~/.claude/skills/`. Then ask Claude in any session, for example: "Here is my Rajasthan plan for March, make the itinerary with timings", "make the premium version", or "give me one page I can send to my parents".

Needs: Python 3 with Pillow (`pip install pillow`), Google Chrome (for the PDF), `curl`, and a network connection (OpenStreetMap for distances and the map, Wikimedia Commons for photographs, Google Fonts).

## Try the example

```bash
cp -R shared/examples/north-east-2026 /tmp/ne-trip
python3 core/trip.py photos-fetch /tmp/ne-trip
python3 core/trip.py build /tmp/ne-trip --style journal
open /tmp/ne-trip/out
```

## Layout of this repository

| Path | What it is |
| --- | --- |
| `core/trip.py`, `core/tripkit/` | The engine: schedule maths, place lookup and road distances, photo search and download with credits, the three page designs and their stylesheets, PDF printing and the fit check. |
| `shared/references/` | `trip-json.md` (every field of the trip file) and `playbook.md` (how to research and build a schedule that holds up). |
| `shared/examples/north-east-2026/` | A complete twelve-day trip, with names and booking reference replaced. |
| `skills/<name>/SKILL.md` | What each skill tells Claude. |
| `skills/<name>/scripts`, `references`, `examples` | Copies made by `./sync.sh` so each skill works on its own. Edit `core/` and `shared/`, then run `./sync.sh`. |

## Keep real trips out of this repository

A trip folder holds names, booking references and travel dates. Keep it somewhere private; `.gitignore` already excludes `photos/` and `out/`.

Photographs come from Wikimedia Commons under Creative Commons licences and are credited on the last page of each itinerary, as those licences require. Distances and map shapes come from OpenStreetMap.

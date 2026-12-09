# Playbook: from a rough plan to a schedule worth printing

The designs only look trustworthy if the numbers are. This is the order of work that gets there, and the mistakes it avoids.

## 1. Start from what the traveller gave you

Usually a table: date, places, night stay. Keep their places, their order and their words. Note what is fixed (flights, trains, booked safaris, festival dates) because the day has to be built around those. If they mark something optional, carry that through to every list and photo caption.

Work in a folder for the trip, outside any code repository, since it will hold names, booking references and other personal details.

## 2. Find every place on the map

```bash
python3 scripts/trip.py geocode DIR GUW="Paltan Bazaar, Guwahati" UMI="Umiam Lake View Point|Umiam Lake"
```

Give each stop a short key. Read what came back: a village with the same name in another state is a common wrong hit. Small viewpoints, waterfalls and passes are often missing; add those to `places.json` by hand. Hotels are usually unknown at this stage, so use the town centre and say so in the checks.

## 3. Measure the roads, then choose honest speeds

```bash
python3 scripts/trip.py roads DIR
```

This measures each drive along the road and fetches the shapes the map is drawn from. Use the distances. Do **not** use the map's drive times in hills or on poor roads: on the trip this was built for, the map said 3 hours for a drive that takes 6 and a half. Choose a steady speed for each kind of road instead, and check it against a couple of travel write-ups for the same route:

| Road | Typical steady speed |
| --- | --- |
| Plains highway, some towns | 45–55 km/h |
| Four-lane hill highway | 35–40 km/h |
| Hill roads | 28–30 km/h |
| High mountain roads | 24–28 km/h |
| Rough tracks, passes above the snow line | about 20 km/h |
| In town | state the minutes outright |

When the command marks a leg SUSPICIOUS or finds no route (border roads, new tunnels, tracks), take the distance from a published source, set `km` by hand and mark it `"approx": true` so the page prints "about".

## 4. Look up what constrains each day

Search for these and build the day around them. Sources disagree often; when they do, plan inside the narrowest window and put the disagreement in `checks`.

- Opening hours and midday closures (temples, monasteries, museums), last entry, last boat or cable car.
- Fixed slots: safaris, guided entries, festival dates and hours.
- Season: is the pass, road or site open in that month at all?
- Permits and where they are checked.
- Sunset for that place and month. Mountain and unlit rural driving after dark is the thing to design out.

## 5. Build each day

Set a start time, then for every stop a stay and a buffer, and let the schedule compute. Guidelines that held up:

- A buffer at every stop, always: 10–15 minutes at a viewpoint, 15–20 at a main sight, 30 where there are queues or boats. Buffers are shown separately from the stay so the traveller can see the slack.
- Add the stops a real day has: meals, tea on a long drive, hotel check-in, permit gates. Without them the times cannot add up.
- Order stops by the road, not by the traveller's list. If their order means doubling back, reorder and tell them.
- Start early on long drive days rather than arriving after dark.

Then read it:

```bash
python3 scripts/trip.py schedule DIR
```

Read every warning. This is where planning errors show up: a sight reached after it closes, a place listed on a day when the road only reaches it at night. When a stop cannot work on its day, move it to the day whose road passes it, and say so in a note on the stop and in your reply. Do not quietly keep an impossible plan, and do not quietly drop a place.

## 6. Photographs of the actual places

```bash
python3 scripts/trip.py photos-search DIR umiam="Umiam Lake" sela="Sela Lake"
```

Open each contact sheet in `photos/_sheets/` and look. Search results for a place regularly include a different place, a bird photographed there, a signboard or a map. Choose by eye, prefer wide landscape frames, and put the exact Commons file title in `trip.json`. Then:

```bash
python3 scripts/trip.py photos-fetch DIR
```

Caption each photo with what it shows. If the picture is near the place rather than of it, the caption says "Near …". Places with no usable photo simply go without one; say which in your reply. The traveller's own photos can be used with `"file"`.

The photo service rate-limits. The commands wait and retry; if several fail, run the fetch again later rather than switching to an unknown source.

## 7. Build, then look at every page

```bash
python3 scripts/trip.py build DIR --style timetable   # or journal, or onepage
```

The build writes the HTML and PDF to `DIR/out/`, a preview image per page to `DIR/out/preview/`, and prints `FIT: ok` or a list of what spills. It needs Google Chrome and the Python package Pillow; fonts come from Google Fonts, so it needs a connection.

Open the preview images and read them as the traveller would. Look for a cropped subject (fix with the photo's `position`), map labels on top of each other (nudge `dx`, `dy`), a day squeezed or a page half empty (set `layout` pages). If `FIT` fails, shorten a note, move a day to another page with `layout`, or drop an `extra` photo; do not shrink the type.

## 8. Say what is solid and what is not

In `checks`, in `method` and in your reply, separate three kinds of figure: booked (flights), measured (road distances), and estimated (drive times, stay lengths, anything marked "about", opening hours the sources disagree on). The traveller will act on these times; an estimate presented as a fact is the one way this document can hurt them.

## Privacy

The full itineraries carry booking references and full names; treat them like a ticket. The one-page sheet is for sharing, so it leaves out the reference and baggage and uses first names. Do not commit a real trip folder to a public repository.

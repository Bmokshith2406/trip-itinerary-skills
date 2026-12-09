# trip.json: the one file a trip is built from

A trip lives in its own folder. `trip.json` is written by hand (or by Claude); the commands fill in the rest.

```
my-trip/
  trip.json            everything below
  places.json          coordinates, written by `geocode`        {KEY: [lat, lon, "name found"]}
  roads.json           distances and road shapes, written by `roads`
  photos/<key>.jpg     written by `photos-fetch`; photos/credits.json holds who to credit
  out/                 the HTML, PDF and preview images, written by `build`
```

A full worked example is in `examples/north-east-2026/trip.json`. Copy it and change it; that is faster than starting empty.

## Contents

- [Top level](#top-level)
- [Days and stops](#days-and-stops): where every time comes from
- [Photos](#photos)
- [Map](#map)
- [Transport, stays, route strip](#transport-stays-route-strip)
- [Closing-page content](#closing-page-content)
- [The one-page share sheet](#the-one-page-share-sheet)
- [Layout overrides](#layout-overrides)

## Top level

| Field | Meaning |
| --- | --- |
| `title` | The trip's name, e.g. "Guwahati to Tawang, and back". `title_html` may add a `<br>` for the journal cover. |
| `eyebrow` | Small line above the title, e.g. "North East India · Winter 2026". |
| `dates_label` | "18–29 December 2026". |
| `file_name` | Start of the output file names. |
| `regions` | Ordered map of key to `{name, color}`. A region is whatever the trip is coloured by: states, countries, islands. Each day and stay names one. Pick colours that mean something there and stay distinct in print. |
| `region_noun` | "states", "countries" … used in "3 states". |
| `sunset` | "16:30". Drawn on the journal's day bar and used to warn about drives ending after dark. Look it up for the place and month. |
| `window` | `["05:00", "21:00"]`, the span of the journal's day bar. Widen it if a day starts earlier or ends later. |
| `speeds` | Named road types to km/h, e.g. `{"default": 30, "highway": 45, "hill": 28}`. A stop's `road` picks one. |
| `hero` | `{photo, caption}`: the cover or header photograph. |
| `closing` | `{photo, caption}`: the wide photograph that ends the journal (optional). |
| `accent` | Colour for the high-point figures. Defaults to the last region's colour. |
| `footer_note` | Replaces the default footer line about times being a plan. |

## Days and stops

Times are never typed in. Each day has a `start`, and every later time is worked out from the drives, the stays and the buffers. Change one number and the day moves with it.

```json
{
  "date": "2026-12-19", "region": "megh", "head": "Guwahati to Shillong", "start": "06:30",
  "from": "GUW",
  "first": {"place": "Leave hotel, Guwahati"},
  "stops": [
    {"place": "Umiam Lake", "at": "UMI", "note": "View point on the highway", "km": 85, "speed": 38, "stay": 30, "buffer": 15},
    {"place": "Hotel, Shillong", "km": 37, "speed": 28}
  ],
  "night": "Shillong",
  "photos": [{"key": "umiam", "caption": "Umiam Lake"}],
  "share_head": "Guwahati to Shillong", "summary": "Umiam Lake · Laitlum Canyon"
}
```

- `first`: the day's opening row. With `stay` and `buffer` it is a real stop (landing at an airport: bags and exit); without, it is just "Leave hotel".
- Each stop is reached by a drive, then stayed at:
  - **Distance**: `km`, or leave it out and give this stop and the previous one an `at` place key (and the day a `from` key) so `roads` measures it. `"approx": true` prints "about" in front; use it for any figure the map could not route.
  - **Drive time**: `speed` in km/h, or `road` naming an entry in `speeds`, or `minutes` to state it outright (short hops in town, a ferry, a walk). `"km": 0, "minutes": 0` means the same place (lunch where you already are).
  - **Time there**: `stay` minutes and `buffer` minutes. Give every real stop a buffer; `schedule` warns about any without one.
  - `note`: one short line under the name. `optional: true` adds an "Optional" tag.
- The last stop is the arrival at the night's stay when the day has `night`; its `note` shows under "Night in …".
- `last`: a fixed departure that ends the trip or a day, `{"time": "11:20", "text": "Flight 6E 565 takes off", "note": "Lands in Hyderabad 14:20", "icon": "plane"}`. The day must add up to exactly that time, or the build stops and says by how much it is out. Icons: `plane`, `train`, `car`, `moon`.
- `photos`: in order. `"extra": true` keeps a photo out of the compact timetable, which has a narrow photo column. `"optional": true` tags it.
- `share_head`, `summary`, `share_end`: wording for the one-page sheet (see below).

Run `trip.py schedule DIR` to read the whole plan as text before building anything.

## Photos

```json
"photos": {
  "hero":  {"commons": "File:Tawang Monastery (Tibetan Buddhist).jpg", "position": "50% 42%"},
  "mine":  {"file": "my-photos/lake.jpg", "credit": "Asha Rao"}
}
```

`commons` is the exact file title on Wikimedia Commons; `photos-fetch` downloads it and records the photographer and licence, which the last page prints because the licences require it. `position` is a CSS `object-position` for when the crop cuts off the subject (a statue's head, a waterfall at the edge). `file` uses the traveller's own picture instead.

## Map

The journal cover and the one-page sheet draw a road map from real road shapes.

```json
"map": {
  "legs":  [{"from": "GUW", "to": "SHL", "region": "megh"},
            {"from": "PTT", "to": "BUM", "region": "arun", "style": "dash", "straight": true},
            {"from": "TEN", "to": "GUW", "region": "assam", "style": "return"}],
  "nodes": [{"at": "GUW", "label": "Guwahati", "region": "assam", "nights": 3, "dx": -4, "dy": -3.2, "anchor": "end"},
            {"at": "DAW", "label": "Dawki", "region": "megh", "dx": 2.2, "dy": 3.2}],
  "context": [{"lon": 91.42, "lat": 27.12, "text": "BHUTAN"}],
  "bounds": [91.02, 24.98, 93.8, 27.86], "scale_km": 50, "scale_at": [92.75, 25.2], "return_label": "Road back, 28 Dec"
}
```

- `legs` use place keys from `places.json`. `roads` fetches each leg's shape. `straight: true` draws a straight line where the map has no road; `style` is `dash` for an uncertain stretch or `return` for a grey dashed road back.
- `nodes` with `nights` are numbered discs with a bold label; without, small rings. `dx`, `dy` and `anchor` (`start`, `middle`, `end`) place the label. The drawing is about 86 units wide and a bold label is about 3.5 units tall. Labels collide in tight clusters: look at the preview and nudge them, or drop a minor place.
- `context` is faint lettering for neighbouring countries or regions. `bounds` is `[west, south, east, north]`; leave it out for an automatic fit, set it when labels are clipped at an edge.

## Transport, stays, route strip

```json
"transport": {"title": "Flights · IndiGo · Economy", "ref_label": "PNR", "ref": "ABC123",
  "legs": [{"tag": "Outbound", "date": "Fri 18 Dec", "carrier": "IndiGo", "no": "6E 972", "icon": "plane",
            "from": "Hyderabad", "from_code": "HYD", "from_sub": "Rajiv Gandhi International", "dep": "08:15",
            "to": "Guwahati", "to_code": "GAU", "to_sub": "LGB International, Terminal 2", "arr": "10:45", "duration": "Non-stop · 2 h 30"}],
  "lines": [["Travellers", "…"], ["Baggage, each adult", "…"]]},
"route": [{"place": "Guwahati", "region": "assam", "nights": 1, "dates": "18 Dec"}],
"route_end": {"place": "Hyderabad", "dates": "29 Dec", "icon": "plane"},
"stays": [{"place": "Guwahati", "region": "assam", "nights": 3, "dates": "18, 21, 28 Dec"}]
```

`transport` is optional (a road trip from home has none) and works for trains with `"icon": "train"`. `route` is the strip of stops in travel order, so a town visited twice appears twice; `stays` totals the nights per place.

## Closing-page content

- `highs`: up to four headline figures, `{"value": "4,170", "unit": "m", "label": "Sela Pass · 24 and 27 Dec"}`; `highs_title` renames the heading. Use them for whatever the trip's defining numbers are: altitude, a long crossing, a depth.
- `checks`: `[["Title", "One or two sentences."], …]`, the "Check before you go" list. This is where anything looked up and uncertain goes.
- `method`: a paragraph saying how the times were worked out, with the speeds used.

## The one-page share sheet

```json
"share": {"title": "Our North East trip", "eyebrow": "Asha, Ravi and Meera · Winter 2026",
  "box": {"title": "When we are in Assam", "region": "assam",
          "items": [{"when": "Fri 18 Dec", "where": "Guwahati", "text": "We land at 10:45. Free from about 17:30."}]},
  "footer": "Times are our plan and may shift a little on the day."}
```

Each day shows `share_head` (or `head`) and `summary` (or the stop names joined). The last day shows `share_end` where the others show the night stay. `box` is written for the one person the sheet is for; its `region` tints that region's days in the list.

## Layout overrides

Pages are packed automatically from estimated heights. When the fit check fails or a page looks unbalanced, say which days go on which page (days are numbered from 0):

```json
"layout": {"timetable": {"pages": [[0, 1], [2, 3, 4, 5], [6, 7, 8, 9], [10, 11]]},
           "journal": {"per_page": 2, "pages": [[0, 1], [2, 3]]}}
```

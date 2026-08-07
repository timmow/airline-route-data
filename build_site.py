#!/usr/bin/env python3
"""Build the static site for the shortest-flight-walk analysis.

Reads airline_routes.json, runs the greedy walk from every airport, and writes a
single self-contained site/index.html with the data inlined.

    python3 build_site.py [--out site]
"""

import argparse
import json
import os
from collections import Counter, defaultdict

from shortest_flight_walk import load_airports, walk

HERE = os.path.dirname(os.path.abspath(__file__))
LAND = os.path.join(HERE, "data", "ne_110m_land.geojson")

# Must match the projection in the page's JavaScript.
MAP_W, MAP_H, LAT_LIMIT = 1000, 500, 83
CONTINENT_NAMES = {"AF": "Africa", "AS": "Asia", "EU": "Europe",
                   "NA": "N. America", "OC": "Oceania", "SA": "S. America",
                   "??": "Unknown"}

# Walks worth calling out on the page, with the hook for each.
FEATURED = [
    ("LHR", "Heathrow stops at Campbeltown",
     "Five flights and it is over. Campbeltown, on the Kintyre peninsula, has "
     "exactly one route out — back to Glasgow, which you have already used. "
     "Heathrow's shortest route points inward, into the dense UK regional "
     "network, and greedy then squeezes you down its narrowest twig."),
    ("BZZ", "RAF Brize Norton reaches Tierra del Fuego",
     "Brize Norton's only listed routes are the South Atlantic airbridge, so the "
     "\"shortest\" flight is 6,729 km to Ascension Island, then 6,299 km to the "
     "Falklands. From there the rule ratchets down Patagonia. The biggest "
     "displacement of any airport on earth, entirely by accident."),
    ("HRI", "Hambantota flies 27,357 km",
     "Sri Lanka's white-elephant airport has one scheduled route: 7,098 km to "
     "Minsk. That single leg drops you into the Russian domestic network, and 47 "
     "more hops crawl through Kazakhstan and Kyrgyzstan into Xinjiang."),
    ("NJF", "Al-Najaf gets 57 flights",
     "The longest chain in the world. The Caucasus and ex-Soviet networks are "
     "dense in exactly the short hops a greedy walk feeds on, and they hand you "
     "off to the same Xinjiang conveyor belt."),
    ("MRA", "Misrata collects 22 countries",
     "The most flags of any start: Tunisia, Italy, Malta, Albania, Greece, up "
     "through the Alps and the Benelux core, across Poland and Scandinavia to "
     "Åland, Finland and the Baltics before dying in Norway."),
    ("PPG", "Pago Pago ends in three flights",
     "4,183 km to Honolulu, 88 km to Molokai, then the 13 km hop to Kalaupapa, "
     "the old leprosy settlement on the north shore. Done."),
    ("MEL", "Melbourne lands 8 km from home",
     "Five flights around Tasmania and regional Victoria, and you are stranded "
     "at Melbourne Essendon — a different airport in the same city."),
    ("ATL", "Atlanta is finished immediately",
     "The world's busiest airport manages exactly one flight: 133 km to "
     "Columbus, Georgia, whose only route is straight back to Atlanta. "
     "Singapore, Bangkok and Lima are all one-hop dead ends too."),
]


def land_paths():
    """Natural Earth 110m land, projected to the page's equirectangular grid.

    Emitted as SVG path strings so the page never has to carry the GeoJSON.
    """
    with open(LAND) as handle:
        geo = json.load(handle)

    def project(lon, lat):
        x = (lon + 180) / 360 * MAP_W
        y = (LAT_LIMIT - max(-LAT_LIMIT, min(LAT_LIMIT, lat))) / (2 * LAT_LIMIT) * MAP_H
        return round(x, 1), round(y, 1)

    def ring_to_path(ring):
        pts = [project(lon, lat) for lon, lat in ring]
        # Drop consecutive duplicates left behind by rounding.
        kept = [pts[0]]
        for pt in pts[1:]:
            if pt != kept[-1]:
                kept.append(pt)
        if len(kept) < 3:
            return ""
        head = f"M{kept[0][0]} {kept[0][1]}"
        return head + "".join(f"L{x} {y}" for x, y in kept[1:]) + "Z"

    paths = []
    for feature in geo["features"]:
        geom = feature["geometry"]
        polys = ([geom["coordinates"]] if geom["type"] == "Polygon"
                 else geom["coordinates"])
        for poly in polys:
            d = "".join(ring_to_path(ring) for ring in poly)
            if d:
                paths.append(d)
    return paths


def build_payload():
    airports = load_airports(metric="km")
    codes = sorted(airports)
    index = {code: i for i, code in enumerate(codes)}

    countries = sorted({a["country"] for a in airports.values()})
    country_index = {c: i for i, c in enumerate(countries)}

    # Carriers are deduplicated by IATA code; the walk records codes, not names.
    carrier_names = {}
    for a in airports.values():
        for r in a["routes"]:
            for c in r["carriers"]:
                carrier_names.setdefault(c["iata"], c["name"])
    carrier_codes = sorted(carrier_names)
    carrier_index = {c: i for i, c in enumerate(carrier_codes)}
    carriers = [[code, carrier_names[code]] for code in carrier_codes]

    results = {code: walk(airports, code) for code in codes}

    packed_airports = []
    for code in codes:
        a = airports[code]
        packed_airports.append([
            code,
            a["name"],
            a["city_name"],
            country_index[a["country"]],
            a["continent"] or "??",
            None if a["latitude"] is None else round(float(a["latitude"]), 3),
            None if a["longitude"] is None else round(float(a["longitude"]), 3),
        ])

    # walks[i] = [[destIndex, km, min, [carrierIndex, ...]], ...]
    walks = []
    for code in codes:
        walks.append([[index[leg["to"]], leg["km"], leg["min"],
                       [carrier_index[c] for c in leg["carriers"]]]
                      for leg in results[code]["legs"]])

    stats = build_stats(airports, codes, index, results)

    return {
        "land": land_paths(),
        "countries": countries,
        "carriers": carriers,
        "airports": packed_airports,
        "walks": walks,
        "stats": stats,
        "featured": [[index[c], title, blurb] for c, title, blurb in FEATURED],
    }


def build_stats(airports, codes, index, results):
    every = [results[c] for c in codes]
    hops = sorted(r["hops"] for r in every)

    histogram = Counter()
    for h in hops:
        histogram[min(h, 30)] += 1  # 30 = "30 or more"

    terminals = Counter(r["end"] for r in every)
    matrix = defaultdict(Counter)
    for r in every:
        matrix[airports[r["start"]]["continent"] or "??"][
            airports[r["end"]]["continent"] or "??"] += 1

    order = ["AF", "AS", "EU", "NA", "OC", "SA"]
    return {
        "airports": len(codes),
        "routes": sum(len(a["routes"]) for a in airports.values()),
        "median_hops": hops[len(hops) // 2],
        "mean_hops": round(sum(hops) / len(hops), 1),
        "dead_ends": sum(1 for h in hops if h == 0),
        "one_hop": sum(1 for h in hops if h == 1),
        "long_walks": sum(1 for h in hops if h >= 40),
        "distinct_terminals": len(terminals),
        "histogram": [[h, histogram.get(h, 0)] for h in range(0, 31)],
        "terminals": [[index[c], n] for c, n in terminals.most_common(12)],
        "continents": order,
        "continent_names": [CONTINENT_NAMES[c] for c in order],
        # 45 airports carry no continent code; they are left out of the matrix.
        "matrix": [[matrix[o].get(d, 0) for d in order] for o in order],
        "matrix_totals": [sum(matrix[o].get(d, 0) for d in order) for o in order],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(HERE, "site"))
    args = parser.parse_args()

    payload = build_payload()
    with open(os.path.join(HERE, "site_template.html")) as handle:
        template = handle.read()

    os.makedirs(args.out, exist_ok=True)
    html = template.replace("__DATA__", json.dumps(payload, separators=(",", ":")))
    out = os.path.join(args.out, "index.html")
    with open(out, "w") as handle:
        handle.write(html)
    print(f"Wrote {out} ({os.path.getsize(out) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

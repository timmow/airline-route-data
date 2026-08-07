#!/usr/bin/env python3
"""How far can you get by always taking the shortest available flight?

The rule: stand at an airport, look at every outbound route, and board the one
with the smallest distance in km. Repeat. Never land at an airport you have
already visited (otherwise you just bounce between the same two airports
forever). The walk ends when every destination from where you are standing has
already been visited.

    python3 shortest_flight_walk.py                 # walk from LHR
    python3 shortest_flight_walk.py --start JFK SIN # walk from several airports
    python3 shortest_flight_walk.py --all           # walk from all 3900 airports
    python3 shortest_flight_walk.py --all --json out.json
    python3 shortest_flight_walk.py --metric min          # shortest by flight time
"""

import argparse
import json
import math
import os
from collections import Counter, defaultdict

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "airline_routes.json")
EARTH_RADIUS_KM = 6371.0088


def load_airports(path=DATA, metric="km"):
    """Load the route data, sorted so route[0] is always the shortest hop.

    metric is "km" (great-circle distance) or "min" (scheduled flight time).
    Ties are broken by IATA code to keep every run reproducible.
    """
    with open(path) as handle:
        airports = json.load(handle)

    for airport in airports.values():
        airport["routes"] = sorted(airport["routes"],
                                   key=lambda r: (r[metric], r["iata"]))
    return airports


def great_circle_km(a, b):
    """Straight-line distance between two airport records, or None if unknown."""
    if a["latitude"] is None or b["latitude"] is None:
        return None
    lat1, lon1 = math.radians(float(a["latitude"])), math.radians(float(a["longitude"]))
    lat2, lon2 = math.radians(float(b["latitude"])), math.radians(float(b["longitude"]))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def walk(airports, start):
    """Greedily take the shortest flight to a not-yet-visited airport."""
    if start not in airports:
        raise KeyError(start)

    visited = {start}
    legs = []
    here = start

    while True:
        for route in airports[here]["routes"]:  # already sorted shortest-first
            if route["iata"] not in visited:
                legs.append({"from": here, "to": route["iata"], "km": route["km"],
                             "min": route["min"],
                             "carriers": [c["iata"] for c in route["carriers"]]})
                visited.add(route["iata"])
                here = route["iata"]
                break
        else:
            return summarise(airports, start, legs)


def summarise(airports, start, legs):
    origin = airports[start]
    path = [start] + [leg["to"] for leg in legs]

    displacement = 0.0
    furthest = start
    for code in path:
        d = great_circle_km(origin, airports[code])
        if d is not None and d > displacement:
            displacement, furthest = d, code

    countries = {airports[c]["country"] for c in path}
    continents = {airports[c]["continent"] or "??" for c in path}
    end = path[-1]

    return {
        "start": start,
        "end": end,
        "hops": len(legs),
        "total_km": sum(leg["km"] for leg in legs),
        "total_min": sum(leg["min"] for leg in legs),
        "longest_leg_km": max((leg["km"] for leg in legs), default=0),
        "end_displacement_km": great_circle_km(origin, airports[end]),
        "max_displacement_km": displacement,
        "furthest_airport": furthest,
        "countries": len(countries),
        "continents": sorted(continents),
        "path": path,
        "legs": legs,
    }


# --------------------------------------------------------------------------- #
# reporting
# --------------------------------------------------------------------------- #

def label(airports, code):
    a = airports[code]
    return f"{code} ({a['name']}, {a['city_name']}, {a['country']})"


def print_itinerary(airports, result, max_legs=None):
    print(f"\n=== {label(airports, result['start'])} ===")
    legs = result["legs"]
    shown = legs if max_legs is None or len(legs) <= max_legs else legs[:max_legs]

    for i, leg in enumerate(shown, 1):
        dest = airports[leg["to"]]
        print(f"  {i:3}. {leg['from']} -> {leg['to']:3}  {leg['km']:5} km  "
              f"{leg['min']:4} min   {dest['city_name']}, {dest['country']} "
              f"[{','.join(leg['carriers']) or 'n/a'}]")
    if len(shown) < len(legs):
        print(f"  ... {len(legs) - len(shown)} more legs ...")
        leg = legs[-1]
        dest = airports[leg["to"]]
        print(f"  {len(legs):3}. {leg['from']} -> {leg['to']:3}  {leg['km']:5} km  "
              f"{leg['min']:4} min   {dest['city_name']}, {dest['country']} "
              f"[{','.join(leg['carriers']) or 'n/a'}]")

    if not legs:
        print("  (stuck immediately: no outbound routes)")
        return

    print(f"\n  Stranded at {label(airports, result['end'])}")
    print(f"  {result['hops']} flights, {result['total_km']:,} km flown, "
          f"{result['total_min'] / 60:,.1f} hours in the air")
    print(f"  Longest single leg: {result['longest_leg_km']:,} km")
    print(f"  Ends {result['end_displacement_km']:,.0f} km from the start "
          f"(furthest point {result['max_displacement_km']:,.0f} km, at "
          f"{result['furthest_airport']})")
    print(f"  {result['countries']} countries, continents: "
          f"{', '.join(result['continents'])}")


def leaderboard(airports, results, key, title, n=10, reverse=True, fmt="{:,.0f}"):
    print(f"\n--- {title} ---")
    ranked = sorted(results, key=lambda r: (r[key] is None, r[key]), reverse=reverse)
    for r in ranked[:n]:
        value = fmt.format(r[key]) if r[key] is not None else "n/a"
        print(f"  {value:>10}  {r['start']:3} {airports[r['start']]['city_name']}, "
              f"{airports[r['start']]['country']}  ->  {r['end']} "
              f"({r['hops']} hops, {r['total_km']:,} km)")


def report_all(airports, results):
    print(f"\nRan the greedy walk from all {len(results):,} airports.")

    hops = [r["hops"] for r in results]
    print(f"  Median chain length: {sorted(hops)[len(hops) // 2]} flights")
    print(f"  Mean chain length:   {sum(hops) / len(hops):.1f} flights")
    print(f"  Dead ends (0 hops):  {sum(1 for h in hops if h == 0)}")

    ends = Counter(r["end"] for r in results)
    print(f"\n--- Where everyone ends up ({len(ends)} distinct terminal airports) ---")
    for code, count in ends.most_common(10):
        print(f"  {count:5} starts ({count / len(results):5.1%})  strand you at "
              f"{label(airports, code)}")

    # Which start-airport paths merge? Once two walks touch the same airport
    # with the same visited-set they diverge, but in practice they funnel.
    print("\n--- Continent of origin vs. where you get stranded ---")
    matrix = defaultdict(Counter)
    for r in results:
        matrix[airports[r["start"]]["continent"] or "??"][
            airports[r["end"]]["continent"] or "??"] += 1
    for origin in sorted(matrix):
        row = ", ".join(f"{c}:{n}" for c, n in matrix[origin].most_common())
        print(f"  {origin} -> {row}")

    leaderboard(airports, results, "hops", "Longest chains (most flights)", fmt="{:,}")
    leaderboard(airports, results, "total_km", "Most distance flown", fmt="{:,}")
    leaderboard(airports, results, "max_displacement_km",
                "Got furthest from home (great-circle)")
    leaderboard(airports, results, "countries", "Most countries visited", fmt="{:,}")
    leaderboard(airports, results, "longest_leg_km",
                "Biggest single 'shortest' flight", fmt="{:,}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", nargs="+", default=["LHR"],
                        help="IATA code(s) to start from (default: LHR)")
    parser.add_argument("--all", action="store_true",
                        help="run the walk from every airport and print leaderboards")
    parser.add_argument("--max-legs", type=int, default=None,
                        help="truncate printed itineraries to this many legs")
    parser.add_argument("--metric", choices=["km", "min"], default="km",
                        help="what 'shortest' means: distance (km) or flight time (min)")
    parser.add_argument("--json", metavar="PATH", help="write full results as JSON")
    args = parser.parse_args()

    airports = load_airports(metric=args.metric)

    if args.all:
        results = [walk(airports, code) for code in sorted(airports)]
        report_all(airports, results)
    else:
        results = []
        for code in args.start:
            code = code.upper()
            if code not in airports:
                print(f"Unknown airport: {code}")
                continue
            result = walk(airports, code)
            results.append(result)
            print_itinerary(airports, result, args.max_legs)

    if args.json:
        with open(args.json, "w") as handle:
            json.dump(results, handle, indent=2)
        print(f"\nWrote {args.json}")


if __name__ == "__main__":
    main()

# Always take the shortest flight

**[Interactive version →](https://timmow.github.io/airline-route-data/)** — pick any
airport, trace the walk on a map, and browse the leaderboards.

What happens if you land at an airport, look at the departure board, and always
board the shortest flight available? Run by
[`shortest_flight_walk.py`](shortest_flight_walk.py) over `airline_routes.json`
(3,908 airports, 58,669 routes).

**The rule.** From wherever you are, take the shortest outbound route to an
airport you have not already visited. Stop when every destination on the board
is somewhere you have been. The no-revisiting rule is what makes the game
interesting: 1,182 airports have a *mutual* nearest neighbour, so without it
most walks end in an immediate infinite bounce between two airports
(LHR→MAN→IOM→BHD→IOM→BHD→… forever).

```
python3 shortest_flight_walk.py                  # LHR
python3 shortest_flight_walk.py --start JFK SIN
python3 shortest_flight_walk.py --all            # every airport + leaderboards
python3 shortest_flight_walk.py --metric min     # "shortest" = flight time
```

## Starting at Heathrow: you get to Campbeltown

Five flights, 776 km, and it is over.

| # | Leg | km | min | Carrier |
|---|-----|----|-----|---------|
| 1 | LHR → MAN Manchester | 244 | 60 | BA |
| 2 | MAN → IOM Isle of Man | 175 | 50 | LM, U2 |
| 3 | IOM → BHD Belfast City | 99 | 35 | EI |
| 4 | BHD → GLA Glasgow | 166 | 45 | EI, U2 |
| 5 | GLA → CAL **Campbeltown** | 92 | 45 | LM |

Campbeltown, on the Kintyre peninsula, has exactly one outbound route — back to
Glasgow, which you have already used. The walk dies 561 km from Heathrow,
having never left the British Isles. Heathrow's problem is that its shortest
route (Manchester) points *inward*, into the dense UK regional network, and the
greedy rule then squeezes you down that network's narrowest branch.

## Running it from everywhere

All 3,908 airports:

- Median chain: **5 flights**. Mean 10.0.
- 107 airports are dead ends with no outbound routes at all; 149 more manage
  exactly one flight.
- 133 airports get you 40+ flights.
- Only **493 distinct airports** can strand you, and four of them absorb 20% of
  the world:

| Terminal | Starts | Why it's a trap |
|---|---|---|
| PIH Pocatello, Idaho | 207 (5.3%) | one route, to Salt Lake City |
| SDN Sandane, Norway | 193 (4.9%) | two routes, Sogndal + Oslo |
| AEI Algeciras, Spain | 192 (4.9%) | one route, to Ceuta (heliport) |
| CSG Columbus, Georgia | 174 (4.5%) | one route, to Atlanta |

The greedy rule is a funnel: it pushes you toward whichever regional cluster is
densest nearby, then out along its thinnest twig. Continents are near-inescapable
— 1,073 of 1,099 North American starts end in North America, and 871 of 1,022
Asian starts end in Asia. Europe leaks the most (77 European starts end up stranded in
Asia, via Russia).

## The interesting cases

**RAF Brize Norton → Tierra del Fuego.** BZZ's only listed routes are the
military South Atlantic airbridge, so the "shortest" flight is 6,729 km to
Ascension Island, then 6,299 km to Mount Pleasant in the Falklands. From there
the greedy rule ratchets down South America: Río Gallegos → Punta Arenas →
Porvenir. Five flights, 14,007 km, and you end up **13,306 km from where you
started** — the biggest displacement of any airport on earth, and mostly by
accident.

**Hambantota, Sri Lanka: 27,357 km, 67 hours in the air.** HRI is the famous
white-elephant airport; its one scheduled route is a 7,098 km Belavia flight to
Minsk. That single leg drops you into the Russian domestic network, and the
greedy walk then spends 47 more flights crawling across Russia, Kazakhstan and
Kyrgyzstan into Xinjiang, dying at Ruoqiang in the Taklamakan desert. Longest
total distance from any start.

**Al-Najaf, Iraq: 57 flights**, the longest chain in the world — Baghdad,
Sulaymaniyah, Tehran, Tabriz, Baku, Aktau, Atyrau, Tbilisi, Yerevan, Batumi,
Sochi, Stavropol, Moscow, then
the same Russia → Central Asia → Xinjiang conveyor belt to Ruoqiang. The
Caucasus and the ex-Soviet network are dense in *short* hops, which is exactly
what a greedy shortest-flight walk feeds on.

**Misrata, Libya: 22 countries** in 42 flights, the most of any start. Tunis →
Palermo → Malta → Catania → Lamezia → Tirana → the Greek islands → the Alps →
the German/Benelux core → Poland → Sweden → Åland → Finland → the Baltics →
Denmark → and finally Norway, dying at Sandane. Short-hop density in Europe
makes it the best continent for collecting flags.

**Pago Pago → Kalaupapa in 3 flights.** PPG's shortest option is 4,183 km to
Honolulu; from Honolulu the shortest is 88 km to Molokai; from Molokai it is the
13 km hop to Kalaupapa, the old leprosy settlement. Done.

**Easter Island** does the same trick in reverse: 3,755 km to Santiago, then
nine short Argentine hops to Mar del Plata.

**One-hop wonders.** Atlanta (133 km to Columbus), Singapore (217 km to
Malacca), Bangkok (231 km to Trat) and Lima (204 km to Jauja) are all finished
after a single flight — a huge hub whose nearest neighbour happens to be a spur.

**Melbourne's 1,143 km round trip.** MEL wanders Tasmania and regional Victoria
for five flights and strands you at Melbourne Essendon, **8 km** from where you
took off.

**Major hubs, for comparison:**

| From | Hops | km flown | Stranded at | km from home |
|---|---|---|---|---|
| ATL | 1 | 133 | Columbus GA | 134 |
| SIN | 1 | 217 | Malacca | 218 |
| JFK | 9 | 1,785 | Columbus GA | 1,343 |
| LHR | 5 | 776 | Campbeltown | 561 |
| CDG | 29 | 7,271 | Sandane, Norway | 1,437 |
| FCO | 35 | 9,379 | Algeciras | 1,650 |
| MEX | 37 | 16,945 | Pocatello | 2,901 |
| LAX | 26 | 12,093 | Pocatello | 1,118 |
| PEK | 27 | 10,279 | Songpan | 1,403 |
| DXB | 7 | 2,950 | Zabol, Iran | 887 |
| JNB | 2 | 700 | Francistown | 559 |
| SYD | 8 | 2,120 | Melbourne Essendon | 706 |

## Shortest by *time* instead of distance

`--metric min` changes the answer completely, because short flights are not
always quick ones.

From **Heathrow** you now get 11 flights and a much better holiday: Guernsey →
Jersey → Alderney → Southampton → Manchester → Exeter → Bristol → Isle of Man →
Belfast → Glasgow → **Islay**. Same island group, twice the flights.

Globally the biggest attractor becomes **Monaco (MCM)** — 367 airports (9.4% of
the world) funnel into the 7-minute Monte Carlo helicopter shuttle from Nice and
stop dead. Paris CDG takes 20 flights round the European core to get there.
Runners-up are Rach Gia in Vietnam (161) and Cat Cays in the Bahamas (107).

## Data notes

- Distances are the `km` field in the dataset; great-circle displacement is
  computed with haversine from the airport coordinates. One airport (KUB) has no
  coordinates and 45 have no continent (shown as `??`).
- 1,249 of 58,613 directed edges are one-way in the data, so a walk can reach an
  airport it could not have flown back from.
- Ties are broken by IATA code, so runs are reproducible; results will drift as
  the weekly scrape updates.

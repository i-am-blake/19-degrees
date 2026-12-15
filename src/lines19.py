"""Claim C47: is the half-year 19C line moving toward the pole on other coasts where bull sharks reach their limit, not only
off eastern Australia?
Usage: python3 -I lines19.py [lines.json]
Sea temperature: HadISST monthly, 1 degree grid (Met Office Hadley Centre, via NOAA CoastWatch ERDDAP), at the ocean cells
along three coasts, listed from the warm end to the cool end: eastern Australia (Fraser Island to Wilsons Promontory), the US
Atlantic (Florida to Cape Cod) and southeast Africa (southern Mozambique round to Cape Agulhas). For each year, the line is
where along the coast the cells change from 6 or more months at 19C or warmer to fewer, placed between the two cells and
measured in km along the coast from its warm end. Main test: the yearly line's trend, 1950 to the last full year, on the US
and African coasts (least squares; both must move toward the pole). Eastern Australia is shown alongside. Where the whole
coast stays warm for half the year, the line is set at the coast's cool end, which understates movement there.
The monthly values are cached in lines_hadisst.json.gz beside this script; new months are fetched when the server answers."""
import datetime as dt, gzip, json, math, os, sys, time, urllib.request, statistics as st
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lines.json")
COASTS = {
 "Eastern Australia": [(-25.5, 153.5), (-26.5, 153.5), (-27.5, 153.5), (-28.5, 153.5), (-29.5, 153.5), (-30.5, 153.5), (-31.5, 153.0), (-32.5, 152.5),
                       (-33.5, 151.5), (-34.5, 151.0), (-35.5, 150.5), (-36.5, 150.5), (-37.5, 150.0), (-38.5, 148.5), (-38.5, 146.5)],
 "US Atlantic": [(26.5, -79.5), (27.5, -79.5), (28.5, -80.0), (29.5, -80.5), (30.5, -81.0), (31.5, -80.5), (32.5, -79.5), (33.5, -78.5),
                 (34.5, -76.5), (35.5, -75.0), (36.5, -75.5), (37.5, -75.0), (38.5, -74.5), (39.5, -73.5), (40.5, -72.5), (41.5, -70.5)],
 "Southeast Africa": [(-24.5, 35.5), (-25.5, 33.5), (-26.5, 33.0), (-27.5, 32.5), (-28.5, 32.5), (-29.5, 31.5), (-30.5, 30.5), (-31.5, 29.5),
                      (-32.5, 28.5), (-33.5, 27.0), (-34.5, 25.5), (-34.5, 23.5), (-34.5, 21.5), (-35.5, 20.5)]}
ENDS = {"Eastern Australia": ("Fraser Island", "Wilsons Promontory"), "US Atlantic": ("southern Florida", "Cape Cod"),
        "Southeast Africa": ("southern Mozambique", "Cape Agulhas")}
CACHE = os.path.join(HERE, "lines_hadisst.json.gz")
C = json.load(gzip.open(CACHE, "rt")) if os.path.exists(CACHE) else {}   # "lat,lon" -> {"start": "1950-01", "v": [...]}
UA = {"User-Agent": "19-degrees/1.0 (+https://19-degrees.org)"}
def months_from(s, n):
    y, m = map(int, s.split("-")); m += n - 1; return f"{y + m // 12}-{m % 12 + 1:02d}"
fetched = 0; reachable = True
# Only whole years are used, so new months are fetched only once a further full year could be available, and the
# first failed request ends fetching for this run: the build must never wait on a slow server.
for pts in COASTS.values():
    for la, lo in pts:
        k = f"{la},{lo}"; c = C.get(k, {"start": "1950-01", "v": []})
        have_through = int(c["start"][:4]) + len(c["v"]) // 12 - 1          # last full year cached
        if not reachable or have_through >= dt.date.today().year - 1: continue
        nxt = months_from(c["start"], len(c["v"]) + 1)
        u = (f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/erdHadISST.json?sst%5B({nxt}-16):1:(last)%5D%5B({la})%5D%5B({lo})%5D")
        try:
            time.sleep(1)
            rows = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20))["table"]["rows"]
            for r in rows:
                if r[0][:7] == months_from(c["start"], len(c["v"]) + 1): c["v"].append(None if r[3] is None or r[3] < -100 else round(r[3], 2))
            C[k] = c; fetched += 1
        except Exception as e:
            reachable = False; print("HadISST not reached - using the cached months:", str(e)[:80])
if fetched: json.dump(C, gzip.open(CACHE, "wt"))
def km(a, b, c, d):
    p = math.pi / 180
    return 6371 * 2 * math.asin(math.sqrt(math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2))
res = {}
for coast, pts in COASTS.items():
    pos = [0.0]
    for (a, b), (c, d) in zip(pts, pts[1:]): pos.append(pos[-1] + km(a, b, c, d))
    ser = [C[f"{la},{lo}"] for la, lo in pts]
    years = {}
    for y in range(1950, dt.date.today().year):
        row = []
        for s in ser:
            i0 = (y - int(s["start"][:4])) * 12 - (int(s["start"][5:]) - 1); vals = s["v"][i0:i0 + 12] if i0 >= 0 else []
            row.append(sum(1 for x in vals if x >= 19) if len(vals) == 12 and None not in vals else None)
        if None not in row: years[y] = row
    def line(row):
        for i in range(len(row) - 1):
            if row[i] >= 6 and row[i + 1] < 6: return pos[i] + (pos[i + 1] - pos[i]) * (row[i] - 6) / (row[i] - row[i + 1]), False
        return (pos[-1], True) if row[-1] >= 6 else (0.0, True)
    ys = sorted(years); L = [line(years[y]) for y in ys]; r = stats.linregress(ys, [x for x, _ in L])
    e1 = st.mean(x for (x, _), y in zip(L, ys) if y <= 1979); e2 = st.mean(x for (x, _), y in zip(L, ys) if y >= 2015)
    res[coast] = dict(length_km=round(pos[-1]), trend_km_decade=round(r.slope * 10), p=float(r.pvalue), early_km=round(e1), late_km=round(e2),
                      shift_km=round(e2 - e1), capped=sum(c for _, c in L), years=len(ys), y0=ys[0], y1=ys[-1], warm_end=ENDS[coast][0], cool_end=ENDS[coast][1])
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res))

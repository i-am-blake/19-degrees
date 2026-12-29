"""Claim C19 (hot spells): do shark bites cluster in unusually warm months?
Usage: python3 -I heat19.py <asid.csv> <sst_dir> [heat.json]
Each unprovoked bite's month is ranked by sea temperature (HadISST, the page's regional series) against the same calendar
month in the 10 years either side, on the same stretch of coast, so long-term warming is taken out. A month is "unusually
warm" when at least nine in ten of those other years were cooler: with 20 other years, the three warmest of 21. With no
link that happens about 14% of the time, not 10% (see ranknull.py), so each bite is tested against its own exact share.
Writes heat.json beside this script; build19.py adds it as D.heat."""
import csv, json, math, os, sys, collections
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from regions import REGIONS, region_of
from ranknull import summary, share, two
asid, sdir = sys.argv[1:3]; out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "heat.json")
sst = {}
for name, *_ in REGIONS:
    for d, v in list(csv.reader(open(os.path.join(sdir, name.replace(" ", "_").replace("&", "and") + ".csv"))))[1:]:
        sst[(name, int(d[:4]), int(d[5:7]))] = float(v)
def rank(r, y, m, w=10):
    if (r, y, m) not in sst: return None, 0
    c = [sst[(r, yy, m)] for yy in range(y - w, y + w + 1) if yy != y and (r, yy, m) in sst]
    if len(c) < 10: return None, 0
    v = sst[(r, y, m)]; return (sum(x < v for x in c) + 0.5 * sum(x == v for x in c)) / len(c), len(c)
R = collections.defaultdict(list)
for x in csv.DictReader(open(asid, encoding="utf-8")):
    g = {"white shark": "white", "tiger shark": "tiger", "bull shark": "bull"}.get(x["Shark.common.name"].strip().lower())
    if not g or x["Provoked/unprovoked"].strip() != "unprovoked": continue
    try: y = int(x["Incident.year"]); m = int(x["Incident.month"]); la, lo = float(x["Latitude"]), float(x["Longitude"])
    except ValueError: continue
    if y < 1900: continue
    p, L = rank(region_of(x["State"], la, lo), y, m)
    if p is not None: R[g].append((p, L))
res = {g: summary(v, places=4) for g, v in R.items()}
every = [x for v in R.values() for x in v]; res["all"] = summary(every, places=4)
res["all"]["t_p2"] = round(two([share(L, 0.9) for _, L in every], res["all"]["t"]), 4)
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res))

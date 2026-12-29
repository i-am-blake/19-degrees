"""The coast-by-month table: one row for each stretch of coast and month since 1900, with every source side by side.
Usage: python3 -I coastmonth19.py <asid.csv> <sst_dir> <iod_dmi_hadisst.txt> <imos_dir> <scp-numbers-caught.xlsx> <out data dir>
Writes <out data dir>/coast-month.csv (the open table) and coastmonth.json beside this script (what the /fathom pages show).

Columns
  sea_temp_c            HadISST monthly sea surface temperature at the coast's offshore point (regions.py)
  sea_temp_rank_20y     share of the same calendar month in the 20 years before that were cooler (0 to 1); blank without 20 years
  nino_index            Nino 3.4 index built from HadISST (fetch_nino34.py): three-month running mean of the anomaly against 1991-2020
  dipole_index          Indian Ocean Dipole Mode Index (NOAA PSL, from HadISST)
  bites_*               unprovoked bites with a known month and place (Australian Shark-Incident Database), by species
  tagged_bull_shark_days  tagged bull sharks heard at listening stations: one shark on one day counts once (IMOS, NSW coasts)
  caught_*              bull, tiger and white sharks caught in Queensland's shark-control gear (program areas grouped by coast)
A blank means the source does not cover that coast or month; a zero means it does and recorded none.
The last three inputs are optional: if a file is missing its columns are left blank."""
import csv, json, os, sys, collections
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from regions import REGIONS, region_of
ASID, SST, DMI, IMOS, SCP, OUT = sys.argv[1:7]
MON = "January February March April May June July August September October November December".split()
SINCE = 2000  # the pages count bites from here: reporting before then is patchier

def series(p): return {(int(d[:4]), int(d[5:7])): float(v) for d, v in list(csv.reader(open(p)))[1:]}
sst = {n: series(os.path.join(SST, n.replace(" ", "_").replace("&", "and") + ".csv")) for n, *_ in REGIONS}
oni = series(os.path.join(SST, "nino34.csv")) if os.path.exists(os.path.join(SST, "nino34.csv")) else {}
dmi = {}
if os.path.exists(DMI):
    for line in open(DMI):
        p = line.split()
        if len(p) == 13 and p[0].isdigit():
            for m in range(12):
                if float(p[m + 1]) > -90: dmi[(int(p[0]), m + 1)] = float(p[m + 1])

bites = collections.Counter(); last_bite = (0, 0)
for x in csv.DictReader(open(ASID, encoding="utf-8")):
    try: y = int(float(x["Incident.year"])); m = int(float(x["Incident.month"])); la, lo = float(x["Latitude"]), float(x["Longitude"])
    except ValueError: continue
    last_bite = max(last_bite, (y, m))
    if x["Provoked/unprovoked"].strip().lower() != "unprovoked" or y < 1900: continue
    r = region_of(x["State"], la, lo)
    if r not in sst: continue
    g = {"white shark": "white", "tiger shark": "tiger", "bull shark": "bull"}.get(x["Shark.common.name"].strip().lower(), "other")
    bites[(r, y, m, g)] += 1

# Tagged bull sharks off NSW (the same cut as imos19.py)
tags = collections.Counter(); tag_from = {}; tag_to = None
f = os.path.join(IMOS, "BullShark_Carcharhinusleucas.csv.gz")
if os.path.exists(f):
    import pandas as pd
    lat, lon = "receiver_deployment_latitude", "receiver_deployment_longitude"
    d = pd.read_csv(f, usecols=["animal_id", "date_hour_UTC", lat, lon], low_memory=False); d["t"] = pd.to_datetime(d.date_hour_UTC)
    tag_to = (int(d.t.max().year), int(d.t.max().month))
    n = d[(d[lon] > 150) & (d[lat] < -28.2) & (d[lat] > -37.6)].copy()
    n["region"] = n[lat].map(lambda l: "NSW North Coast" if l > -31 else "Mid North Coast & Hunter" if l > -33.3 else "Sydney & Central Coast" if l > -34.2 else "NSW South Coast")
    n["day"] = n.t.dt.strftime("%Y-%m-%d")
    for r, day in n.drop_duplicates(["animal_id", "day", "region"])[["region", "day"]].itertuples(index=False):
        k = (r, int(day[:4]), int(day[5:7])); tags[k] += 1; tag_from[r] = min(tag_from.get(r, k[1:]), k[1:])

# Queensland shark-control catches, program areas grouped by coast
AREA = {"Gold Coast": "Gold Coast", "Nth Stradbroke Is.": "Sunshine Coast & Moreton Bay", "Bribie Island": "Sunshine Coast & Moreton Bay", "Sunshine Coast South": "Sunshine Coast & Moreton Bay",
        "Sunshine Coast North": "Sunshine Coast & Moreton Bay", "Rainbow Beach": "Sunshine Coast & Moreton Bay", "Bundaberg": "Central QLD & Whitsundays", "Gladstone": "Central QLD & Whitsundays",
        "Capricorn Coast": "Central QLD & Whitsundays", "Mackay": "Central QLD & Whitsundays", "Townsville": "Central QLD & Whitsundays", "Cairns": "Far North Queensland"}
GEAR = {"BULL WHALER": "bull", "TIGER SHARK": "tiger", "WHITE SHARK": "white"}
catch = collections.Counter(); catch_months = set(); areas = collections.defaultdict(set)
if os.path.exists(SCP):
    import openpyxl
    for r in list(openpyxl.load_workbook(SCP, read_only=True, data_only=True)["Sheet1"].iter_rows(values_only=True))[1:]:
        if r[0] is None or r[3] not in AREA: continue
        y, m = int(r[0]), int(r[1]); catch_months.add((y, m)); areas[AREA[r[3]]].add(r[3])
        if r[9] in GEAR: catch[(AREA[r[3]], y, m, GEAR[r[9]])] += int(r[14] or 0)

def rank(r, y, m):
    c = [sst[r][(yy, m)] for yy in range(y - 20, y) if (yy, m) in sst[r]]
    return "" if len(c) < 20 or (y, m) not in sst[r] else round(sum(v < sst[r][(y, m)] for v in c) / 20, 2)
cols = ["coast", "state", "year", "month", "sea_temp_c", "sea_temp_rank_20y", "nino_index", "dipole_index", "bites_white", "bites_bull", "bites_tiger", "bites_other",
        "tagged_bull_shark_days", "caught_bull", "caught_tiger", "caught_white"]
sea_to = max(k for s in sst.values() for k in s); end = max(sea_to, last_bite); rows = []
for name, _, st, *_ in REGIONS:
    for y in range(1900, end[0] + 1):
        for m in range(1, 13):
            if (y, m) > end: continue
            t = tags.get((name, y, m), 0) if name in tag_from and tag_from[name] <= (y, m) <= tag_to else ""
            c = [catch.get((name, y, m, g), 0) if name in areas and (y, m) in catch_months else "" for g in ("bull", "tiger", "white")]
            b = [bites.get((name, y, m, g), 0) if (y, m) <= last_bite else "" for g in ("white", "bull", "tiger", "other")]
            rows.append([name, st, y, m, round(sst[name][(y, m)], 2) if (y, m) in sst[name] else "", rank(name, y, m), oni.get((y, m), ""), dmi.get((y, m), ""), *b, t, *c])
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "coast-month.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(cols); w.writerows(rows)

# What the /fathom pages show, for each coast
ten = list(range(sea_to[0] - 10, sea_to[0])) if sea_to[1] < 12 else list(range(sea_to[0] - 9, sea_to[0] + 1))
full = lambda last: last[0] if last[1] == 12 else last[0] - 1  # last complete year
slug = lambda n: n.lower().replace("&", "and").replace(" ", "-")
coasts = []
for name, desc, st, *_ in REGIONS:
    by = [[sum(bites.get((name, y, m, g), 0) for y in range(SINCE, last_bite[0] + 1)) for g in ("white", "bull", "tiger", "other")] for m in range(1, 13)]
    usual = [round(sum(sst[name][(y, m)] for y in ten) / len(ten), 1) for m in range(1, 13)]
    c = dict(name=name, slug=slug(name), state=st, desc=desc, bites=dict(by_month=by, since=[sum(x[i] for x in by) for i in range(4)],
             since_1900=sum(v for (r, y, m, g), v in bites.items() if r == name)), sea=dict(usual=usual, years=[ten[0], ten[-1]]), tags=None, catch=None)
    if name in tag_from:
        y1 = full(tag_to); mm = [sum(tags.get((name, y, m), 0) for y in range(2015, y1 + 1)) for m in range(1, 13)]
        if sum(mm) >= 300: c["tags"] = dict(days=sum(mm), share=[round(100 * v / sum(mm), 1) for v in mm], years=[2015, y1])
    if name in areas:
        y1 = full(max(catch_months)); sp = {g: sum(catch.get((name, y, m, g), 0) for y in range(2015, y1 + 1) for m in range(1, 13)) for g in ("tiger", "bull", "white")}
        mm = [sum(catch.get((name, y, m, g), 0) for y in range(2015, y1 + 1) for g in sp) for m in range(1, 13)]
        if sum(mm) >= 100: c["catch"] = dict(sharks=sum(mm), by_species=sp, share=[round(100 * v / sum(mm), 1) for v in mm], years=[2015, y1], areas=sorted(areas[name]))
    coasts.append(c)
ym = lambda k: f"{k[0]}-{k[1]:02d}"
out = dict(since=SINCE, bites_to=ym(last_bite), sea_to=ym(sea_to), rows=len(rows), columns=cols, coasts=coasts)
json.dump(out, open(os.path.join(here, "coastmonth.json"), "w"), indent=1)
print("coast-month:", len(rows), "rows,", len(cols), "columns | bites", sum(bites.values()), "| tagged coast-months", sum(1 for r in rows if r[12] != ""), "| catch coast-months", sum(1 for r in rows if r[13] != ""))

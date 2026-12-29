"""Claim C6 (rain): are bull shark bites more likely in wetter-than-usual months at the place they happened?
Usage:
  python3 -I rain19.py fetch <asid.csv> <chirps_dir> [kd_dir]   download CHIRPS monthly rain (and, optionally, MODIS water clarity) at bite sites
  python3 -I rain19.py test  <asid.csv> <chirps_dir> [kd_dir] [rain.json]
  python3 -I rain19.py gauge <asid.csv> <sites.csv> <gauge_monthly.csv> [rain.json]   adds the rain-gauge check (files from the gauge-data branch)
  python3 -I rain19.py mouths <asid.csv> <river_mouths_east.csv> <ne_10m_coastline.geojson> [rain.json]   adds the river-mouth check (east coast, 24-36 S)
Data: CHIRPS v2.0 monthly precipitation, 0.05 deg, 1981 to now (Funk et al. 2015, Scientific Data; public domain, CC0),
and MODIS Aqua Kd490 monthly water clarity, 2003-2022 (NASA Ocean Biology Processing Group), both via NOAA CoastWatch ERDDAP.
The bite database gives month and year, not the day, so this is a monthly test: for each bite, the bite month's rain is ranked
against the same calendar month in every other year (1982-2025) at the same 5 km cell. With no link, each bite has an exact
chance of a month in the wettest quarter or tenth, set by how many other years are on record (ranknull.py): with 43 other
years, a quarter and about 11%. White shark bites are the comparison group."""
import csv, glob, json, math, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ranknull
E = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/"
def bites(asid, y0):
    for x in csv.DictReader(open(asid)):
        sp = x["Shark.common.name"].lower(); sp = "bull" if "bull" in sp else "white" if "white" in sp else "tiger" if "tiger" in sp else None
        if not sp or x["Provoked/unprovoked"].strip() != "unprovoked" or not x["Latitude"].strip(): continue
        if not x["Incident.year"].isdigit() or not x["Incident.month"].strip() or int(x["Incident.year"]) < y0: continue
        yield sp, int(x["Incident.year"]), int(x["Incident.month"]), round(float(x["Latitude"]), 2), round(float(x["Longitude"]), 2), x["Site.category"].strip()
UA = {"User-Agent": "19-degrees/1.0 (+https://19-degrees.org)"}
FAILS = [0]; MISSING = []
def get(url, fn):
    """One polite download: files already saved are reused, one request at a time with a pause after each, and the run
    stops after 5 failures in a row so a server that is down or blocking is never hammered."""
    if os.path.exists(fn) and os.path.getsize(fn) > 0: return
    for t in range(2):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
            open(fn, "wb").write(d); FAILS[0] = 0; time.sleep(1); return
        except Exception: time.sleep(20 * (t + 1))
    print("could not fetch", fn, flush=True); FAILS[0] += 1; MISSING.append(fn)
    if FAILS[0] >= 5: sys.exit("rain19.py: 5 downloads failed in a row; stopping so the server isn't hammered")
def last_month(fn):
    try: t = open(fn).read().strip().rsplit("\n", 1)[-1].split(",")[0]; return int(t[:4]), int(t[5:7])
    except Exception: return (0, 0)
def series(fn, a, b):
    cells = {}
    for t, la, lo, v in list(csv.reader(open(fn)))[2:]:
        if v != "NaN": cells.setdefault((float(la), float(lo)), {})[(int(t[:4]), int(t[5:7]))] = float(v)
    if not cells: return {}
    return cells[min(cells, key=lambda k: (k[0] - a) ** 2 + (k[1] - b) ** 2)]
def rank(s, y, m, years, need=8):
    if (y, m) not in s: return None
    clim = [s[(yy, m)] for yy in years if yy != y and (yy, m) in s]
    if len(clim) < need: return None
    v = s[(y, m)]; return Rank((sum(c < v for c in clim) + 0.5 * sum(c == v for c in clim)) / len(clim), len(clim))
class Rank(float):
    """A rank that remembers how many other years it was ranked against, so the test can use the exact chance for each bite."""
    def __new__(cls, v, L): r = super().__new__(cls, v); r.L = L; return r
def summary(ps):
    out = ranknull.summary([(p, p.L) for p in ps]); out["mean"] = round(sum(ps) / len(ps), 2); return out
mode, asid, cdir = sys.argv[1:4]; kdir = sys.argv[4] if len(sys.argv) > 4 else None
if mode == "mouths":
    import random
    out = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "rain.json")
    M = [(float(r["lon"]), float(r["lat"])) for r in csv.DictReader(open(cdir))]
    def km(a, b): return math.hypot((a[0] - b[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 110.57)
    def dm(p): return min(km(p, m) for m in M)
    segs = []
    for f in json.load(open(kdir))["features"]:
        g = f["geometry"]; cs = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        for c in cs:
            for a, b in zip(c, c[1:]):
                if -36 <= a[1] <= -24 and a[0] > 150 and b[0] > 150: segs.append((a, b, km(a, b)))
    tot = sum(x[2] for x in segs); random.seed(1); base = []
    for _ in range(3000):
        t = random.uniform(0, tot)
        for a, b, l in segs:
            if t <= l: f = t / l; base.append(dm((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))); break
            t -= l
    sp_d = {"bull": [], "white": [], "tiger": []}
    for x in csv.DictReader(open(asid)):
        sp = x["Shark.common.name"].lower(); sp = "bull" if "bull" in sp else "white" if "white" in sp else "tiger" if "tiger" in sp else None
        if not sp or x["Provoked/unprovoked"].strip() != "unprovoked" or not x["Latitude"].strip() or x["Site.category"].strip() != "coastal": continue
        p = (float(x["Longitude"]), float(x["Latitude"]))
        if -36 <= p[1] <= -24 and p[0] > 149.5: sp_d[sp].append(dm(p))
    res = json.load(open(out)) if os.path.exists(out) else {}
    res["mouths"] = {"km": 5, "coast_pct": round(100 * sum(d <= 5 for d in base) / len(base))}
    for sp, d in sp_d.items(): res["mouths"][sp] = {"n": len(d), "k": sum(x <= 5 for x in d), "pct": round(100 * sum(x <= 5 for x in d) / len(d))}
    json.dump(res, open(out, "w"), indent=1); print(json.dumps(res["mouths"])); sys.exit()
if mode == "gauge":
    import collections
    out = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "rain.json")
    ser = collections.defaultdict(dict); near = collections.defaultdict(list)
    for r in csv.DictReader(open(kdir)): ser[r["station"]][(int(r["year"]), int(r["month"]))] = float(r["prcp_mm"])
    for r in csv.DictReader(open(cdir)):
        if r["station"]: near[(float(r["lat"]), float(r["lon"]))].append((float(r["km"]), r["station"]))
    ps = {"bull": [], "white": [], "tiger": []}; recent = {"bull": [], "white": [], "tiger": []}
    for sp, y, m, a, b, cat in bites(asid, 1900):
        p = None
        for d, st in sorted(near.get((a, b), [])):
            p = rank(ser[st], y, m, range(1900, 2026), 20)
            if p is not None: break
        if p is None: continue
        ps[sp].append(p)
        if y >= 1982: recent[sp].append(p)
    res = json.load(open(out)) if os.path.exists(out) else {}
    res["gauge"] = {"bull": summary(ps["bull"]), "white": summary(ps["white"]), "bull_1982": summary(recent["bull"]), "white_1982": summary(recent["white"])}
    json.dump(res, open(out, "w"), indent=1); print(json.dumps(res["gauge"])); sys.exit()
if mode == "fetch":
    os.makedirs(cdir, exist_ok=True)
    need = {}
    for r in bites(asid, 1981): need[(r[3], r[4])] = max(need.get((r[3], r[4]), (0, 0)), (r[1], r[2]))
    for a, b in sorted(need):
        fn = os.path.join(cdir, f"{a}_{b}.csv")
        if os.path.exists(fn) and last_month(fn) < need[(a, b)] and (need[(a, b)][0], need[(a, b)][1]) < tuple(time.gmtime()[:2]): os.rename(fn, fn + ".old")   # saved copy ends before a bite here: refresh it
        get(E + f"chirps20GlobalMonthlyP05.csv?precip%5B(1981-01-01):1:(last)%5D%5B({a-0.06}):1:({a+0.06})%5D%5B({b-0.06}):1:({b+0.06})%5D", fn)
        if os.path.exists(fn + ".old"): (os.remove if os.path.exists(fn) else (lambda p: os.rename(p, fn)))(fn + ".old")   # keep the old copy if the refresh failed
    if kdir:
        os.makedirs(kdir, exist_ok=True)
        for a, b in sorted({(r[3], r[4]) for r in bites(asid, 2003) if r[1] <= 2022}):
            get(E + f"erdMH1kd490mday.csv?k490%5B(2003-01-16):1:(2022-05-16)%5D%5B({a+0.15}):1:({a-0.15})%5D%5B({b-0.15}):1:({b+0.15})%5D", os.path.join(kdir, f"{a}_{b}.csv"))
    sys.exit(f"rain19.py: {len(MISSING)} files missing; not testing on partial data" if MISSING else 0)
out = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "rain.json")
res = {"y0": 1982}; ps = {"bull": [], "white": [], "tiger": []}; cats = {}
for sp, y, m, a, b, cat in bites(asid, 1982):
    fn = os.path.join(cdir, f"{a}_{b}.csv")
    if not os.path.exists(fn): continue
    s = series(fn, a, b); p = rank(s, y, m, range(1982, 2026))
    if p is None: continue
    ps[sp].append(p)
    if sp == "bull": cats.setdefault(cat, []).append(p)
    res["y1"] = max(res.get("y1", 0), y)
res["bull"] = summary(ps["bull"]); res["white"] = summary(ps["white"])
if ps["tiger"]: res["tiger"] = summary(ps["tiger"])
res["bull_cat"] = {k: summary(v) for k, v in cats.items() if len(v) >= 5}
if kdir:
    import statistics as st
    kp = []
    for sp, y, m, a, b, cat in bites(asid, 2003):
        fn = os.path.join(kdir, f"{a}_{b}.csv")
        if sp != "bull" or y > 2022 or not os.path.exists(fn): continue
        cells = {}
        for t, la, lo, v in list(csv.reader(open(fn)))[2:]:
            if v != "NaN": cells.setdefault((int(t[:4]), int(t[5:7])), []).append(float(v))
        s = {k: st.median(v) for k, v in cells.items()}; p = rank(s, y, m, range(2003, 2023))
        if p is not None: kp.append(p)
    if kp: res["kd"] = summary(kp)
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res))

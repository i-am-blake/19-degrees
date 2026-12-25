"""Claim C48: do sharks move before a storm arrives, not only after it?
Usage: python3 -I storm19.py <qld_gbr_catches.csv.gz> <storm_pressure.csv.gz> <imos_dir> <out storm.json>

Two records, tested the same way:
  Catches   Queensland Shark Control Program, every animal caught in the Great Barrier Reef marine parks with its date,
            July 2016 on (Queensland Government open data, CC BY 4.0). Five areas: Cairns, Townsville, Mackay,
            Capricorn Coast, Gladstone.
  Tags      IMOS Animal Tracking acoustic detections of tagged bull and tiger sharks (CC BY 4.0; the 'imos-data' branch).
            A 'shark-day' is one tagged shark heard on one day within 0.75 degrees of a region's centre.
  Pressure  Sea-level air pressure once a day from the US Navy's global weather model (NAVGEM, 0.5 degree grid; FNMOC, via
            NOAA CoastWatch ERDDAP, free to use and redistribute), at the grid point beside each area, February 2013 on.

An event starts on the first day pressure is in the lowest 3% for that time of year at that place (each day against the
median of the same 31-day window in every year), with no such day in the 10 days before. Catches or shark-days in the
3 days before, days 0 to 2 and days 3 to 7 are compared with ordinary days at the same place 8 to 20 days before and 12 to
24 days after, leaving out any day within 5 days of another low-pressure day. That holds season, gear and receivers fixed.
The ratio is the daily rate in the window over the daily rate on the ordinary days, summed over events; the 95% range
comes from resampling events 4,000 times (fixed seed, so the numbers repeat).
Other species: thirteen more tagged species from the same network (imos/storm_tags.csv.gz, one row per animal, day and
receiver position, made by fetch-imos.yml) are tested the same way wherever a species has enough shark-days.
Cyclones: the same comparison with events set by tropical cyclone tracks instead of pressure (IBTrACS, NOAA NCEI;
imos/cyclones.csv.gz): the first day a storm that reached 34 knots comes within 400 km of the place.
Limits: gear is pulled or left unchecked ahead of cyclones and a catch is dated when the gear is checked; receivers hear
less in rough water. Both would look like fewer sharks."""
import csv, gzip, json, os, sys, collections, datetime as dt
import numpy as np

CATCH, PRES, IMOS, OUT = sys.argv[1:5]
PCT, GAP = 0.03, 10
W = {"before": range(-3, 0), "during": range(0, 3), "after": range(3, 8)}
CTRL = list(range(-20, -7)) + list(range(12, 25))
REGIONS = {"Sydney": (-34.0, 151.2), "South-east Queensland": (-27.5, 153.3), "Capricorn Coast": (-23.4, 151.9),
           "Mackay": (-20.3, 148.9), "Townsville": (-19.2, 146.9), "Cairns": (-16.9, 145.9), "Ningaloo": (-22.5, 113.8),
           "Perth": (-32.0, 115.6), "Adelaide": (-35.0, 138.2)}
PLACE = {**REGIONS, "Gladstone": (-23.85, 151.3)}   # where each pressure series and catch area sits, for cyclone distance
TAGFILES = {"bull": "BullShark_Carcharhinusleucas.csv.gz", "tiger": "TigerShark_Galeocerdocuvier.csv.gz"}
NAMES = {"CommonBlacktipShark": "common blacktip", "AustralianBlacktipShark": "Australian blacktip", "PigeyeShark": "pigeye", "SpottailShark": "spot-tail",
         "BlacktipReefShark": "blacktip reef", "GreyReefShark": "grey reef", "BronzeWhaler": "bronze whaler", "DuskyWhaler": "dusky", "SandbarShark": "sandbar",
         "GreatHammerhead": "great hammerhead", "ScallopedHammerhead": "scalloped hammerhead", "LemonShark": "lemon", "GreynurseShark": "grey nurse"}
CYC_KM, CYC_KT = 400, 34

def group(s):
    if "TIGER" in s: return "tiger"
    if s in ("BULL WHALER", "BULL SHARK"): return "bull"
    if any(k in s for k in ("WHALER", "SHARK", "HAMMERHEAD", "BLACKTIP", "MAKO")): return "other"

# pressure, and the events at each place
P = collections.defaultdict(dict)
with gzip.open(PRES, "rt") as f:
    for r in csv.DictReader(f):
        d = dt.date.fromisoformat(r["date"])
        for k, v in r.items():
            if k != "date" and v: P[k][d] = float(v)
EV = {}
for a, s in P.items():
    days = sorted(s); doy = {d: d.timetuple().tm_yday for d in days}; by = collections.defaultdict(list)
    for d in days: by[doy[d]].append(s[d])
    med = {}
    for y in range(1, 367):
        ref = sorted(v for k in range(-15, 16) for v in by.get((y + k - 1) % 365 + 1, []))
        med[y] = ref[len(ref) // 2] if ref else None
    an = {d: s[d] - med[doy[d]] for d in days}
    thr = sorted(an.values())[int(len(an) * PCT)]; low = sorted(d for d in an if an[d] <= thr); on = []
    for d in low:
        if not on or (d - on[-1][1]).days > GAP: on.append([d, d])
        else: on[-1][1] = d
    EV[a] = ([x[0] for x in on], set(low), round(thr, 1))

# cyclone events at each place
def km(a, b):
    p = np.pi / 180
    return 6371 * np.arccos(min(1, np.sin(a[0] * p) * np.sin(b[0] * p) + np.cos(a[0] * p) * np.cos(b[0] * p) * np.cos((a[1] - b[1]) * p)))
CYC, CYCDAYS, storms = {}, {}, collections.defaultdict(list)
_cy = os.path.join(IMOS, "cyclones.csv.gz")
if os.path.exists(_cy):
    with gzip.open(_cy, "rt") as f:
        for r in csv.DictReader(f):
            try: storms[r["storm_id"]].append(((dt.datetime.fromisoformat(r["time_utc"][:19]) + dt.timedelta(hours=10)).date(), float(r["lat"]), float(r["lon"]), float(r["wind_kt"] or 0)))
            except ValueError: continue
    for a in EV:
        first_days = []; near = set()
        for sid, pts in storms.items():
            if max(p[3] for p in pts) < CYC_KT: continue
            ds = sorted(p[0] for p in pts if km(PLACE[a], (p[1], p[2])) <= CYC_KM)
            if ds: first_days.append(ds[0]); near.update(ds)
        CYC[a] = sorted(set(first_days)); CYCDAYS[a] = near

def windows(counts, area, first, last, events=None):
    """One row per event at this place: for each window (count, days, count on ordinary days, ordinary days)."""
    onsets, low, _ = EV[area]; rows = []
    if events is not None: onsets, low = events.get(area, []), low | CYCDAYS.get(area, set())
    for d0 in onsets:
        if not (first + dt.timedelta(25) <= d0 <= last - dt.timedelta(25)): continue
        ctrl = [d0 + dt.timedelta(i) for i in CTRL if all((d0 + dt.timedelta(i + j)) not in low for j in range(-5, 6))]
        if len(ctrl) < 10: continue
        cn = sum(counts.get(x, 0) for x in ctrl)
        rows.append({w: (sum(counts.get(d0 + dt.timedelta(i), 0) for i in rg), len(rg), cn, len(ctrl)) for w, rg in W.items()})
    return rows

def summarise(rows):
    out = {"events": len(rows)}
    for w in W:
        a = np.array([r[w] for r in rows], float); n, d, cn, cd = a.sum(0)
        idx = np.random.default_rng(19).integers(0, len(a), (4000, len(a))); S = a[idx].sum(1)
        with np.errstate(divide="ignore", invalid="ignore"): b = (S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3])
        b = np.sort(np.where(np.isfinite(b), b, np.inf))   # a resample with nothing on its ordinary days counts as high
        out[w] = {"n": int(n), "days": int(d), "ctrl_n": int(cn), "ctrl_days": int(cd), "ratio": round((n / d) / (cn / cd), 2),
                  "lo": round(float(b[100]), 2), "hi": round(float(b[3900]), 2)}
    return out

# 1. dated catches
C = collections.defaultdict(collections.Counter); animals = 0; dates = []
with gzip.open(CATCH, "rt") as f:
    for r in csv.DictReader(f):
        g = group(r["species"])
        if not g or r["area"] not in P: continue
        d = dt.date.fromisoformat(r["date"]); k = int(r["n"]); animals += k; dates.append(d)
        C[(r["area"], g)][d] += k; C[(r["area"], "all")][d] += k
first, last = min(dates), max(dates)
catch = {"from": first.isoformat(), "to": last.isoformat(), "sharks": animals, "areas": sorted({a for a, _ in C}), "groups": {}}
for g in ("tiger", "bull", "other", "all"):
    rows = [r for a in catch["areas"] for r in windows(C[(a, g)], a, first, last)]
    catch["groups"][g] = summarise(rows)

# 2. tagged sharks: bull and tiger from their full files, the other species from the small combined file
def tag_rows():
    start = min(min(x) for x in P.values())
    for sp, fn in TAGFILES.items():
        p = os.path.join(IMOS, fn)
        if not os.path.exists(p): continue
        with gzip.open(p, "rt") as f:
            for r in csv.DictReader(f):
                try: la, lo = float(r["receiver_deployment_latitude"]), float(r["receiver_deployment_longitude"])
                except ValueError: continue
                d = (dt.datetime.fromisoformat(r["date_hour_UTC"].replace("Z", "+00:00")[:19]) + dt.timedelta(hours=10)).date()
                if d >= start: yield sp, r["animal_id"], d, la, lo
    p = os.path.join(IMOS, "storm_tags.csv.gz")
    if os.path.exists(p):
        with gzip.open(p, "rt") as f:
            for r in csv.DictReader(f):
                d = dt.date.fromisoformat(r["day"])
                if d >= start and r["species"] in NAMES: yield NAMES[r["species"]], r["animal_id"], d, float(r["lat"]), float(r["lon"])
seen = collections.defaultdict(lambda: collections.defaultdict(set))   # species -> region -> {(animal, day)}
for sp, aid, d, la, lo in tag_rows():
    for reg, (x, y) in REGIONS.items():
        if abs(la - x) < 0.75 and abs(lo - y) < 0.75: seen[sp][reg].add((aid, d)); break
tags, pooled, pooled_cyc, cyc_tags = {}, [], [], {}
for sp, regs in seen.items():
    rows, used, crow = [], [], []
    for reg, pairs in regs.items():
        c = collections.Counter(d for _, d in pairs); rr = windows(c, reg, min(c), max(c))
        if len(rr) >= 8 and sum(x["before"][2] for x in rr) >= 100:
            rows += rr; used.append(reg); crow += windows(c, reg, min(c), max(c), CYC)
    if len(rows) >= 30:
        sharks = len({a for reg in used for a, _ in regs[reg]})
        tags[sp] = {**summarise(rows), "sharks": sharks, "regions": used,
                    "from": min(d for reg in used for _, d in regs[reg]).isoformat(), "to": max(d for reg in used for _, d in regs[reg]).isoformat()}
        pooled_cyc += crow
        if len(crow) >= 10: cyc_tags[sp] = summarise(crow)
cyclones = None
if CYC:
    crows = [r for a in catch["areas"] for r in windows(C[(a, "all")], a, first, last, CYC)]
    cyclones = {"km": CYC_KM, "knots": CYC_KT, "storms": len({sid for sid, pts in storms.items() if max(p[3] for p in pts) >= CYC_KT}),
                "catch": summarise(crows) if len(crows) >= 10 else None, "tags_all": summarise(pooled_cyc) if len(pooled_cyc) >= 10 else None, "tags": cyc_tags}

out = {"pct": int(PCT * 100), "threshold_hpa": {a: EV[a][2] for a in sorted(EV)}, "pressure_from": min(min(s) for s in P.values()).isoformat(),
       "pressure_to": max(max(s) for s in P.values()).isoformat(), "catch": catch, "tags": tags, "cyclones": cyclones}
json.dump(out, open(OUT, "w"), indent=1)
print("storm: catches, all sharks before", catch["groups"]["all"]["before"]["ratio"], "| tags", {k: (v["before"]["ratio"], v["events"]) for k, v in tags.items()})

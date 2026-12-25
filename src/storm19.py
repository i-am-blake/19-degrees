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
Limits: gear is pulled or left unchecked ahead of cyclones and a catch is dated when the gear is checked; receivers hear
less in rough water. Both would look like fewer sharks."""
import csv, gzip, json, os, sys, collections, datetime as dt
import numpy as np

CATCH, PRES, IMOS, OUT = sys.argv[1:5]
PCT, GAP = 0.03, 10
W = {"before": range(-3, 0), "during": range(0, 3), "after": range(3, 8)}
CTRL = list(range(-20, -7)) + list(range(12, 25))
REGIONS = {"Sydney": (-34.0, 151.2), "South-east Queensland": (-27.5, 153.3), "Capricorn Coast": (-23.4, 151.9),
           "Mackay": (-20.3, 148.9), "Townsville": (-19.2, 146.9), "Ningaloo": (-22.5, 113.8)}
TAGFILES = {"bull": "BullShark_Carcharhinusleucas.csv.gz", "tiger": "TigerShark_Galeocerdocuvier.csv.gz"}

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

def windows(counts, area, first, last):
    """One row per event at this place: for each window (count, days, count on ordinary days, ordinary days)."""
    onsets, low, _ = EV[area]; rows = []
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
        b = np.sort((S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3]))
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

# 2. tagged sharks
tags = {}
for sp, fn in TAGFILES.items():
    p = os.path.join(IMOS, fn)
    if not os.path.exists(p): continue
    seen = {r: set() for r in REGIONS}; animals_seen = set(); start = min(min(s) for s in P.values())
    with gzip.open(p, "rt") as f:
        for r in csv.DictReader(f):
            try: la, lo = float(r["receiver_deployment_latitude"]), float(r["receiver_deployment_longitude"])
            except ValueError: continue
            t = dt.datetime.fromisoformat(r["date_hour_UTC"].replace("Z", "+00:00")[:19]) + dt.timedelta(hours=10)
            if t.date() < start: continue
            for reg, (x, y) in REGIONS.items():
                if abs(la - x) < 0.75 and abs(lo - y) < 0.75:
                    seen[reg].add((r["animal_id"], t.date())); animals_seen.add(r["animal_id"])
    rows = []; used = []
    for reg, pairs in seen.items():
        if not pairs: continue
        c = collections.Counter(d for _, d in pairs); rr = windows(c, reg, min(c), max(c))
        if len(rr) >= 8 and sum(x["before"][2] for x in rr) >= 100: rows += rr; used.append(reg)
    if rows:
        tags[sp] = {**summarise(rows), "sharks": len(animals_seen), "regions": used,
                    "from": min(d for reg in used for _, d in seen[reg]).isoformat(), "to": max(d for reg in used for _, d in seen[reg]).isoformat()}

out = {"pct": int(PCT * 100), "threshold_hpa": {a: EV[a][2] for a in sorted(EV)}, "pressure_from": min(min(s) for s in P.values()).isoformat(),
       "pressure_to": max(max(s) for s in P.values()).isoformat(), "catch": catch, "tags": tags}
json.dump(out, open(OUT, "w"), indent=1)
print("storm: catches, all sharks before", catch["groups"]["all"]["before"]["ratio"], "| tags", {k: (v["before"]["ratio"], v["events"]) for k, v in tags.items()})

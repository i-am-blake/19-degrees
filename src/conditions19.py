"""Conditions at the time of each news-reported incident, saved once and never recomputed (src/incident_conditions.json).
  python3 -I conditions19.py extra_incidents.json incident_conditions.json [river_mouths_east.csv]
For each incident that has a "date" (YYYY-MM-DD) and is not saved yet:
  sst        modelled sea surface temperature at the incident's position that day (Open-Meteo Marine, daily mean, °C)
  rain_week  rain in the 7 days (mm) and 3 days (mm3) to that morning in the river catchment behind the nearest rain-watch beach, if within 40 km
             (Bureau of Meteorology Water Data Online, average of the catchment's gauges; see rainwatch19.py)
  river_km   distance to the nearest river mouth, east coast only (OpenStreetMap river ends; see river_mouths.py)
A value that can't be fetched is left out, never guessed. Saved entries also keep the incident's month, state, species and
outcome (no names, no links) so the claims tally on /incidents/ survives after the database catches up and the page goes."""
import csv, datetime as dt, json, math, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rainwatch19
xf, out = sys.argv[1], sys.argv[2]; mouths = sys.argv[3] if len(sys.argv) > 3 else ""
HERE = os.path.dirname(os.path.abspath(__file__))
def km(a, b, c, d): return math.hypot((b - d) * 111.32 * math.cos(math.radians((a + c) / 2)), (a - c) * 110.57)
def slug(x): return f"{x['year']}-{x['month']:02d}-" + re.sub(r"[^a-z0-9]+", "-", x["place"].lower()).strip("-")
def sst(lat, lon, day):
    u = "https://marine-api.open-meteo.com/v1/marine?" + urllib.parse.urlencode({"latitude": lat, "longitude": lon, "daily": "sea_surface_temperature_mean",
        "start_date": day, "end_date": day, "timezone": "GMT", "cell_selection": "sea"})
    v = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=rainwatch19.UA), timeout=40).read())["daily"]["sea_surface_temperature_mean"][0]
    return round(float(v), 1) if v is not None and 5 < float(v) < 35 else None
def rain(lat, lon, day):
    n, (pt, river) = min(rainwatch19.B.items(), key=lambda kv: km(lat, lon, *kv[1][0]))
    if km(lat, lon, *pt) > 40: return None
    G = json.load(open(os.path.join(HERE, "rain_gauges.json"), encoding="utf-8"))[n]; d1 = dt.date.fromisoformat(day); tot = []
    for s in G["gauges"]:
        v = rainwatch19.q(request="getTimeseriesValues", ts_id=s["ts"], **{"from": (d1 - dt.timedelta(8)).isoformat(), "to": (d1 + dt.timedelta(1)).isoformat()}, returnfields="Timestamp,Value")
        d = {t[:10]: float(x) for t, x in (v[0]["data"] if isinstance(v, list) else v["data"]) if x is not None}
        want = [(d1 - dt.timedelta(k)).isoformat() for k in range(7)]
        if sum(1 for k in want if k in d) >= 6 and all(k in d for k in want[:3]): tot.append((sum(d.get(k, 0.0) for k in want), sum(d[k] for k in want[:3])))
    return dict(mm=round(sum(t[0] for t in tot) / len(tot)), mm3=round(sum(t[1] for t in tot) / len(tot)), river=river, gauges=len(tot)) if tot else None
def river(lat, lon):
    if not (mouths and os.path.exists(mouths)) or lon < 145: return None
    best = min(((km(lat, lon, float(r["lat"]), float(r["lon"])), r["name"]) for r in csv.DictReader(open(mouths, encoding="utf-8"))), default=None)
    return dict(km=round(best[0], 1), name=best[1]) if best and best[0] <= 100 else None

S = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}; n0 = len(S)
for x in json.load(open(xf, encoding="utf-8")):
    k = slug(x)
    if k in S or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(x.get("date", ""))): continue
    c = dict(date=x["date"], year=x["year"], month=x["month"], state=x["state"], species=x.get("species", ""), fatal=bool(x.get("fatal")), unprovoked=bool(x.get("unprovoked")))
    for name, f in (("sst", lambda: sst(x["lat"], x["lon"], x["date"])), ("rain_week", lambda: rain(x["lat"], x["lon"], x["date"])), ("river", lambda: river(x["lat"], x["lon"]))):
        try:
            v = f()
            if v is not None: c[name] = v
        except Exception as e: print(k, name, "not available:", repr(e)[:90], flush=True)
    if "sst" not in c and "rain_week" not in c and (dt.date.today() - dt.date.fromisoformat(x["date"])).days < 5: continue   # try again on the next build
    S[k] = c; print("saved", k, {a: c.get(a) for a in ("sst", "rain_week", "river")}, flush=True)
if len(S) != n0: json.dump(S, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
print("conditions:", len(S), "incidents saved,", len(S) - n0, "new")

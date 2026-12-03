"""Rain watch: rain over the last week in the river catchment behind each reference beach, from the Bureau of Meteorology's
Water Data Online gauges (daily totals to 9 am). Read by the /season page from data/rain-watch.json.
  python3 -I rainwatch19.py setup rain_gauges.json      once: find the gauges inside each catchment (needs geopandas; HydroBASINS level 8)
  python3 -I rainwatch19.py rain_gauges.json out.json   daily: this week's rain from those gauges
A gauge counts only if it reported in the last three days. Saves nothing unless at least five beaches return rain,
so a Bureau outage is never shown as a dry week."""
import datetime as dt, io, json, sys, time, urllib.parse, urllib.request, zipfile
from collections import defaultdict
UA = {"User-Agent": "19-degrees/1.0 (+https://19-degrees.org)"}
W = "http://www.bom.gov.au/waterdata/services?"
TS = "DMQaQc.Merged.DailyTotal.09HR"
B = {  # beach: (river point, river)
    "Gold Coast": ((-28.0, 153.33), "Nerang"), "Ballina": ((-28.86, 153.55), "Richmond"), "Coffs Harbour": ((-30.29, 153.12), "Coffs Creek"),
    "Port Macquarie": ((-31.43, 152.88), "Hastings"), "Newcastle": ((-32.88, 151.70), "Hunter"), "Sydney": ((-33.83, 151.10), "Parramatta"),
    "Wollongong": ((-34.53, 150.80), "Lake Illawarra"), "Jervis Bay": ((-34.88, 150.65), "Shoalhaven"), "Batemans Bay": ((-35.70, 150.15), "Clyde"),
    "Eden": ((-37.10, 149.86), "Towamba")}
def q(**p):
    u = W + urllib.parse.urlencode({"service": "kisters", "type": "queryServices", "format": "json", **p})
    for k in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
        except Exception as e: err = e; time.sleep(4 * (k + 1))
    raise err

def setup(out):
    import geopandas as gpd
    from shapely.geometry import Point
    from shapely.ops import unary_union
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request("https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_au_lev08_v1c.zip", headers=UA), timeout=300).read())); z.extractall("hb")
    hb = gpd.read_file([f"hb/{n}" for n in z.namelist() if n.endswith(".shp")][0])
    up = defaultdict(list)
    for x, y in zip(hb.HYBAS_ID, hb.NEXT_DOWN): up[y].append(x)
    geom = dict(zip(hb.HYBAS_ID, hb.geometry)); six = hb.sindex
    def catchment(la, lo):  # the basin at the river point and everything upstream of it
        for dx in (0, -0.02, -0.04, -0.06, -0.08, -0.1):
            p = Point(lo + dx, la); ids = [hb.HYBAS_ID.iloc[i] for i in six.query(p) if hb.geometry.iloc[i].contains(p)]
            if ids: break
        else: return None
        todo, seen = [ids[0]], set()
        while todo: x = todo.pop(); seen.add(x); todo += [u for u in up[x] if u not in seen]
        return unary_union([geom[i] for i in seen])
    stl = q(request="getStationList", parametertype_name="Rainfall", returnfields="station_no,station_name,station_latitude,station_longitude", bBox="149.5,-37.5,153.7,-27.8")
    cand = [dict(zip(stl[0], r)) for r in stl[1:]]; res = {}
    for n, (rp, river) in B.items():
        poly = catchment(*rp); area = round(gpd.GeoSeries([poly], crs=4326).to_crs(3577).area.iloc[0] / 1e6)
        inside = [s for s in cand if poly.buffer(0.02).contains(Point(float(s["station_longitude"]), float(s["station_latitude"])))]
        gauges = []
        for s in inside[:60]:
            try:
                ts = q(request="getTimeseriesList", station_no=s["station_no"], parametertype_name="Rainfall", returnfields="ts_id,ts_name")
                t = next((r for r in ts[1:] if r[1] == TS), None)
                if t: gauges.append({"no": s["station_no"], "name": s["station_name"], "ts": t[0]})
            except Exception as e: print(n, s["station_name"], "error", repr(e)[:80], flush=True)
        res[n] = {"river": river, "area_km2": area, "in_catchment": len(inside), "gauges": gauges}; print(n, river, area, "km2,", len(gauges), "gauges", flush=True)
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)

def daily(gfile, out):
    G = json.load(open(gfile, encoding="utf-8")); today = dt.date.today()
    a0, b0 = (today - dt.timedelta(12)).isoformat(), (today + dt.timedelta(1)).isoformat(); res = {}
    for n, g in G.items():
        days, used = defaultdict(list), 0
        for s in g["gauges"]:
            try:
                v = q(request="getTimeseriesValues", ts_id=s["ts"], **{"from": a0, "to": b0}, returnfields="Timestamp,Value")
                d = {t[:10]: float(x) for t, x in (v[0]["data"] if isinstance(v, list) else v["data"]) if x is not None}
                if d and max(d) >= (today - dt.timedelta(3)).isoformat():
                    used += 1
                    for k, x in d.items(): days[k].append(x)
            except Exception as e: print(n, s["name"], "error", repr(e)[:80], flush=True)
        r = {k: g[k] for k in ("river", "area_km2", "in_catchment", "events_per_year_2000_25", "hist_stations") if k in g}; r["current"] = used
        ks = sorted(k for k, v in days.items() if len(v) >= max(1, used // 2))
        if ks:
            L = dt.date.fromisoformat(ks[-1]); m = lambda k: round(sum(days[k]) / len(days[k]), 1) if k in days else 0.0
            last8 = [m((L - dt.timedelta(k)).isoformat()) for k in range(7, -1, -1)]
            r.update(latest=ks[-1], last8=last8, week_total=round(sum(last8[1:]), 1))
        res[n] = r; print(n, json.dumps({k: r.get(k) for k in ("current", "latest", "week_total")}), flush=True)
    ok = sum(1 for r in res.values() if "last8" in r)
    if ok < 5: sys.exit(f"Only {ok} beaches returned rain: not saving")
    json.dump({"made": today.isoformat(), "beaches": res}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    setup(sys.argv[2]) if sys.argv[1] == "setup" else daily(sys.argv[1], sys.argv[2])

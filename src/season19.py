"""Season calendar: how many days a year the sea off each reference beach is 19°C or warmer, then (1982-92) and now
(the last ten seasons), from NOAA OISST v2.1 daily sea surface temperature (0.25° cell nearest each beach, via NOAA CoastWatch).
Seasons run July to June. Shown on the /season page from src/season.json; refreshed monthly.
Usage: python3 -I season19.py <cache folder> <season.json>   (needs xarray, netCDF4, scipy)"""
import concurrent.futures as cf, datetime as dt, glob, json, math, os, sys, time, urllib.request
import numpy as np, xarray as xr
from scipy import stats
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(D, exist_ok=True); NOW = dt.date.today().year
U = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ncdcOisst21Agg.nc?sst[({a}):1:({b})][(0.0)][(-37.125):1:(-27.875)][(150.0):1:(153.75)]"
def one(y):
    fn = f"{D}/{y}.nc"
    if y < NOW - 1 and os.path.exists(fn) and os.path.getsize(fn) > 100000: return y, "have"   # finished years don't change
    for k in range(6):
        try: open(fn, "wb").write(urllib.request.urlopen(U.format(a=f"{y}-01-01", b=f"{y}-12-31" if y < NOW else "last"), timeout=600).read()); return y, "ok"
        except Exception as e: err = str(e); time.sleep(20 * (k + 1))
    return y, "failed " + err
with cf.ThreadPoolExecutor(3) as ex:
    got = list(ex.map(one, range(1982, NOW + 1)))
bad = [g for g in got if g[1].startswith("failed")]
if bad: sys.exit(f"could not fetch {len(bad)} years, e.g. {bad[0]}: not saving")
B = {"Gold Coast": (-28.0, 153.55), "Ballina": (-28.87, 153.7), "Coffs Harbour": (-30.3, 153.3), "Port Macquarie": (-31.45, 153.05), "Newcastle": (-32.95, 151.9),
     "Sydney": (-33.9, 151.35), "Wollongong": (-34.45, 151.0), "Jervis Bay": (-35.1, 150.85), "Batemans Bay": (-35.75, 150.35), "Eden": (-37.05, 150.05)}
ds = xr.concat([xr.open_dataset(f).sst.isel(zlev=0).load() for f in sorted(glob.glob(f"{D}/*.nc"))], "time")
la, lo = ds.latitude.values, ds.longitude.values; v0 = ds.isel(time=-1).values; res = {}
for n, (a, b) in B.items():
    best = min((math.hypot(la[i] - a, (lo[j] - b) * math.cos(math.radians(a))), i, j) for i in range(len(la)) for j in range(len(lo)) if not np.isnan(v0[i, j]))
    s = ds.isel(latitude=best[1], longitude=best[2]); d = {str(t)[:10]: float(x) for t, x in zip(s.time.values, s.values) if not np.isnan(x)}
    def season(y):
        a0 = dt.date(y, 7, 1); return np.array([d.get((a0 + dt.timedelta(k)).isoformat(), np.nan) for k in range((dt.date(y + 1, 7, 1) - a0).days)])
    yrs = [y for y in range(1982, NOW) if np.isnan(season(y)).sum() <= 15]   # full seasons only (a few missing days allowed)
    cnt = {y: int(round(np.nanmean(season(y)[~np.isnan(season(y))] >= 19) * len(season(y)))) for y in yrs}
    def clim(ys):
        m = np.nanmean(np.array([season(y)[:365] for y in ys]), 0); p = np.concatenate([m[-7:], m, m[:7]]); sm = np.convolve(p, np.ones(15) / 15, "valid"); on = np.where(sm >= 19)[0]
        f = lambda k: (dt.date(2001, 7, 1) + dt.timedelta(int(k))).strftime("%-d %b")
        o = {"days": int(len(on)), "yrs": f"{ys[0]}–{str(ys[-1] + 1)[2:]}"}
        if len(on) == 365: o["all_year"] = True
        elif len(on):  # the longest warm run, which may wrap past 1 July
            w = np.concatenate([sm >= 19, sm >= 19]); run = (0, 0); k = 0
            while k < 730:
                if w[k]:
                    j = k
                    while j < 730 and w[j] and j - k < 365: j += 1
                    if j - k > run[1]: run = (k, j - k)
                    k = j
                else: k += 1
            o.update(start=f(run[0] % 365), end=f((run[0] + run[1] - 1) % 365))
        return o
    lr = stats.linregress(yrs, [cnt[y] for y in yrs])
    res[n] = {"then": clim([y for y in yrs if y <= 1991]), "now": clim(yrs[-10:]), "per_decade": round(lr.slope * 10, 1), "p": round(lr.pvalue, 4), "data_to": max(d)}
    print(n, json.dumps(res[n]), flush=True)
if len(res) != len(B): sys.exit("missing beaches: not saving")
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)

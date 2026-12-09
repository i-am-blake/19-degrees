"""Claims C30 (white shark nurseries), C31 (seal colonies) and the NSW SMART drumline first look on C1 and C16.
Usage: python3 -I newdata19.py <oisst_california_santa_barbara.csv> <california incidents .xlsx> [newdata.json]
C30  Logan et al. (2024) daily presence of 27 young white sharks tagged off southern California, 2010-2023 (Dryad,
     doi:10.5061/dryad.stqjq2cbz, CC0; kept in src/ as logan_jws_presence.csv.gz). For each shark and season (June to May)
     tracked from 1 August to 31 March: the last day detected at a southern California nursery and the share of
     November-February days detected there, against the July-December sea temperature anomaly off Santa Barbara
     (NOAA OISST, against 1991-2020). Spearman correlation. Exploratory.
C31  California shark incidents (CDFW): white shark incidents within 25 km (main test) and 50 km (check) of the three
     mainland elephant seal colonies founded since 1975 (Ano Nuevo 1975, Point Reyes 1981, Piedras Blancas 1992), in the
     20 years before and after each colony formed, against incidents more than 100 km from any of them in the same
     years. Mantel-Haenszel odds ratio across the three colonies. Exploratory.
SMART NSW SMART drumline annual reports, 2020-21 to 2024-25 (NSW DPIRD): every bull, tiger and white shark capture with
     its month and area, read from the reports' capture lists into src/nsw_smart_captures.csv. Bull sharks as a share
     of the three, by stretch of coast."""
import collections, csv, datetime as dt, gzip, json, math, os, sys, statistics as st
import openpyxl
from scipy.stats import spearmanr
from scipy.stats import chi2
HERE = os.path.dirname(os.path.abspath(__file__))
sstf, caxl = sys.argv[1:3]
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "newdata.json")
D = {}

# ---- C30 ----
sst, clim = {}, collections.defaultdict(list)
for r in csv.DictReader(open(sstf)):
    d = dt.date.fromisoformat(r["time"][:10]); v = float(r["sst"]); sst[d] = v
    if 1991 <= d.year <= 2020: clim[(d.month, d.day)].append(v)
cl = {k: st.mean(v) for k, v in clim.items()}
NUR = {"SantaBarbara", "SantaMonicaBay", "LA_LB", "Oceanside", "Ventura", "SanDiego", "Orange"}
by = collections.defaultdict(list)
for x in csv.DictReader(gzip.open(os.path.join(HERE, "logan_jws_presence.csv.gz"), "rt")):
    d = dt.date.fromisoformat(x["Date"]); s = d.year if d.month >= 6 else d.year - 1
    by[(x["Shark"], s)].append((d, x["Dect"] == "1" and x["Region"] in NUR))
seasons = []
for (sh, s), v in by.items():
    days = [d for d, _ in v]
    if min(days) > dt.date(s, 8, 1) or max(days) < dt.date(s + 1, 3, 31): continue
    nd = [d for d, n in v if n and d <= dt.date(s + 1, 5, 31)]
    if len(nd) < 5: continue
    an = [sst[d] - cl[(d.month, d.day)] for d in (dt.date(s, 7, 1) + dt.timedelta(i) for i in range(184)) if d in sst and (d.month, d.day) in cl]
    if not an: continue
    win = [n for d, n in v if d.month in (11, 12, 1, 2)]
    seasons.append(dict(shark=sh, season=s, anom=round(st.mean(an), 2), last=(max(nd) - dt.date(s, 6, 1)).days, winter=round(sum(win) / len(win), 3)))
r1 = spearmanr([x["anom"] for x in seasons], [x["last"] for x in seasons]); r2 = spearmanr([x["anom"] for x in seasons], [x["winter"] for x in seasons])
D["c30"] = dict(n=len(seasons), sharks=len({x["shark"] for x in seasons}), all_sharks=len({k[0] for k in by}),
                y0=min(x["season"] for x in seasons), y1=max(x["season"] for x in seasons),
                last_rho=round(float(r1.statistic), 2), last_p=float(r1.pvalue), winter_rho=round(float(r2.statistic), 2), winter_p=float(r2.pvalue))

# ---- C31 ----
ws = openpyxl.load_workbook(caxl, read_only=True).active
rows = list(ws.iter_rows(values_only=True)); ix = {k: i for i, k in enumerate(rows[0])}
W = [(r[ix["Date"]].year, float(r[ix["Latitude"]]), float(r[ix["Longitude"]])) for r in rows[1:]
     if str(r[ix["Species"]]).strip() == "White" and r[ix["Latitude"]] and r[ix["Longitude"]] and hasattr(r[ix["Date"]], "year")]
COL = {"Año Nuevo": (37.108, -122.337, 1975), "Point Reyes": (37.995, -122.97, 1981), "Piedras Blancas": (35.666, -121.284, 1992)}
def km(a, b, c, d):
    p = math.pi / 180
    return 6371 * 2 * math.asin(math.sqrt(math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2))
last_inc = max(y for y, _, _ in W)
def mh(tabs):  # Mantel-Haenszel pooled odds ratio and test (no continuity correction), as in statsmodels' StratifiedTable
    num = den = sa = se = sv = 0.0
    for (a, b), (c, d) in tabs:
        n = a + b + c + d; num += a * d / n; den += b * c / n
        r1, c1 = a + b, a + c; sa += a; se += r1 * c1 / n; sv += r1 * (n - r1) * c1 * (n - c1) / (n * n * (n - 1))
    return num / den, float(chi2.sf((sa - se) ** 2 / sv, 1))
def c31(R):
    tabs, per = [], {}
    for name, (la, lo, y) in COL.items():
        y0, y1 = max(min(x[0] for x in W), y - 20), min(last_inc, y + 20); t = [[0, 0], [0, 0]]
        for yr, a, b in W:
            if not y0 <= yr <= y1: continue
            far = min(km(a, b, c[0], c[1]) for c in COL.values()) > 100
            row = 0 if km(a, b, la, lo) <= R else (1 if far else None)
            if row is not None: t[row][0 if yr < y else 1] += 1
        tabs.append(t); per[name] = dict(year=y, near_before=t[0][0], near_after=t[0][1], far_before=t[1][0], far_after=t[1][1])
    orr, p = mh([[[v + 0.5 for v in r] for r in t] for t in tabs])
    return dict(km=R, ratio=round(1 / orr, 2), p=p, colonies=per,
                near=sum(t[0][0] + t[0][1] for t in tabs))
D["c31"] = dict(main=c31(25), check=c31(50), n=len(W), last=last_inc)

# ---- SMART drumlines ----
cap = list(csv.DictReader(open(os.path.join(HERE, "nsw_smart_captures.csv"))))
band = lambda la: "north" if la > -30 else ("mid" if la > -33 else "south")
st_ = {b: collections.Counter() for b in ("north", "mid", "south")}
for x in cap:
    if x["report"].startswith("2020-21"): continue  # that year covers Ballina to Evans Head only
    st_[band(float(x["lat"]))][x["species"]] += 1
south_bull = [dict(area=x["area"], year=int(x["year"]), month=int(x["month"])) for x in cap if x["species"] == "bull" and float(x["lat"]) <= -33]
months = collections.Counter(int(x["month"]) for x in cap if x["species"] == "bull")
D["smart"] = dict(seasons=sorted({x["report"][:7] for x in cap if not x["report"].startswith("2020-21")}),
                  bands={b: dict(bull=c["bull"], target=sum(c.values()), pct=round(100 * c["bull"] / sum(c.values()), 1)) for b, c in st_.items()},
                  south_bull=sorted(south_bull, key=lambda x: (x["year"], x["month"])), bull_months=[months.get(m, 0) for m in range(1, 13)],
                  bull_total=sum(months.values()))
json.dump(D, open(out, "w"), indent=1)
print(json.dumps({k: (v if k != "c31" else {"main": {kk: v["main"][kk] for kk in ("ratio", "p", "near")}, "check": {kk: v["check"][kk] for kk in ("ratio", "p", "near")}}) for k, v in D.items()}, default=str)[:1500])

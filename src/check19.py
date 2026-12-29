"""Consistency check: do the numbers written into the page's text still match the data the page was built from?
Usage: python3 -I check19.py <19-degrees.html> [asid.csv]
The build fills the page's data block; the sentences around it are written by hand in page19.html. This script reads both
from the built page and stops (exit 1) if a sentence no longer matches the data, so a stale number can't go live.
It also checks sums and percentages written in the text ("18 of 31 (58%)") and counts (claims, early results, products).
With asid.csv it also checks the Western Australia bull shark counts in claim C7. Literature figures are not checked here."""
import collections, csv, html, json, re, sys

page = open(sys.argv[1], encoding="utf-8").read()
D = json.loads(re.search(r'id="n19-data">(.*?)</script>', page, re.S).group(1))
body = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", page, flags=re.S)
T = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))
T = T.replace(" ", " ").replace(" ", " ")
# The change log and "how to cite" record what was true on a date; skip them.
for a, b in (("What has changed Results as they come in", "Who holds the data"), ("How to cite this page", "Free to use with credit")):
    i = T.find(a); j = T.find(b, i + 1)
    if i >= 0 and j > i: T = T[:i] + T[j:]

bad, ok = [], 0
def num(s): return float(s.replace(",", ""))
def check(label, got, want):
    global ok
    if got == want: ok += 1
    else: bad.append(f"{label}: page says {got}, data says {want}")
def find(label, pat, every=False):
    m = list(re.finditer(pat, T)) if every else [re.search(pat, T)]
    m = [x for x in m if x]
    if not m: bad.append(f"{label}: sentence not found (reworded? update check19.py)"); return []
    return m

WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
sp, im, hb, rn = D["species"], D["imos"], D["heat"], D["rain"]

# Headline: bull shark bites and the 19°C line
for m in find("bull bites (hero)", r"(\d+) bull shark bites\. Not one below 19", True):
    check("bull bites (hero)", int(m[1]), sp["bull"]["n"])
for m in find("bull bites (home)", r"(\d+) bull shark bites in Australia since 1900\. Not one in a month when the sea was below 19", True):
    check("bull bites (home)", int(m[1]), sp["bull"]["n"])
for m in find("bull bites (notebook)", r"(\d+) of (\d+) bull shark bites below 19", True):
    check("bull bites below 19°C (notebook)", (int(m[1]), int(m[2])), (sp["bull"]["below"], sp["bull"]["n"]))
if sp["bull"]["below"]: bad.append("the page says no bull shark bite was below 19°C, but the data has one")

# Sydney's months at 19°C or more, now and 2050
syd = {b["name"]: b for b in D["ahead"]["east"]["beaches"]}
for m in find("Sydney months", r"Sydney's sea now stays at 19°C \(66°F\) or warmer (\w+) months a year"):
    check("Sydney months a year at 19°C", WORDS.get(m[1].lower(), m[1]), syd["Sydney"]["now"])

# Drownings vs shark deaths
r = D["ratio"]
for m in find("drowning totals", r"([\d,]+) coastal drownings (\d+) fatal shark bites"):
    check("drowning totals", (int(num(m[1])), int(m[2])), (r["drown"], r["shark"]))
for m in find("drown ratio", r"about (\d+) people drown", True):
    check("people drown per shark death", int(m[1]), round(r["drown"] / r["shark"]))

# Tagged sharks (IMOS)
for m in find("IMOS days", r"(\d+) tagged bull sharks off NSW, (\d+)–(\d+): ([\d.]+)% of ([\d,]+) detection days were in months at 19°C or warmer"):
    check("IMOS headline", (int(num(m[5])), int(m[1]), int(m[2]), int(m[3]), float(m[4])),
          (im["days"], im["sharks"], im["y0"], im["y1"], im["pct_warm"]))
for m in find("IMOS south", r"though (\d+)% of months south of Sydney were cooler"):
    check("months below 19°C south of Sydney", int(m[1]), im["south_months_below"])
c2 = im["c2"]
for m in find("C2", r"from (\d+)–(\d+) a season in \d+–\d+ to (\d+)–(\d+) a season since \d+"):
    check("C2 sharks a season", tuple(map(int, m.groups())), (c2["early_min"], c2["early_max"], c2["recent_min"], c2["recent_max"]))
for m in find("C2 stations", r"rising to (\d+) in (\d+) and falling to (\d+)–(\d+) since"):
    check("C2 listening stations", tuple(map(int, m.groups())), (c2["rec_peak"], c2["rec_peak_season"], c2["rec_last3_min"], c2["rec_last3_max"]))
c16 = im["c16"]
for m in find("C16", r"median of (\d+ \w+) in \d+–\d+ to (\d+ \w+) in (\d+)–(\d+), about ([\d.]+) days later each year \(95% CI ([\d.]+) to ([\d.]+); (\d+) shark-years from (\d+) sharks"):
    check("C16 leaving later", (m[1], m[2], int(m[3]), int(m[4]), float(m[5]), float(m[6]), float(m[7]), int(m[8]), int(m[9])),
          (c16["early"], c16["recent"], c16["recent_from"], c16["recent_to"], c16["slope"], c16["lo"], c16["hi"], c16["n"], c16["sharks"]))

# C6 rain and river mouths
b = rn["bull"]
for m in find("C6 rain", r"(\d+) of (\d+) bull shark bites \((\d+)%\) came in months among the wettest 25%.*?\(p = ([\d.]+)\)"):
    check("C6 wet months", (int(m[1]), int(m[2]), int(m[3]), float(m[4])), (b["q"], b["n"], b["q_pct"], b["q_p"]))
for m in find("C6 white", r"White shark bites, the comparison, sit close to chance in both \((\d+)% and (\d+)%\)"):
    check("C6 white shark comparison", (int(m[1]), int(m[2])), (rn["white"]["q_pct"], rn["gauge"]["white"]["q_pct"]))
mo = rn["mouths"]
for m in find("C6 mouths", r"(\d+) of (\d+) coastal bull shark bites \((\d+)%\) were within (\d+) km of a river mouth, against (\d+)% of the coastline"):
    check("C6 river mouths", tuple(map(int, m.groups())), (mo["bull"]["k"], mo["bull"]["n"], mo["bull"]["pct"], mo["km"], mo["coast_pct"]))
for m in find("C6 mouths others", r"But white \((\d+)%\) and tiger shark bites \((\d+)%\) were too"):
    check("C6 river mouths, white and tiger", (int(m[1]), int(m[2])), (mo["white"]["pct"], mo["tiger"]["pct"]))

# C19 warm spells
def p(x): return f"{x:.3f}".rstrip("0").rstrip(".") if x >= 0.01 else f"{x:.3f}"
def pvs(x): return "p < 0.001" if x < 0.001 else f"p = {x:.3f}" if x < 0.01 else f"p = {x:.2f}"
half = lambda x: int(x + 0.5)
for m in find("C19 chance", r"among the three warmest of those 21 years, which chance gives about (\d+)% of the time"):
    check("C19 chance", int(m[1]), hb["all"]["t_exp_pct"])
for m in find("C19 white", r"White shark bites came in such months (\d+)% of the time \((\d+) of (\d+), against (\d+) expected\), about ([\d.]+) times what chance gives \((p [=<] [\d.]+)\)"):
    w = hb["white"]; check("C19 white", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5], m[6]), (w["t_pct"], w["t"], w["n"], half(w["t_exp"]), f"{w['t_ratio']:.1f}", pvs(w["t_p"])))
for m in find("C19 tiger", r"Tiger shark bites came in them (\d+)% of the time \((\d+) of (\d+), against (\d+) expected\), (more than chance gives|which could still be chance) \((p [=<] [\d.]+)\)"):
    g = hb["tiger"]; check("C19 tiger", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5], m[6]),
                           (g["t_pct"], g["t"], g["n"], half(g["t_exp"]), "more than chance gives" if g["t_p"] < 0.05 else "which could still be chance", pvs(g["t_p"])))
for m in find("C19 bull", r"Bull shark bites didn't stand out \((\d+)%, (\d+) of (\d+), p = ([\d.]+)\)"):
    check("C19 bull", (int(m[1]), int(m[2]), int(m[3]), float(m[4])), (hb["bull"]["t_pct"], hb["bull"]["t"], hb["bull"]["n"], round(hb["bull"]["t_p"], 2)))

# Tiger sharks in the rain test (C6), when present
if rn.get("tiger"):
    tg = rn["tiger"]
    for m in find("C6 tiger", r"Tiger shark bites lean wetter too: (\d+) of (\d+) \((\d+)%\) came in the wettest quarter of months \(p = ([\d.]+)\), and (\d+) \((\d+)%\) in the very wettest months, where chance gives about (\d+)% \(p = ([\d.]+)\)"):
        check("C6 tiger", (int(m[1]), int(m[2]), int(m[3]), m[4], int(m[5]), int(m[6]), int(m[7]), m[8]), (tg["q"], tg["n"], tg["q_pct"], f"{tg['q_p']:.2f}", tg["t"], tg["t_pct"], tg["t_exp_pct"], f"{tg['t_p']:.3f}"))

# Claims C26 (iod19.py) and C18 (coastpop19.py), when present
if "iod" in D:
    a = D["iod"]["all"]
    for m in find("C26", r"Compared with the same calendar month in the same decade, (\d+) bites against about ([\d.]+) expected \(p = ([\d.]+)\), and (\d+) in negative months against about (\d+(?:\.\d)?)"):
        check("C26 dipole", (int(m[1]), float(m[2]), m[3], int(m[4]), float(m[5])), (a["pos"], a["pos_exp"], f"{a['p']:.2f}", a["neg"], a["neg_exp"]))
if "coastpop" in D:
    C = D["coastpop"]; d0 = next(x for x in C["decades"] if x["decade"] == C["base"]); dN = C["decades"][-1]
    for m in find("C18", r"grew ([\d.]+) times from the 1990s to the (\d+)s, while unprovoked bites per million coastal residents a year rose from ([\d.]+) to ([\d.]+) \(([\d.]+) times\), and bull shark bites from ([\d.]+) to ([\d.]+) \(([\d.]+) times\)"):
        check("C18 coastal population", (float(m[1]), int(m[2]), float(m[3]), float(m[4]), float(m[5]), float(m[6]), float(m[7]), float(m[8])),
              (C["pop_growth"], dN["decade"], d0["rate"], dN["rate"], C["rate_growth"], d0["bull_rate"], dN["bull_rate"], C["bull_growth"]))

# Claim C25 (obis19.py), when present
if "obis" in D:
    A, U = D["obis"]["groups"]["africa"], D["obis"]["groups"]["us"]
    for m in find("C25", r"Off Mozambique and South Africa, ([\d,]+) days that tagged bull sharks were detected \((\d+)–(\d+)\) all fell in months at 19°C or warmer, the coolest ([\d.]+)°C, though (\d+)% of months in the same places were below 19°C\. Off the US Gulf and Atlantic coasts, ([\d.]+)% of ([\d,]+) bull shark record-days were at 19°C or warmer \((\d+) below, the coolest ([\d.]+)°C\), against (\d+)% of months below 19°C there\. Tiger sharks range cooler: ([\d.]+)% of ([\d,]+) US record-days at 19°C or warmer, the coolest ([\d.]+)°C"):
        b, ub, ut = A["bull"], U["bull"], U["tiger"]
        check("C25 outside Australia", (int(num(m[1])), int(m[2]), int(m[3]), float(m[4]), int(m[5]), float(m[6]), int(num(m[7])), int(m[8]), float(m[9]), int(m[10]), float(m[11]), int(num(m[12])), float(m[13])),
              (b["days"], b["y0"], b["y1"], b["min"], b["cell_months_below_pct"], ub["pct_warm"], ub["days"], ub["below"], ub["min"], ub["cell_months_below_pct"], ut["pct_warm"], ut["days"], ut["min"]))
    if A["bull"]["below"]: bad.append("C25: the page says no African bull shark detection was in a month below 19°C, but the data has one")
    W = D["obis"]["groups"].get("california", {}).get("white")
    if W:
        for m in find("C25 white", r"Off California, all ([\d,]+) days that tagged white sharks were detected \((\d+)–(\d+)\) fell in months below 19°C \(median ([\d.]+)°C\)\. But the sea there is below 19°C in (\d+)% of months"):
            check("C25 white sharks off California", (int(num(m[1])), int(m[2]), int(m[3]), float(m[4]), int(m[5])), (W["days"], W["y0"], W["y1"], W["median"], W["cell_months_below_pct"]))
        if W["below"] != W["days"]: bad.append("C25: the page says every California white shark detection day was in a month below 19°C, but the data has one at 19°C or warmer")

# Water on the day, time of day and the moon, when present
if "fieldnotes" in D:
    w, t = D["fieldnotes"]["water"], D["fieldnotes"]["time"]
    for m in find("water on the day", r"All (\d+) bull shark bites with a temperature taken at the scene were at ([\d.]+)°C or warmer; (\d+) of (\d+) tiger and (\d+) of (\d+) white shark bites were below 19°C"):
        check("water on the day", (int(m[1]), float(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6])),
              (w["bull"]["n"], w["bull"]["min"], w["tiger"]["below19"], w["tiger"]["n"], w["white"]["below19"], w["white"]["n"]))
    if w["bull"]["below19"]: bad.append("water on the day: a bull shark bite below 19°C was recorded at the scene")
    for m in find("C21 time of day", r"(\d+)% of (\d+) bull shark bites with a recorded time happened at night \(8 pm to 5 am\), against (\d+)% of (\d+) white and tiger shark bites \(p = ([\d.]+)\)\. Across dawn, dusk and night together the shares are close \((\d+)% and (\d+)%, p = ([\d.]+)\)"):
        b, o = t["bull"], t["others"]
        check("C21 time of day", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5], int(m[6]), int(m[7]), m[8]),
              (b["night_pct"], b["n"], o["night_pct"], o["n"], f"{t['p_night']:.2f}", b["low_pct"], o["low_pct"], f"{t['p']:.2f}"))
if "lunar" in D:
    A, C, I = D["lunar"]["all"], D["lunar"]["california_white"], D["lunar"]["islands_bull"]
    for m in find("C24 moon", r"Of (\d+) bites with a known date in California, Réunion and New Caledonia, (\d+) \((\d+)%\) came within 3\.7 days of a full or new moon, about the half that chance gives \(p = ([\d.]+)\)\. California's white shark bites: (\d+) of (\d+) \((\d+)%\)\. The exception was bull sharks in the islands, with only (\d+) of (\d+) \((\d+)%; p = ([\d.]+)\)"):
        check("C24 moon", (int(m[1]), int(m[2]), int(m[3]), m[4], int(m[5]), int(m[6]), int(m[7]), int(m[8]), int(m[9]), int(m[10]), float(m[11])),
              (A["n"], A["near"], A["near_pct"], f"{A['p']:.2f}", C["near"], C["n"], C["near_pct"], I["near"], I["n"], I["near_pct"], I["p"]))

# C19 daily marine heatwaves (mhw19.py) and C6 Beachwatch (beach19.py), when present
# Result paragraphs from the monthly-refreshed tests: build19.py writes them from the data with results19.py, verdicts
# included. Here they are rebuilt from the page's own data block and must match the page word for word.
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import results19
for pid, (fn, need) in results19.PARAS.items():
    if not all(k in D for k in need) or not results19.ready(fn, D): continue
    m = re.search(rf'<p class="agres" id="{pid}">(.*?)</p>', page, re.S)
    if not m: bad.append(f"{pid}: paragraph not found"); continue
    check(pid, m[1] == fn(D), True)
for pat, fn, need in results19.SENTENCES:
    if not all(k in D for k in need) or (need == ("lunar",) and "hawaii_all" not in D["lunar"]): continue
    m = pat.search(page); check(fn.__name__, bool(m) and m[0] == fn(D), True)
import grades19
for a in re.finditer(r'<article class="claim" id="(c\d+)" data-status="(\w+)">.{0,240}?<span class="(cstat[^"]*)">([^<]*)</span>', page, re.S):
    try: want = grades19.grade(a[1], D)
    except (KeyError, TypeError): continue
    check(f"{a[1].upper()} grade", (a[2], a[4], a[3]), (want[0], grades19.show(want[1]), grades19.css(*want)))
import explain19
H = explain19.load_history()
for a in re.finditer(r'<section class="wts" id="wts-(c\d+)"([^>]*)>(.*?)</section>', page, re.S):
    try: body = explain19.block(a[1], D, H)
    except (KeyError, TypeError): continue
    check(f"{a[1].upper()} summary", a[3] == (f"<h5>Where this stands</h5><dl>{body}</dl>" if body else ""), True)

# Every tested claim names its evidence tier, and no grade sits above what that tier allows
import grades19 as _G
for cid in _G.TESTS:
    check(f"{cid.upper()} has an evidence tier", cid in _G.EVID, True)
    try: st, lab = _G.grade(cid, D)
    except (KeyError, TypeError): continue
    if cid in _G.EVID and min(_G.EVID[cid][0]) >= 4: check(f"{cid.upper()} grade is within its evidence tier", lab != _G.LABEL["supports"] and st not in ("supported", "strong"), True)

# Claim C23 (california19.py), when present
if "california" in D:
    ca = D["california"]; e0, e3, t = ca["eras"][0], ca["eras"][-1], ca["test"]
    for m in find("C23", r"Of (\d+) white shark incidents in California from (\d+) to (\d+), (\d+) were south of Point Conception, against (\d+) of (\d+) in (\d+)–(\d+)\. The median latitude moved from ([\d.]+)°N in (\d+)–(\d+) to ([\d.]+)°N since 2014, about (\d+) km south \(p = ([\d.]+)\)"):
        check("C23 California", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6]), int(m[7]), int(m[8]), float(m[9]), int(m[10]), int(m[11]), float(m[12]), int(m[13]), float(m[14])),
              (e3["n"], e3["era"][0], e3["era"][1], e3["south"], e0["south"], e0["n"], e0["era"][0], e0["era"][1], t["pre_lat"], t["pre"][0], t["pre"][1], t["post_lat"], abs(t["shift_km"]), t["p"]))
    if t["shift_km"] >= 0: bad.append("C23: the page says incidents moved south, but the data now shows a northward shift")

# Claim C7 (leeuwin19.py), when present
if "leeuwin" in D:
    lw = D["leeuwin"]
    for m in find("C7 current", r"Western Australia has (\d+) recorded unprovoked bull shark bites since 1900, (\d+) of them since 2020\..*?to (\w+) (\d{4})\)\. (\d+) of the (\d+) recent bites can be checked.*?(\d+) of the (\d+) came in stronger-than-usual months, which could still be chance \(p = ([\d.]+)\)"):
        mon = ["January","February","March","April","May","June","July","August","September","October","November","December"]
        check("C7 warm current", (int(m[1]), int(m[2]), f"{m[4]}-{mon.index(m[3]) + 1:02d}", int(m[5]), int(m[6]), int(m[7]), int(m[8]), float(m[9])),
              (lw["n"], lw["since2020"], lw["last"], lw["checked"], lw["since2020"], lw["strong"], lw["checked"], lw["p"]))

# Réunion and New Caledonia (islands19.py), when present
if "islands" in D:
    I = D["islands"]; c6 = I["c6"]; R, N = I["islands"]["Reunion"], I["islands"]["New Caledonia"]
    for m in find("islands C6", r"(\d+) of (\d+) bull shark bites \((\d+)%\) came after 50 mm or more of rain over 3 days, against (\d+) of (\d+) bites by other identified sharks \((\d+)%; p = ([\d.]+)\)\. The water was turbid at (\d+)% of bull shark bites and (\d+)% of the others \(p = ([\d.]+)\)"):
        b, o = c6["bull"], c6["other"]
        check("islands C6", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6]), m[7], int(m[8]), int(m[9]), m[10]),
              (b["wet"], b["rain_n"], b["wet_pct"], o["wet"], o["rain_n"], o["wet_pct"], f"{c6['p_wet']:.2f}", b["turbid_pct"], o["turbid_pct"], f"{c6['p_turbid']:.2f}"))
    for m in find("islands C22", r"coldest month since 1980 averaged ([\d.]+)°C off Réunion and ([\d.]+)°C off New Caledonia, so all (\d+) bull shark bites there came in water above 19°C \(coolest bite month ([\d.]+)°C\)"):
        bs = [R["species"]["bull"], N["species"]["bull"]]
        check("islands C22", (float(m[1]), float(m[2]), int(m[3]), float(m[4])), (R["sea_min"], N["sea_min"], sum(x["n"] for x in bs), min(x["min"] for x in bs)))
    if R["months_below19"] or N["months_below19"]: bad.append("islands: the page says the sea there never falls to 19°C, but the data has months below")

# Western Australia's bull shark jump (chart data) and population
w = D["wa_spike"]
if not w["post"] > w["pre"]: bad.append(f"WA: page says more bull shark bites since 2020 than in the 120 years before, data has {w['post']} vs {w['pre']}")
for m in find("WA story angle counts", r"More bull shark bites since 2020 \(\s*(\d+)\s*\) than in the previous 120 years combined \(\s*(\d+)\s*\)"):
    check("WA story angle counts", (int(m[1]), int(m[2])), (w["post"], w["pre"]))
pm = D["pop_mid"]
if not pm[max(pm, key=int)] / pm["1900"] > 6: bad.append("population: page says more than sixfold since 1900")

# Home: "What we know so far" is built from the data files
if all(k in D for k in results19.WK_NEED) and results19.ready(results19.what_we_know, D):
    check("Home: what we know so far", results19.what_we_know(D) in page, True)
# Safety, "Start with where you swim": each other coast's species counts add up to its list
if D.get("hawaii", {}).get("counts"): check("where you swim: Hawaii adds up", sum(D["hawaii"]["counts"].values()), D["hawaii"]["n"])
for _k, _v in D.get("islands", {}).get("islands", {}).items():
    if _v.get("counts"): check(f"where you swim: {_k} adds up", sum(_v["counts"].values()), _v["n"])
# Claims: results first, then the claims waiting for data
_r, _n = page.find('id="h-results"'), page.find('id="h-next"')
check("claims split into results and next to test", 0 < _r < _n, True)
for _a in re.finditer(r'<article class="claim" id="(c\d+)" data-status="(\w+)">', page):
    check(f"{_a[1].upper()} sits in the right list", (_a[2] in ("open", "nt")) == (_a.start() > _n), True)

# Counts
cards = page.count('class="claim"')
early = sum(page.count(f'data-status="{s}"') for s in ("early", "ruled", "supported", "strong"))
for lab, pat, want in (("claims", r"Testable claims (\d+)", cards),
                       ("open claims", r"Pick one of the (\d+) open claims", len(re.findall(r'<article class="claim" id="c\d+" data-status="(?:open|nt)"', page))),
                       ("claims tested", r"Tested so far (\d+)", early)):
    for m in find(lab, pat, True): check(f"number of {lab} ('{m[0]}')", int(m[1]), want)
# The same count written out in words ("Forty-three claims")
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
def words(w):
    t, _, o = w.lower().partition("-")
    return _TENS[t] + (_ONES.index(o) if o else 0) if t in _TENS else _ONES.index(t) if t in _ONES else None
for m in re.finditer(r"\b([A-Za-z]+(?:-[a-z]+)?) (?:specific |testable )?claims\b", T):
    n = words(m[1])
    if n is not None and n > 9: check(f"number of claims in words ('{m[0]}')", n, cards)
# Every claim card names the decision it informs
for c in re.finditer(r'<article class="claim" id="(c\d+)"([\s\S]*?)</article>', page):
    check(f"{c[1].upper()} has a 'Decision it informs' line", bool(re.search(r"<dt( class=\"dec\")?>Decision it informs</dt>", c[2])), True)
    check(f"{c[1].upper()} shows its question on the card face", ('class="cfor"' in c[2]) == ('<dt class="dec">' in c[2]), True)
    check(f"{c[1].upper()} has a 'Measured per' line", "<dt>Measured per</dt>" in c[2], True)
i = page.find('id="h-products"'); seg = page[i:page.find("</section>", i)]
prods = seg.count('<td class="psrc">')
for pat in (r"Products checked (\d+)", r"See all (\d+) products", r"(\d+) products checked,"):
    for m in find("products", pat, True): check(f"number of products ('{m[0]}')", int(m[1]), prods)

# Sums written in the text
for m in find("Queensland catch", r"caught ([\d,]+) bull sharks since \d+, ([\d,]+) on drumlines,? (?:and )?([\d,]+) in nets(?: and ([\d,]+) by other gear)?"):
    check("Queensland bull shark catch (total = parts)", int(num(m[1])), sum(int(num(x)) for x in m.groups()[1:] if x))
for m in find("Queensland bites", r"Of the (\d+) bull shark bites in Queensland since.*?, (\d+) was within.*?, (\d+) at beaches with drumlines only, and (\d+) away"):
    check("Queensland bull shark bites (total = parts)", int(m[1]), int(m[2]) + int(m[3]) + int(m[4]))
for m in find("NSW nets", r"Only (\d+) were target sharks \((\d+) white, (\d+) tiger, (\d+) bull\)"):
    check("NSW net target sharks (total = parts)", int(m[1]), int(m[2]) + int(m[3]) + int(m[4]))
# "x of y (z%)" anywhere: z should be x/y rounded
for m in re.finditer(r"\b(\d[\d,]*) of (?:the )?(\d[\d,]*)\b[^()%.;]{0,90}?\((\d+(?:\.\d)?)%", T):
    x, y, z = num(m[1]), num(m[2]), float(m[3])
    if y and abs(100 * x / y - z) > 0.51: bad.append(f"percentage: '{m[0]}' — {m[1]} of {m[2]} is {100 * x / y:.1f}%")
    else: ok += 1

# C7 needs the bite database
if len(sys.argv) > 2:
    wa = [int(x["Incident.year"]) for x in csv.DictReader(open(sys.argv[2], encoding="utf-8"))
          if x["State"].strip() == "WA" and "bull" in x["Shark.common.name"].lower()
          and x["Provoked/unprovoked"].strip() == "unprovoked" and x["Incident.year"].isdigit()]
    # Safety, "Start with where you swim": every bite since 1900 with a place is in exactly one region, and each species adds up
    _sp = {"white shark": "white", "tiger shark": "tiger", "bull shark": "bull"}
    _all = collections.Counter()
    for x in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
        try: y = int(float(x["Incident.year"])); float(x["Latitude"]); float(x["Longitude"])
        except ValueError: continue
        if y >= 1900: _all[_sp.get((x["Shark.common.name"] or "").strip().lower(), "other")] += 1
    if D.get("region_species"):
        for _k in ("bull", "tiger", "white", "other"):
            check(f"where you swim: {_k} bites across regions", sum(r[1][_k] for r in D["region_species"]), _all[_k])
    for m in find("C7", r"Western Australia has (\d+) recorded (?:unprovoked )?bull shark bites since 1900, (\d+) of them since 2020"):
        check("C7 WA unprovoked bull shark bites", (int(m[1]), int(m[2])), (len(wa), sum(1 for y in wa if y >= 2020)))

# Every entry in "What has changed" is a date and one paragraph, so the text can't spill into the date column
_cl = re.search(r'<ol class="chlog">(.*?)</ol>', page, re.S)
if _cl:
    for _i, _li in enumerate(re.findall(r'<li>(.*?)</li>', _cl[1], re.S)):
        check(f"change log entry {_i + 1} is one paragraph", bool(re.fullmatch(r'<time>[^<]*</time><p>(?:(?!</p>).)*</p>', _li, re.S)), True)

# C48: sharks before a storm (first look)
if "storm" in D:
    _st = D["storm"]; _g = _st["catch"]["groups"]; _tg = _st["tags"]
    for m in find("C48 catches", r"caught ([\d,]+) sharks from .{0,160}? lowest (\d+)% for the place and season \((\d+) events at (\d+) areas\), catches ran at (\d\.\d\d) times"):
        check("C48 catches", (int(m.group(1).replace(",", "")), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)),
              (_st["catch"]["sharks"], _st["pct"], _g["all"]["events"], len(_st["catch"]["areas"]), f'{_g["all"]["before"]["ratio"]:.2f}'))
    for m in find("C48 tags", r"bull sharks (\d\.\d\d) \((\d\.\d\d) to (\d\.\d\d); (\d+) sharks, (\d+) events\); tiger sharks (\d\.\d\d) \((\d\.\d\d) to (\d\.\d\d); (\d+) sharks, (\d+) events\)"):
        _f = lambda x: (f'{x["before"]["ratio"]:.2f}', f'{x["before"]["lo"]:.2f}', f'{x["before"]["hi"]:.2f}', str(x["sharks"]), str(x["events"]))
        check("C48 tags", m.groups(), _f(_tg["bull"]) + _f(_tg["tiger"]))
    for m in find("C48 species", r"(\d+) species had enough tagged sharks to test \(([\d,]+) sharks in all\)"):
        check("C48 species", (int(m.group(1)), int(m.group(2).replace(",", ""))), (len(_tg), sum(x["sharks"] for x in _tg.values())))
    if (_st.get("cyclones") or {}).get("tags_all"):
        _ta = _st["cyclones"]["tags_all"]
        for m in find("C48 cyclones", r"within (\d+) km of a listening area \((\d+) cases, each one species at one area\), tagged sharks of all species were heard at (\d\.\d\d) times"):
            check("C48 cyclones", (int(m.group(1)), int(m.group(2)), m.group(3)), (_st["cyclones"]["km"], _ta["events"], f'{_ta["before"]["ratio"]:.2f}'))
# Studies: the panel lists every member with its grade, and every member card names its study
import results19 as _R19
for _sid, _s in _R19.STUDIES.items():
    _pm = re.search(rf'<article class="study" id="study-{_sid}">(.*?)</article>', page, re.S)
    check(f"study {_sid}: panel on the page", bool(_pm), True)
    for _cid, _ in _s["claims"]:
        _cm = re.search(rf'<article class="claim" id="{_cid}"[\s\S]*?</article>', page)
        check(f"study {_sid}: {_cid} is listed in the panel with its grade", bool(_pm and re.search(rf'href="#{_cid}">.*?class="cstat', _pm.group(1), re.S)), True)
        check(f"study {_sid}: {_cid} names its study", bool(_cm and f'href="#study-{_sid}"' in _cm.group(0) and "<b>Study:</b>" in _cm.group(0)), True)
# C50: sharks per drone flight (first look). Rates are recomputed from drones.json as it sits in the page data.
if "drones" in D:
    _dp = {p["key"]: p for p in D["drones"]["periods"]}; _per = lambda p: f'{p["sharks"] / p["flights"] * 1000:.0f}'
    for m in find("C50 per flight", r"saw about (\d+) sharks per 1,000 flights in research flights at 42 beaches from 2017 to 2021, (\d+) in 2023–24, (\d+) in 2024–25, (\d+) in 2025–26 and (\d+) in July and August 2026"):
        check("C50 per flight", m.groups(), tuple(_per(_dp[k]) for k in ("2017-21", "2023-24", "2024-25", "2025-26", "2026-07-08")))
    for m in find("C50 step", r"flights rose from about ([\d,]+) to about ([\d,]+) while sharks seen rose from ([\d,]+) to ([\d,]+)"):
        check("C50 step", tuple(int(x.replace(",", "")) for x in m.groups()), (_dp["2023-24"]["flights"], _dp["2024-25"]["flights"], _dp["2023-24"]["sharks"], _dp["2024-25"]["sharks"]))
    _s = D["drones"]["summer_2024_25"]; _h = lambda sh, hr: f"{sh / hr * 1000:.0f}"
    for m in find("C50 per hour", r"about (\d+) in 2017–2021, (\d+) in 2023–24, (\d+) in the summer of 2024–25 and (\d+) in July and August 2026"):
        check("C50 per hour", m.groups(), (_h(_dp["2017-21"]["sharks"], _dp["2017-21"]["flights"] * _dp["2017-21"]["mins_per_flight"] / 60), _h(_dp["2023-24"]["sharks"], _dp["2023-24"]["hours"]),
                                           _h(_s["sharks"], _s["hours"]), _h(_dp["2026-07-08"]["sharks"], _dp["2026-07-08"]["hours"])))
    for m in find("C50 summer species", r"Of (\d+) sharks seen in the summer of 2024–25, (\d+) were not identified to species"):
        check("C50 summer species", (int(m.group(1)), int(m.group(2)), _s["bull"] + _s["white"] + _s["unknown"]), (_s["sharks"], _s["unknown"], _s["sharks"]))
    for m in find("C50 research flights on the card", r"(\d+) sharks in ([\d,]+) flights, most of them whaler sharks"):
        check("C50 research flights on the card", (int(m.group(1)), int(m.group(2).replace(",", ""))), (_dp["2017-21"]["sharks"], _dp["2017-21"]["flights"]))
# No sentence is said twice inside one claim card (the same point in the result and in "Where this stands", or a pasted-twice line)
for _m in re.finditer(r'<article class="claim" id="(c\d+)"[^>]*>(.*?)</article>', page, re.S):
    _txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<svg.*?</svg>", " ", _m[2], flags=re.S))))
    _ss = [re.sub(r"[^a-z0-9 ]", "", x.lower()).strip() for x in re.split(r"(?<=[.?!])\s+(?=[A-Z0-9“\"'(])", _txt) if len(x) >= 60 and not x.startswith("If there were no real effect")]
    _dup = [k for k, n in collections.Counter(_ss).items() if n > 1]
    check(f"{_m[1].upper()}: a sentence appears twice in the card ('{_dup[0][:70]}…')" if _dup else f"{_m[1].upper()}: no sentence repeated in the card", bool(_dup), False)

# C51: the Indian Ocean Dipole and tiger shark bites (first look). The bite count is recounted from the database.
_t = D.get("iod", {}).get("tiger_aus")
if _t and len(sys.argv) > 2:
    _n51 = 0
    for x in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
        if x["Provoked/unprovoked"].strip() != "unprovoked" or not x["Incident.month"].strip() or not x["Incident.year"].isdigit(): continue
        _n51 += ("1950-01" <= f'{int(x["Incident.year"])}-{int(x["Incident.month"]):02d}' <= D["iod"]["last"] and "tiger" in x["Shark.common.name"].lower())
    _q = lambda q: "p < 0.001" if q < 0.001 else f"p = {q:.3f}" if q < 0.01 else f"p = {q:.2f}"
    _v = lambda x: (x["pos"], x["n"], x["pos_exp"], _q(x["p"]))
    _g = lambda m, i: (int(m.group(i)), int(m.group(i + 1)), float(m.group(i + 2)), m.group(i + 3))
    _vs = r"(\d+) of (\d+) against about ([\d.]+) expected \((p [=<] [\d.]+)\)"
    for m in find("C51 all bites", r"Of (\d+) unprovoked tiger shark bites around Australia since (\d{4}), (\d+) of them off Queensland, (\d+) came in months when the Indian Ocean Dipole was positive \(index \+0\.4 or above\), against about ([\d.]+) expected from the same calendar months in the same decade \((p [=<] [\d.]+)\)"):
        check("C51 all bites", (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), float(m.group(5)), m.group(6)), (_n51, _t["first"], _t["qld"], _t["all"]["pos"], _t["all"]["pos_exp"], _q(_t["all"]["p"])))
    for m in find("C51 before and since", r"first seen in bites before (\d{4}): " + _vs + r"\. It showed again from \d{4} on, years that played no part in finding it: " + _vs):
        check("C51 before and since", (int(m.group(1)),) + _g(m, 2) + _g(m, 6), (_t["split"],) + _v(_t["found"]) + _v(_t["held"]))
    for m in find("C51 counted once", r"Counting each state and month once, it is " + _vs + r"; before \d{4}, " + _vs + r"; since, " + _vs):
        check("C51 counted once", _g(m, 1) + _g(m, 5) + _g(m, 9), _v(_t["months"]["all"]) + _v(_t["months"]["found"]) + _v(_t["months"]["held"]))
    check("C51 periods add up", (_t["found"]["n"] + _t["held"]["n"], _t["months"]["found"]["n"] + _t["months"]["held"]["n"]), (_t["all"]["n"], _t["months"]["all"]["n"]))
    _up = _t["all"]["p"] < .05 and _t["all"]["ratio"] > 1; _solid = _t["months"]["all"]["p"] < .05 and _t["months"]["all"]["ratio"] > 1
    find("C51 headline matches the numbers", r"First look: more bites in positive-dipole months, counted either way\." if _up and _solid else
         r"First look: more bites in positive-dipole months, but a few single events carry it\." if _up else r"First look: no clear link\. Of \d+ unprovoked tiger shark")

# C49: El Niño and NSW white shark bites (first look). The bite count is recounted from the database; the rest is held to the page data.
_w = D.get("enso", {}).get("white_nsw")
if _w:
    _e = D["enso"]; _n49 = 0
    for x in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
        try: _k = f'{int(float(x["Incident.year"]))}-{int(float(x["Incident.month"])):02d}'
        except ValueError: continue
        _n49 += (_e["first"] <= _k <= _e["last"] and x["State"].strip().upper() == "NSW" and x["Provoked/unprovoked"].strip().lower() == "unprovoked"
                 and (x["Shark.common.name"] or "").strip().lower() == "white shark")
    _p = lambda q: "p < 0.001" if q < 0.001 else f"p = {q:.3f}" if q < 0.01 else f"p = {q:.2f}"
    for m in find("C49 El Niño months", r"Of (\d+) unprovoked white shark bites off New South Wales since (\d{4}), (\d+) came in El Niño months \(index \+0\.5 or above\), against about ([\d.]+) expected from the same calendar months in the same decade \((p [=<] [\d.]+)\)"):
        check("C49 El Niño months", (int(m.group(1)), m.group(2), int(m.group(3)), float(m.group(4)), m.group(5)), (_n49, _e["first"][:4], _w["nino"]["obs"], _w["nino"]["exp"], _p(_w["nino"]["p"])))
    for m in find("C49 strong months", r"In strong El Niño months \(\+1\.5 or above\) it was (\d+) against about ([\d.]+) expected \((p [=<] [\d.]+)\)"):
        check("C49 strong months", (int(m.group(1)), float(m.group(2)), m.group(3)), (_w["strong"]["obs"], _w["strong"]["exp"], _p(_w["strong"]["p"])))
    for m in find("C49 without 2015-16", r"But (\d+) of the (\d+) bites came in 2015 and 2016, (\d+) of them on the North Coast.{0,80}? With those two years left out, El Niño months have (\d+) against about ([\d.]+) expected \((p [=<] [\d.]+)\) and strong months (\d+) against about ([\d.]+) expected \((p [=<] [\d.]+)\)"):
        _r = _w["rest"]
        check("C49 without 2015-16", (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), float(m.group(5)), m.group(6), int(m.group(7)), float(m.group(8)), m.group(9)),
              (_w["run"]["n"], _n49, _w["run"]["north"], _r["nino"]["obs"], _r["nino"]["exp"], _p(_r["nino"]["p"]), _r["strong"]["obs"], _r["strong"]["exp"], _p(_r["strong"]["p"])))
        check("C49 years add up", _w["run"]["n"] + _r["n"], _n49)
    _up = _w["nino"]["p"] < .05 and _w["nino"]["ratio"] > 1; _holds = _w["rest"]["nino"]["p"] < .05 and _w["rest"]["nino"]["ratio"] > 1
    find("C49 headline matches the numbers", r"First look: more bites in El Niño months, with or without 2015 and 2016\." if _up and _holds else r"First look: more bites in El Niño months, but one run of bites carries it\." if _up else r"First look: no clear link\. Of \d+ unprovoked white shark")
print(f"check19: {ok} checks passed, {len(bad)} problems")
for x in bad: print("  -", x)
sys.exit(1 if bad else 0)

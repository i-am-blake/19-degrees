"""Writes the result sentences that come from the monthly-refreshed tests, from the data, at build time.
build19.py calls fill(html, D) after loading the results, so a new OBIS download or a new Hawaii incident updates the page
text instead of blocking the weekly publish. check19.py then checks the same sentences against the data as before.
Each paragraph is replaced whole (by its id); two Hawaii sentences inside older paragraphs are replaced in place."""
import re
import grades19 as G
import explain19 as X

def pf(p):
    return "p &lt; 0.001" if p < 0.001 else f"p = {p:.3f}" if p < 0.01 else f"p = {p:.2f}"

A = lambda url, text: f'<a href="{url}" target="_blank" rel="noopener">{text}</a>'
QLD = A("https://www.data.qld.gov.au/dataset/fisheries-queensland-s-shark-control-program-information-and-data", "Queensland Shark Control Program")
WDO = A("https://www.bom.gov.au/waterdata/", "Water Data Online")
HDL = A("https://dlnr.hawaii.gov/sharks/shark-incidents/incidents/", "Hawaii DLNR")
MON = "January February March April May June July August September October November December".split()

sig = lambda x, k="p": x[k] is not None and x[k] < 0.05

def mhwC19(D):
    M = D["mhw"]; c, h, ht, ib, it, a = M["california_white"], M["hawaii_all"], M["hawaii_tiger"], M["islands_bull"], M["islands_tiger"], M["all"]
    up = lambda x: x["pct"] > x["expected_pct"]
    def d(x):
        if sig(x): return "are more common during heatwaves" if up(x) else "are less common during heatwaves"
        return "lean that way" if up(x) else "lean the other way" if x["pct"] < x["expected_pct"] else "show no difference"
    link = A("https://www.ncei.noaa.gov/products/optimum-interpolation-sst", "marine heatwaves")
    lead = {"supports": f"bites are more common during {link}.", "leans": f"bites lean toward {link}, not settled.",
            "none": f"no clear link with {link} yet.", "other": f"bites are less common during {link}."}[G.V(up(a), a["p"])]
    dc, dh = d(c), d(h)
    haw = (f'and so {"are" if dc.startswith("are") else "do"} Hawaii\'s' if dh == dc else f"while Hawaii's {dh}")
    if not up(ib) and not up(it):
        isl = "didn't" if up(c) else "weren't more common during heatwaves either"
    elif up(ib) and up(it): isl = "lean toward heatwaves" + (" too" if up(c) else "")
    else: isl = "were mixed"
    return (f'Early result, by day, on the coasts that record the date of each bite: {lead} '
            f'California\'s white shark bites {dc}, {c["in_heatwave"]} of {c["n"]} ({c["pct"]}%) during a heatwave against {c["expected_pct"]}% expected for the same place and time of year (p = {c["p"]:.2f}), '
            f'{haw}, {h["in_heatwave"]} of {h["n"]} ({h["pct"]}% against {h["expected_pct"]}%; p = {h["p"]:.2f}), tiger sharks {ht["in_heatwave"]} of {ht["n"]}. '
            f'Bull and tiger shark bites at Réunion and New Caledonia {isl} ({ib["in_heatwave"]} of {ib["n"]} and {it["in_heatwave"]} of {it["n"]}). '
            f'All together, {a["in_heatwave"]} of {a["n"]} ({a["pct"]}% against {a["expected_pct"]}%; p = {a["p"]:.2f}).')

def bwC6(D):
    b, w = D["beachwatch"]["bull"], D["beachwatch"]["white"]
    end = "Small numbers, so this is a lead, not a finding." if sig(b) and b["pct"] > b["expected_pct"] else "Small numbers, and no clear link so far."
    return ('Early result, beach water quality: near beaches tested by ' + A("https://www.beachwatch.nsw.gov.au/", "Beachwatch")
            + ', which measures the gut bacteria that stormwater and sewage overflow wash in after rain, '
            f'{b["dirtiest_quarter"]} of {b["n"]} NSW bull shark bites since 1992 came in months when that water was in its dirtiest quarter for the time of year, where chance gives about {b["expected"]:g} (p = {b["p"]}), against {w["dirtiest_quarter"]} of {w["n"]} white shark bites. '
            + end)

def plumeC6(D):
    rv, hb = D["rivers"], D["harbour"]; b, w, t = rv["bull"], rv["white"], rv["tiger"]; hs, hw = hb["sharks"], hb["hours_west"]
    r_ok = sig(b) and b["pct"] > 25; h_ok = sig(hs) and hs["ratio"] > 1
    lead = "both back it up." if r_ok and h_ok else "one backs it up." if r_ok or h_ok else "neither backs it up."
    tl = "come with high flow" if sig(t) and t["pct"] > 25 else "lean toward high flow" if t["pct"] > 25 else "don't lean toward high flow either"
    hsx = ("more of them were around" if hs["ratio"] > 1 else "fewer of them were around") if sig(hs) else "no more of them were around"
    hwx = ("fewer hours" if hw["ratio"] < 1 else "more hours" if hw["ratio"] > 1 else "about the same hours")
    return (f'Early result, testing the plume idea two more ways: {lead} Rivers: of {b["n"]} NSW and Queensland bull shark bites since 1970 with a river gauge within 60 km, '
            f'{b["high_quarter"]} ({b["pct"]}%) came in a month when nearby rivers ran in their highest quarter for the time of year, against 25% by chance and {w["high_quarter"]} of {w["n"]} white shark bites ({w["pct"]}%). '
            f'Tiger sharks {tl}: {t["high_quarter"]} of {t["n"]} ({t["pct"]}%). '
            f'Sydney Harbour, {hb["animals"]} tagged bull sharks: {hsx} after the harbor tested dirtier than usual ({hs["ratio"]} times as many over the following fortnight, compared within the same month; {pf(hs["p"])}), '
            f'and west of the Harbour Bridge they were picked up for {hwx} ({hw["ratio"]} times; {pf(hw["p"])})'
            + (", though stormy water also shortens how far receivers can hear a tag. " if hw["ratio"] < 1 else ". ")
            + '(River flow: ' + WDO + '; tags: IMOS; water: Harbourwatch.)')

def qldC6(D):
    q = D["tigerqld"]; qb, qt, qo = q["bull"], q["tiger"], q["other_sharks"]
    lead = (("when rivers run high, bull sharks come to the beaches." if qb["ratio"] > 1 else "when rivers run high, fewer bull sharks are caught.")
            if sig(qb) else "no clear change in bull sharks when rivers run high.")
    areas = f', and higher at {qb["areas_higher"]} of {qb["areas_tested"]} areas' if "areas_higher" in qb else ""
    ch = lambda x: f'changed ({x["ratio"]} times, {pf(x["p"])}' if sig(x) else f"didn't change ({x['ratio']} times"
    if not sig(qt) and not sig(qo):
        rest = f'Tiger sharks didn\'t change ({qt["ratio"]} times; <a href="#c28">C28</a>), nor did other sharks ({qo["ratio"]} times).'
    else:
        rest = f'Tiger sharks {ch(qt)}; <a href="#c28">C28</a>); other sharks {ch(qo)}).'
    return ('Early result, from the sharks\' side: ' + lead + ' Queensland\'s shark-control gear from the Gold Coast to Bundaberg caught '
            f'{qb["per_month_high"]:.2f} bull sharks a month in months when nearby rivers ran in their highest quarter for the time of year, against {qb["per_month_other"]:.2f} in other months of the same calendar month, place and five years: '
            f'{qb["ratio"]} times as many ({pf(qb["p"])}){areas}. {rest} '
            f'With {qb["caught_high"] + qb["caught_other"]} bull sharks caught, this says far more than the bite tests above can. ({QLD}; {WDO}.)')

def wkC18(D):
    w = D["exposure"]["weekend"]; ca, nc, hi, al = w["california"], w["new_caledonia"], w["hawaii"], w["all"]
    b = D["beachday"]; h, c, su, ns = b["hot"]["all"], b["calm"]["all"], b["big_waves"]["surfers"], b["big_waves"]["not_surfing"]
    more = lambda x: sig(x) and x["ratio"] > 1
    people = more(al)
    lead = "bites follow people." if people else "no clear weekend effect."
    ncx = "New Caledonia shows the same" if more(nc) else "New Caledonia doesn't"
    hix = "Hawaii shows it too" if more(hi) else "Hawaii, where locals surf every day, doesn't"
    wx = (("points the same way, faintly" if people else "leans toward busy beach days, faintly") if h["pct"] > 25 and c["pct"] > 25
          else "doesn't point the same way")
    return (f'Early result, by day: {lead} In California, {ca["busy"]} of {ca["n"]} bites ({ca["pct"]}%) fell on a weekend, which is {ca["expected_pct"]}% of days: '
            f'{ca["ratio"]} times as many bites per weekend day as per weekday ({pf(ca["p"])}). {ncx} ({nc["busy"]} of {nc["n"]}, {nc["ratio"]} times; {pf(nc["p"])}); '
            f'{hix} ({hi["busy"]} of {hi["n"]}, {hi["ratio"]} times). All {al["n"]} day-dated bites: {al["ratio"]} times ({pf(al["p"])}).'
            + (" Sharks don't keep a calendar, so this is people, not sharks." if people else "")
            + ' Beach weather on the day (' + A("https://open-meteo.com/", "Open-Meteo") + f' historical weather and waves) {wx}: '
            f'{h["k"]} of {h["n"]} bites ({h["pct"]}%) came on a day in the hottest quarter for the place and season, '
            f'and {c["k"]} ({c["pct"]}%) in the calmest, against 25% by chance ({pf(h["p"])} and {pf(c["p"])}). Big surf: {su["pct"]}% of surfers\' bites came on the biggest-wave quarter of days and {ns["pct"]}% of everyone else\'s'
            + (", as you'd expect if bites follow who is in the water." if su["pct"] > ns["pct"] else "."))

def whaleC5(D):
    w = D["whales"]; mm = w["migration_months"]
    months = ", ".join(MON[m - 1] for m in mm[:-1]) + " and " + MON[mm[-1] - 1]
    up = w["white_pct"] > w["other_pct"]
    lead = {"supports": "white shark bites follow the whale season.", "leans": "leans that way, not settled.",
            "none": "no clear link.", "other": "points the other way."}[G.V(up, w["p"])]
    return (f'Early result: {lead} Off NSW, {w["humpback_records"]:,} humpback whale records on ' + A("https://obis.org", "OBIS") + f' peak in {months}. '
            f'{w["white_in"]} of {w["white_n"]} NSW white shark bites since 1980 ({w["white_pct"]}%) came in those months, against {w["other_in"]} of {w["other_n"]} bull, tiger and whaler shark bites ({w["other_pct"]}%; {pf(w["p"])}). '
            'Comparing species keeps the season\'s beach crowds out of it. Whale records also depend on when people look. These are bites from the whole NSW coast, not only the north coast, and white shark risk varies a lot from place to place along it, so a north-coast test is still needed. These are bites from the whole NSW coast, not only the north coast, and white shark risk varies a lot from place to place along it, so a north-coast test is still needed.')

def whitecoolC5(D):
    w = D["whitecool"]
    grew = w["trend_p"] < 0.05 and w["trend_pct_per_year"] > 0; fell = w["trend_p"] < 0.05 and w["trend_pct_per_year"] < 0
    cool = w["cool_p"] < 0.05 and w["cool_ratio"] > 1; warm = w["cool_p"] < 0.05 and w["cool_ratio"] < 1
    lead = ("the whales' calendar, not their numbers." if not grew and not cool else "both the whales' numbers and cool water count." if grew and cool
            else "catches have grown with the whales." if grew else "cooler water brings more.")
    t = f'({w["trend_pct_per_year"]}% a year, {pf(w["trend_p"])}; {w["first_half"]} in the first fifteen years, {w["second_half"]} in the next)'
    s2 = f'and white shark catches grew too {t}' if grew else f'but white shark catches fell {t}' if fell else f"but white shark catches didn't {t}"
    k = f'({w["cooler"]["per_month"]:.3f} against {w["warmer"]["per_month"]:.3f} a month in warmer ones, compared within the same calendar month; {w["cool_ratio"]} times, {pf(w["cool_p"])})'
    s3 = (f"Cooler-than-usual months caught more {k}" if cool else f"Cooler-than-usual months caught fewer {k}" if warm
          else f"Nor did cooler-than-usual months catch more {k}" if not grew else f"Cooler-than-usual months didn't catch more {k}")
    end = " White sharks pass on a fixed winter calendar that overlaps the whales'; neither the whales' numbers nor the cold drives it. Runs of baitfish such as sea mullet and Australian salmon fall in the same months and may set that calendar instead; this test can't tell them apart. Runs of baitfish such as sea mullet and Australian salmon fall in the same months and may set that calendar instead; this test can't tell them apart." if not grew and not cool else ""
    return ('Early result, from the sharks\' side: ' + lead + ' Queensland\'s shark-control gear, Gold Coast to Bundaberg, '
            f'caught {w["total"]} white sharks from May to November between 1996 and 2025. '
            f'East Australian humpbacks grew roughly tenfold over those years, {s2}. {s3}.{end} ({QLD}; HadISST.)')

def chlC4(D):
    c = D["chlorophyll"]; a = c["all"]
    v = G.V(a["pct"] > 25, a["p"]); link = v == "supports"
    lead = {"supports": "bites follow greener water.", "leans": "bites lean toward greener water, not settled.",
            "none": "no clear link with greener water.", "other": "bites come in clearer water."}[v]
    return (f'First look, on a related question (do bites fall in greener months?): {lead} NASA ' + A("https://oceancolor.gsfc.nasa.gov/", "MODIS") + ' chlorophyll (plankton, the base of the baitfish food chain), 2003 to 2022: '
            f'{a["greenest_quarter"]} of {a["n"]} Australian bites ({a["pct"]}%) came in a month in the greenest quarter for that place and time of year, against 25% by chance ({pf(a["p"])}); '
            f'white sharks {c["white"]["pct"]}%, bull sharks {c["bull"]["pct"]}%.' + (" Monthly satellite averages may be too coarse to see a bait run." if not link else ""))

def tideC24(D):
    t = D["tides"]["all"]
    lead = "bites aren't spread evenly." if sig(t) else "no effect either."
    return (f'Tides, the other thing the moon drives: {lead} Of {t["n"]} bites with a known time in California and Hawaii, {t["pct"][0]}% came around low water, {t["pct"][1]}% on the rising tide, '
            f'{t["pct"][2]}% around high water and {t["pct"][3]}% on the falling tide' + (", close to a quarter each" if not sig(t) else "")
            + f' ({pf(t["p"])}). (' + A("https://tidesandcurrents.noaa.gov/", "NOAA") + ' tide predictions.)')

def c28_ok(D):
    q, ta = D["tigerqld"]["tiger"], D["tigerrain"]["all"]["tiger"]
    return sig(ta) and ta["pct"] > 25, sig(q) and q["ratio"] > 1

def tigerC28(D):
    q, qb, ta = D["tigerqld"]["tiger"], D["tigerqld"]["bull"], D["tigerrain"]["all"]["tiger"]
    a, b = c28_ok(D)
    lead = {"supports": "supports it so far.", "leans": "leans toward it so far.", "none": "no clear link so far.", "other": "points the other way so far."}[G.g_c28(D)]
    tests = "Two stronger tests agree." if a and b else "Two stronger tests disagree." if a or b else "Two stronger tests don't."
    qx = ("the quarter chance gives" if not sig(ta) else "more than the quarter chance gives" if ta["pct"] > 25 else "fewer than the quarter chance gives")
    rate = ("at the same rate" if not sig(q) else "more often" if q["ratio"] > 1 else "less often")
    bull = ("while bull shark catches more than doubled" if sig(qb) and qb["ratio"] >= 2 else f'while bull shark catches rose {qb["ratio"]} times' if sig(qb) and qb["ratio"] > 1
            else f'and bull shark catches changed {qb["ratio"]} times')
    return ('Early result: ' + lead + ' A 2019 Australian study found tiger shark bite risk rose with rainfall, and this page\'s monthly rain test leaned the same way (<a href="#c6">C6</a>). '
            f'{tests} By the day, {ta["wettest_quarter"]} of {ta["n"]} tiger shark bites in Hawaii, Réunion and New Caledonia followed a 3-day spell in the wettest quarter for the place and season, {qx} ({pf(ta["p"])}). '
            f'And Queensland\'s shark-control gear, Gold Coast to Bundaberg since 1996, caught tiger sharks {rate} in high-river months as in others ({q["per_month_high"]:.2f} against {q["per_month_other"]:.2f} a month; {q["ratio"]} times, {pf(q["p"])}), '
            f'{bull} (<a href="#c6">C6</a>). (Rain: ' + A("https://open-meteo.com/", "Open-Meteo") + '; river flow: ' + WDO + '; catches: ' + QLD + '.)')

def upC29(D):
    u = D["upwelling"]; v = G.g_c29(D); p2 = G.binom2(u["strongest_quarter"], u["n"], 0.25)
    pos = "fewer than the quarter chance gives" if u["strongest_pct"] < 25 else "more than the quarter chance gives" if u["strongest_pct"] > 25 else "the quarter chance gives"
    lead = {"supports": "supports it so far.", "leans": "leans toward it so far.", "none": "no clear link so far.", "other": "leans the other way."}[v]
    end = ("This agrees with Ryan et al.'s cooler-water finding from Australia. " if v == "supports" else
           "Ryan et al.'s cooler-water finding came from Australia and compared places, not days, so this doesn't rule it out there. ")
    return (f'Early result: {lead} Of {u["n"]} California white shark incidents since 1988, {u["strongest_quarter"]} ({u["strongest_pct"]}%) followed a week in the strongest-upwelling quarter for the latitude and season, '
            f'{pos} ({pf(p2)}); {u["weakest_quarter"]} ({u["weakest_pct"]}%) followed the weakest. ' + end
            + '(' + A("https://upwell.pfeg.noaa.gov/erddap/info/erdCUTIdaily/index.html", "NOAA upwelling index") + '; California Department of Fish and Wildlife.)')

def stationsC16(D):
    c = D["imos"]["c16"]; l, r = c["listening"], c["long_run"]
    m = lambda v: str(v).replace("-", "−")
    ci = lambda x: f'{m(x["slope"])} days a year; 95% CI {m(x["lo"])} to {m(x["hi"])}'
    s1 = (f'counting only stations that were in the water from March to August of that year, departures still moved later ({ci(l)})' if sig(l) and l["slope"] > 0
          else f'counting only stations that were in the water from March to August of that year, there\'s no clear trend ({ci(l)})')
    if sig(r) and r["slope"] > 0:
        s2 = f'At the {r["stations"]} stations that listened in at least 8 of the {r["years"]} years, it holds too ({ci(r)}; {r["n"]} shark-years).'
        end = ""
    else:
        s2 = f'At the {r["stations"]} stations that listened in at least 8 of the {r["years"]} years, there\'s no clear trend ({ci(r)}; {r["n"]} shark-years).'
        end = " So part of the shift may come from where receivers sat, not when sharks left. A full deployment history would settle it."
    return f'Holding the listening stations fixed: {s1}. {s2}{end}'

LOGAN = A("https://doi.org/10.5061/dryad.stqjq2cbz", "Logan et al. 2024, Dryad, CC0")
SMARTL = A("https://www.sharksmart.nsw.gov.au/technology-trials-and-research/smart-drumlines", "NSW DPIRD SMART drumline annual reports")
def vd(cid, D):
    lab = G.show(G.grade(cid, D)[1])
    return "Early result (exploratory): " + {"Unclear": "no clear link", "Leans yes": "leans toward it", "Early yes": "supports it", "Leans no": "leans the other way", "Early no": "points the other way"}.get(lab, lab.lower())
def rho(x): return f"{x:.2f}".replace("-", "−")
NUMW = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
def seas(x): return x.replace("-", "–")
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
def nurC30(D):
    c = D["newdata"]["c30"]
    return (f'{vd("c30", D)}. {c["all_sharks"]} young white sharks were tagged off southern California and tracked daily on listening stations ({LOGAN}). '
            f'In the {c["n"]} seasons where a shark was tracked from August to March ({c["sharks"]} sharks, {c["y0"]}–{c["y1"]}), how late it stayed at the nursery '
            f'(ρ = {rho(c["last_rho"])}, {pf(c["last_p"])}) and how much of the winter it spent there (ρ = {rho(c["winter_rho"])}, {pf(c["winter_p"])}) didn\'t follow '
            'how warm the water was off Santa Barbara from July to December (NOAA OISST). Many of these sharks stay all year, and most seasons fall in 2017–2022, so the test is weak. '
            'The NSW nurseries at Port Stephens and Stockton Beach are still untested: their tagging data isn\'t public.')
def sealC31(D):
    c = D["newdata"]["c31"]; m, k = c["main"], c["check"]; pr = k["colonies"]["Point Reyes"]
    return (f'{vd("c31", D)}. Northern elephant seals founded three new mainland colonies in California: Año Nuevo (1975), Point Reyes (1981) and Piedras Blancas (1992). '
            f'Within 25 km of them, white shark incidents didn\'t rise faster in the 20 years after each colony formed than incidents more than 100 km from any colony '
            f'({m["near"]} incidents near them; {pf(m["p"])}). Within 50 km they rose more slowly ({pf(k["p"])}), mostly because the Point Reyes area had '
            f'{pr["near_before"]} incidents in the 20 years before 1981 and {pr["near_after"]} after. Fewer people swim near protected colonies, which can explain that on its own. '
            '(California Department of Fish and Wildlife incidents; colony founding years from the National Park Service and the Año Nuevo census.)')
def _smart(D):
    s = D["newdata"]["smart"]; b = s["bands"]
    sb = "; ".join(f'{x["area"]} ({MON[x["month"] - 1]} {x["year"]})' for x in s["south_bull"])
    return s, b, sb
def smartC1(D):
    s, b, sb = _smart(D)
    return (f'First look, NSW: on SMART drumlines, which record how many days each area was fished, {b["north"]["pct"]:.0f}% of the bull, tiger and white sharks caught '
            f'from Tweed to Yamba were bull sharks, {b["mid"]["pct"]:.0f}% from Coffs Harbour to Newcastle, and {b["south"]["bull"]} of {b["south"]["target"]} from the Central Coast south '
            f'({seas(s["seasons"][0])} to {seas(s["seasons"][-1])}): {sb}. {NUMW.get(len(s["seasons"]), len(s["seasons"]))} seasons are too few for a trend; they set a baseline. ({SMARTL}.)')
def smartC16(D):
    s, b, sb = _smart(D); mo = s["bull_months"]; on = [i for i, v in enumerate(mo) if v]
    peak = sorted(range(12), key=lambda i: -mo[i])[:3]
    return (f'Drumline check (first look): the {s["bull_total"]} bull sharks caught on NSW SMART drumlines from 2020 to 2025 came between {MON[min(on, key=lambda i: (i - 10) % 12)]} and '
            f'{MON[max(on, key=lambda i: (i - 10) % 12)]}, most in {", ".join(MON[i] for i in sorted(peak)[:-1])} and {MON[sorted(peak)[-1]]}. From the Central Coast south, the drumlines caught {b["south"]["bull"]}: {sb}. ({SMARTL}.)')
def linesC47(D):
    c = D["lines"]; u, a, e = c["US Atlantic"], c["Southeast Africa"], c["Eastern Australia"]
    one = lambda name, x: f'{name}, {x["shift_km"]} km ({x["warm_end"]} toward {x["cool_end"]})'
    return (f'{vd("c47", D)}. In HadISST\'s monthly sea temperature, the half-year 19°C line moved toward the pole along all three coasts between 1950–79 and '
            f'2015–{str(u["y1"])[2:]}, measured along the coast: ' + one("southeast Africa", a) + "; " + one("eastern Australia", e) + "; " + one("the US Atlantic", u)
            + f'. The yearly trend is clear for both test coasts ({pf(max(u["p"], a["p"]))}), but the US line barely moves: it sits near Cape Hatteras, where the Gulf Stream turns away from the coast. '
            f'In {a["capped"]} of {a["years"]} years the whole African coast stayed warm for half the year, so its shift is understated. '
            'The grid is 1° (about 100 km), coarse near the coast, and yearly values follow each other, so the p-values are optimistic. '
            f'({A("https://www.metoffice.gov.uk/hadobs/hadisst/", "HadISST")}, Met Office Hadley Centre.)')
# Massachusetts white shark detections, 2021-2024 (Massachusetts Division of Marine Fisheries and Atlantic White Shark
# Conservancy, shared with this site). At the Conservancy's request no data file is published: only the totals shown on
# the site, all receivers combined, are kept here. Sea temperature: HadISST, mean of three 1-degree cells off Massachusetts.
MA = dict(months=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
          det=[17, 0, 0, 0, 1478, 13885, 61506, 202374, 152193, 159024, 82250, 9846],
          sst=[7.3, 5.7, 5.5, 7.7, 11.1, 16.6, 20.4, 21.4, 19.5, 16.0, 12.8, 9.4],
          warm_det=416073, inwater_months=36, inwater_warm=12)
LOGBOOK = A("https://shiny.atlanticwhiteshark.org/logbook/", "White Shark Logbook")
def maC25(D):
    m = MA; tot = sum(m["det"]); pk = max(range(12), key=lambda i: m["det"][i])
    peak = max(m["det"]); left, y0, h, band, bw = 60, 40, 170, 52, 34
    bars = []
    for i in range(12):
        hh = m["det"][i] / peak * h; warm = m["sst"][i] >= 19; x = left + i * band
        bars.append(f'<rect x="{x}" y="{y0 + h - hh:.1f}" width="{bw}" height="{hh:.1f}" fill="{"var(--warm)" if warm else "var(--cold)"}"><title>{m["months"][i]}: {m["det"][i]:,} detections; sea {m["sst"][i]:.1f}°C</title></rect>')
        if m["det"][i] >= 50000: bars.append(f'<text x="{x + bw / 2}" y="{y0 + h - hh - 5:.1f}" text-anchor="middle" fill="currentColor">{round(m["det"][i] / 1000)}k</text>')
        bars.append(f'<text x="{x + bw / 2}" y="{y0 + h + 16}" text-anchor="middle" fill="currentColor" opacity=".7">{m["months"][i]}</text>'
                    f'<text x="{x + bw / 2}" y="{y0 + h + 34}" text-anchor="middle" fill="currentColor" opacity="{1 if warm else .7}">{m["sst"][i]:.1f}°</text>')
    svg = (f'<svg viewBox="0 0 700 290" role="img" aria-label="Massachusetts white shark detections by month" style="display:block;width:100%;max-width:700px;margin:14px 0 4px;font-size:12px">'
           f'<text x="60" y="22" font-size="15" font-weight="600" fill="currentColor">Most detections came in the warmest months</text>' + "".join(bars)
           + f'<line x1="{left}" x2="{left + 12 * band - 18}" y1="{y0 + h}" y2="{y0 + h}" stroke="currentColor" opacity=".4"/><text x="4" y="{y0 + h + 34}" fill="currentColor" opacity=".7">Sea °C</text>'
           f'<text x="60" y="275" fill="currentColor" opacity=".7">Orange: months at 19°C or warmer; blue: cooler (2021–2024 average). Detections, all receivers combined.</text></svg>')
    return (f'<b>Off Massachusetts, white sharks are detected most in the warmest months.</b> Of {tot:,} acoustic detections of tagged white sharks on receivers along the '
            f'Massachusetts coast in 2021–2024, {round(100 * m["warm_det"] / tot)}% came in months when the sea averaged 19°C or warmer (July to September), although only about a third of the months '
            f'receivers were in the water (late April to January; {m["inwater_warm"]} of the {m["inwater_months"]} full months from May) were that warm. Detections peaked in {MON[pk]}, at a monthly '
            f'average of {m["sst"][pk]:.1f}°C, stayed high into October, at {m["sst"][9]:.1f}°C, and had all but stopped by January ({m["det"][0]} detections), while the receivers '
            'were still listening. A detection is logged each time a tagged shark passes a receiver, so a few sharks that stay near one receiver count many times. '
            f'(Data: Massachusetts Division of Marine Fisheries and Atlantic White Shark Conservancy, {LOGBOOK}. Sea temperature: HadISST.)' + svg)
def juvC30(D):
    if "newdata" in D and "c30" in D["newdata"]: return nurC30(D)
    j = D["imos"]["c30"]
    return ('First look: the public data can\'t test this yet. ' + A("https://researchdata.edu.au/imos-animal-tracking-2007-ongoing/3961802", "IMOS Animal Tracking")
            + f' has {j["all_white"]} tagged white sharks in all. {j["sharks"]} young ones (under 3 m) were picked up off the Central Coast and Newcastle, '
            f'on {j["days"]} days across {j["years"]} years between {j["y0"]} and {j["y1"]}: too few to compare warm and cool years. '
            'The nursery tagging at Port Stephens and Stockton Beach isn\'t in the public data, and that is what would make this testable.')

def ruledC24(D):
    a = D["lunar"]["all"]; lo, hi = G.wilson(a["near"], a["n"])
    if G.g_c24(D) != "ruled": return ""
    return (f'Why ruled out: {a["near"]} of {a["n"]} bites ({a["near_pct"]}%) came within 3.7 days of a full or new moon, where chance gives half. '
            f'The 95% range, {100 * lo:.0f}% to {100 * hi:.0f}%, stops short of the 60% that a 1.5-times effect would give, so a moon effect worth acting on would have shown up.')

def ruledC5(D):
    if G.g_c5(D) != "ruled": return ""
    import math
    from statistics import NormalDist
    w = D["whitecool"]; b = math.log(1 + w["trend_pct_per_year"] / 100); z = NormalDist().inv_cdf(1 - w["trend_p"] / 2)
    yrs = len(w["per_year"]) - 1; most = math.exp((b + 1.96 * abs(b) / z) * yrs)
    return ('Why ruled out: the card\'s own test is whether the peak matches white sharks\' own winter move north, regardless of whales. '
            f'East Australian humpbacks grew roughly tenfold since the 1990s, but Queensland\'s winter white shark catches did not: at most {most:.2f} times over {yrs} years on the 95% range, '
            'short of the 1.5 times a whale-driven rise would need. The bite peak still falls in the migration months; the whales don\'t explain it.')

def shareC1(D):
    c = D["catchshare"]; s, n = c["south"], c["north"]; f, l = c["first_years"], c["last_years"]
    sg = lambda x: f"{x:.1f}".replace("-", "−")
    fall = n["diff_pts"] < 0
    return (f'Early result (exploratory, not specified in advance): in southern Queensland\'s shark-control gear (Rainbow Beach to the Gold Coast), '
            f'bull sharks {"rose" if s["diff_pts"] > 0 else "fell"} from {s["first"]["pct"]}% of all sharks caught in {f[0]}–{f[1]} ({s["first"]["bull"]:,} of {s["first"]["sharks"]:,}) '
            f'to {s["last"]["pct"]}% in {l[0]}–{l[1]} ({s["last"]["bull"]:,} of {s["last"]["sharks"]:,}): a {"rise" if s["diff_pts"] > 0 else "fall"} of {abs(s["diff_pts"])} percentage points '
            f'(95% CI {sg(s["ci"][0])} to {sg(s["ci"][1])}; {pf(s["p"])}). In the north their share {"fell" if fall else "rose"} from {n["first"]["pct"]}% to {n["last"]["pct"]}% '
            f'({sg(n["diff_pts"])} points, 95% CI {sg(n["ci"][0])} to {sg(n["ci"][1])}). This is share of catch, not catch per unit of effort; the effort-based test is under "Already known". '
            f'NSW data would extend it south. ' + A("https://www.data.qld.gov.au/dataset/fisheries-queensland-s-shark-control-program-information-and-data", "Queensland Shark Control Program data"))

def projC3(D):
    P = D["proj"]; e, sy, wo, al = P["eden"], P["sydney"], P["wollongong"], P["albany"]
    rng = f'{e["lo"]} to {e["hi"]}' if e["lo"] != e["hi"] else f'all {e["lo"]}'
    reach = (f'So the half-year line reaches Eden, about 50 km short of the Victorian border; whether it crosses the border needs finer, downscaled projections.'
             if e["median"] >= 6 else "So the half-year line stays north of Eden.")
    return (f'Early result (global climate models, not yet downscaled): we took {e["models"]} CMIP6 models under a middle emissions path (SSP2-4.5), measured each one\'s warming from 2016–2025 to 2040–2059 '
            f'at each beach\'s sea patch, and added it to the temperatures observed there in 2016–2025. Off Eden (37.1°S), the median model gives {e["median"]} months a year at 19°C or more by about 2050, '
            f'up from {e["now"]} now (the middle 80% of models: {rng}). {reach} Further north, Sydney reaches about {sy["median"]} months and Wollongong about {wo["median"]}. '
            f'On the west coast Albany stays near {al["median"]}. These broadly match the simple trend used in "Looking ahead". Models: '
            + A("https://wcrp-cmip.org/cmip-phase-6-cmip6/", "CMIP6") + ', via the Pangeo public archive.')

def tagsC25(D):
    t = D["tags_sa"]
    return (f'Measured on the sharks themselves: {t["sharks"]} bull sharks tagged in South Africa\'s Breede River, near the southern edge of their range, '
            f'carried temperature tags for {t["days_range"][0]} to {t["days_range"][1]} days each in {t["years"]}. They spent {t["pct_time_19_or_warmer"]}% of their time in water at 19°C or warmer. '
            f'On {t["days_mean_below19"]} of {t["shark_days"]} shark-days the day\'s average fell below 19°C, '
            + (f'{t["cold_week"]}; ' if t.get("cold_week") else "")
            + f'the coldest reading was {t["coldest"]}°C. The tags don\'t record where each shark was. ('
            + A("https://doi.org/10.1038/s41558-024-01966-8", "Lubitz et al. 2024") + "; data on " + A("https://doi.org/10.5061/dryad.xd2547dn1", "Dryad") + ", CC0.)")

def dailyC25(D):
    d = D["daily"]; u, sp, m = d["us"]["bull"], d["us_bull_split"], d["manatee_river"]; n = m["nov_mar"]
    return (f'Matched to the day: this test replaces monthly averages over a 1° square with daily satellite temperature for each record\'s own 0.25° cell (about 25 km, 1981 on). '
            f'Off the US, {u["below19"]:,} of {u["shark_days"]:,} bull shark days ({u["below19_pct"]:.1f}%) fell on a day below 19°C, and one population accounts for {sp["river_dataset"]["below19"]} of them. '
            f'In the Manatee River at Bradenton, Florida, {m["animals"]} tagged bull sharks were detected from {m["y0"]} to {m["y1"]}, {m["winter_animals"]} of them in winter and {m["two_winters"]} in two or more winters. '
            f'From November to March they were detected on {100 * n["cold_detected"] / n["cold_days"]:.0f}% of days below 19°C and {100 * n["warm_detected"] / n["warm_days"]:.0f}% of warmer days, so they did not leave when it got cold. '
            f'A tide gauge in the bay agrees with the satellite to within {abs(m["gauge"]["satellite_minus_gauge"])}°C on average; its coldest day with a detection was {m["gauge"]["min"]}°C. '
            f'The sharks\' ages aren\'t recorded; young bull sharks commonly use rivers like this as nurseries. Elsewhere the pattern holds ({sp["elsewhere"]["below19"]} of {sp["elsewhere"]["days"]:,} days below 19°C), with two limits: the Texas surveys recorded almost no winter days, and sightings follow when people are in the water. '
            f'The Australian bite result (claim C22) is not affected. (Tags: '
            + A("https://members.oceantrack.org/project?ccode=FACT.BTSNP", "FACT Network and Havenworth Coastal Conservation") + ", via the Ocean Tracking Network and " + A("https://obis.org", "OBIS") + ", CC BY 4.0; sea temperature "
            + A("https://www.ncei.noaa.gov/products/optimum-interpolation-sst", "NOAA OISST v2.1") + "; water temperature " + A("https://tidesandcurrents.noaa.gov/stationhome.html?id=8726384", "NOAA tide gauges") + " at Port Manatee and St. Petersburg.)")

def tagtempC25(D):
    T = D["tagtemp"]; sy, cl, cs = T["sydney"], T["clarence"], T["clarence_size"]
    return (f'Measured on Australian sharks: {T["sharks"]} tagged bull sharks carried tags that record water temperature ({T["y0"]}–{T["y1"]}). '
            f'In Sydney Harbour, {sy["sharks"]} sharks with a median length of {sy["median_length_cm"]} cm logged {sy["shark_days"]:,} shark-days, {sy["below19"]} of them below 19°C, and none in June to August. '
            f'In the Clarence River in northern NSW, {cl["sharks"]} sharks with a median length of {cl["median_length_cm"]} cm logged {cl["shark_days"]:,} shark-days, {cl["below19"]} of them below 19°C; '
            f'{cl["sharks_in_winter"]} sharks had winter days and {cl["sharks_80_winter_days"]} had 80 or more'
            + (f' ({cl["identical_records"]} of them have identical records and may be one shark)' if cl["identical_records"] else "") + ". "
            f'Size separates them within the one river: across all tags there, {cs["small"]["with_winter_day"]} of {cs["small"]["sharks"]} sharks under 150 cm at tagging were detected in winter, '
            f'against none of {cs["large"]["sharks"]} sharks of 200 cm or more, which were detected on only {cs["large"]["days"]} days in all. '
            f'Length is recorded once, at tagging, so a shark tracked for years has grown. {T["left_out_pct"]}% of the temperature readings had no calibration and were left out. ('
            + A("https://researchdata.edu.au/imos-animal-tracking-2007-ongoing/3961802", "IMOS Animal Tracking") + ", CC BY 4.0.)")

def sizeC43(D):
    z = D["size"]; ag = z["aging"]; g = z["checks"]["first_two_years_no_curve"]["by_shark"]
    first = [w["winter_days"] for a in ag for w in a["winters"][:1]]; late = [w["winter_days"] for a in ag for w in a["winters"] if w["est_cm"] >= 220]
    return (f'{z["sharks_with_length"]} bull sharks tracked in NSW had a length at tagging ({z["sharks_without_length"]} had none and are left out). Each was aged forward to the day of every detection with a growth curve from the Northern Territory ('
            + A("https://doi.org/10.1071/MF10271", "Tillett et al. 2011") + '). '
            f'Aging out: {len(ag)} sharks tagged small were detected in two or more winters. In their first winter they were detected on {min(first)} to {max(first)} winter days; once they reached an estimated 220 cm or more, on {min(late)} to {max(late)}. They taper off; they don\'t stop. '
            f'Counting each shark only for its first two years after tagging, with no growth curve, {g["small"]["winter_sharks"]} of {g["small"]["sharks"]} small sharks and {g["large"]["winter_sharks"]} of {g["large"]["sharks"]} large ones were detected in winter. '
            'Winter here means June to August in NSW, not cold water: the temperatures are on the ' + '<a href="#c25">C25</a> card. Winter days also depend on where receivers were; the Clarence River array ran mainly from 2010 to 2014. ('
            + A("https://researchdata.edu.au/imos-animal-tracking-2007-ongoing/3961802", "IMOS Animal Tracking") + ", CC BY 4.0.)")

ASIDL = A("https://zenodo.org/records/18752301", "Australian Shark-Incident Database")
def survC44(D):
    c = D["newclaims"]["c44"]; e, l, s = c["early"], c["late"], c["species"]; d = {x["decade"]: x for x in c["decades"]}
    lab = G.show(G.grade("c44", D)[1])  # the sentence follows the grade, checks included
    lead = {"Early yes": "more injured victims survive now", "Leans yes": "more injured victims survive overall, but not after white or bull shark bites",
            "Unclear": "no clear change in how many injured victims survive", "Early no": "fewer injured victims survive now",
            "Leans no": "fewer injured victims may survive now, not settled"}.get(lab, "see the grade above")
    sp = lambda k: f'{s[k]["early"]["pct"]}% to {s[k]["late"]["pct"]}%'
    return (f'Early result (exploratory): {lead}. Of people injured in unprovoked bites, {e["pct"]}% died in 1960–1989 ({e["fatal"]} of {e["n"]}) '
            f'and {l["pct"]}% from 2000 to {c["last_year"]} ({l["fatal"]} of {l["n"]}; {pf(c["p"])}). By shark, tiger shark bites went from {sp("tiger")}, '
            f'but white shark bites went from {sp("white")} and bull shark bites from {sp("bull")}. Deaths per decade haven\'t fallen: {d[2010]["fatal"]} in the 2010s and '
            f'{d[max(d)]["fatal"]} so far in the 2020s, while recorded injuries rose from {d[1960]["injured"]} in the 1960s to {d[2010]["injured"]} in the 2010s. '
            f'More minor bites being recorded can lower the share on its own. ' + nominorC44(c) + f'({ASIDL}, CC BY 4.0.)')
def nominorC44(c):
    m = c.get("nominor")
    if not m: return ""
    e, l, t = m["early"], m["late"], m["tiger"]
    went = "still fell" if l["pct"] < e["pct"] and m["p"] < 0.05 else "no longer clearly fell"
    return (f'Leaving out minor cuts, teeth marks and grazes, the share {went}: {e["pct"]}% of injured victims died in 1960–1989 ({e["fatal"]} of {e["n"]}) '
            f'and {l["pct"]}% since 2000 ({l["fatal"]} of {l["n"]}; {pf(m["p"])}); after tiger shark bites, {t["early"]["pct"]}% to {t["late"]["pct"]}%. ')
def absC18(D):
    a = D["abspop"]; e, l = a["early"], a["late"]
    went = "rose" if l["rate"] > e["rate"] else "fell"
    verdict = ("so this check points the same way" if l["rate"] > e["rate"] and a["p"] < 0.20 else
               "so this check doesn't settle it" if l["rate"] > e["rate"] else "so this check points the other way")
    return (f'Second check, official counts: on the southern NSW coast itself (the {a["areas"]} small areas whose center is within 15 km of the sea, Port Macquarie to '
            f'Eden), residents grew from {a["pop_2001"] / 1e6:.2f} million in 2001 to {a["pop_2024"] / 1e6:.2f} million in 2024 ({a["pop_growth"]:.2f} times). '
            f'Bites per million residents a year {went} from {e["rate"]:.2f} in 2001–2010 to {l["rate"]:.2f} from {l["years"][:4]} to {MON[a["last_month"] - 1] + " " if a["last_month"] < 12 else ""}{a["last_year"]} '
            f'({e["bites"]} and {l["bites"]} bites; {pf(a["p"])}), {verdict}. (Population: {A("https://www.abs.gov.au/statistics/people/population/regional-population/latest-release", "Australian Bureau of Statistics, Regional population")}, CC BY 4.0.)')
def tigerC45(D):
    c = D["newclaims"]["c45"]; e, l = c["early"], c["late"]
    return (f'Early result (exploratory): {c["son"]} of {c["n"]} tiger shark incidents in Hawaii ({c["first"]}–{c["last"]}) came in September to November '
            f'({c["son_pct"]}%, where a quarter of the year gives 25%; {pf(c["p_season"])}), {c["by_month"][9]} of them in October. That share was {e["pct"]}% up to 2010 '
            f'({e["son"]} of {e["n"]}) and {l["pct"]}% since ({l["son"]} of {l["n"]}; {pf(c["p"])}).' + ("" if D.get("freetests", {}).get("c45") else " The test against autumn sea temperature hasn\'t been run yet.") + f' ({HDL}.)')
def gearC46(D):
    c = D["newclaims"]["c46"]; a, r = c["all"], c["recent"]; o = a["other_by"]
    part = lambda k: f'{o[k]["n"]:,} {k} ({o[k]["alive_pct"]}% found alive)'
    ratio = lambda g: a["gear"][g]["other"] / a["gear"][g]["target"]
    return (f'Early result: from {c["first"]} to {c["last"]}, Queensland\'s nets and drumlines caught {a["target"]:,} tiger, bull and white sharks and {a["other"]:,} other animals, '
            f'so {a["pct_other"]}% of the catch was something else: {part("other sharks")}, {part("rays, fish and others")}, {part("turtles")} and {part("dolphins and whales")}. '
            f'In the last 10 years ({c["recent_from"]}–{c["last"]}) the share was {r["pct_other"]}%. Nets caught {ratio("net"):.1f} other animals for every target shark, drumlines {ratio("drum"):.1f}. '
            f'This counts what the gear catches; whether it reduces bites is <a href="#c20">C20</a>. ({QLD}, CC BY 4.0.)')
def ensoC32(D):
    c = D["newclaims"]["c32"]
    return (f'First look: El Niño and La Niña don\'t explain the extra warm months. Off Sydney, the number of months a year at 19°C or warmer rose by about '
            f'{c["per_decade"]} a decade from {c["first"]} to {c["last"]}. With that rise taken out, the link with the year\'s mean El Niño index is r = {c["r"]:.2f} ({pf(c["p"])}): '
            f'El Niño years ran {c["nino"]["months"]:+.1f} months against the trend ({c["nino"]["n"]} years) and La Niña years {c["nina"]["months"]:+.1f} ({c["nina"]["n"]} years). '
            'This rules out one natural swing, not all of them. (HadISST, Met Office; the El Niño index is built from the same record.)')

OSM = A("https://www.openstreetmap.org/copyright", "OpenStreetMap")
def F(D, k): return D["freetests"][k]
def sstC45(D):
    c = F(D, "c45"); w, k = c["warm"], c["cool"]
    return (f'Sea temperature check: in years when Hawaii\'s autumn sea ran warmer than the median, {w["pct"]}% of tiger shark incidents ({w["son"]} of {w["n"]}) came in September to November, '
            f'against {k["pct"]}% in cooler autumns ({k["son"]} of {k["n"]}; {pf(c["p"])}, {c["years"]} years). The difference points the claim\'s way but is not settled. '
            f'({HDL}; {A("https://www.ncei.noaa.gov/products/optimum-interpolation-sst", "NOAA OISST")} around five islands.)')
def natC32(D):
    c = F(D, "c32"); m = c["models"]
    return (f'First look with climate models: in the {len(m)} models in the public CMIP6 archive run both with and without human emissions, the sea off Sydney averaged '
            f'{c["all"]} months a year at 19°C or warmer in 1991–2014 with all causes included, and {c["natural"]} with natural causes only, from {c["base"]} in the 1950–1979 average year. '
            f'The difference points the claim\'s way, but the real sea had {c["observed"]} warm months a year in 1991–2014, so the models reproduce only a small part of the rise. '
            'Coarse global models are known to under-represent the strengthening East Australian Current, and so few models can\'t settle it. '
            f'({A("https://pangeo-data.github.io/pangeo-cmip6-cloud/", "CMIP6 via Pangeo")}, CC BY 4.0; HadISST, Met Office.)')
def landC33(D):
    c = F(D, "c33"); ok = [r for r in c["areas"] if r.get("cleared_pct") is not None]
    top = sorted(ok, key=lambda r: -r["rise"])[:2]; bot = sorted(ok, key=lambda r: r["rise"])[:2]
    f = lambda r: f'{r["area"]} ({r["river"]}: {r["rise"]:.1f} times, {r["cleared_pct"]}% cleared)'
    lead = {"Early yes": "the high-river rise is larger where catchments are more cleared", "Leans yes": "the rise may be larger where catchments are more cleared",
            "Unclear": "no clear link between the rise and how cleared the catchment is", "Early no": "the rise is smaller, not larger, where catchments are more cleared",
            "Leans no": "the rise may be smaller where catchments are more cleared"}.get(G.show(G.grade("c33", D)[1]), "see the grade above")
    return (f'Early result (exploratory): {lead}. In {c["n"]} Queensland shark-control areas, each compared with its main river, bull shark catches rose in the river\'s high-flow months in '
            f'{c["rises"]} of {c["n"]}. The rise was largest at {f(top[0])} and {f(top[1])}, and smallest at {f(bot[0])} and {f(bot[1])} (rank correlation {f"{c['rho']:+.2f}".replace("-", "−")}, {pf(c["p"])}). '
            'The most cleared catchments are also the largest and most dammed rivers, so cleared land and river size can\'t be told apart with so few areas. '
            f'({QLD}; {WDO}; {A("https://www.hydrosheds.org/products/hydrobasins", "HydroBASINS")}; {A("https://esa-worldcover.org/", "ESA WorldCover 2021")}, CC BY 4.0.)')
def rampC34(D):
    c = F(D, "c34"); a, b, o = c["all"], c["bull"], c["open_coast"]
    return (f'Early result (exploratory): bites are no closer to boat ramps than the beaches around them. Of {a["n"]} unprovoked bites, {a["pct"]}% were closer to a boat ramp or '
            f'fish-cleaning table than the typical beach within 50 km ({pf(a["p"])}; a half would mean no link). For bull sharks it was {b["pct"]}% of {b["n"]} ({pf(b["p"])}), and on open coast '
            f'{o["pct"]}% of {o["n"]}. Compared with random coastline instead of beaches, bites looked much closer to ramps, but that only showed that both are where people are. '
            f'({OSM} ramps and {c["beaches"]:,} beaches, ODbL; {ASIDL}.)')
def canalC35(D):
    c = F(D, "c35"); b, n = c["built"], c["natural"]
    return (f'Early result (exploratory): no sign that built-up estuaries hold bull sharks longer. Listening stations in built-up estuaries (Sydney Harbour, Georges River, Port Hacking, '
            f'the Logan and the Sunshine Coast rivers) picked up a tagged bull shark in {b["pct"]}% of the {b["months"]} months they were in the water, and stations in natural estuaries on the same coast '
            f'(the Clarence, Kalang-Bellinger, Shoalhaven and Wallis Lake) in {n["pct"]}% of {n["months"]} ({pf(c["p"])}). Which estuary counts as built-up was set by hand, and the months '
            f'a station was in the water are known only from stations that heard a tagged animal. ({A("https://animaltracking.aodn.org.au/", "IMOS Animal Tracking")}, CC BY 4.0.)')
def droneC50(D):
    d = D["drones"]; P = {p["key"]: p for p in d["periods"]}; s = d["summer_2024_25"]
    per = lambda p: p["sharks"] / p["flights"] * 1000
    hrs = lambda p: p["sharks"] / (p["hours"] if p.get("hours") else p["flights"] * p["mins_per_flight"] / 60) * 1000
    a, b = P["2023-24"], P["2024-25"]; early = max(per(P["2017-21"]), per(a)); late = min(per(P[k]) for k in ("2024-25", "2025-26", "2026-07-08"))
    lead = ("First look: more sharks per flight since 2024–25, but the figures are not like for like. " if late > 1.5 * early else
            "First look: no clear change in sharks per flight, and the figures are not like for like. ")
    rates = ", ".join(f'{per(p):.0f} in {p["long"]}' for p in d["periods"][1:-1])
    return (lead + f'From published totals, drones off New South Wales saw about {per(P["2017-21"]):.0f} sharks per 1,000 flights in {P["2017-21"]["long"]}, {rates} and '
            f'{per(d["periods"][-1]):.0f} in {d["periods"][-1]["long"]}. Between {a["label"]} and {b["label"]}, flights rose from about {a["flights"]:,} to about {b["flights"]:,} while sharks seen rose from '
            f'{a["sharks"]:,} to {b["sharks"]:,}, so more flights alone do not explain that step. Per 1,000 flying hours, where hours or flight length were given: about {hrs(P["2017-21"]):.0f} in 2017–2021, '
            f'{hrs(a):.0f} in {a["label"]}, {hrs(s):.0f} in the summer of 2024–25 and {hrs(P["2026-07-08"]):.0f} in July and August 2026. '
            f'What these can\'t show: each total comes from an announcement with its own dates, beaches and counting rule ({a["label"]} is {a["sharks"]} sharks in one and '
            f'{d["second_count_2023_24"]} sightings in another); the same shark can be counted more than once; and drones, cameras and spotting software have changed. '
            f'Of {s["sharks"]} sharks seen in the summer of 2024–25, {s["unknown"]} were not identified to species. ('
            + " · ".join(A(p["url"], p["src"]) for p in d["periods"]) + " · " + A(s["url"], s["src"]) + ".)")
def iodC51(D):
    t = D["iod"]["tiger_aus"]; a, f, h, m = t["all"], t["found"], t["held"], t["months"]
    vs = lambda x: f'{x["pos"]} of {x["n"]} against about {x["pos_exp"]} expected ({pf(x["p"])})'
    up = a["p"] < .05 and a["ratio"] > 1; solid = m["all"]["p"] < .05 and m["all"]["ratio"] > 1
    lead = ("First look: more bites in positive-dipole months, counted either way. " if up and solid else
            "First look: more bites in positive-dipole months, but a few single events carry it. " if up else "First look: no clear link. ")
    place = {"QLD": "Queensland", "NSW": "New South Wales", "WA": "Western Australia", "NT": "the Northern Territory", "SA": "South Australia", "VIC": "Victoria", "TAS": "Tasmania"}
    word = lambda n: NUMW.get(n, str(n)).lower()
    runs = [f'{word(n)} came off {place.get(st, st)} in {MON[mo - 1]} {y}' for y, mo, st, n in t["runs_pos"]]
    return (lead + f'Of {a["n"]} unprovoked tiger shark bites around Australia since {t["first"]}, {t["qld"]} of them off Queensland, {a["pos"]} came in months when the Indian Ocean Dipole was positive (index +0.4 or above), '
            f'against about {a["pos_exp"]} expected from the same calendar months in the same decade ({pf(a["p"])}). '
            f'The pattern was first seen in bites before {t["split"]}: {vs(f)}. It showed again from {t["split"]} on, years that played no part in finding it: {vs(h)}. '
            + (f'But bites in the same state and month are often one event or one run: {_and(runs)}. ' if runs else "")
            + f'Counting each state and month once, it is {vs(m["all"])}; before {t["split"]}, {vs(m["found"])}; since, {vs(m["held"])}. '
            'No mechanism is known, and this was one of 72 comparisons of this kind run together, where a few would look this strong by luck. ')

def ninoC49(D):
    e = D["enso"]; c = e["white_nsw"]; a, s, r, b, now = c["nino"], c["strong"], c["rest"], c["bull"]["nino"], c["now"]
    my = lambda v: f"{MON[int(v[5:7]) - 1]} {v[:4]}"
    vs = lambda x: f'{x["obs"]} against about {x["exp"]} expected ({pf(x["p"])})'
    num = lambda n: "seven" if n == 7 else NUMW.get(n, str(n)).lower()
    up = a["p"] < .05 and a["ratio"] > 1; holds = r["nino"]["p"] < .05 and r["nino"]["ratio"] > 1
    lead = ("First look: more bites in El Niño months, with or without 2015 and 2016. " if up and holds else
            "First look: more bites in El Niño months, but one run of bites carries it. " if up else "First look: no clear link. ")
    bull_up = b["p"] < .05 and b["ratio"] > 1
    txt = (lead + f'Of {c["n"]} unprovoked white shark bites off New South Wales since {e["first"][:4]}, {a["obs"]} came in El Niño months (index +0.5 or above), '
           f'against about {a["exp"]} expected from the same calendar months in the same decade ({pf(a["p"])}). In strong El Niño months (+1.5 or above) it was {vs(s)}, '
           f'spread over {num(c["strong_events"]["with_bites"])} of the {num(c["strong_events"]["all"])} El Niños that reached that strength in this index. '
           f'But {c["run"]["n"]} of the {c["n"]} bites came in 2015 and 2016, {c["run"]["north"]} of them on the North Coast, and those years take in the strong El Niño of 2015–16. '
           f'With those two years left out, El Niño months have {vs(r["nino"])} and strong months {vs(r["strong"])}. '
           + ("Bull shark bites rise too: " if bull_up else "Bull shark bites show no such rise: ")
           + f'{b["obs"]} of {c["bull"]["n"]} off NSW in El Niño months against about {b["exp"]} expected ({pf(b["p"])}). '
           'Bites that come in runs are not independent of each other, so these tests overstate how sure the result is. ')
    if now["months"]:
        k = now["observed"]
        txt += (f'The 2026–27 El Niño so far: its strong months from {my(now["months"][0])} to {my(now["months"][-1])} have {k} white shark bite{"" if k == 1 else "s"} off NSW, '
                f'against {now["expected"]} in the same months of an average year from 2016 to 2025 (database to {my(now["db_to"])}). ')
    else:
        txt += f'The 2026–27 El Niño is not in the test yet: the index used here runs to {my(e["last"])}. '
    return txt + f'({ASIDL}, CC BY 4.0; El Niño index from HadISST.)'
def stormC48(D):
    c = D["storm"]; k = c["catch"]; g = k["groups"]; tg = c["tags"]; b, ti = tg["bull"], tg["tiger"]; cy = c.get("cyclones") or {}
    my = lambda v: f"{MON[int(v[5:7]) - 1]} {v[:4]}"
    rng = lambda x: f'{x["ratio"]:.2f} times the rate on ordinary days nearby (95% range {x["lo"]:.2f} to {x["hi"]:.2f})'
    one = lambda x: f'{x["before"]["ratio"]:.2f} ({x["before"]["lo"]:.2f} to {x["before"]["hi"]:.2f}; {x["sharks"]} sharks, {x["events"]} events)'
    inside = lambda x: x["before"]["lo"] <= 1 <= x["before"]["hi"]
    rest = {n: x for n, x in tg.items() if n not in ("bull", "tiger")}; out = [n for n, x in tg.items() if not inside(x)]
    none = all(inside(g[q]) for q in ("all", "tiger", "bull", "other")) and not out
    lo_n, hi_n = (min(rest, key=lambda n: rest[n]["before"]["ratio"]), max(rest, key=lambda n: rest[n]["before"]["ratio"])) if rest else (None, None)
    txt = (("First look: no sign of it. " if none else "First look: mixed. ")
           + f'Queensland\'s shark-control gear in the Great Barrier Reef marine parks caught {k["sharks"]:,} sharks from {my(k["from"])} to {my(k["to"])}, each with its date. '
           f'In the three days before air pressure fell into its lowest {c["pct"]}% for the place and season ({g["all"]["events"]} events at {len(k["areas"])} areas), catches ran at {rng(g["all"]["before"])}'
           + (", and tiger, bull and other sharks each showed no clear change. " if all(inside(g[q]) for q in ("tiger", "bull", "other")) else ". ")
           + f'Tagged sharks don\'t depend on gear being in the water. On listening stations around Australia, {len(tg)} species had enough tagged sharks to test ({sum(x["sharks"] for x in tg.values()):,} sharks in all). '
           f'The number heard each day in the three days before a low, against ordinary days: bull sharks {one(b)}; tiger sharks {one(ti)}')
    if rest: txt += f'; the other {len(rest)} species ran from {rest[lo_n]["before"]["ratio"]:.2f} ({lo_n}) to {rest[hi_n]["before"]["ratio"]:.2f} ({hi_n})'
    txt += (". A value of 1.00 means no change, and every range includes it. " if not out else
            f'. The range excludes 1.00 for {" and ".join(out)}; with {len(tg)} species tested, one falling outside by chance would not be surprising. ')
    ta, ca = cy.get("tags_all"), cy.get("catch")
    if ta:
        txt += (f'Tropical cyclones tell the same story. In the three days before a cyclone came within {cy["km"]} km of a listening area ({ta["events"]} cases, each one species at one area), tagged sharks of all species were heard at '
                f'{ta["before"]["ratio"]:.2f} times the ordinary rate ({ta["before"]["lo"]:.2f} to {ta["before"]["hi"]:.2f}), then {ta["during"]["ratio"]:.2f} as it passed and {ta["after"]["ratio"]:.2f} in the days after: '
                + ("no fewer than usual at any stage, so no sign of sharks leaving ahead of it" if ta["before"]["ratio"] >= 0.95 else "fewer than usual before it")
                + (f'. Catches before {ca["events"]} cyclone approaches ran at {ca["before"]["ratio"]:.2f} times ({ca["before"]["lo"]:.2f} to {ca["before"]["hi"]:.2f}), too few events to say. ' if ca else ". "))
    txt += (f'In days 3 to 7 after a low, tiger shark catches ran at {g["tiger"]["after"]["ratio"]:.2f} times ordinary days ({g["tiger"]["after"]["lo"]:.2f} to {g["tiger"]["after"]["hi"]:.2f}), which fits {A("#c28", "C28")}. '
            'Limits: most pressure lows are not cyclones; gear is pulled or left unchecked ahead of cyclones; receivers hear less in rough water; and a shark heard near a receiver says it was there, not where it went next. '
            f'(Catches: {A("https://www.data.qld.gov.au/dataset/qld-shark-control-program-catch-statistics-great-barrier-reef-marine-park", "Queensland Shark Control Program")}; '
            f'tags: {A("https://animaltracking.aodn.org.au/", "IMOS Animal Tracking")}; pressure: {A("https://coastwatch.pfeg.noaa.gov/erddap/griddap/erdNavgem05DPres.html", "US Navy NAVGEM")}, via NOAA; '
            f'cyclone tracks: {A("https://www.ncei.noaa.gov/products/international-best-track-archive", "IBTrACS")}.)')
    return txt

def reefC42(D):
    c = F(D, "c42"); p = c["periods"]
    lim = lambda x: f'{abs(x["median_limit"]):.0f}°S'
    return (f'First look: the southern limit of {c["species"]} tropical reef fish off eastern Australia moved from about {lim(p[0])} in {p[0]["years"]} to {lim(p[1])} in {p[1]["years"]} '
            f'and {lim(p[2])} in {p[2]["years"]}, counting each species against all fish records in the same area to allow for where people look. That is much further than the '
            'half-year 19°C line has moved. Early records are few, many of these fish are young strays carried south each summer rather than settled populations, and reporting grew after 2009. '
            f'({A("https://www.ala.org.au/", "Atlas of Living Australia")}, counts of records only.)')

PARAS = {"mhwC19": (mhwC19, ("mhw",)), "bwC6": (bwC6, ("beachwatch",)), "plumeC6": (plumeC6, ("rivers", "harbour")),
         "qldC6": (qldC6, ("tigerqld",)), "wkC18": (wkC18, ("exposure", "beachday")), "whaleC5": (whaleC5, ("whales",)),
         "whitecoolC5": (whitecoolC5, ("whitecool",)), "chlC4": (chlC4, ("chlorophyll",)), "tideC24": (tideC24, ("tides",)),
         "tigerC28": (tigerC28, ("tigerqld", "tigerrain")), "upC29": (upC29, ("upwelling",)),
         "stationsC16": (stationsC16, ("imos",)), "juvC30": (juvC30, ("imos",)), "sealC31": (sealC31, ("newdata",)), "linesC47": (linesC47, ("lines",)), "maC25": (maC25, ()), "smartC1": (smartC1, ("newdata",)), "smartC16": (smartC16, ("newdata",)),
         "shareC1": (shareC1, ("catchshare",)), "projC3": (projC3, ("proj",)),
         "tagsC25": (tagsC25, ("tags_sa",)), "dailyC25": (dailyC25, ("daily",)), "tagtempC25": (tagtempC25, ("tagtemp",)), "sizeC43": (sizeC43, ("size",)),
         "survC44": (survC44, ("newclaims",)), "absC18": (absC18, ("abspop",)), "tigerC45": (tigerC45, ("newclaims",)), "gearC46": (gearC46, ("newclaims",)), "ensoC32": (ensoC32, ("newclaims",)),
         "sstC45": (sstC45, ("freetests",)), "natC32": (natC32, ("freetests",)), "landC33": (landC33, ("freetests",)),
         "rampC34": (rampC34, ("freetests",)), "canalC35": (canalC35, ("freetests",)), "reefC42": (reefC42, ("freetests",)), "stormC48": (stormC48, ("storm",)), "ninoC49": (ninoC49, ("enso",)), "droneC50": (droneC50, ("drones",)), "iodC51": (iodC51, ("iod",))}

def hawaiiC6(D):
    h = D["hawaii"]
    return (f'Hawaii ({h["first"]}–{h["last"]}): the water was turbid or muddy at {h["tiger_murky_pct"]}% of tiger shark bites ({h["tiger_murky"]} of {h["tiger_clarity_n"]}) '
            f'and {h["other_murky_pct"]}% of bites by other identified sharks ({h["other_murky"]} of {h["other_clarity_n"]}; p = {h["p_murky"]:.2f}), '
            + ("so murky water isn't special to tiger sharks there." if h["p_murky"] >= 0.05 else
               "so murky water does stand out for tiger sharks there." if h["tiger_murky_pct"] > h["other_murky_pct"] else "so tiger shark bites come in clearer water there."))

def hawaiiC24(D):
    a, t = D["lunar"]["hawaii_all"], D["lunar"]["hawaii_tiger"]
    return f'Hawaii {"agrees" if a["p"] >= 0.05 else "differs"}: {a["near"]} of {a["n"]} bites ({a["near_pct"]}%; p = {a["p"]:.2f}), and {t["near"]} of {t["n"]} tiger shark bites'

SENTENCES = [(re.compile(r"Hawaii \(\d{4}–\d{4}\): the water was turbid or muddy at .*?(?:so murky water isn't special to tiger sharks there|so murky water does stand out for tiger sharks there|so tiger shark bites come in clearer water there)\."), hawaiiC6, ("hawaii",)),
             (re.compile(r"Hawaii (?:agrees|differs): \d+ of \d+ bites \(\d+%; p = [\d.]+\), and \d+ of \d+ tiger shark bites"), hawaiiC24, ("lunar",))]

CLS = {"early": "cstat early", "ruled": "cstat ruled", "look": "cstat look", "nt": "cstat nt", "open": "cstat",
       "supported": "cstat sup", "strong": "cstat strong"}

def apply_grades(html, D):
    def one(m):
        cid = m[1]
        try: st, lab = G.grade(cid, D)
        except (KeyError, TypeError): return m[0]  # data for this claim not built yet: keep the page as it is
        return f'<article class="claim" id="{cid}" data-status="{st}">' + m[2] + f'<span class="{G.css(st, lab)}">{G.show(lab)}</span>'
    return re.sub(r'<article class="claim" id="(c\d+)" data-status="\w+">(.{0,240}?)<span class="cstat[^"]*">[^<]*</span>', one, html, flags=re.S)

NEXT = ("open", "nt")
def split_claims(html):
    """Claims with a result come first, in their groups; claims still waiting for data follow, in the same groups."""
    a = html.find('<h3 class="cgroup">')
    if a < 0 or 'id="h-next"' in html: return html
    end = html.index("\n  </section>", a)
    region = html[a:end]
    parts = re.split(r'(<h3 class="cgroup">.*?</h3>)', region, flags=re.S)[1:]
    groups = [(parts[i], re.findall(r'<article class="claim" id="c\d+" data-status="(\w+)">.*?</article>', parts[i + 1], re.S),
               re.findall(r'(<article class="claim" id="c\d+" data-status="\w+">.*?</article>)', parts[i + 1], re.S)) for i in range(0, len(parts), 2)]
    def block(head, arts, cls):
        return f'    {head}\n    <div class="{cls}">\n      ' + "\n      ".join(arts) + "\n    </div>\n" if arts else ""
    done = "".join(block(h, [x for st, x in zip(sts, arts) if st not in NEXT], "claims") for h, sts, arts in groups)
    wait = "".join(block(h, [x for st, x in zip(sts, arts) if st in NEXT], "claims next") for h, sts, arts in groups)
    n_done = sum(st not in NEXT for _, sts, _ in groups for st in sts); n_wait = sum(st in NEXT for _, sts, _ in groups for st in sts)
    out = (f'<h3 class="splith" id="h-results">Results so far</h3>\n    <p class="sub"><span class="num">{n_done} / {n_done+n_wait}</span> claims with a first look or a result</p>\n' + done +
           f'    <h3 class="splith" id="h-next">Next to test</h3>\n    <p class="sub"><span class="num">{n_wait} / {n_done+n_wait}</span> claims waiting for data</p>\n' + wait)
    return html[:a] + out.rstrip("\n") + html[end:]

def _n(x): return f"{x:,}"
def what_we_know(D):
    """Home panel: a few results per kind of evidence, strongest evidence first. Every number comes from the data files."""
    def row(cid, text):
        st, lab = G.grade(cid, D)
        return f'<li><a href="#{cid}"><span class="wk-t">{text}</span><span class="{G.css(st, lab)}">{G.show(lab)}</span></a></li>'
    sy = D["tagtemp"]["sydney"]; z = D["size"]["main"]["by_shark"]; c16 = D["imos"]["c16"]; q = D["tigerqld"]["bull"]
    cols = [
        ("top", "Measured or tracked on sharks", "From tags", [
            ("c25", f'Large bull sharks leave Sydney Harbour before winter. Their tags recorded {sy["below19"]} {"day" if sy["below19"] == 1 else "days"} below 19°C in {_n(sy["shark_days"])}.'),
            ("c43", f'Small bull sharks stay in rivers through winter: {z["small"]["winter_sharks"]} of {z["small"]["sharks"]} small tagged sharks were detected then, against {z["large"]["winter_sharks"]} of {z["large"]["sharks"]} large ones.'),
            ("c16", f'Tagged bull sharks now leave Sydney around {c16["recent"]}, against {c16["early"]} in 2010–2013. The shift fades at long-running stations.')]),
        ("", "Catch with the effort recorded", "From shark-control catches", [
            ("c6", f'When rivers run high, shark-control gear catches {q["ratio"]:.2f} times as many bull sharks.'),
            ("c1", "Bull shark catch rates at Queensland's southern beaches show no clear rise."),
            ("c5", "White shark bites on the NSW north coast don't peak when humpbacks migrate past.")]),
        ("", "Bite records, stand-ins, models", "From bite records", [
            ("c19", "White shark bites come more often in unusually warm months, though a day-by-day check did not clearly agree."),
            ("c24", "Bites don't cluster around the full or new moon."),
            ("c29", "Cold upwelling doesn't appear to bring more white shark incidents. People also avoid that water.")])]
    body = "".join(f'<section class="wk-col {c}"><span class="wk-k">{k}</span><h3>{h}</h3><ul>{"".join(row(*r) for r in rows)}</ul></section>' for c, k, h, rows in cols)
    return ('<h3 class="blockh wk-h">What we know so far</h3><p class="sub" style="margin:0">Strongest evidence first. '
            'Each line links to its claim, with the test, the numbers and what would change it.</p>'
            f'<div class="wk">{body}</div><p class="hcta" style="margin-top:18px"><a class="ghbtn" href="#h-agenda">See all the claims</a></p>')
WK_NEED = ("tagtemp", "size", "imos", "tigerqld")

def ready(fn, D):  # a result file from before a test was added lacks its fields until the next run
    try: fn(D); return True
    except (KeyError, TypeError): return False

def fill(html, D, history=None):
    html = split_claims(apply_grades(html, D))
    if all(k in D for k in WK_NEED) and ready(what_we_know, D):
        html = re.sub(r'(<div id="wk" class="wkwrap">).*?(</div>)', lambda m: m.group(1) + what_we_know(D) + m.group(2), html, count=1, flags=re.S)
    H = X.load_history() if history is None else history
    def wts(m):
        try: body = X.block(m[1], D, H)
        except (KeyError, TypeError): return m[0]
        return f'<section class="wts" id="wts-{m[1]}"' + (f'><h5>Where this stands</h5><dl>{body}</dl></section>' if body else ' hidden></section>')
    html = re.sub(r'<section class="wts" id="wts-(c\d+)"[^>]*>.*?</section>', wts, html, flags=re.S)
    for pid, (fn, need) in PARAS.items():
        if all(k in D for k in need) and ready(fn, D):
            html = re.sub(rf'(<p class="agres" id="{pid}">).*?(</p>)', lambda m: m.group(1) + fn(D) + m.group(2), html, count=1, flags=re.S)
    for pat, fn, need in SENTENCES:
        if all(k in D for k in need) and (need != ("lunar",) or "hawaii_all" in D["lunar"]):
            html = pat.sub(lambda m: fn(D), html, count=1)
    return html

# One short question per claim for the card face (approved 24 Nov 2026). The full "Decision it informs" wording stays inside
# the card on the claim's own page; on the card face it is hidden so the card says one thing.
QUESTION = {
 "c1": "How far south should shark safety reach?", "c3": "Will Victoria need to plan for bull sharks?",
 "c4": "Does shark season now run into autumn?", "c5": "When do white sharks pass the north coast?",
 "c29": "Can an ocean forecast flag white shark days?", "c30": "When do young white sharks arrive at Stockton Beach?",
 "c31": "Do seal colonies need extra shark watch?", "c47": "Is the 19°C line moving on other coasts too?", "c16": "When does bull shark season end?",
 "c22": "Does the 19°C rule work in other countries?", "c25": "Do tagged sharks follow the 19°C rule too?",
 "c23": "When and where do white sharks gather in California?", "c38": "More bull sharks, or the same sharks moving south?",
 "c42": "Is the whole ocean moving south, not just sharks?", "c43": "Do bull sharks stay in rivers through winter?",
 "c6": "How long after rain should you stay out?", "c28": "After rain, is it bull sharks or tiger sharks?",
 "c48": "Do sharks move before a storm arrives?", "c49": "Does El Niño bring more white shark bites off NSW?", "c51": "Does a positive dipole bring more tiger shark bites?",
 "c50": "Are drones seeing more sharks, or just flying more?",
 "c7": "Do strong-current years bring more bites?", "c26": "Do positive-dipole years bring more bites?",
 "c32": "Is the longer season here to stay?", "c33": "Does what's upstream change what's at the river mouth?",
 "c8": "When are tiger sharks near turtle beaches?", "c17": "Should we watch where the baitfish go?",
 "c18": "Are bites rising, or just crowds?", "c19": "Do heatwaves bring sharks and people together?",
 "c27": "Does cage-diving bait change shark behavior?", "c24": "Should the moon be on the warning sign?",
 "c45": "When is Hawaii's tiger shark season?", "c40": "Do people actually follow beach closures?",
 "c34": "Do fish scraps draw sharks to shore?", "c35": "Do canal estates need their own signs?",
 "c36": "Does baitfish fishing change where sharks feed?", "c41": "Which estuaries raise the next generation of sharks?",
 "c9": "Where should bleeding kits go?", "c10": "Which drones actually spot sharks?",
 "c11": "Does a surf leash make a good tourniquet?", "c12": "Kits or patrol hours: which does more?",
 "c44": "Is the biggest gain in rescue and first aid?", "c13": "Which beaches need kits and patrols first?",
 "c14": "Do bite-resistant wetsuits work?", "c15": "Do board lights keep sharks away?",
 "c20": "Keep, change or replace each beach's nets?", "c21": "When should SMART drumlines be in the water?",
 "c46": "What does each type of gear catch?", "c39": "What does a shark alert really tell you?"}
def decisions(html):
    """Each claim card shows its question under the title; the 'Decision it informs' row inside the card is hidden there
    so the card doesn't say it twice. Both stay in the markup: check19 reads them, and the claim's own page shows the row."""
    def one(m):
        a = m.group(0); cid = m.group(1); d = re.search(r"<dt>Decision it informs</dt><dd>.*?</dd>", a, re.S)
        if not d or cid not in QUESTION: return a
        a = a.replace(d.group(0), d.group(0).replace("<dt>", '<dt class="dec">').replace("<dd>", '<dd class="dec">'), 1)
        return a.replace("</h4>", f'</h4><span class="cfor"><b>Helps answer:</b> {html_escape(QUESTION[cid])}</span>', 1)
    return re.sub(r'<article class="claim" id="(c\d+)"[\s\S]*?</article>', one, html)
from html import escape as html_escape

# Larger studies: claims that test one question together. The cards stay in their groups; each one names its study,
# and the Research page lists every study with its claims and their current grades.
STUDIES = {"climate": dict(title="Can a climate outlook warn of a shark season ahead?", short="Climate outlook",
    intro="El Niño, La Niña and the Indian Ocean Dipole can be forecast months ahead. If they moved bites or the warm season, shark advice could be set before summer. Five claims test that: two on each side of the country, and one on tiger sharks around it.",
    claims=[("c49", "El Niño and white shark bites off New South Wales"), ("c7", "La Niña, the warm current and bull shark bites off Western Australia"),
            ("c26", "The Indian Ocean Dipole and bites off Western Australia"), ("c51", "The Indian Ocean Dipole and tiger shark bites around Australia"),
            ("c32", "El Niño, La Niña and Sydney's extra warm months")])}
def _and(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
def studies(html, D):
    """Fill the studies panel, and add each study's name to its claims' cards (on the face and as the first row inside)."""
    panel = ""
    for sid, s in STUDIES.items():
        ids = [c for c, _ in s["claims"]]; rows = ""
        for cid, label in s["claims"]:
            try: st, lab = G.grade(cid, D); chip = f'<span class="{G.css(st, lab)}">{G.show(lab)}</span>'
            except (KeyError, TypeError): chip = ""
            rows += f'<li><a href="#{cid}"><span class="cid">{cid.upper()}</span><span class="st-t">{html_escape(label)}</span>{chip}</a></li>'
        panel += (f'<article class="study" id="study-{sid}"><div class="kicker">Study · {len(ids)} claims</div><h4>{html_escape(s["title"])}</h4>'
                  f'<p>{html_escape(s["intro"])}</p><ul>{rows}</ul></article>')
        for cid in ids:
            others = _and([f'<a href="#{o}">{o.upper()}</a>' for o in ids if o != cid]); plain = _and([o.upper() for o in ids if o != cid])
            def one(m, cid=cid, others=others, plain=plain, sid=sid, s=s):
                a = m.group(0)
                a = a.replace('</span><span class="cmore"', f'<br><b>Study:</b> {html_escape(s["short"])}, with {plain}</span><span class="cmore"', 1) if 'class="cfor"' in a else a
                return a.replace('<dl class="cdl">', f'<dl class="cdl"><dt>Study</dt><dd><a href="#study-{sid}">{html_escape(s["title"])}</a> Tested together with {others}.</dd>', 1)
            html = re.sub(rf'<article class="claim" id="{cid}"[\s\S]*?</article>', one, html, count=1)
    return re.sub(r'(<div id="studies" class="studies">).*?(</div>)', lambda m: m.group(1) + panel + m.group(2), html, count=1, flags=re.S)

"""/fathom: the record for each stretch of coast, month by month, and what has been tested there.
Reads src/coastmonth.json (coastmonth19.py, weekly). Every number on these pages comes from that file or from a claim's
current grade, so nothing here is written by hand. No forecast, no score for a beach or a day, no live readings."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
MON = "January February March April May June July August September October November December".split()
STATE = {"NSW": "New South Wales", "QLD": "Queensland", "WA": "Western Australia", "SA": "South Australia", "VIC": "Victoria", "TAS": "Tasmania", "NT": "Northern Territory"}
# Claims whose own wording names a coast. Others that cover the whole country are listed for every coast.
ON = {"NSW": ["c16", "c49", "c50", "c4", "c17"], "QLD": ["c46"], "WA": ["c7", "c26"]}
ON_COAST = {"NSW North Coast": ["c5"], "Mid North Coast & Hunter": ["c18"], "Sydney & Central Coast": ["c18", "c32"], "NSW South Coast": ["c18", "c3"],
            "Gold Coast": ["c1"], "Sunshine Coast & Moreton Bay": ["c1"], "Victoria": ["c3"]}
ALL = ["c6", "c19", "c51", "c44"]
CSS = """  <style>
.fy{min-width:540px}.fy th,.fy td{padding:8px}.fy td{white-space:nowrap}.fy td.n{font-variant-numeric:tabular-nums;text-align:right}.fy th.n{text-align:right}
.fy .fb{display:inline-block;height:10px;border-radius:0 4px 4px 0;background:var(--cold);vertical-align:middle;margin-right:8px}
.fnav a{display:inline-flex;align-items:center;min-height:24px}
.fy td:last-child{color:inherit}.fy tr.tot td,.fy tr.tot th{border-top:2px solid var(--rule);font-weight:600}
.fl{list-style:none;padding:0;margin:8px 0;display:grid;gap:10px}.fl li{display:grid;grid-template-columns:3.2em 1fr;gap:4px 10px;align-items:baseline;max-width:none}
.fl .cstat{justify-self:start;grid-column:2}.fl a{font-weight:600}
.fc{list-style:none;padding:0;margin:8px 0 24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}
.fc a{display:block;border:1px solid var(--rule);border-radius:12px;padding:12px 14px;text-decoration:none;min-height:44px}.fc b{display:block;font:700 17px/1.3 var(--f-display);color:var(--ink)}
.fc span{font-size:14px;color:var(--muted)}
  </style>
"""
num = lambda n: "no one two three four five six seven eight nine".split()[n] if n <= 9 else f"{n:,}"
def join(a): return a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1]
def ym(s): return f"{MON[int(s[5:7]) - 1]} {s[:4]}"

def build(D, CLAIMS, write, page, esc, badge):
    f = os.path.join(HERE, "coastmonth.json")
    if not os.path.exists(f): return []
    J = json.load(open(f, encoding="utf-8")); since = J["since"]; to = ym(J["bites_to"]); written = []
    bull = D.get("species", {}).get("bull", {})
    def claims(ids):
        rows = "".join(f'<li><a href="/claims/{c}">{CLAIMS[c]["label"]}</a><span>{esc(CLAIMS[c]["title"])}</span>{badge(CLAIMS[c])}</li>' for c in ids if c in CLAIMS)
        return f'<ul class="fl">{rows}</ul>' if rows else ""
    def coast(c):
        by = c["bites"]["by_month"]; tot = [sum(r) for r in by]; n = sum(tot); sp = c["bites"]["since"]; top = max(tot) or 1
        pres = c["tags"] or c["catch"]; col = "Tagged bull sharks" if c["tags"] else "Caught in control gear" if c["catch"] else None
        usual = c["sea"]["usual"]; y0, y1 = c["sea"]["years"]
        head = "<tr><th scope=\"col\">Month</th><th scope=\"col\">Bites since " + str(since) + "</th><th scope=\"col\" class=\"n\">White</th><th scope=\"col\" class=\"n\">Bull</th><th scope=\"col\" class=\"n\">Tiger</th><th scope=\"col\" class=\"n\">Other</th><th scope=\"col\" class=\"n\">Usual sea</th>" + (f'<th scope="col" class="n">{col}</th>' if pres else "") + "</tr>"
        rows = "".join(f'<tr><th scope="row">{MON[m][:3]}</th><td><i class="fb" style="width:{round(90 * tot[m] / top)}px"></i>{tot[m]}</td>' + "".join(f'<td class="n">{v}</td>' for v in by[m])
                       + f'<td class="n">{usual[m]:.1f}°C</td>' + (f'<td class="n">{pres["share"][m]:.0f}%</td>' if pres else "") + "</tr>" for m in range(12))
        rows += f'<tr class="tot"><th scope="row">Year</th><td>{n}</td>' + "".join(f'<td class="n">{v}</td>' for v in sp) + '<td class="n"></td>' + ('<td class="n">100%</td>' if pres else "") + "</tr>"
        parts = [f"{num(v)} by {'a ' + k + ' shark' if v == 1 else k + ' sharks'}" for k, v in zip(("white", "bull", "tiger"), sp[:3]) if v]
        if sp[3]: parts.append("one by another or unidentified shark" if sp[3] == 1 else f"{num(sp[3])} by other or unidentified sharks")
        rec = (f"From {since} to {to}, {num(n)} unprovoked bite{'' if n == 1 else 's'} {'was' if n == 1 else 'were'} recorded on this coast" + (": " + join(parts) if n else "") + ". "
               f"The record since 1900 holds {c['bites']['since_1900']:,}.")
        if n >= 20:
            order = sorted(range(12), key=lambda m: -tot[m])[:3]; share = sum(tot[m] for m in order)
            rec += f" {join([MON[m] for m in sorted(order)])} hold {share} of the {n} ({round(100 * share / n)}%)."
        else: rec += " That is too few to show a season."
        cool = [MON[m] for m in range(12) if usual[m] < 19]
        warm = "every month" if not cool else "no month" if len(cool) == 12 else "every month but " + join(cool) if len(cool) <= 5 else join([MON[m] for m in range(12) if usual[m] >= 19])
        sea = (f"The sea off this coast usually stays below 19°C all year (monthly averages, {y0} to {y1})." if len(cool) == 12 else
               f"The sea off this coast usually averages 19°C or more in {warm} (monthly averages, {y0} to {y1}).")
        if bull.get("n") and not bull.get("below") and len(cool) < 12:
            sea += f' Australia\'s record has {bull["n"]} bull shark bites since 1900 and none in a month when the sea averaged below 19°C (<a href="/questions/what-is-the-19c-line">the 19°C line</a>).'
        if c["tags"]:
            t = c["tags"]; pk = sorted(range(12), key=lambda m: -t["share"][m])[:3]
            pp = (f"<p>Tagged bull sharks: listening stations on this coast heard tagged sharks on {t['days']:,} shark-days from {t['years'][0]} to {t['years'][1]}. "
                  f"{join([MON[m] for m in sorted(pk)])} hold {sum(t['share'][m] for m in pk):.0f}% of them. Tagged sharks are a sample, not a count of sharks, and stations move over the years.</p>")
        elif c["catch"]:
            k = c["catch"]; pk = sorted(range(12), key=lambda m: -k["share"][m])[:3]
            pp = (f"<p>Shark-control gear ({join(k['areas'])}): {k['sharks']:,} bull, tiger and white sharks were caught from {k['years'][0]} to {k['years'][1]} "
                  f"({join([f'{v:,} {g}' for g, v in k['by_species'].items() if v])}). {join([MON[m] for m in sorted(pk)])} hold {sum(k['share'][m] for m in pk):.0f}% of the catch. "
                  "Catches depend on where and how the gear is set, so they show timing, not how many sharks are there.</p>")
        else: pp = "<p>No open tracking or catch record covers this coast well enough to show when sharks are present.</p>"
        here = claims(ON_COAST.get(c["name"], []) + ON.get(c["state"], [])); everywhere = claims(ALL)
        foot = (f"Bites: unprovoked, every species, {since} to {to}; each place is approximate. Usual sea: the monthly average in open water off this coast, {y0} to {y1}; it describes the season, not the water at the beach."
                + (f" Tagged bull sharks: share of the year's tagged-shark days, {c['tags']['years'][0]} to {c['tags']['years'][1]}." if c["tags"] else
                   f" Caught in control gear: share of the year's catch of bull, tiger and white sharks, {c['catch']['years'][0]} to {c['catch']['years'][1]}." if c["catch"] else ""))
        body = CSS + f"""  <p class="lead"><b>{esc(c['name'])}</b>: {esc(c['desc'])}. What has been recorded on this stretch of coast, month by month, and what has been tested here. This is the record, not a forecast, and it gives no score for any beach or day.</p>
  <h2>The year on this coast</h2>
  <div class="tbl"><table class="fy"><caption class="sr">Bites by month and species since {since}, the usual sea temperature{', and ' + col.lower() if pres else ''}, on the {esc(c['name'])} coast</caption><thead>{head}</thead><tbody>{rows}</tbody></table></div>
  <p class="note">{foot}</p>
  <h2>What the record shows</h2>
  <p>{rec}</p>
  <p>{sea}</p>
  {pp}
  <h2>What has been tested here</h2>
  {('<p>Claims that name this coast or its state, with their current grade:</p>' + here) if here else '<p>No claim on this site tests this coast by name yet.</p>'}
  <p>Claims that cover the whole country:</p>{everywhere}
  <h2>What this page does not do</h2>
  <ul><li>It does not forecast. The claims above test what might move the record, such as hot spells, rain and climate swings, and none is settled.</li>
  <li>It does not score a beach or a day, and it takes no side on nets or drumlines.</li>
  <li>It counts recorded bites. More people in the water and better reporting raise the count over time.</li></ul>
  <p class="note">Context, not safety advice. Follow lifesavers, beach signs and local authorities.</p>
  <p>Data: every row behind this page is in <a href="/data/coast-month.csv">coast-month.csv</a> (<a href="/open-data">open data</a>). Sources: Australian Shark-Incident Database; Met Office HadISST{'; IMOS Animal Tracking' if c['tags'] else '; Queensland Shark Control Program' if c['catch'] else ''} (<a href="/sources">all sources</a>).</p>
  <p class="fnav"><a href="/fathom/">All coasts</a>{' · <a href="/season">Season Watch</a>: the 19°C season and rain at a beach on this coast' if c['state'] == 'NSW' or c['name'] == 'Gold Coast' else ''}</p>
"""
        return write(f"fathom/{c['slug']}", page(f"fathom/{c['slug']}", f"{c['name']}: the record by month", "Fathom", body, h1=f"{c['name']}, month by month",
                     desc=f"Shark bites recorded on the {c['name']} coast ({c['desc']}) by month and species since {since}, the usual sea temperature, and what 19 Degrees has tested there. The record, not a forecast.",
                     crumbs=[("Fathom", "/fathom/")]))
    for c in J["coasts"]: written.append(coast(c))
    groups = ""
    for st in dict.fromkeys(c["state"] for c in J["coasts"]):
        items = "".join(f'<li><a href="/fathom/{c["slug"]}"><b>{esc(c["name"])}</b><span>{esc(c["desc"])} · {sum(c["bites"]["since"])} bite{"" if sum(c["bites"]["since"]) == 1 else "s"} since {since}</span></a></li>' for c in J["coasts"] if c["state"] == st)
        groups += f"<h2>{STATE[st]}</h2><ul class=\"fc\">{items}</ul>"
    body = CSS + f"""  <p class="lead"><b>Pick a stretch of coast.</b> Each page shows what has been recorded there month by month: bites by species, the usual sea temperature, when tagged or caught sharks show up, and what this site has tested on that coast. It is the record, not a forecast, and it gives no score for any beach or day.</p>
  {groups}
  <h2>How to read it</h2>
  <p>Bites are counted from {since} to {to}, where reporting is steadier; the full record since 1900 is in the table. A coast with few bites has no season to show, and the pages say so. Where a source does not cover a coast, the page leaves it out and does not guess.</p>
  <p>Data: one table with a row for every coast and month since 1900, <a href="/data/coast-month.csv">coast-month.csv</a> ({J['rows']:,} rows), on the <a href="/open-data">open data</a> page.</p>
  <p class="note">Context, not safety advice. Follow lifesavers, beach signs and local authorities.</p>
"""
    written.append(write("fathom/index", page("fathom/", "Fathom: the record by coast and month", "Fathom", body, h1="The record, coast by coast",
                   desc=f"For 17 stretches of Australian coast: shark bites by month and species since {since}, the usual sea temperature, when sharks are present, and what has been tested there. The record, not a forecast.")))
    return written

"""/incidents: a calm context page for each shark incident reported in the news that is not yet in the Australian
Shark-Incident Database (src/extra_incidents.json, checked against a credible outlet before it is added).
Each page says what was reported and gives context: how warm the sea nearby stays, where to find official alerts, and
the questions people ask. Rules: no names of the people involved, ever; no photos; no detail beyond the report's basics;
a fatal incident with a "reported" date is held for 48 hours before its page appears. Pages go when the database catches up."""
import datetime, json, math, os, re
import regions
HERE = os.path.dirname(os.path.abspath(__file__))
MON = "January February March April May June July August September October November December".split()
STATE = {"NSW": "New South Wales", "QLD": "Queensland", "WA": "Western Australia", "SA": "South Australia", "VIC": "Victoria", "TAS": "Tasmania", "NT": "the Northern Territory"}
ALERTS = {"NSW": ('SharkSmart NSW', "https://www.sharksmart.nsw.gov.au/"), "WA": ("SharkSmart WA", "https://www.sharksmart.com.au/staying-safe/shark-sightings-detections-responses")}
DOING = {"Surfing or on a board": "surfing or riding a board", "Swimming or wading": "swimming or wading", "Diving, snorkelling or spearfishing": "diving, snorkelling or spearfishing", "Fishing or boating": "fishing or boating"}
def cap(place): return ", ".join(" ".join(w.capitalize() for w in part.split()) for part in reversed(place.split(", ")))   # "perth, sorrento beach" -> "Sorrento Beach, Perth"
def km(a, b, c, d):
    p = math.pi / 180; return 12742 * math.asin(math.sqrt(math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2))

def build(D, write, page, esc):
    X = json.load(open(os.path.join(HERE, "extra_incidents.json"), encoding="utf-8")); today = datetime.date.today(); items = []
    cp = os.path.join(HERE, "incident_conditions.json"); COND = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
    RM = D.get("region_months") or {}
    L = D.get("asid_last") or {}; last = (int(L["year"]), int(L["month"])) if isinstance(L, dict) and L else tuple(int(v) for v in str(L)[:7].split("-")) if L else (0, 0)
    for x in X:
        if (x["year"], x["month"]) <= last: continue   # the database has caught up with this one
        if x.get("fatal") and x.get("reported") and (today - datetime.date.fromisoformat(x["reported"])).days < 2: continue   # 48-hour hold
        where = cap(x["place"]); when = f"{MON[x['month'] - 1]} {x['year']}"
        slug = f"{x['year']}-{x['month']:02d}-" + re.sub(r"[^a-z0-9]+", "-", x["place"].lower()).strip("-")
        doing = DOING.get(x.get("activity", ""), "in the water")
        lead = (f"A person died after a shark bite while {doing} at {where}, {STATE.get(x['state'], x['state'])}, in {when}." if x.get("fatal")
                else f"A shark incident was reported at {where}, {STATE.get(x['state'], x['state'])}, in {when}, involving a person {doing}. It was not fatal.")
        facts = [f"<li><b>Where:</b> {esc(where)}, {esc(STATE.get(x['state'], x['state']))}</li>", f"<li><b>When:</b> {when}</li>",
                 f"<li><b>Activity:</b> {esc(x.get('activity') or 'not reported')}</li>",
                 f"<li><b>Shark:</b> {esc(x['species']) if x.get('species') else 'species not confirmed'}</li>",
                 f"<li><b>Recorded as:</b> {'unprovoked' if x.get('unprovoked') else 'provoked'}</li>"]
        host = re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*", r"\1", x.get("ref", "")))
        src = f'<p>Reported by <a href="{esc(x["ref"])}" rel="noopener">{esc(host)}</a>. It is not yet in the Australian Shark-Incident Database; this page goes when the database includes it.</p>' if x.get("ref") else ""
        near = min(D["beaches"], key=lambda b: km(x["lat"], x["lon"], b["beach"][0], b["beach"][1])); dist = km(x["lat"], x["lon"], near["beach"][0], near["beach"][1])
        months = near["months_now"]
        sea = (f'<p>At {esc(near["name"])}, the nearest beach this site tracks ({round(dist / 10) * 10 or 10} km away), the sea now averages 19°C or warmer '
               f'{"all year" if months >= 12 else f"for {months} months of the year"}.</p>') if dist <= 300 else ""
        reg = regions.region_of(x["state"], x["lat"], x["lon"]); rs = dict(D.get("region_species") or []).get(reg)
        if rs and rs["bull"] + rs["tiger"] + rs["white"] >= 10:
            order = sorted(("white", "tiger", "bull"), key=lambda k: -rs[k])
            known = ", ".join(f"{rs[k]} by {k} sharks" for k in order)
            lead_sp = "" if x.get("species") else "The species here isn't confirmed. "
            sea += (f'<p>{lead_sp}In the national database, bites since 1900 in the {esc(reg)} region with one of the three main species on record: {known}. '
                    f'Another {rs["other"]} were by other species or not identified.</p>')
        c = COND.get(slug) or {}; cl = []; bull = x.get("species") == "bull shark"
        if "sst" in c:
            cl.append(f'<li><b>Sea:</b> {c["sst"]}°C at this spot that day, {"at or above" if c["sst"] >= 19 else "below"} the 19°C line (modelled sea surface temperature, Open-Meteo).</li>')
        if "rain_week" in c:
            r = c["rain_week"]
            cl.append(f'<li><b>Rain:</b> {r["mm"]} mm in the 7 days before and {r["mm3"]} mm in the last 3, in the {esc(r["river"])} catchment ({"1 gauge" if r["gauges"] == 1 else str(r["gauges"]) + " gauges"}, Bureau of Meteorology).</li>')
        if "river" in c:
            cl.append(f'<li><b>River mouth:</b> {c["river"]["km"]} km from the nearest one ({esc(c["river"]["name"])}). Most bites of every species are near river mouths, because that is where people swim.</li>')
        if reg in RM and sum(RM[reg]) >= 20:
            cl.append(f'<li><b>Time of year:</b> {RM[reg][x["month"] - 1]} of the {sum(RM[reg])} bites since 1900 in the {esc(reg)} region were in {MON[x["month"] - 1]} ({round(100 * RM[reg][x["month"] - 1] / sum(RM[reg]))}%).</li>')
        fit = ""
        if c:
            if not bull: fit = "<p>The site's weather claims are about bull sharks. " + ("This incident's species isn't confirmed, so it can't be scored against them." if not x.get("species") else "This incident involved another species, so they don't apply.") + "</p>"
            else:
                f = []
                if "sst" in c: f.append(f'{"fits" if c["sst"] >= 19 else "does not fit"} the <a href="/story">19°C line</a>')
                if "rain_week" in c and "river" in c: f.append(f'{"fits" if c["river"]["km"] <= 5 and c["rain_week"]["mm3"] > 50 else "does not fit"} claim <a href="/claims/c6">C6</a> (within 5 km of a river mouth and 3 days of more than 50 mm of rain)')
                fit = f"<p>As a bull shark bite, this one {' and '.join(f)}.</p>" if f else ""
        cond = (f'  <h2>Conditions at the time</h2>\n  <ul>{"".join(cl)}</ul>\n  {fit}\n' if cl else "")
        al = ALERTS.get(x["state"])
        alerts = (f'<p>For current sightings and beach closures, see <a href="{al[1]}" rel="noopener">{al[0]}</a> or ask the lifeguards on the beach.</p>' if al
                  else "<p>For current sightings and beach closures, check your state's fisheries agency or ask the lifeguards on the beach.</p>")
        body = (f'  <p class="answer">{esc(lead)}</p>\n  <p class="meta">News-reported · not yet in the national database</p>\n'
                f'  <h2>What was reported</h2>\n  <ul>{"".join(facts)}</ul>\n  {src}\n'
                + cond +
                f'  <h2>Context</h2>\n  {sea}\n  <p>Shark bites are rare. <a href="/questions/are-shark-attacks-common-in-australia">Are shark attacks common in Australia?</a> · '
                f'<a href="/questions/how-many-shark-attacks-in-australia">How many this year?</a> · <a href="/questions/">All questions</a></p>\n'
                f'  <h2>Official information</h2>\n  {alerts}\n'
                '  <p class="note">This site doesn\'t name the people involved. General information only, not safety advice. Spotted an error? <a href="/#contact">Tell us</a>.</p>\n')
        title = f"Shark incident at {where}, {when}: what's known"
        items.append((x["year"], x["month"], slug, where, when, bool(x.get("fatal")), title, body, lead))
    items.sort(reverse=True); written = []
    for y, m, slug, where, when, fatal, title, body, lead in items:
        written.append(write(f"incidents/{slug}", page(f"incidents/{slug}", title, "Reported in the news", body, desc=lead, crumbs=[("Incidents", "/incidents/")])))
    lst = "".join(f'<li><a href="/incidents/{s}">{esc(w)}</a>, {wh}{" (fatal)" if f else ""}</li>' for _, _, s, w, wh, f, *_ in items) or "<li>None at the moment.</li>"
    B = [c for c in COND.values() if c.get("species") == "bull shark"]; t1 = [c for c in B if "sst" in c]; t2 = [c for c in B if "rain_week" in c and "river" in c]
    other = len(COND) - len(B)
    tally = ("  <h2>How new incidents compare with the claims</h2>\n"
             "  <p>Each incident since December 2026 is scored once, on the day's conditions, against the two bull shark claims that can be checked that way. "
             "These bites happened after the claims were graded, so they test them on new data. Scores stay here after an incident moves into the database.</p>\n"
             '  <div class="tbl"><table><thead><tr><th>Claim</th><th>Bites that could be scored</th><th>Fit</th></tr></thead><tbody>'
             f'<tr><td>Bull shark bites happen in water of 19°C or warmer (<a href="/story">the 19°C line</a>)</td><td>{len(t1)}</td><td>{sum(c["sst"] >= 19 for c in t1)}</td></tr>'
             f'<tr><td>Bull shark bites come within 5 km of a river mouth and 3 days of more than 50 mm of rain (<a href="/claims/c6">C6</a>)</td><td>{len(t2)}</td><td>{sum(c["river"]["km"] <= 5 and c["rain_week"]["mm3"] > 50 for c in t2)}</td></tr>'
             "</tbody></table></div>\n"
             f'  <p class="note">{"No incident has been scored yet." if not COND else f"{other} of {len(COND)} recorded incidents involved another species or none was confirmed, so they could not be scored."} Too few to mean much yet; the count is kept so it can.</p>\n')
    body = ('  <p class="lead">Shark incidents reported in the news that the national database hasn\'t recorded yet, each with context from this site\'s data. No names. A fatal incident is listed 48 hours after it is reported.</p>\n'
            f"  <ul>{lst}</ul>\n"
            + tally +
            '  <p>Everything in the database is counted on the <a href="/story">Story</a> and <a href="/research">Research</a> pages. For today\'s alerts, see <a href="/questions/was-there-a-shark-attack-today">the official sources</a>.</p>\n')
    written.append(write("incidents/index", page("incidents/", "Recent shark incidents in Australia, in context", "Incidents", body,
                         desc="Shark incidents reported in the news but not yet in the Australian Shark-Incident Database, each with context: the sea nearby, official alerts and how rare bites are.")))
    return written

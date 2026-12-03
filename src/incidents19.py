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
        al = ALERTS.get(x["state"])
        alerts = (f'<p>For current sightings and beach closures, see <a href="{al[1]}" rel="noopener">{al[0]}</a> or ask the lifeguards on the beach.</p>' if al
                  else "<p>For current sightings and beach closures, check your state's fisheries agency or ask the lifeguards on the beach.</p>")
        body = (f'  <p class="answer">{esc(lead)}</p>\n  <p class="meta">News-reported · not yet in the national database</p>\n'
                f'  <h2>What was reported</h2>\n  <ul>{"".join(facts)}</ul>\n  {src}\n'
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
    body = ('  <p class="lead">Shark incidents reported in the news that the national database hasn\'t recorded yet, each with context from this site\'s data. No names. A fatal incident is listed 48 hours after it is reported.</p>\n'
            f"  <ul>{lst}</ul>\n"
            '  <p>Everything in the database is counted on the <a href="/story">Story</a> and <a href="/research">Research</a> pages. For today\'s alerts, see <a href="/questions/was-there-a-shark-attack-today">the official sources</a>.</p>\n')
    written.append(write("incidents/index", page("incidents/", "Recent shark incidents in Australia, in context", "Incidents", body,
                         desc="Shark incidents reported in the news but not yet in the Australian Shark-Incident Database, each with context: the sea nearby, official alerts and how rare bites are.")))
    return written

"""Claim C9 (first look): how many shark-bite deaths involved only a limb wound, the kind a tourniquet or firm pressure can reach?
Usage: python3 -I firstaid19.py <asid.csv> [recovery_outcomes.json]
Uses the Australian Shark-Incident Database's injury location for unprovoked fatal bites. "Limb only" means every listed
wound is on an arm, hand, leg, thigh, calf or foot. The pelvic region and shoulder count as junctional (hard to tourniquet)
and the torso and head as trunk.
Since 2000 the count is made only on people who were recovered, using recovery_outcomes.json: the database lists a body
part for some deaths where the person was not recovered or only remains were found, and those have no wound record.
Before 2000 the outcomes have not been checked, so those lines use the database's field alone."""
import csv, json, os, sys, collections
LIMB = {"leg", "thigh", "calf", "foot", "arm", "hand", "legs", "arms"}
def cls(loc):
    l = loc.lower().replace(" and ", ",").replace(";", ",")
    if not l.strip(): return "unknown"
    if "not recovered" in l: return "no body"
    parts = {p.strip() for p in l.split(",") if p.strip()}
    if parts <= LIMB: return "limb only"
    if any("torso" in p or "head" in p for p in parts): return "trunk or head"
    return "junctional"
rows = [x for x in csv.DictReader(open(sys.argv[1], encoding="utf-8")) if x["Victim.injury"].strip().lower() == "fatal" and x["Provoked/unprovoked"].strip() == "unprovoked" and x["Incident.year"].isdigit()]
for lab, y0 in (("since 1900", 1900), ("since 1960", 1960)):
    c = collections.Counter(cls(x["Injury.location"]) for x in rows if int(x["Incident.year"]) >= y0)
    known = c["limb only"] + c["trunk or head"] + c["junctional"]
    print(f"{lab} (database field only, outcomes not checked): deaths {sum(c.values())}, known wound {known}, limb only {c['limb only']} ({100*c['limb only']/known:.0f}%), trunk or head {c['trunk or head']}, junctional {c['junctional']}, no body {c['no body']}, unknown {c['unknown']}")
OUT = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "recovery_outcomes.json"), encoding="utf-8"))["incidents"]
def outcome(x):
    ym = f'{x["Incident.year"]}-{int(x["Incident.month"] or 0):02d}'
    hit = [o["outcome"] for o in OUT if o["month"] == ym and o["state"] == x["State"].strip() and o["match"] in x["Location"].lower()]
    return hit[0] if len(hit) == 1 else "not yet checked"
since = [x for x in rows if int(x["Incident.year"]) >= 2000]; o = collections.Counter(outcome(x) for x in since)
c = collections.Counter(cls(x["Injury.location"]) for x in since if outcome(x) == "recovered"); known = c["limb only"] + c["trunk or head"] + c["junctional"]
print(f"since 2000 (recovered people only): deaths {len(since)}, recovered {o['recovered']}, recorded wound {known}, limb only {c['limb only']} ({100*c['limb only']/known:.0f}%), trunk or head {c['trunk or head']}, junctional {c['junctional']}, no wound recorded {c['unknown'] + c['no body']}; not recovered {o['not recovered']}, remains only {o['remains only']}, open {o['open']}, not yet checked {o['not yet checked']}")
if o["not yet checked"]: print(f"::warning::firstaid19: {o['not yet checked']} death(s) since 2000 have no entry in recovery_outcomes.json; add them before quoting the count")

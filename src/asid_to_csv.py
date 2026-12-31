"""Convert the Australian Shark-Incident Database spreadsheet (Zenodo) to the CSV the build scripts read.
Usage: python3 -I asid_to_csv.py "<Australian Shark-Incident Database Public Version.xlsx>" asid.csv
Download the newest version from https://zenodo.org/records/18752301 (CC BY 4.0)."""
import csv, json, os, sys
from openpyxl import load_workbook
src, out = sys.argv[1:3]
ws = load_workbook(src, read_only=True, data_only=True).worksheets[0]
rows = ws.iter_rows(values_only=True)
head = next(rows)
head = list(head)
# Version 11 (October 2026) changed the layout. Put it back the way the build scripts read it, so every script keeps working:
# the provoked column's old name, months as numbers, species names with "shark", and the activity groups used before
# (kept by the database as Former.Victim.activity; where that is empty, as it is for records added since, the current column is used). The free-text Notes column is left out.
MONTHS = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
PLAIN = {"", "unknown", "wobbegong", "dogfish", "australian blacktip or common blacktip"}
def species(v):
    t = str(v or "").strip(); k = t.lower()
    if k in PLAIN or k.endswith("shark"): return t
    if k == "whaler or tiger": return "whaler shark or tiger shark"
    return t + " shark"
ACT = {"unknown": "", "standing in water": "other: standing in water", "floating": "other: floating", "hull scraping": "other: hull scraping"}
if "Provoked.unprovoked" in head: head[head.index("Provoked.unprovoked")] = "Provoked/unprovoked"
fa = head.index("Former.Victim.activity") if "Former.Victim.activity" in head else None
keep = [i for i, h in enumerate(head) if h not in (None, "", "Former.Victim.activity", "Notes")]
yi, mi, si, ai = head.index("Incident.year"), head.index("Incident.month"), head.index("Shark.common.name"), head.index("Victim.activity")
# Positions the database has wrong, each with its reason (position_fixes.json, keyed by the database's record number).
# A fix applies only while the database still carries the wrong value, so a corrected database is never overridden.
FIX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "position_fixes.json"), encoding="utf-8"))
ui, lai, loi, sti, li = (head.index(k) for k in ("UIN", "Latitude", "Longitude", "State", "Location"))
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def uin(v): return str(int(v)) if isinstance(v, (int, float)) and float(v).is_integer() else str(v or "").strip()
def state_of(la, lo):   # which state a point is in, from the borders (the Queensland-NSW line follows Boundary Street at Coolangatta)
    if la < -39.2: return "TAS"
    if lo < 129: return "WA"
    if la > -26: return "NT" if lo < 138 else "QLD"
    if lo < 140.96: return "SA"
    if la > (-28.1647 - min(0.012, (153.5517 - lo) * 0.32) if lo < 153.5517 else -28.1647): return "QLD"
    return "NSW" if la > -37.505 else "VIC"
fixed = []; odd = []; refilled = 0
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([head[i] for i in keep])
    n = 0
    for r in rows:
        if r[yi] in (None, ""): continue
        r = list(r)
        if isinstance(r[mi], str) and r[mi].strip().lower() in MONTHS: r[mi] = MONTHS[r[mi].strip().lower()]
        elif isinstance(r[mi], str) and r[mi].strip() and not r[mi].strip().isdigit(): sys.exit(f"asid_to_csv: month not understood: {r[mi]!r}")
        r[si] = species(r[si])
        if fa is not None:
            v = str(r[fa] or "").strip()
            if not v: v = str(r[ai] or "").strip(); refilled += bool(v)   # records added since version 11 leave the former column empty: keep the activity the database gives
            r[ai] = ACT.get(v.lower(), v)
        fx = FIX.get(uin(r[ui])); la, lo = num(r[lai]), num(r[loi])
        if fx and la is not None and lo is not None:
            if abs(la - fx["was"][0]) < 1e-6 and abs(lo - fx["was"][1]) < 1e-6: r[lai], r[loi] = la, lo = fx["lat"], fx["lon"]; fixed.append(uin(r[ui]))
            else: print(f"::warning::asid_to_csv: record {uin(r[ui])} no longer matches position_fixes.json, so the database's own position is used; review the fix")
        st = str(r[sti] or "").strip()
        if la is not None and lo is not None and st in ("NSW", "QLD", "WA", "SA", "VIC", "TAS", "NT") and state_of(la, lo) != st: odd.append((uin(r[ui]), st, str(r[li] or "").strip(), la, lo))
        w.writerow(["" if r[i] is None else r[i] for i in keep]); n += 1
print(f"wrote {n} incidents to {out}; positions corrected from position_fixes.json: {', '.join(fixed) or 'none'}; activity taken from the database's current column where the former one is empty: {refilled}")
for u, st, loc, la, lo in odd: print(f"::warning::asid_to_csv: record {u} ({st}, {loc}) has a position outside {st}: {la}, {lo}. Check it and add a reviewed entry to position_fixes.json if the database is wrong.")

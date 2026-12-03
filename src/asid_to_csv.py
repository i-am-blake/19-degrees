"""Convert the Australian Shark-Incident Database spreadsheet (Zenodo) to the CSV the build scripts read.
Usage: python3 -I asid_to_csv.py "<Australian Shark-Incident Database Public Version.xlsx>" asid.csv
Download the newest version from https://zenodo.org/records/18752301 (CC BY 4.0)."""
import csv, sys
from openpyxl import load_workbook
src, out = sys.argv[1:3]
ws = load_workbook(src, read_only=True, data_only=True).worksheets[0]
rows = ws.iter_rows(values_only=True)
head = next(rows)
head = list(head)
# Version 11 (October 2026) changed the layout. Put it back the way the build scripts read it, so every script keeps working:
# the provoked column's old name, months as numbers, species names with "shark", and the activity groups used before
# (kept by the database as Former.Victim.activity). The free-text Notes column is left out.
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
        if fa is not None: v = str(r[fa] or "").strip(); r[ai] = ACT.get(v.lower(), v)
        w.writerow(["" if r[i] is None else r[i] for i in keep]); n += 1
print(f"wrote {n} incidents to {out}")

"""Can the CMS inspection data support a serious-violation model?
Serious = scope/severity G-L (actual harm or immediate jeopardy)."""
import csv, sys
from collections import Counter, defaultdict
raw = sys.argv[1]
rd = lambda n: csv.DictReader(open(f"{raw}/{n}", encoding="utf-8-sig", errors="replace", newline=""))
CCN = "CMS Certification Number (CCN)"
homes = {r[CCN]: r for r in rd("NH_ProviderInfo_Nov2026.csv")}
print("active homes", len(homes), "| PA", sum(h["State"] == "PA" for h in homes.values()))

types, surveys = Counter(), defaultdict(set)
for r in rd("NH_SurveyDates_Nov2026.csv"):
    types[(r["Type of Survey"], r["Survey Cycle"])] += 1
    if r["Type of Survey"] == "Health Standard":
        surveys[r[CCN]].add(r["Survey Date"])
print("survey types/cycles", sorted(types.items()))

sev, ns, cites, seen = Counter(), 0, defaultdict(list), set()
for r in rd("NH_HealthCitations_Nov2026.csv"):
    ns += 1
    s = r["Scope Severity Code"]; sev[s] += 1
    k = (r[CCN], r["Survey Date"], r["Deficiency Tag Number"], s, r["Standard Deficiency"], r["Complaint Deficiency"])
    seen.add(k)
    cites[r[CCN]].append((r["Survey Date"], s, r["Standard Deficiency"] == "Y"))
print("citations", ns, "distinct", len(seen), "severity", sorted(sev.items()))

BAD = set("GHIJKL")
yr, yrbad = Counter(), Counter()
rows = []
for c, ds in surveys.items():
    ds = sorted(ds)
    for i, d in enumerate(ds):
        bad = any(x[0] == d and x[1] in BAD and x[2] for x in cites[c])
        yr[d[:4]] += 1; yrbad[d[:4]] += bad
        if i:  # history strictly before this inspection
            past = [x for x in cites[c] if x[0] < d]
            rows.append((d, bad, sum(x[1] in BAD for x in past), len(past), c, i))
print("standard inspections per home", Counter(len(v) for v in surveys.values()))
for y in sorted(yr): print(y, yr[y], "serious", yrbad[y], f"{yrbad[y]/yr[y]:.1%}")
print("inspections with an earlier one on file", len(rows), "serious", sum(r[1] for r in rows))
print("history position", Counter(r[5] for r in rows))

def rate(z): return f"{sum(r[1] for r in z)}/{len(z)} = {sum(r[1] for r in z)/max(1,len(z)):.1%}"
print("prior serious:", rate([r for r in rows if r[2]]), "| none:", rate([r for r in rows if not r[2]]))
for y in ("2024", "2025", "2026"):
    t = [r for r in rows if r[0][:4] == y]
    if not t: continue
    pos = sum(r[1] for r in t)
    top = sorted(t, key=lambda r: (-r[2], -r[3], r[4]))[: len(t)//10]
    print(y, "n", len(t), "serious", pos, "| baseline top 10% catches", f"{sum(r[1] for r in top)/pos:.1%}")
st = defaultdict(list)
for r in rows: st[homes[r[4]]["State"] if r[4] in homes else "?"].append(r)
rs = sorted((sum(x[1] for x in v)/len(v), s, len(v)) for s, v in st.items() if len(v) >= 100)
print("state range", [(s, f"{a:.1%}", n) for a, s, n in rs[:4] + rs[-4:]])

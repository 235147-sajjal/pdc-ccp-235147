"""Slow, independent check (csv + Decimal ROUND_HALF_UP, no shared code with common.py).
usage: python3 verify_reference.py input.csv outdir"""
import csv, os, sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

TABLE = [(85, "A", "4.00"), (80, "A-", "3.67"), (75, "B+", "3.33"), (70, "B", "3.00"),
         (65, "B-", "2.67"), (60, "C+", "2.33"), (55, "C", "2.00"), (50, "C-", "1.67"), (0, "F", "0.00")]
ORDER = [g for _, g, _ in TABLE]

def grade(m):
    for low, g, p in TABLE:
        if m >= low:
            return g, Decimal(p)

pts, cred, klass, dist = defaultdict(Decimal), defaultdict(int), {}, defaultdict(int)
with open(sys.argv[1], newline="") as f:
    for r in csv.DictReader(f):
        g, p = grade(int(r["marks"])); s = int(r["student_id"]); h = int(r["credit_hours"])
        pts[s] += p * h; cred[s] += h; klass[s] = int(r["class_id"]); dist[(r["course_code"], g)] += 1

gpa = {s: (pts[s] / cred[s]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for s in pts}
os.makedirs(sys.argv[2], exist_ok=True)
with open(os.path.join(sys.argv[2], "gpa.csv"), "w") as f:
    f.write("student_id,gpa\n")
    for s in sorted(gpa):
        f.write(f"{s},{gpa[s]}\n")

rows = []
for c in range(1, 21):
    members = sorted((s for s in gpa if klass[s] == c), key=lambda s: (-gpa[s], s))
    for i, s in enumerate(members):
        if i and gpa[s] == gpa[members[i - 1]]:
            rank = rows[-1][3]
        else:
            rank = i + 1
        rows.append((c, s, gpa[s], rank))
with open(os.path.join(sys.argv[2], "ranks.csv"), "w") as f:
    f.write("class_id,student_id,gpa,rank\n")
    for r in rows:
        f.write("%d,%d,%s,%d\n" % r)
with open(os.path.join(sys.argv[2], "distribution.csv"), "w") as f:
    f.write("course_code,grade,count\n")
    for k in range(1, 41):
        for g in ORDER:
            f.write(f"C{k:02d},{g},{dist[('C%02d' % k, g)]}\n")

"""Input generator.  usage: python3 generate.py N input.csv
Seed = full Reg# (235147), so my data differs from everybody else's."""
import random
import sys

REG = 235147

n_records = int(sys.argv[1])
out_path = sys.argv[2]
if n_records % 5:
    sys.exit("N must be a multiple of 5 (5 records per student)")

rng = random.Random(REG)
students = n_records // 5
rows = []
for sid in range(1, students + 1):
    class_id = rng.randint(1, 20)
    for k in rng.sample(range(1, 41), 5):          # 5 different courses
        credit = (k % 4) + 1                       # course Ck has (k mod 4)+1 credits
        rows.append(f"{sid},{class_id},C{k:02d},{credit},{rng.randint(0, 100)}")
rng.shuffle(rows)                                  # records of a student end up scattered

with open(out_path, "w") as f:
    f.write("student_id,class_id,course_code,credit_hours,marks\n")
    f.write("\n".join(rows))
    f.write("\n")
print(f"wrote {n_records} records ({students} students) to {out_path}")

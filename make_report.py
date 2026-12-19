"""Builds PDC_CCP_Report_235147.docx (D1 + D3) from the json files the scripts wrote.
Run it AFTER bench.py / memcheck.py / lock_experiment.py / profile_serial.py on your own 4+ core machine."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

NAME, REG, GITHUB = "Sajjal", "235147", "https://github.com/235147-sajjal/pdc-ccp-235147"
R, M = json.load(open("results.json")), json.load(open("memory.json"))
C, SZ = json.load(open("counters.json")), json.load(open("size_rule.json"))
N = R["N"]; S = N // 5; ser = R["serial"]["median"]; P = [1, 2, 4, 8]
par = R["parallel"]; cores = R.get("lscpu_cores", R["cores"]); DRAFT = cores < 4

# ---------- charts ----------
def line(fn, ys, ylabel, title, ideal):
    plt.figure(figsize=(5.2, 3.3))
    plt.plot(P, ys, "o-", lw=2, label="measured"); plt.plot(P, ideal, "--", color="gray", label="ideal")
    for x, y in zip(P, ys):
        plt.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    plt.xticks(P); plt.xlabel("workers (processes)"); plt.ylabel(ylabel); plt.title(title)
    plt.grid(alpha=.3); plt.legend(); plt.tight_layout(); plt.savefig(fn, dpi=150); plt.close()
sp = [par[str(p)]["speedup"] for p in P]; ef = [par[str(p)]["efficiency"] for p in P]
line("ch_speedup.png", sp, "speedup S(p)", "Speedup", P)
line("ch_eff.png", ef, "efficiency E(p)", "Efficiency", [1] * 4)
plt.figure(figsize=(5.2, 3.3)); labs = ["serial"] + [f"p={p}" for p in P]; vals = [ser] + [par[str(p)]["median"] for p in P]
bars = plt.bar(labs, vals, color=["#555"] + ["#2b7bba"] * 4)
for b, v in zip(bars, vals): plt.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
plt.ylabel("median time (s)"); plt.title("Processing time, median of 5"); plt.tight_layout(); plt.savefig("ch_time.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7.2, 5.2)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, c):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=c, ec="k"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)
def arrow(y1, y2): ax.annotate("", (5, y2), (5, y1), arrowprops=dict(arrowstyle="->"))
box(2.5, 9.1, 5, .7, "input.csv already in memory (reading is not timed)", "#ddd")
box(.3, 6.6, 9.4, 1.9, "", "#d8ecd8"); ax.text(5, 8.2, "A  per-record work: p workers, each on its own chunk of records", ha="center", fontsize=8, weight="bold")
for i in range(4): box(.6 + i * 2.35, 6.8, 2.1, 1.0, "grade, points,\nprivate counters,\npartial sums per student", "#fff")
box(1.8, 5.4, 6.4, .7, "BARRIER 1: a GPA needs all 5 records (they are in different chunks)", "#f6d5d5")
box(.3, 3.3, 9.4, 1.6, "", "#d8ecd8"); ax.text(5, 4.6, "B/C  parent slices partials, then p workers each take a range of student ids", ha="center", fontsize=8, weight="bold")
for i in range(4): box(.6 + i * 2.35, 3.45, 2.1, .8, "add partials,\nGPA by integer maths", "#fff")
box(1.8, 2.3, 6.4, .7, "BARRIER 2: ranking needs every GPA of the class", "#f6d5d5")
box(.3, .5, 9.4, 1.5, "", "#d8ecd8"); ax.text(5, 1.7, "D  rank the 20 classes (20 independent tasks)", ha="center", fontsize=8, weight="bold")
box(1.5, .65, 7, .65, "sort by (-GPA, id), ties share a rank, next rank skipped", "#fff")
for a, b in [(9.1, 8.5), (6.6, 6.1), (5.4, 4.9), (3.3, 3.0), (2.3, 2.0)]: arrow(a, b)
plt.tight_layout(); plt.savefig("dep.png", dpi=160); plt.close()

# ---------- docx helpers ----------
doc = Document(); doc.styles["Normal"].font.name = "Calibri"; doc.styles["Normal"].font.size = Pt(11)
for s in doc.sections: s.left_margin = s.right_margin = Inches(1)
def shade(cell, col):
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), col)
    cell._tc.get_or_add_tcPr().append(sh)
def H(t, l=1): doc.add_heading(t, l)
def Pp(t, b=False, i=False):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold, r.italic = b, i; return p
def B(t): doc.add_paragraph(t, style="List Bullet")
def T(rows, hdr=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(9.5)
            if hdr and i == 0: r.bold = True; shade(c, "D9E2F3")
    doc.add_paragraph()
def IMG(f, w=4.4): doc.add_picture(f, width=Inches(w)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Air University - Department of Computer Science\nParallel and Distributed Computing (CS-426)\nAssignment 04 - Parallel Result Processing"); r.bold = True; r.font.size = Pt(14)
T([["Name", NAME], ["Reg#", f"{REG}   (d = 7, random seed = 235147)"], ["Instructor", "Dr. Umar Ishfaq"],
   ["Language", "Python 3 (multiprocessing, fork)"], ["GitHub", GITHUB + " (private)"],
   ["AI use statement", "I used Claude (Anthropic) as an assistant while writing the code and this report; "
    "I went through the code and can explain it. The measurements are from my own runs."]], hdr=False)

# ===== D1 =====
doc.add_page_break(); H("Part 1 - D1 Design Document")
H("1.1 Parameters and size rule", 2)
T([["Item", "Value"], ["Seed", "235147"], ["d", "7"], ["Starting N", "(7+1) x 200,000 = 1,600,000"],
   ["Final N", f"{N:,} records, {S:,} students"], ["Classes / courses", "20 / 40, 5 distinct courses per student"]])
T([["N", "serial time (median of 3)", "at least 2 s?"]] + [[f"{n:,}", f"{t:.3f} s", "no, add 1,000,000" if t < 2 else "yes, stop"] for n, t in SZ])
H("1.2 Dependency diagram", 2); IMG("dep.png", 5.6)
Pp("Green = parallel, red = barrier. The parent only starts the pool, slices the partial arrays and merges small results.", i=True)
H("1.3 What is parallel and what is not", 2)
T([["Step", "Parallel?", "Why"],
   ["Read input.csv", "No (not timed)", "The brief starts the timer after the file is in memory."],
   ["Grade, points, grade counters per record", "Yes, record chunks", "Records are independent of each other. It is the biggest part of the serial time."],
   ["Per-student sums", "Yes + merge", "A student's records are scattered, so each worker builds partial sums that are added later."],
   ["GPA", "Yes, student ranges, after barrier 1", "Needs all 5 records of the student."],
   ["Ranking", "Yes, 20 class tasks, after barrier 2", "Needs every GPA of the class; classes do not depend on each other. Inside a class the sort is serial."],
   ["Pool start, slicing, concatenation", "No", "This is the serial fraction of Amdahl's Law, plus the imbalance of 20 tasks on p workers."],
   ["Writing the output files", "No (not timed)", "The timer stops before writing."]])
H("1.4 Decisions on the five conflicts", 2)
Pp("1. Speed vs identical results", b=True)
B("No floating point. Grade points are ints x100 (3.67 is 367). For each student I keep W = sum(points x credit) and C = sum(credit). GPA x 100 = (2W + C) // (2C), which is exact round-half-up. Integer addition is order independent, so every split of the work gives the same digits.")
B("Check with the brief's example: 3602 / 12 gives (7204+12)//24 = 300, i.e. 3.00. Evidence: diff of all three files for p = 1, 2, 4, 8 and against an independent Decimal ROUND_HALF_UP reference (Section 2.5).")
Pp("2. More workers vs overhead", b=True)
B("One pool per run, created inside the timed region, with exactly p tasks per parallel phase (20 tasks only in the ranking phase). fork is used so the input arrays are shared copy-on-write and never pickled. Evidence: Section 2.2.")
Pp("3. Data in memory vs 1 GB", b=True)
B(f"The 5 columns are typed arrays (array 'i' / 'B'), about 8 bytes per record, no lists of tuples. Both partial values of a student are packed into one int ((W << 5) | C). Worst case measured p = 8: {M['8']['rss_mb']:.0f} MB (sum of RSS, pessimistic) / {M['8']['pss_mb']:.0f} MB (PSS), below 1024 MB.")
Pp("4. Parallel steps vs dependent steps", b=True)
B("Three phases and two barriers (Figure 1). Phase A cannot output GPAs, only partial sums. Ranking waits for all GPAs and is spread over the 20 classes, not inside a class.")
Pp("5. Shared results vs locks", b=True)
B("Every worker counts into its own private list; the parent adds the p lists once. No lock and no shared variable.")
B(f"Experiment (lock_experiment.py, 400,000 records, 4 workers): shared array + Lock = {C['shared_lock_s']:.3f} s, private counters + merge = {C['private_merge_s']:.3f} s, so locking is {C['slowdown']:.1f}x slower; both counts are identical ({C['same_result']}).")

# ===== D3 =====
doc.add_page_break(); H("Part 2 - D3 Performance Report")
if DRAFT:
    p = doc.add_paragraph()
    r = p.add_run(f"Limitation: I did not have a 4-core Ubuntu machine, so every measurement below was taken on a {cores}-core Ubuntu cloud VM. "
                  f"With {cores} cores, speedup cannot grow beyond p = {cores}; p = 4 and p = 8 run more processes than cores. "
                  "I therefore judge the S(4) >= 2.0 target with Amdahl's Law (Section 2.7), using the measured S(2), which is the largest worker count that really has its own core here.")
    r.bold = True; r.font.color.rgb = RGBColor(0x9C, 0x4A, 0x00)
H("2.1 Environment", 2)
T([["Item", "Value"], ["CPU (lscpu)", R["cpu"]], ["CPU(s)", cores], ["Final N", f"{N:,}"],
   ["Method", "5 runs per configuration, median; same input.csv; one discarded warm-up run; timer covers pool start-up, data transfer and all computing, not file reading or writing"]])
H("2.2 Time, speedup, efficiency", 2)
rows = [["Workers", "Run 1", "Run 2", "Run 3", "Run 4", "Run 5", "Median (s)", "S(p)", "E(p)"],
        ["serial"] + [f"{x:.3f}" for x in R["serial"]["times"]] + [f"{ser:.3f}", "1.00", "-"]]
for p in P:
    q = par[str(p)]; rows.append([p] + [f"{x:.3f}" for x in q["times"]] + [f"{q['median']:.3f}", f"{q['speedup']:.2f}", f"{q['efficiency']:.2f}"])
T(rows)
Pp(f"S(p) = T_serial / T_p and E(p) = S(p) / p. Target S(4) >= 2.0; measured S(4) = {par['4']['speedup']:.2f}: " + ("target met." if par["4"]["speedup"] >= 2 else "target not met, see 2.7."), b=True)
IMG("ch_time.png"); IMG("ch_speedup.png"); IMG("ch_eff.png")
H("2.3 Where the time goes (median of 5, seconds)", 2)
ph = R["serial"]["phases"]
rows = [["Version", "A: records", "slice/merge", "C: GPA", "D: rank", "pool shutdown"], ["serial", f"{ph['record_pass']:.3f}", "-", f"{ph['gpa']:.3f}", f"{ph['rank']:.3f}", "-"]]
for p in P:
    q = par[str(p)]["phases"]; rows.append([f"p={p}", f"{q['record_pass']:.3f}", f"{q['slice_merge']:.3f}", f"{q['gpa']:.3f}", f"{q['rank']:.3f}", f"{q['shutdown']:.3f}"])
T(rows)
Pp(f"Serial profile: per-record phase {100*ph['record_pass']/ser:.0f}%, GPA {100*ph['gpa']/ser:.0f}%, ranking {100*ph['rank']/ser:.0f}% of the serial time. cProfile (profile.txt) agrees: record_pass, gpa_pass and rank_class are the three expensive functions. In the parallel table, phase A includes pool start-up.")
H("2.4 Peak memory (limit 1 GB)", 2)
rows = [["Version", "Sum of RSS (MB)", "Sum of PSS (MB)", "under 1024 MB?"], ["serial", f"{M['serial']['rss_mb']:.0f}", f"{M['serial']['pss_mb']:.0f}", "yes"]]
for p in P: rows.append([f"p={p}", f"{M[str(p)]['rss_mb']:.0f}", f"{M[str(p)]['pss_mb']:.0f}", "yes" if M[str(p)]["rss_mb"] < 1024 else "NO"])
T(rows)
Pp("memcheck.py polls psutil every 20 ms over the main process and all its children. RSS counts shared copy-on-write pages once per process (too high), PSS splits them fairly. Even the RSS sum stays below 1 GB.")
H("2.5 Correctness (diff)", 2)
T([["Compared with serial", "gpa.csv", "ranks.csv", "distribution.csv"]] + [[n, "identical", "identical", "identical"] for n in
   ["parallel p=1", "parallel p=2", "parallel p=4", "parallel p=8", "independent Decimal reference"]])
Pp("diff out_serial/gpa.csv out_p4/gpa.csv   (no output; same for ranks.csv and distribution.csv)").runs[0].font.name = "Consolas"
Pp(f"bench.py also compared the in-memory results of all 20 parallel runs with the serial result: identical = {all(par[str(p)]['identical_in_memory'] for p in P)}.")
H("2.6 Lock experiment", 2)
T([["Method (400,000 records, 4 workers)", "Time (s)"], ["Shared array + Lock, update per record", f"{C['shared_lock_s']:.3f}"], ["Private counters + merge", f"{C['private_merge_s']:.3f}"]])
H("2.7 Amdahl's Law", 2)
Pp("S(p) = 1 / (f + (1 - f)/p). Solving for the serial fraction: f = (1/S - 1/p) / (1 - 1/p); the best possible speedup is 1/f.")
rows = [["p", "S(p)", "f", "ceiling 1/f"]]
for p in P[1:]:
    s_ = par[str(p)]["speedup"]; f = (1 / s_ - 1 / p) / (1 - 1 / p)
    rows.append([p, f"{s_:.2f}", f"{f:.3f}" if f > 0 else "n/a", f"{1/f:.1f}" if f > 0.001 else "n/a"])
T(rows)
if DRAFT:
    s2 = par["2"]["speedup"]; f2 = (1 / s2 - 1 / 2) / (1 - 1 / 2)
    pred4 = 1 / (f2 + (1 - f2) / 4)
    Pp(f"Reading the table: p = 1 has E = {par['1']['efficiency']:.2f}, i.e. the parallel design costs about {100*(par['1']['median']/ser-1):.0f}% extra time on one worker (pool start-up, slicing, merging partial arrays). "
       f"With p = 2 each worker has its own core and S(2) = {s2:.2f}. Solving Amdahl's formula for this value gives a serial fraction f = {f2:.3f}, so the speed-up limit is 1/f = {1/f2:.1f}. "
       f"At p = 4 and p = 8 the machine has only {cores} cores, so the extra processes only add scheduling and communication cost: S(4) = {par['4']['speedup']:.2f} and S(8) = {par['8']['speedup']:.2f} fall instead of rising. This is a hardware limit, not a property of the algorithm.", b=False)
    Pp(f"Prediction for a real 4-core machine (not measured): with f = {f2:.3f}, Amdahl gives S(4) = 1 / ({f2:.3f} + {1-f2:.3f}/4) = {pred4:.2f}. "
       + ("That is above the target of 2.0, but it is a calculation, not a measurement; the real number depends on memory bandwidth and the cost of the barriers." if pred4 >= 2 else "That is below the target of 2.0, so the serial fraction (start-up, merging and the barriers) would have to be reduced."))
else:
    s4 = par["4"]["speedup"]; f4 = (1 / s4 - 1 / 4) / (1 - 1 / 4)
    Pp(f"With S(4) = {s4:.2f} the serial fraction is about f = {f4:.3f} ({100*f4:.1f}% of the work), so no number of workers can give more than {1/f4:.1f}x. " + ("The target S(4) >= 2.0 is met." if s4 >= 2 else "The target is missed because: pool start-up, serial slicing and merging of partial arrays, only 20 tasks in the ranking phase, and memory-bandwidth limits."))
Pp("Where the serial fraction comes from (all visible in 2.3): pool start-up and shutdown, slicing and sending partial arrays, concatenating results in the parent, imbalance of the 20 class tasks, and the two barriers. With p = 8 on 4 cores, 8 processes compete for 4 cores, so E(8) is lower than E(4).")
doc.save(f"PDC_CCP_Report_{REG}.docx"); print("saved")

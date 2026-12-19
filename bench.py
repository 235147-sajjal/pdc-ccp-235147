"""5 timed runs each of serial and parallel p=1,2,4,8; median reported.
Only the processing phase is timed (input already in memory).  usage: python3 bench.py input.csv"""
import json, os, statistics as st, subprocess, sys, time
from common import load_input
from serial import process_serial
from parallel import process_parallel

RUNS = 5
data = load_input(sys.argv[1])
out = {"N": len(data[0]), "runs": RUNS, "cpu": "", "cores": os.cpu_count(), "serial": {}, "parallel": {}}
for line in subprocess.run(["lscpu"], capture_output=True, text=True).stdout.splitlines():
    if line.startswith("Model name"):
        out["cpu"] = line.split(":", 1)[1].strip()
    if line.startswith("CPU(s):"):
        out["lscpu_cores"] = int(line.split(":")[1])

def timed(fn, *args):
    ph = {}
    t = time.perf_counter(); res = fn(*args, ph)
    return time.perf_counter() - t, ph, res

def same(a, b):
    return (a["gpa"] == b["gpa"] and a["counts"] == b["counts"] and
            all(a["ranked"][c][1:] == b["ranked"][c][1:] for c in range(1, 21)))

process_serial(data)                                   # warm-up, discarded
runs = [timed(process_serial, data) for _ in range(RUNS)]
ref = runs[0][2]
out["serial"] = {"times": [r[0] for r in runs], "median": st.median(r[0] for r in runs),
                 "phases": {k: st.median(r[1][k] for r in runs) for k in runs[0][1]}}
print("serial", out["serial"]["median"], flush=True)

for p in (1, 2, 4, 8):
    runs = [timed(process_parallel, data, p) for _ in range(RUNS)]
    med = st.median(r[0] for r in runs)
    out["parallel"][str(p)] = {
        "times": [r[0] for r in runs], "median": med,
        "speedup": out["serial"]["median"] / med,
        "efficiency": out["serial"]["median"] / med / p,
        "identical_in_memory": all(same(r[2], ref) for r in runs),
        "phases": {k: st.median(r[1][k] for r in runs) for k in runs[0][1]}}
    q = out["parallel"][str(p)]
    print(p, round(med, 3), round(q["speedup"], 2), q["identical_in_memory"], flush=True)
json.dump(out, open("results.json", "w"), indent=2)

"""SIZE RULE for d=7: start N=(7+1)*200000=1,600,000; while median serial time < 2 s, N += 1,000,000."""
import json, statistics, subprocess, sys
N, log = 1_600_000, []
while True:
    subprocess.run([sys.executable, "generate.py", str(N), "input.csv"], check=True, stdout=subprocess.DEVNULL)
    ts = []
    for _ in range(3):
        out = subprocess.run([sys.executable, "serial.py", "input.csv", "out_serial"],
                             capture_output=True, text=True, check=True).stdout
        ts.append(float(out.split("PROCESS_TIME=")[1].split()[0]))
    t = statistics.median(ts)
    log.append([N, round(t, 3)])
    print(f"N={N} serial={t:.3f}s", flush=True)
    if t >= 2.0:
        break
    N += 1_000_000
open("final_n.txt", "w").write(str(N))
json.dump(log, open("size_rule.json", "w"))
print("FINAL_N =", N)

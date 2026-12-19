"""Peak memory of the WHOLE program (parent + all workers), polled with psutil every 20 ms.
RSS sum over-counts pages shared by fork; PSS splits them fairly.  usage: python3 memcheck.py input.csv"""
import json, subprocess, sys, time, psutil

def run(cmd):
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL)
    top = psutil.Process(proc.pid)
    peak_rss = peak_pss = 0
    while proc.poll() is None:
        rss = pss = 0
        for q in [top] + top.children(recursive=True):
            try:
                rss += q.memory_info().rss
                pss += q.memory_full_info().pss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        peak_rss, peak_pss = max(peak_rss, rss), max(peak_pss, pss)
        time.sleep(0.02)
    return peak_rss / 2**20, peak_pss / 2**20

res = {"serial": run([sys.executable, "serial.py", sys.argv[1], "mem_s"])}
for p in (1, 2, 4, 8):
    res[str(p)] = run([sys.executable, "parallel.py", sys.argv[1], f"mem_p{p}", str(p)])
    print(p, res[str(p)], flush=True)
print("serial", res["serial"])
json.dump({k: {"rss_mb": v[0], "pss_mb": v[1]} for k, v in res.items()}, open("memory.json", "w"), indent=2)

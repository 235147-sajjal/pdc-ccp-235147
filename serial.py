"""Serial reference: one process, one thread.  usage: python3 serial.py input.csv outdir"""
import sys, time
from common import *


def process_serial(data, phases=None):
    t0 = time.perf_counter()
    S, N = n_students(data), len(data[0])
    acc, cl_of, counts = record_pass(data, 0, N, S)
    t1 = time.perf_counter()
    gpa, keys = gpa_pass([acc[1:]], [cl_of[1:]], 1)
    t2 = time.perf_counter()
    ranked = {cl: rank_class(cl, keys[cl]) for cl in range(1, N_CLASSES + 1)}
    t3 = time.perf_counter()
    if phases is not None:
        phases.update(record_pass=t1 - t0, gpa=t2 - t1, rank=t3 - t2)
    return {"gpa": gpa, "ranked": ranked, "counts": counts}


if __name__ == "__main__":
    data = load_input(sys.argv[1])
    start = time.perf_counter()                 # timer starts after input is in memory
    res = process_serial(data)
    print("PROCESS_TIME=%.4f" % (time.perf_counter() - start))   # stops before writing
    write_outputs(res, sys.argv[2])

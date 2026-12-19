"""Parallel version (processes, because of the GIL).  usage: python3 parallel.py input.csv outdir p

  A  record_pass on p chunks of records            (parallel)
  -- barrier 1: a GPA needs all 5 records of a student, they sit in different chunks
  B  parent adds the p count tables and cuts the partial arrays by student range
  C  gpa_pass on p student ranges                  (parallel)
  -- barrier 2: ranking needs every GPA of the class
  D  rank_class for the 20 classes                 (parallel, 20 tasks)
"""
import sys, time
import multiprocessing as mp
from common import *

_DATA = None        # set before the pool is forked, so workers inherit it (no pickling)


def _task_a(args):
    lo, hi, S = args
    return record_pass(_DATA, lo, hi, S)


def _task_c(args):
    first, acc_parts, cl_parts = args
    return gpa_pass(acc_parts, cl_parts, first)


def _task_d(args):
    return rank_class(*args)


def split(n, p, start=0):
    """p nearly equal [lo, hi) ranges covering start .. start+n"""
    size, extra, out, lo = n // p, n % p, [], start
    for i in range(p):
        hi = lo + size + (i < extra)
        out.append((lo, hi))
        lo = hi
    return out


def process_parallel(data, p, phases=None):
    global _DATA
    _DATA = data
    t0 = time.perf_counter()
    S, N = n_students(data), len(data[0])
    pool = mp.get_context("fork").Pool(p)               # start-up is inside the timer
    try:
        parts = pool.map(_task_a, [(lo, hi, S) for lo, hi in split(N, p)], chunksize=1)
        t1 = time.perf_counter()
        counts = [sum(col) for col in zip(*(c for _, _, c in parts))]
        jobs = [(lo, [a[lo:hi] for a, _, _ in parts], [c[lo:hi] for _, c, _ in parts])
                for lo, hi in split(S, p, 1)]
        t2 = time.perf_counter()
        outs = pool.map(_task_c, jobs, chunksize=1)
        gpa, by_class = array("H"), {}
        for g, keys in outs:
            gpa.extend(g)
            for cl, k in keys.items():
                by_class.setdefault(cl, array("q")).extend(k)
        t3 = time.perf_counter()
        ranked = {r[0]: r for r in pool.map(
            _task_d, [(cl, by_class[cl]) for cl in range(1, N_CLASSES + 1)], chunksize=1)}
        t4 = time.perf_counter()
    finally:
        pool.close(); pool.join()
    t5 = time.perf_counter()
    if phases is not None:
        phases.update(record_pass=t1 - t0, slice_merge=t2 - t1, gpa=t3 - t2,
                      rank=t4 - t3, shutdown=t5 - t4)
    return {"gpa": gpa, "ranked": ranked, "counts": counts}


if __name__ == "__main__":
    data = load_input(sys.argv[1])
    p = int(sys.argv[3])
    start = time.perf_counter()
    res = process_parallel(data, p)
    print("PROCESS_TIME=%.4f" % (time.perf_counter() - start))
    write_outputs(res, sys.argv[2])

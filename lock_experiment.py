"""Conflict 5: ONE shared counter array behind a Lock (update per record) versus
PRIVATE counters per worker merged at the end.  400,000 records, 4 workers.
usage: python3 lock_experiment.py input.csv"""
import json, multiprocessing as mp, sys, time
from common import *
from parallel import split

M, P = 400_000, 4
DATA = load_input(sys.argv[1])
shared = lock = None

def init(arr, lk):
    global shared, lock
    shared, lock = arr, lk

def with_lock(rng):
    lo, hi = rng
    for c, m in zip(DATA[2][lo:hi], DATA[4][lo:hi]):
        with lock:
            shared[c * 9 + GRADE_OF[m]] += 1

def private(rng):
    lo, hi = rng
    cnt = [0] * 360
    for c, m in zip(DATA[2][lo:hi], DATA[4][lo:hi]):
        cnt[c * 9 + GRADE_OF[m]] += 1
    return cnt

ctx = mp.get_context("fork")
arr, lk = ctx.Array("q", 360, lock=False), ctx.Lock()
t = time.perf_counter()
with ctx.Pool(P, initializer=init, initargs=(arr, lk)) as pool:
    pool.map(with_lock, split(M, P), chunksize=1)
t_lock = time.perf_counter() - t
t = time.perf_counter()
with ctx.Pool(P) as pool:
    parts = pool.map(private, split(M, P), chunksize=1)
merged = [sum(col) for col in zip(*parts)]
t_priv = time.perf_counter() - t
r = {"shared_lock_s": t_lock, "private_merge_s": t_priv, "same_result": list(arr) == merged,
     "slowdown": t_lock / t_priv}
print(r); json.dump(r, open("counters.json", "w"), indent=2)

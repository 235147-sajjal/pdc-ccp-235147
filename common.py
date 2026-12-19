"""Shared pieces used by BOTH serial.py and parallel.py (Reg# 235147).

Rule I followed: no floats anywhere.  Grade points are kept x100 as ints
(3.67 -> 367).  For every student I only need two integers:
    W = sum(points100 * credit)      C = sum(credit)
and then  GPA*100 = (2W + C) // (2C)  which is exactly "round half up" of W/C.
Integer sums do not care in which order they are added, so any way of
splitting the records between workers gives the same digits.

Per-student partial result is ONE int:  (W << 5) | C
  C <= 20 fits in 5 bits, so adding two packed ints adds both W and C.
"""
from array import array

GRADES = ("A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F")
N_COURSES = 40
N_CLASSES = 20
SID_BITS = 24                       # student ids < 16.7 million

# (lowest mark, grade index, points x100)
_SCALE = ((85, 0, 400), (80, 1, 367), (75, 2, 333), (70, 3, 300), (65, 4, 267),
          (60, 5, 233), (55, 6, 200), (50, 7, 167), (0, 8, 0))


def _lookup(mark, col):
    for low, gi, pts in _SCALE:
        if mark >= low:
            return gi if col == 0 else pts


GRADE_OF = [_lookup(m, 0) for m in range(101)]     # mark -> grade index
POINTS_OF = [_lookup(m, 1) for m in range(101)]    # mark -> points x100


def load_input(path):
    """Read the csv into typed arrays (about 8 bytes per record).  NOT timed."""
    sid, cls, crs = array("i"), array("B"), array("B")
    hrs, mrk = array("B"), array("B")
    with open(path) as f:
        f.readline()
        for line in f:
            a, b, c, d, e = line.split(",")
            sid.append(int(a)); cls.append(int(b)); crs.append(int(c[1:]) - 1)
            hrs.append(int(d)); mrk.append(int(e))
    return sid, cls, crs, hrs, mrk


def n_students(data):
    return len(data[0]) // 5


def record_pass(data, lo, hi, S):
    """Work on records lo..hi-1.  Returns
       acc    : array, acc[s] = packed partial (W<<5|C) of student s from THESE records
       cl_of  : array, class of every student seen in this chunk (0 = not seen)
       counts : private grade counters, index course*9+grade"""
    sid, cls, crs, hrs, mrk = data
    acc = array("i", bytes(4 * (S + 1)))
    cl_of = array("B", bytes(S + 1))
    counts = [0] * (N_COURSES * 9)
    grade_of, points_of = GRADE_OF, POINTS_OF
    for s, cl, c, h, m in zip(sid[lo:hi], cls[lo:hi], crs[lo:hi], hrs[lo:hi], mrk[lo:hi]):
        acc[s] += ((points_of[m] * h) << 5) + h
        cl_of[s] = cl
        counts[c * 9 + grade_of[m]] += 1
    return acc, cl_of, counts


def gpa_pass(acc_parts, cl_parts, first_sid):
    """Needs ALL partials of the students in this range (that is the barrier).
    acc_parts / cl_parts: lists of arrays, each covering ids first_sid, first_sid+1, ...
    Returns (gpa array in hundredths, {class: array of sort keys})."""
    gpa = array("H")
    keys = {}
    sid = first_sid
    for packed_tuple, cl_tuple in zip(zip(*acc_parts), zip(*cl_parts)):
        v = sum(packed_tuple)
        c = v & 31
        g = (2 * (v >> 5) + c) // (2 * c)
        gpa.append(g)
        cl = max(cl_tuple)
        bucket = keys.get(cl)
        if bucket is None:
            bucket = keys[cl] = array("q")
        bucket.append(((400 - g) << SID_BITS) | sid)    # sorts by -GPA, then id
        sid += 1
    return gpa, keys


def rank_class(cl, keys):
    """Sort one class and give ranks (ties share, next rank skipped)."""
    mask = (1 << SID_BITS) - 1
    sids, gpas, ranks = array("i"), array("H"), array("i")
    prev_g, prev_rank = -1, 0
    for pos, k in enumerate(sorted(keys), 1):
        g = 400 - (k >> SID_BITS)
        rank = prev_rank if g == prev_g else pos
        sids.append(k & mask); gpas.append(g); ranks.append(rank)
        prev_g, prev_rank = g, rank
    return cl, sids, gpas, ranks


def two_dec(g):
    return f"{g // 100}.{g % 100:02d}"


def write_outputs(res, outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "gpa.csv"), "w") as f:
        f.write("student_id,gpa\n")
        f.write("".join(f"{i},{two_dec(g)}\n" for i, g in enumerate(res["gpa"], 1)))
    with open(os.path.join(outdir, "ranks.csv"), "w") as f:
        f.write("class_id,student_id,gpa,rank\n")
        for cl in range(1, N_CLASSES + 1):
            _, s, g, r = res["ranked"][cl]
            f.write("".join(f"{cl},{a},{two_dec(b)},{c}\n" for a, b, c in zip(s, g, r)))
    with open(os.path.join(outdir, "distribution.csv"), "w") as f:
        f.write("course_code,grade,count\n")
        for c in range(N_COURSES):
            for gi, name in enumerate(GRADES):
                f.write(f"C{c + 1:02d},{name},{res['counts'][c * 9 + gi]}\n")

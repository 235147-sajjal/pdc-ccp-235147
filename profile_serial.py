"""cProfile of the serial version -> profile.txt.  usage: python3 profile_serial.py input.csv"""
import cProfile, io, pstats, sys
from common import load_input
from serial import process_serial
d = load_input(sys.argv[1])
pr = cProfile.Profile(); pr.enable(); process_serial(d); pr.disable()
buf = io.StringIO(); pstats.Stats(pr, stream=buf).sort_stats("cumulative").print_stats(8)
open("profile.txt", "w").write(buf.getvalue()); print(buf.getvalue())

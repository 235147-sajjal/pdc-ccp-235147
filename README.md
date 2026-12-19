# PDC CCP - Parallel Result Processing (Reg# 235147, d = 7)
Python 3.10+, Ubuntu, at least 4 cores.   `pip install psutil matplotlib python-docx`

## Run (exact commands)
```
python3 find_n.py                                  # size rule (start 1,600,000) -> final_n.txt, size_rule.json
python3 generate.py $(cat final_n.txt) input.csv   # regenerate the input (seed 235147)
python3 serial.py input.csv out_serial             # prints PROCESS_TIME
python3 parallel.py input.csv out_p4 4             # repeat with 1 2 4 8
for f in gpa ranks distribution; do diff out_serial/$f.csv out_p4/$f.csv; done   # no output = identical
python3 verify_reference.py input.csv out_ref      # independent Decimal check, then diff against out_serial
python3 bench.py input.csv                         # 5 runs x (serial,1,2,4,8) -> results.json
python3 memcheck.py input.csv                      # peak memory of all processes -> memory.json
python3 lock_experiment.py input.csv               # shared+Lock vs private counters -> counters.json
python3 profile_serial.py input.csv                # cProfile -> profile.txt
lscpu                                              # CPU model and cores for the report
python3 make_report.py                             # builds PDC_CCP_Report_235147.docx
```
Files: common.py (shared kernels), serial.py, parallel.py, generate.py, find_n.py and the measuring scripts.
Do not upload input.csv (it is regenerated from the seed).

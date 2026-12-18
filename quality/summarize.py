#!/usr/bin/env python3
"""Resume los JSON de k6 (quality/reports/qs*_*.json): p95, errores y throughput por corrida y su mediana."""
import glob
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

folder = sys.argv[1] if len(sys.argv) > 1 else "quality/reports"
groups = defaultdict(list)
for path in sorted(glob.glob(f"{folder}/qs*_run*.json")):
    key = re.sub(r"_run\d+\.json$", "", Path(path).name)
    with open(path, encoding="utf-8") as report:
        m = json.load(report)["metrics"]
    p95 = m["http_req_duration{scenario:load}"]["p(95)"]
    failed = m["http_req_failed{scenario:load}"]
    err = failed.get("value", failed.get("rate", 0))
    rps = m["http_reqs{scenario:load}"]["rate"]
    groups[key].append((p95, err, rps))

print(f"{'grupo':<16}{'corridas':>9}{'p95 (ms)':>12}{'errores':>10}{'req/s':>9}   p95 por corrida")
for key, runs in groups.items():
    p95s = [r[0] for r in runs]
    median_p95 = statistics.median(p95s)
    median_errors = statistics.median(r[1] for r in runs)
    verdict = "PASS" if median_p95 < 300 and median_errors < 0.01 else "FAIL"
    print(f"{key:<16}{len(runs):>9}{statistics.median(p95s):>12.1f}"
          f"{statistics.median(r[1] for r in runs) * 100:>9.2f}%{statistics.median(r[2] for r in runs):>9.1f}   "
          + ", ".join(f"{x:.0f}" for x in p95s) + f"   {verdict}")

levels = []
for key, runs in groups.items():
    match = re.fullmatch(r"qs2_vus(\d+)", key)
    if match:
        levels.append((
            int(match.group(1)),
            statistics.median(r[0] for r in runs),
            statistics.median(r[1] for r in runs),
            statistics.median(r[2] for r in runs),
        ))

levels.sort()
if len(levels) < 2:
    print("\nQS-2 knee: insufficient load levels to identify a trend.")
else:
    # Treat a 20% drop in throughput per VU from one tested step to the next
    # as the operational knee; this is an explicit assumption, not a system SLO.
    knee = None
    for previous, current in zip(levels, levels[1:]):
        previous_efficiency = previous[3] / previous[0]
        current_efficiency = current[3] / current[0]
        if current_efficiency <= previous_efficiency * 0.8:
            knee = current[0]
            break
    max_tested = levels[-1][0]
    if knee is None:
        print(f"\nQS-2 knee: not observed up to {max_tested} VUs (maximum tested); "
              "the capacity limit beyond this load is unknown.")
    else:
        print(f"\nQS-2 knee: first observed at {knee} VUs "
              f"(throughput per VU dropped by at least 20% from the preceding step); "
              f"maximum tested: {max_tested} VUs.")

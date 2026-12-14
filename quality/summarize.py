#!/usr/bin/env python3
"""Resume los JSON de k6 (quality/reports/qs*_*.json): p95, errores y throughput por corrida y su mediana."""
import glob
import json
import re
import statistics
import sys
from collections import defaultdict

folder = sys.argv[1] if len(sys.argv) > 1 else "quality/reports"
groups = defaultdict(list)
for path in sorted(glob.glob(f"{folder}/qs*_run*.json")):
    key = re.sub(r"_run\d+\.json$", "", path.split("/")[-1])
    m = json.load(open(path))["metrics"]
    p95 = m["http_req_duration{scenario:load}"]["p(95)"]
    failed = m["http_req_failed{scenario:load}"]
    err = failed.get("value", failed.get("rate", 0))
    rps = m["http_reqs{scenario:load}"]["rate"]
    groups[key].append((p95, err, rps))

print(f"{'grupo':<16}{'corridas':>9}{'p95 (ms)':>12}{'errores':>10}{'req/s':>9}   p95 por corrida")
for key, runs in groups.items():
    p95s = [r[0] for r in runs]
    print(f"{key:<16}{len(runs):>9}{statistics.median(p95s):>12.1f}"
          f"{statistics.median(r[1] for r in runs) * 100:>9.2f}%{statistics.median(r[2] for r in runs):>9.1f}   "
          + ", ".join(f"{x:.0f}" for x in p95s))

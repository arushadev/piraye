"""Measure package import in fresh Python interpreters."""

import json
import os
from pathlib import Path
import subprocess
import sys
from statistics import median


def main() -> None:
    probe = """
from benchmark_support import peak_rss_mib
from time import perf_counter
import json
import os
import sys

reads = []
def audit(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = os.fsdecode(args[0]).replace(os.sep, "/")
        if "/normalizer/data/" in path and path.endswith(".json"):
            reads.append(path)
sys.addaudithook(audit)
start = perf_counter()
import piraye
print(json.dumps([perf_counter() - start, peak_rss_mib(), len(reads)]))
"""
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(Path(__file__).parent), env.get("PYTHONPATH"))))
    samples = [
        json.loads(subprocess.check_output([sys.executable, "-c", probe], text=True, env=env))
        for _ in range(5)
    ]
    elapsed, peak, reads = map(median, zip(*samples))
    print(f"cold import: {elapsed * 1000:.2f} ms, {peak:.1f} MiB peak RSS, {reads} mapping reads")


if __name__ == "__main__":
    main()

"""Measure package import in fresh Python interpreters."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from statistics import median

from benchmark_support import report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON Lines")
    args = parser.parse_args()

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
    samples = [json.loads(subprocess.check_output([sys.executable, "-c", probe], text=True, env=env)) for _ in range(5)]
    elapsed, peak, reads = map(median, zip(*samples, strict=True))
    cold = f"{elapsed * 1000:.2f}"
    rss = f"{peak:.1f}"
    report(
        {"Cold ms": cold, "Peak RSS MiB": rss, "Mapping reads": str(reads)},
        f"cold import: {cold} ms, {rss} MiB peak RSS, {reads} mapping reads",
        json_output=args.json,
    )


if __name__ == "__main__":
    main()

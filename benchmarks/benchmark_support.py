"""Shared inputs and measurements for the repository benchmarks."""

import json

from pathlib import Path
import resource
from statistics import median
import sys
from time import perf_counter


SIZES = ("short", "10kb", "1mb")


def report(row: dict[str, str], message: str, *, json_output: bool) -> None:
    print(json.dumps(row) if json_output else message)


def corpus(size: str, *, whitespace_heavy: bool = False) -> str:
    passage = (Path(__file__).parent / "data" / "mixed.txt").read_bytes()
    if size == "short":
        return passage.splitlines()[0].decode()
    if whitespace_heavy:
        passage += b" " * 1024 + b"\n"
    length = {"10kb": 10 * 1024, "1mb": 1024 * 1024}[size]
    data = (passage * (length // len(passage) + 1))[:length]
    text = data.decode(errors="ignore")
    return text + " " * (length - len(text.encode()))


def measure(operation, repeats: int) -> tuple[float, float, object]:
    start = perf_counter()
    result = operation()
    cold = perf_counter() - start
    warm_samples = []
    for _ in range(repeats):
        result = None
        start = perf_counter()
        result = operation()
        warm_samples.append(perf_counter() - start)
    return cold, median(warm_samples), result


def peak_rss_mib() -> float:
    high_water = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return high_water / (1024 ** (2 if sys.platform == "darwin" else 1))

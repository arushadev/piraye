"""Measure token merging with prebuilt streams and no tokenizer setup."""

import argparse
from functools import partial
from statistics import median
from time import process_time
from timeit import Timer

from benchmark_support import report

from piraye.tasks.tokenizer.impl.token_merger import TokenMerger
from piraye.tasks.tokenizer.token import Token


def disjoint_streams(size: int) -> tuple[list[Token], list[Token]]:
    return (
        [Token("ab", "first", (4 * i, 4 * i + 2), []) for i in range(size)],
        [Token("cd", "second", (4 * i + 2, 4 * i + 4), []) for i in range(size)],
    )


def nested_streams(size: int) -> tuple[list[Token], list[Token]]:
    return (
        [Token("ab" * size, "parent", (0, 2 * size), [])],
        [Token("a", "child", (2 * i, 2 * i + 1), []) for i in range(size)],
    )


def overlapping_streams(size: int) -> tuple[list[Token], list[Token]]:
    return (
        [Token("abc", "first", (4 * i, 4 * i + 3), []) for i in range(size)],
        [Token("cde", "second", (4 * i + 2, 4 * i + 5), []) for i in range(size)],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON Lines")
    args = parser.parse_args()

    merger = TokenMerger()
    if not args.json:
        print(f"{'case':<13} {'input tokens':>12} {'CPU ms':>11} {'us/token':>10}")
    for name, make_streams in (
        ("disjoint", disjoint_streams),
        ("nested", nested_streams),
        ("overlapping", overlapping_streams),
    ):
        for size in (2_000, 4_000, 8_000, 16_000, 32_000):
            previous, new = make_streams(size)
            result = merger.merge(previous, new)
            count = len(previous) + len(new)
            if name == "nested":
                assert len(result) == 1 and result[0].sub_tokens == new
            else:
                assert len(result) == count and all(not token.sub_tokens for token in result)

            timer = Timer(partial(merger.merge, previous, new), timer=process_time)
            elapsed = median(timer.repeat(repeat=5, number=3)) / 3
            tokens = f"{count:,}"
            cpu_ms = f"{elapsed * 1000:.2f}"
            per_token = f"{elapsed * 1_000_000 / count:.2f}"
            report(
                {"Case": name, "Input tokens": tokens, "CPU ms": cpu_ms, "µs/token": per_token},
                f"{name:<13} {tokens:>12} {cpu_ms:>11} {per_token:>10}",
                json_output=args.json,
            )


if __name__ == "__main__":
    main()

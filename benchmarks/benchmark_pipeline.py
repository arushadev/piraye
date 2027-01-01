"""Measure token merging with prebuilt streams and no tokenizer setup."""

from statistics import median
from time import process_time
from timeit import Timer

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
    merger = TokenMerger()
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

            timer = Timer(lambda: merger.merge(previous, new), timer=process_time)
            elapsed = median(timer.repeat(repeat=5, number=3)) / 3
            print(f"{name:<13} {count:>12,d} {elapsed * 1000:>11.2f} {elapsed * 1_000_000 / count:>10.2f}")


if __name__ == "__main__":
    main()

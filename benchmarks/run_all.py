"""Run the Piraye benchmark suite and summarize the results in Markdown tables."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from benchmark_support import SIZES

_NUMERIC = re.compile(r"^-?[\d,]+(?:\.\d+)?$")
_NORMALIZER_MODES = ("character", "word", "sentence", "lingua")
_TOKENIZER_MODES = ("regex", "word", "sentence")


def print_table(title: str, rows: list[dict[str, str]]) -> None:
    columns = list(dict.fromkeys(key for row in rows for key in row))
    cells = [[row.get(column, "—") for column in columns] for row in rows]
    widths = [max(len(cell) for cell in column) for column in zip(columns, *cells, strict=True)]
    numeric = [
        any(row.get(column, "—") != "—" for row in rows)
        and all(_NUMERIC.fullmatch(row.get(column, "—")) for row in rows if row.get(column, "—") != "—")
        for column in columns
    ]

    def align(values: list[str]) -> list[str]:
        return [
            value.rjust(width) if right else value.ljust(width)
            for value, width, right in zip(values, widths, numeric, strict=True)
        ]

    print(f"\n## {title}\n")
    print("| " + " | ".join(align(columns)) + " |")
    print("| " + " | ".join("-" * width for width in widths) + " |")
    for row in cells:
        print("| " + " | ".join(align(row)) + " |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes", nargs="+", choices=SIZES, default=SIZES, help="corpus sizes to benchmark (default: all sizes)"
    )
    parser.add_argument(
        "--variants",
        action="store_true",
        help="also run M4 comparison variants (whitespace-heavy, plain, and force-lookup inputs)",
    )
    args = parser.parse_args()

    groups = {
        "Cold import": [("benchmark_import.py",)],
        "Mapping and construction": [
            ("benchmark_mapping.py", case) for case in ("empty", "mapping", "character", "multilingual", "detector")
        ],
        "Normalization": [("benchmark_normalizer.py", mode, size) for size in args.sizes for mode in _NORMALIZER_MODES],
        "Tokenization": [("benchmark_tokenizer.py", mode, size) for size in args.sizes for mode in _TOKENIZER_MODES],
        "Text cleaning": [("benchmark_tokenizer.py", "regex", size, "--clean-only") for size in args.sizes],
        "Pipeline merging": [("benchmark_pipeline.py",)],
    }
    if args.variants:
        groups["Normalization variants"] = [
            *(
                ("benchmark_normalizer.py", mode, size, "--whitespace-heavy")
                for size in args.sizes
                for mode in _NORMALIZER_MODES
            ),
            *(("benchmark_normalizer.py", "character", size, "--plain") for size in args.sizes),
        ]
        groups["Cleaning variants"] = [
            ("benchmark_tokenizer.py", "regex", size, "--clean-only", "--force-lookup") for size in args.sizes
        ]

    directory = Path(__file__).resolve().parent
    tables: dict[str, list[dict[str, str]]] = {}
    for title, commands in groups.items():
        rows = []
        for script, *arguments in commands:
            label = " ".join((script, *arguments))
            print(f"Running {label}", file=sys.stderr, flush=True)
            result = subprocess.run(
                [sys.executable, "-u", str(directory / script), *arguments, "--json"],
                stdout=subprocess.PIPE,
                encoding="utf-8",
                check=False,
            )
            if result.returncode:
                if result.stdout:
                    print(result.stdout, file=sys.stderr, end="")
                raise SystemExit(result.returncode)

            try:
                measurements = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{label} produced invalid benchmark output: {exc}") from exc
            if not measurements:
                raise SystemExit(f"{label} produced no benchmark results")
            rows.extend(measurements)
        tables[title] = rows

    print("# Piraye benchmark results")
    for title, rows in tables.items():
        print_table(title, rows)


if __name__ == "__main__":
    main()

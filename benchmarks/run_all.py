"""Run the Piraye benchmark suite and summarize the results in Markdown tables."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from benchmark_support import SIZES


def print_table(title: str, rows: list[dict[str, str]]) -> None:
    columns = list(dict.fromkeys(key for row in rows for key in row))
    cells = [[row.get(column, "—") for column in columns] for row in rows]
    widths = [max(len(cell) for cell in column) for column in zip(columns, *cells, strict=True)]

    print(f"\n## {title}\n")
    print("| " + " | ".join(header.ljust(width) for header, width in zip(columns, widths, strict=True)) + " |")
    print("| " + " | ".join("-" * width for width in widths) + " |")
    for row in cells:
        print("| " + " | ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)) + " |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes", nargs="+", choices=SIZES, default=SIZES, help="corpus sizes to benchmark (default: all sizes)"
    )
    args = parser.parse_args()

    groups = {
        "Cold import": [("benchmark_import.py",)],
        "Mapping and construction": [
            ("benchmark_mapping.py", case) for case in ("empty", "mapping", "character", "multilingual", "detector")
        ],
        "Normalization": [
            ("benchmark_normalizer.py", mode, size)
            for size in args.sizes
            for mode in ("character", "word", "sentence", "lingua")
        ],
        "Tokenization": [
            ("benchmark_tokenizer.py", mode, size) for size in args.sizes for mode in ("regex", "word", "sentence")
        ],
        "Text cleaning": [("benchmark_tokenizer.py", "regex", size, "--clean-only") for size in args.sizes],
        "Pipeline merging": [("benchmark_pipeline.py",)],
    }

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

"""Measure mapping reads and first and repeated construction in a fresh process."""

import argparse
from functools import partial
import os
import sys
from time import perf_counter

from benchmark_support import measure, peak_rss_mib, report

from piraye import NormalizerBuilder
from piraye.tasks.normalizer.mappings import MappingDict


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("empty", "mapping", "character", "multilingual", "detector"))
    parser.add_argument("--json", action="store_true", help="emit JSON Lines")
    args = parser.parse_args()
    reads = []

    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            path = os.fsdecode(args[0]).replace(os.sep, "/")
            if "/normalizer/data/" in path and path.endswith(".json"):
                reads.append(path)

    sys.addaudithook(audit)
    if args.case == "empty":
        operation = partial(MappingDict.load_jsons, [])
    elif args.case == "mapping":
        operation = partial(MappingDict.load_jsons, ["alphabet_fa", "alphabet_en", "digit_fa", "punc_fa"])
    elif args.case == "character":
        operation = NormalizerBuilder().alphabet_fa().digit_fa().punctuation_fa().tokenizing().build
    elif args.case == "multilingual":
        from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder

        operation = MultiLingualNormalizerBuilder().build
    else:
        from lingua import Language, LanguageDetectorBuilder

        def operation():
            return LanguageDetectorBuilder.from_languages(Language.PERSIAN, Language.ARABIC, Language.ENGLISH).build()

    start = perf_counter()
    result = operation()
    first = perf_counter() - start
    first_reads = len(reads)
    _, warm, _ = measure(operation, repeats=9)
    first_ms = f"{first * 1000:.3f}"
    warm_ms = f"{warm * 1000:.3f}"
    warm_reads = f"{(len(reads) - first_reads) / 10:g}"
    rss = f"{peak_rss_mib():.1f}"
    report(
        {
            "Case": args.case,
            "First ms": first_ms,
            "Warm ms": warm_ms,
            "First reads": str(first_reads),
            "Warm reads": warm_reads,
            "Peak RSS MiB": rss,
        },
        f"{args.case}: first {first_ms} ms/{first_reads} reads, warm {warm_ms} ms/{warm_reads} reads, {rss} MiB peak RSS",
        json_output=args.json,
    )
    if args.case == "detector":
        first_detect, warm_detect, _ = measure(
            lambda: result.detect_language_of("Hello, سلام! مرحبا."),
            repeats=9,
        )
        first_ms = f"{first_detect * 1000:.3f}"
        warm_ms = f"{warm_detect * 1000:.3f}"
        rss = f"{peak_rss_mib():.1f}"
        report(
            {
                "Case": "detection",
                "First ms": first_ms,
                "Warm ms": warm_ms,
                "First reads": "0",
                "Warm reads": "0",
                "Peak RSS MiB": rss,
            },
            f"detection: first {first_ms} ms, warm {warm_ms} ms, {rss} MiB peak RSS",
            json_output=args.json,
        )


if __name__ == "__main__":
    main()

"""Measure mapping reads and first and repeated construction in a fresh process."""

import argparse
from functools import partial
import os
import sys
from time import perf_counter

from benchmark_support import measure, peak_rss_mib

from piraye import NormalizerBuilder
from piraye.tasks.normalizer.mappings import MappingDict


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("empty", "mapping", "character", "multilingual", "detector"))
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
    print(
        f"{args.case}: first {first * 1000:.3f} ms/{first_reads} reads, "
        f"warm {warm * 1000:.3f} ms/{(len(reads) - first_reads) / 10:g} reads, "
        f"{peak_rss_mib():.1f} MiB peak RSS"
    )
    if args.case == "detector":
        first_detect, warm_detect, _ = measure(
            lambda: result.detect_language_of("Hello, سلام! مرحبا."),
            repeats=9,
        )
        print(
            f"detection: first {first_detect * 1000:.3f} ms, warm {warm_detect * 1000:.3f} ms, "
            f"{peak_rss_mib():.1f} MiB peak RSS"
        )


if __name__ == "__main__":
    main()

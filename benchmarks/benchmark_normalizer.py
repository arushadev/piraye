"""Measure first and repeated normalization in a fresh process."""

import argparse
from hashlib import sha256

from benchmark_support import SIZES, corpus, measure, peak_rss_mib

from piraye import NormalizerBuilder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("character", "word", "sentence", "lingua"))
    parser.add_argument("size", choices=SIZES)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--plain", action="store_true", help="Use only length-preserving alphabet and digit rules")
    parser.add_argument("--whitespace-heavy", action="store_true", help="Include long whitespace runs in the passage")
    args = parser.parse_args()

    builder = NormalizerBuilder().alphabet_en().digit_en()
    if not args.plain:
        builder.punctuation_en().diacritic_delete().space_normal().remove_extra_spaces()
    character = builder.build()
    if args.mode == "character":
        normalizer = character
    else:
        from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder

        multilingual = MultiLingualNormalizerBuilder(dict.fromkeys(("fa", "ar", "en"), character))
        configure = {
            "word": multilingual.word_level,
            "sentence": multilingual.sentence_level,
            "lingua": multilingual.lingua_mode,
        }[args.mode]
        normalizer = configure().build()

    text = corpus(args.size, whitespace_heavy=args.whitespace_heavy)
    first, warm, result = measure(lambda: normalizer.normalize(text), args.repeats)
    peak = peak_rss_mib()
    fingerprint = sha256(repr(result).encode()).hexdigest()[:12]
    print(
        f"{args.mode}/{args.size}{'/plain' if args.plain else ''}{'/whitespace' if args.whitespace_heavy else ''} "
        f"({len(text.encode()):,} bytes): first {first * 1000:.2f} ms, "
        f"warm {warm * 1000:.2f} ms, {len(text) / warm:,.0f} chars/s, {1 / warm:,.2f} docs/s, "
        f"{peak:.1f} MiB peak RSS, result {fingerprint}"
    )


if __name__ == "__main__":
    main()

"""Measure first and repeated normalization in a fresh process."""

import argparse
from hashlib import sha256

from benchmark_support import SIZES, corpus, measure, peak_rss_mib, report

from piraye import NormalizerBuilder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("character", "word", "sentence", "lingua"))
    parser.add_argument("size", choices=SIZES)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--plain", action="store_true", help="Use only length-preserving alphabet and digit rules")
    parser.add_argument("--whitespace-heavy", action="store_true", help="Include long whitespace runs in the passage")
    parser.add_argument("--json", action="store_true", help="emit JSON Lines")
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
    case = f"{args.mode}/{args.size}{'/plain' if args.plain else ''}{'/whitespace' if args.whitespace_heavy else ''}"
    size = f"{len(text.encode()):,}"
    first_ms = f"{first * 1000:.2f}"
    warm_ms = f"{warm * 1000:.2f}"
    chars_per_second = f"{len(text) / warm:,.0f}"
    docs_per_second = f"{1 / warm:,.2f}"
    rss = f"{peak:.1f}"
    report(
        {
            "Case": case,
            "Input bytes": size,
            "First ms": first_ms,
            "Warm ms": warm_ms,
            "Chars/s": chars_per_second,
            "Docs/s": docs_per_second,
            "Peak RSS MiB": rss,
            "Fingerprint": fingerprint,
        },
        f"{case} ({size} bytes): first {first_ms} ms, warm {warm_ms} ms, {chars_per_second} chars/s, "
        f"{docs_per_second} docs/s, {rss} MiB peak RSS, result {fingerprint}",
        json_output=args.json,
    )


if __name__ == "__main__":
    main()

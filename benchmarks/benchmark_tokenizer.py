"""Measure tokenizer throughput and verify token-tree output fingerprints."""

import argparse
from hashlib import sha256

from benchmark_support import SIZES, corpus, measure, peak_rss_mib, report

from piraye import NltkSentenceTokenizer, NltkWordTokenizer
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("regex", "word", "sentence"))
    parser.add_argument("size", choices=SIZES)
    parser.add_argument("--force-lookup", action="store_true", help="Use the mutable mapping instead of translation")
    parser.add_argument("--clean-only", action="store_true", help="Time text cleaning without token matching")
    parser.add_argument("--json", action="store_true", help="emit JSON Lines")
    args = parser.parse_args()

    factories = {
        "regex": lambda: RegexTokenizer(r"\w+|[^\w\s]"),
        "word": NltkWordTokenizer,
        "sentence": NltkSentenceTokenizer,
    }
    tokenizer = factories[args.mode]()
    if args.force_lookup:
        # Accessing the per-instance mapping enables the general offset-aware path.
        tokenizer._en_mapping = dict(tokenizer._en_mapping)
    text = corpus(args.size)
    if args.clean_only:
        first, warm, cleaned = measure(lambda: tokenizer._clean_text(text), repeats=5)
        rss = f"{peak_rss_mib():.1f}"
        digest = sha256(cleaned.encode()).hexdigest()[:12]
        first_ms = f"{first * 1000:.2f}"
        warm_ms = f"{warm * 1000:.2f}"
        chars_per_second = f"{len(text) / warm:,.0f}"
        report(
            {
                "Size": args.size,
                "First ms": first_ms,
                "Warm ms": warm_ms,
                "Chars/s": chars_per_second,
                "Peak RSS MiB": rss,
                "Fingerprint": digest,
            },
            f"clean/{args.size}: first {first_ms} ms, warm {warm_ms} ms, "
            f"{chars_per_second} chars/s, {rss} MiB peak RSS, result {digest}",
            json_output=args.json,
        )
        return

    first, warm, tokens = measure(lambda: tokenizer.tokenize(text), repeats=3)
    rss = f"{peak_rss_mib():.1f}"
    digest = sha256()
    for token in tokens:
        digest.update(repr(token).encode())
    case = f"{args.mode}/{args.size}"
    count = f"{len(tokens):,}"
    first_ms = f"{first * 1000:.2f}"
    warm_ms = f"{warm * 1000:.2f}"
    tokens_per_second = f"{len(tokens) / warm:,.0f}"
    fingerprint = digest.hexdigest()[:12]
    report(
        {
            "Case": case,
            "Tokens": count,
            "First ms": first_ms,
            "Warm ms": warm_ms,
            "Tokens/s": tokens_per_second,
            "Peak RSS MiB": rss,
            "Fingerprint": fingerprint,
        },
        f"{case}: {count} tokens, first {first_ms} ms, warm {warm_ms} ms, "
        f"{tokens_per_second} tokens/s, {rss} MiB peak RSS, result {fingerprint}",
        json_output=args.json,
    )


if __name__ == "__main__":
    main()

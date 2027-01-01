"""Measure tokenizer throughput and verify token-tree output fingerprints."""

import argparse
from hashlib import sha256

from benchmark_support import SIZES, corpus, measure, peak_rss_mib

from piraye import NltkSentenceTokenizer, NltkWordTokenizer
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("regex", "word", "sentence"))
    parser.add_argument("size", choices=SIZES)
    parser.add_argument("--force-lookup", action="store_true", help="Use the mutable mapping instead of translation")
    parser.add_argument("--clean-only", action="store_true", help="Time text cleaning without token matching")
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
        peak = peak_rss_mib()
        digest = sha256(cleaned.encode()).hexdigest()[:12]
        print(
            f"clean/{args.size}: first {first * 1000:.2f} ms, warm {warm * 1000:.2f} ms, "
            f"{len(text) / warm:,.0f} chars/s, {peak:.1f} MiB peak RSS, result {digest}"
        )
        return

    first, warm, tokens = measure(lambda: tokenizer.tokenize(text), repeats=3)
    peak = peak_rss_mib()
    digest = sha256()
    for token in tokens:
        digest.update(repr(token).encode())
    print(
        f"{args.mode}/{args.size}: {len(tokens):,} tokens, first {first * 1000:.2f} ms, "
        f"warm {warm * 1000:.2f} ms, {len(tokens) / warm:,.0f} tokens/s, "
        f"{peak:.1f} MiB peak RSS, result {digest.hexdigest()[:12]}"
    )


if __name__ == "__main__":
    main()

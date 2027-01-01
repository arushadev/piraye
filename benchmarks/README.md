# Piraye benchmarks

Run from the repository root with an editable installation and the `full`
extra. Each invocation starts a fresh Python process. Use the same interpreter,
input files, and machine when comparing revisions.

## Run the full suite

```sh
uv run --locked --all-extras python benchmarks/run_all.py
```

The runner measures cold import, all mapping and construction cases, every
normalizer and tokenizer mode, text cleaning, and pipeline merging. It uses
the short, 10 KiB, and 1 MiB inputs and stops on the first failure. When
all cases finish, it prints six Markdown tables to standard output. Progress
goes to standard error, so redirecting standard output saves just the report.

```sh
uv run --locked --all-extras python benchmarks/run_all.py > benchmark-results.md
```

For a shorter run, limit the input sizes.

```sh
uv run --locked --all-extras python benchmarks/run_all.py --sizes short 10kb
```

`--sizes` applies to normalization, tokenization, cleaning, and variants.
Import, mapping, and pipeline merging still run their full sets of cases.

Pass `--variants` to include the comparison inputs used in the M4 tables:
whitespace-heavy normalization for every mode and size, character `--plain`
normalization, and `--force-lookup` cleaning.

```sh
uv run --locked --all-extras python benchmarks/run_all.py --variants
```

## Run individual benchmarks

```sh
uv run --locked --all-extras python benchmarks/benchmark_import.py
uv run --locked --all-extras python benchmarks/benchmark_mapping.py multilingual
uv run --locked --all-extras python benchmarks/benchmark_normalizer.py word 10kb
uv run --locked --all-extras python benchmarks/benchmark_normalizer.py lingua 1mb --whitespace-heavy --repeats 1
uv run --locked --all-extras python benchmarks/benchmark_tokenizer.py word 1mb
uv run --locked --all-extras python benchmarks/benchmark_tokenizer.py regex 1mb --clean-only
uv run --locked --all-extras python benchmarks/benchmark_pipeline.py
```

Each individual benchmark also accepts `--json` for JSON Lines output.

The normalizer accepts `character`, `word`, `sentence`, and `lingua` modes.
The tokenizer accepts `regex`, `word`, and `sentence`. Both use the same
[mixed-script corpus](data/mixed.txt) and accept `short`, `10kb`, and `1mb`.
The normalizer's `--whitespace-heavy` option adds long whitespace runs between
passages. The `--plain` option isolates length-preserving alphabet and digit
translation. The tokenizer's `--force-lookup` option uses its mutable character
mapping to compare the Python lookup path with the stock translation table.
The mapping benchmark accepts `empty`, `mapping`, `character`, `multilingual`,
and `detector`.

The import benchmark reports median cold time from five fresh interpreters.
Other timing benchmarks show the first operation and median repeated wall time,
except for the merger, which measures CPU time over prebuilt token streams.
Memory is peak process RSS, including imports and any loaded language models.
The normalizer fingerprints the output text, shifts, and punctuation positions.
The tokenizer fingerprints the complete token stream.

## M4 comparison

Baseline commit `5800ab8` and the M4 working tree ran on the same machine with CPython 3.12.16
and the locked dependencies. The paired runs used one CPU per suite and one Rayon/OpenBLAS
worker. Background contention differed between runs. The unchanged raw Lingua model
load took 2.64 s during the baseline block and 0.94 s during the M4 block, so wall-clock
ratios are indicative. The 1 MiB multilingual case is whitespace-heavy. The 10 KiB document contains repeated short
sentences and about 1,250 word tokens. All language routes use the same character rules
for these comparisons, so precedence changes do not confound the throughput measurements.

### Startup and construction

| Operation | First ms, baseline → M4 | Warm ms, baseline → M4 | JSON reads first/warm, baseline → M4 | Peak MiB, baseline → M4 |
|---|---:|---:|---:|---:|
| Import | 1491.60 → 833.26 | — | 0/— → 0/— | 54.7 → 54.9 |
| empty | 22.771 → 0.001 | 28.593 → 0.000 | 8/8 → 0/0 | 57.0 → 55.1 |
| mapping | 103.185 → 11.376 | 75.728 → 0.014 | 8/8 → 8/0 | 57.8 → 56.8 |
| character | 54.262 → 11.188 | 65.555 → 0.008 | 24/24 → 8/0 | 57.8 → 56.6 |
| multilingual | 497.304 → 20.754 | 512.971 → 0.114 | 88/88 → 8/0 | 63.6 → 58.9 |
| detector | 0.522 → 0.332 | 0.273 → 0.177 | 0/0 → 0/0 | 57.5 → 57.5 |

In an adjacent spot check on the same CPU, multilingual construction took
198.29 ms first and 168.41 ms warm at baseline, then 14.30 ms first and
0.217 ms warm after M4. The same 1 MiB whitespace-heavy character input took
4.11 s first and 4.58 s warm at baseline, then 2.35 s first and 2.16 s warm.
Peak RSS for that character run was 67.3 MiB before and 66.9 MiB after. Both
character runs produced the same fingerprint.

In a separate detector-only experiment, fresh construction took 357 µs versus 0.83 µs
for a language-tuple cache hit. Repeated multilingual construction in the same
experiment took 4.53 ms with fresh detectors and 3.62 ms with reuse, with peak RSS
of about 134 MiB for both. The shared candidate matched independently built
detectors on 84 calls across eight threads. The test suite also runs concurrent
word and mixed normalization to verify reuse through the public builder.

### Normalization

| Case | First ms, baseline → M4 | Warm ms, baseline → M4 | Warm throughput, baseline → M4 | Peak MiB, baseline → M4 |
|---|---:|---:|---:|---:|
| character/short | 0.84 → 0.19 | 0.60 → 0.11 | 101,013 → 551,517 chars/s | 56.8 → 56.9 |
| word/short | 4928.70 → 559.84 | 6.74 → 0.55 | 148.44 → 1,821.03 docs/s | 151.3 → 147.1 |
| sentence/short | 2683.58 → 557.75 | 1.11 → 0.51 | 901.48 → 1,960.29 docs/s | 150.1 → 150.9 |
| lingua/short | 3468.49 → 567.34 | 2.30 → 0.39 | 435.17 → 2,539.90 docs/s | 158.7 → 150.2 |
| character/10kb | 50.38 → 11.20 | 57.57 → 11.07 | 119,080 → 619,507 chars/s | 56.8 → 56.7 |
| word/10kb | 3456.76 → 649.92 | 524.65 → 44.79 | 1.91 → 22.32 docs/s | 161.0 → 148.2 |
| sentence/10kb | 4015.70 → 601.78 | 233.05 → 33.37 | 4.29 → 29.97 docs/s | 159.2 → 156.3 |
| lingua/10kb | 4660.37 → 593.53 | 466.24 → 45.70 | 2.14 → 21.88 docs/s | 150.5 → 150.7 |
| character/1mb/whitespace | 13583.74 → 910.59 | 12504.05 → 900.33 | 77,789 → 1,080,349 chars/s | 67.2 → 67.0 |
| word/1mb/whitespace | 31834.83 → 2630.37 | 26528.83 → 1969.71 | 0.04 → 0.51 docs/s | 160.3 → 174.5 |
| sentence/1mb/whitespace | 18823.18 → 1863.03 | 13853.24 → 1311.86 | 0.07 → 0.76 docs/s | 154.2 → 161.7 |
| lingua/1mb/whitespace | 7452.44 → 1995.48 | 6253.74 → 1466.70 | 0.16 → 0.68 docs/s | 163.9 → 154.8 |

In the separate dense 1 MiB character trial, the baseline took 194.83 s warm.
Unbounded buffering took 9.40 s warm at 95.3 MiB peak RSS. Bounded chunks took
13.44 s warm at 70.0 MiB, with the same result fingerprint in all three trials.
The samples are wall times from the shared runner. The bounded buffer was retained
for its lower peak memory and improvement over the baseline.

### Tokenization and merging

| Case | First ms, baseline → M4 | Warm ms, baseline → M4 | Warm throughput, baseline → M4 | Peak MiB, baseline → M4 |
|---|---:|---:|---:|---:|
| regex/short (21 tokens) | 0.42 → 17.56 | 0.22 → 0.05 | 96,019 → 385,498 tokens/s | 57.2 → 56.9 |
| word/short (14 tokens) | 0.94 → 15.43 | 0.30 → 0.11 | 46,963 → 124,421 tokens/s | 57.2 → 56.9 |
| sentence/short (4 tokens) | 7.48 → 12.84 | 0.28 → 0.10 | 14,173 → 40,469 tokens/s | 57.1 → 56.9 |
| regex/10kb (2,234 tokens) | 45.37 → 18.38 | 83.85 → 8.55 | 26,643 → 261,186 tokens/s | 57.2 → 56.9 |
| word/10kb (1,247 tokens) | 53.40 → 22.40 | 143.60 → 7.14 | 8,684 → 174,753 tokens/s | 57.1 → 56.9 |
| sentence/10kb (214 tokens) | 70.73 → 19.48 | 33.49 → 5.57 | 6,389 → 38,438 tokens/s | 57.3 → 56.8 |
| regex/1mb (229,369 tokens) | 9297.24 → 1072.35 | 9646.18 → 1166.01 | 23,778 → 196,712 tokens/s | 138.9 → 138.0 |
| word/1mb (127,434 tokens) | 10088.38 → 1589.86 | 6743.40 → 1441.89 | 18,898 → 88,380 tokens/s | 120.6 → 119.4 |
| sentence/1mb (21,846 tokens) | 13908.80 → 671.81 | 10649.23 → 654.94 | 2,051 → 33,356 tokens/s | 83.8 → 68.7 |
| Cleaning/short | 0.07 → 13.86 | 0.04 → 0.01 | 1,446,320 → 6,084,181 chars/s | 57.3 → 56.9 |
| Cleaning/10kb | 5.58 → 11.91 | 5.31 → 0.96 | 1,290,299 → 7,111,704 chars/s | 57.1 → 56.8 |
| Cleaning/1mb | 1103.58 → 118.25 | 787.94 → 105.14 | 891,817 → 6,683,151 chars/s | 83.9 → 59.5 |

| Merge case | Input tokens | CPU ms, baseline → M4 |
|---|---:|---:|
| disjoint | 4,000 | 14.31 → 4.01 |
| disjoint | 64,000 | 179.59 → 75.07 |
| nested | 2,001 | 28.29 → 6.18 |
| nested | 32,001 | 301.22 → 121.14 |
| overlapping | 4,000 | 40.09 → 14.11 |
| overlapping | 64,000 | 337.09 → 284.71 |

In an adjacent 1 MiB cleaning comparison, the stock translation table took 214 ms
warm at 59.5 MiB peak RSS. The mutable mapping took 284 ms at 84.3 MiB. Both
produced the same text fingerprint.

The merger implementation is unchanged from the baseline. All paired normalization
and tokenization cases produced identical fingerprints. A separate mapping snapshot
confirmed identical entries and flags for all 14 single-rule maps. Of 182 ordered
two-rule combinations, 14 changed to honor the caller's first rule.

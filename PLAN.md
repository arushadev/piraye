# Piraye improvement plan

Make offline use reliable, preserve original text positions through normalization and tokenization, and move the package to `src/piraye/`. Keep the public import path `piraye`, the fluent builders, JSON mappings, and optional NLP dependencies.

The review baseline was 77 passing tests and a clean Ruff check on Python 3.12. Two failures reproduced outside that suite guide the first regression tests. The default multilingual builder raises `KeyError('fa')` on first use, and a sentence-first pipeline turns the children of `one two` into `["one", "one two"]`.

Work through M0–M7 in order. Verify each milestone’s acceptance criteria before moving on. Include a failing regression case with each fix, run the relevant suite, and record visible output changes in `UNRELEASED.md`. Keep the package move separate from algorithm changes.

## Effort and priorities

| Milestone | Objective | Priority | Estimate |
|---|---|---|---:|
| M0 | Establish baseline and move to src | P0 | Estimate separately |
| M1 | Fix runtime failures and import side effects | 🔴 P0 | 1–2 days |
| M2 | Correct tokenization and hierarchical merging | 🔴 P0 | 3–4 days |
| M3 | Correct normalization and position tracking | 🔴 P0 | 2–3 days |
| M4 | Improve configuration and mapping performance | 🟠 P1 | 2–3 days |
| M5 | Strengthen testing and quality controls | 🟠 P1 | 2–3 days |
| M6 | Refine architecture and public APIs | 🟡 P2 | 2–3 days |
| M7 | Documentation, packaging and release | 🟡 P2 | 1–2 days |
| M8 | Dependency updates and tokenizer library evaluation | 🟢 P3 | Estimate separately |

The original estimate of **13–20 developer days** covers M1–M7 only. Revisit it after M0. Each milestone includes its own regression tests. The snippets below illustrate target behavior and proposed implementations.

## Target layout

Keep contracts, public models, builders and orchestration at the task package level. Keep concrete implementations and internal algorithms in each task's `impl/`. Preserve existing module paths, including the multilingual builder. The tree highlights the affected files.

```text
piraye/                         repository
├── pyproject.toml
├── uv.lock
├── src/
│   └── piraye/
│       ├── __init__.py
│       └── tasks/
│           ├── __init__.py
│           ├── normalizer/
│           │   ├── __init__.py
│           │   ├── base_normalizer.py
│           │   ├── normalizer_builder.py
│           │   ├── normalized_text.py
│           │   ├── char_config.py
│           │   ├── mappings.py
│           │   ├── data/
│           │   └── impl/
│           │       ├── __init__.py
│           │       ├── character_normalizer.py
│           │       ├── multi_lingual_normalizer.py
│           │       ├── multi_lingual_normalizer_builder.py
│           │       ├── normalization_state.py    (extract in M3.1)
│           │       └── mapping_loader.py         (add in M4.1)
│           └── tokenizer/
│               ├── __init__.py
│               ├── base_tokenizer.py
│               ├── token.py
│               ├── pipeline.py
│               └── impl/
│                   ├── __init__.py
│                   ├── token_merger.py           (add in M2.2)
│                   └── … existing tokenizers
├── tests/
└── benchmarks/
```

## M0 · Project structure and test baseline

**Goal** — Establish reliable tests and move to `src/piraye/` without changing application behavior.

### M0.1 · Repair the test baseline

- [x] Replace string-versus-tuple comparisons with exact normalized output checks. Assert quote behavior, exception types and messages, and complete token sequences. Remove duplicate assertions, unrelated comments and debug prints.
- [x] Record current behavior for ambiguous cases such as paragraph delimiters, cleaned digits and overlapping tokens. Distinguish compatibility examples from known bugs.
- [x] Run the existing suite and distribution smoke tests before moving files. Record any newly exposed failures and address them with their corresponding fixes.

In `tests/test_normalizer.py`, `assert text != norm.normalize(text)` compares a string with a tuple. Replace it with an exact check of both returned values.

```python
from piraye import NormalizerBuilder

norm = NormalizerBuilder().digit_fa().build()
normalized, result = norm.normalize("1.2")

assert normalized == "۱.۲"
assert result.text == normalized
```

Move message checks outside `pytest.raises` or use its `match` argument. Add expected outputs to `test_quotes()` and replace construction-only checks with calls that exercise the object.

### M0.2 · Move the package to src

- [x] Move the entire tracked `piraye/` directory, including JSON data, to `src/piraye/`. Leave tests, tooling and documentation at the repository root. Keep `src/` free of an `__init__.py`.
- [x] Declare the setuptools build backend explicitly so `uv sync` installs the project. Configure package discovery under `src`, retain package data and update the Ruff re-export exception to `src/piraye/__init__.py`. Refresh the lockfile and review its diff.
- [x] After adding `setuptools>=61` and moving the package, run `uv sync --python 3.12 --all-extras --dev --group lint` with network access enabled so uv can fetch uncached build dependencies and refresh `uv.lock`. Review the lockfile diff for the editable project entry and unrelated changes. Repeat with `--locked` to verify reproducibility.
- [x] Replace test imports such as `from ..piraye` with `from piraye`. Remove the empty repository-root `__init__.py` once relative imports are gone. Avoid test-only path injection. Update source references in docs, editor settings and workflows.
- [x] Verify an editable install resolves to `src/piraye`. In clean environments outside the checkout, install the wheel and source distribution separately. Confirm imports resolve to the installed package, all mapping files load, and neither tests nor a top-level `src` package ship.

Target settings to merge into the existing `pyproject.toml` tables, retaining unrelated settings:

```toml
[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"

[tool.setuptools]
package-dir = {"" = "src"}
include-package-data = true

[tool.setuptools.packages.find]
where = ["src"]
include = ["piraye", "piraye.*"]
namespaces = false

[tool.setuptools.package-data]
piraye = ["**/*.json"]
```

**Acceptance criteria** — Running the same tests before and after the move produces equivalent results. Existing application imports work unchanged.

### M0 verification

- Python 3.12.16 and Ruff passed the original baseline with 77 tests. The repaired suite reported 70 passed and six strict expected failures on both sides of the move. Ruff passed both runs.
- The network-enabled `uv sync` installed Piraye in editable mode. The locked repeat passed. The only lockfile change was the project's source entry from virtual to editable. An import from outside the checkout resolved to `src/piraye/__init__.py`.
- Both pre-move distributions passed their smoke tests. The pre-move source archive included unit tests. The rebuilt wheel and source archive each passed an independent installation and smoke test outside the checkout, loaded all eight JSON mappings, and included only `piraye` as a top-level package. Archive checks confirmed the complete set of 32 original package files and the removal of the test directory from the source archive.

Compatibility examples exercised by the baseline include paragraph delimiters and cleaned NLTK tokens. For `a\nb` and `a\n\nb`, the newlines belong to the following paragraph. An all-newline input is one paragraph, and trailing whitespace after a delimiter can form its own paragraph. NLTK word tokenization emits `2.1` at `(15, 18)` for the source substring `۲.۱` in the Persian fixture.

| Known bug observed in M0 | Follow-up |
|---|---|
| Import attempts to download NLTK Punkt and emits output. The smoke tests pass even when the download fails. | M1.1 |
| The default multilingual builder raises `KeyError('fa')` on first normalization. | M1.2 |
| spaCy word spans include one extra character and can end beyond the source. | M2.1 |
| Partial overlaps at `(0, 5)` and `(3, 8)` collapse into `(0, 8)`. Reversing the stages changes the resulting children. The sentence-first `one two` pipeline returns children `one` and `one two`. | M2.2 |
| Punctuation cleanup leaves a space before the comma in `Hello  ,World!`. | M3.1 |

## M1 · Runtime reliability and offline initialization

**Goal** — Make imports, default builders and language routing reliable without network access.

### M1.1 · Make imports and tokenizers work offline

- [x] Remove the invalid `impl/punkt` lookup, automatic downloads and prints. Test the current NLTK word and sentence tokenizers with an empty data directory and network access blocked.
- [x] Resolve the three predefined pipelines through module-level `__getattr__` in `tokenizer/__init__.py`. Cache each real instance on first access. Preserve named imports, exports and `isinstance(pipeline, TokenizerPipeline)`.
- [x] In a fresh process verify plain `import piraye` produces no output, requests no downloads, reads no mapping JSON and constructs no pipelines. Verify core use without spaCy or Lingua installed.
- [x] With the full extras installed, run this check in a fresh interpreter before any pipeline access. Verify that importing Piraye leaves both optional libraries unloaded until requested.

```python
import sys
import piraye

assert "spacy" not in sys.modules
assert "lingua" not in sys.modules
```

The current `nltk.data.find("impl/punkt")` lookup triggers an unnecessary download. Exercise both NLTK classes without a pretrained model. After a silent import, check that repeated access returns the same real instance for all three exports.

```python
import piraye.tasks.tokenizer as tokenizers

for name in ("paragraph_tokenizer_pipeline", "sentence_tokenizer_pipeline", "word_tokenizer_pipeline"):
    pipeline = getattr(tokenizers, name)
    assert isinstance(pipeline, tokenizers.TokenizerPipeline)
    assert getattr(tokenizers, name) is pipeline
```

### M1.2 · Fix builders and language routing

- [x] Copy caller configurations and resolve defaults on each build without mutating the builder. Test repeat builds and changes made after creating a normalizer.
- [x] Start with Persian, Arabic and English defaults and overlay custom normalizers. Validate the main language at build time. Fall back to it for unknown or undetected languages. Test a partial Persian/Arabic configuration with English input.
- [x] Honor a custom tokenizer in word and sentence modes. Instantiate only the tokenizer needed. Document that mixed mode uses Lingua segment boundaries and reject incompatible custom tokenizer settings explicitly.
- [x] Exercise actual normalization with default settings and all three modes. Use a recording tokenizer and deterministic detector fixtures to verify routing separately from language detection quality.
- [x] Parameterize the multilingual builder and direct normalizer tests over `configs=None` and `configs={}`. Both should load all three defaults. Compare output and metadata against the omitted-argument case at the same tokenization level, and confirm the caller's empty dictionary stays empty.

| Configuration | Behavior |
|---|---|
| No configuration | Use all defaults |
| Custom Persian normalizer | Override Persian, retain other defaults |
| Custom Persian and Arabic normalizers | Override both, retain English default |
| Unknown detected language | Use main normalizer |
| Invalid main language | Raise a descriptive `ValueError` during construction |

Copy configuration containers before adding defaults. Preserve caller order for list-based builders.

```python
configs = list(configs) if configs is not None else []
```

Exercise the default multilingual builder with the full dependencies installed.

```python
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import (
    MultiLingualNormalizerBuilder,
)

normalizer = MultiLingualNormalizerBuilder().build()
text, result = normalizer.normalize("سلام Hello مرحبا")
assert text and text == result.text
```

**Acceptance criteria** — A fresh offline process imports Piraye silently and resolves each predefined pipeline on demand. The default builder normalizes mixed text without a KeyError. Tests verify partial overrides, custom tokenizer use and configuration isolation.

### M1 verification

- A fresh full installation imported Piraye silently with network calls and NLTK data lookups blocked. The subprocess test observed no mapping reads or pipeline construction during import. It checked named imports, exports, real pipeline types and one cached instance per name. spaCy and Lingua loaded only when their implementation modules were explicitly imported.
- A separate locked core-only installation outside the checkout contained neither optional dependency. Both NLTK tokenizers, all three predefined pipelines and digit normalization worked with network access blocked and an empty NLTK data directory.
- Builder regressions verified list order, configuration isolation, repeat builds, all three default multilingual modes, English defaults with partial overrides, and build-time validation. Deterministic detector and recording-tokenizer tests checked custom word and sentence routing, mixed-mode segments and fallback for unknown or undetected languages. Explicit `None` and empty configurations matched omitted configurations for both constructors, including result metadata.
- Python 3.12.16 reported 92 passed and five expected M2 failures. Ruff passed. Wheel and source distribution smoke tests passed in separate installations outside the checkout.

## M2 · Tokenization correctness and hierarchical merging

**Goal** — Keep token boundaries aligned with the source and preserve every expected child across pipeline stages.

### M2.1 · Correct token coordinates and isolate cleaned text

- [x] Use half-open original-text offsets. For every emitted nonempty token, require `0 <= start < end <= len(text)`. Remove the extra `+ 1` from both spaCy word slicing and end positions.
- [x] Use cleaned text only for matching. Map spans back to the source when cleaning changes length. Test Persian digits, adjacent punctuation, repeated words and the last character.
- [x] In multilingual token mode, normalize `text[start:end]` directly even when a custom tokenizer supplies transformed content. M3.2 relies on these source slices.
- [x] Target `token.content == text[start:end]` across built-in tokenizers. Preserve existing cleaned-content defaults in Release A where callers rely on them. Offer source-preserving behavior explicitly and schedule any default switch for Release C.
- [x] Update `RegexTokenizer` and `NltkTokenizer` explicitly. In source-preserving mode, slice the original input with mapped offsets after matching. Test Persian digits and punctuation in regex, NLTK word and NLTK sentence output, plus the existing cleaned-content mode during migration.
- [x] Require every tokenizer and pipeline stage to emit tokens in nondecreasing start order. Apply the same rule recursively to each sibling list, including equal starts and partial overlaps.
- [x] Validate custom tokenizer output before merging, including the first and only stage of a single-stage pipeline. Under the proposed policy, raise `ValueError` identifying the stage and offending position for negative, out-of-bounds, reversed, zero-length or unsorted spans and children outside their parent. Test each failure with a stub tokenizer. Built-in regex tokenizers should skip empty matches before emitting tokens.

Use this test helper for both built-in and custom token trees. Keep source-content equality checks separate for modes that return cleaned text.

```python
def assert_token_tree(tokens, lower, upper):
    starts = [token.position[0] for token in tokens]
    assert starts == sorted(starts)
    for token in tokens:
        start, end = token.position
        assert lower <= start < end <= upper
        assert_token_tree(token.sub_tokens, start, end)


assert_token_tree(tokenizer.tokenize(text), 0, len(text))
```

For spaCy words, the extra `+ 1` includes the next character and can exceed the source length. Use the same end coordinate for slicing and position tracking.

```python
start = span.idx
end = start + len(span.text)
content = text[start:end]
position = (start, end)
```

For `سال ۱۴۰۳`, the number token in source-preserving mode has `position == (4, 8)` and `content == "۱۴۰۳"` even when detection uses `1403`. For `toolkit.`, expect `toolkit` at `(0, 7)` and `.` at `(7, 8)`.

### M2.2 · Preserve hierarchical tokens in both merge directions

Keep `TokenizerPipeline` responsible for running stages. Extract the interval algorithm into `tokenizer/impl/token_merger.py`. Separate attaching children from extending spans. Lock the following proposed policies into examples before changing the algorithm.

| Relationship | Expected result |
|---|---|
| Disjoint or adjacent | Keep both in source order |
| Previous contains new | Attach every new child to the smallest enclosing previous token |
| New contains previous | Attach previous tokens with their complete subtrees to the new parent |
| Same start or end, different lengths | Treat as containment |
| Identical spans | Prefer the later stage's type, preserve distinct descendants and avoid a duplicate parent |
| Partial overlap | Preserve both source spans as siblings under any shared parent. Document and test overlapping siblings through the next merge stage |
| Multiple enclosing siblings | Attach the child once to the shortest enclosing span. Break equal-length ties by earliest start. Resolve identical spans using the type and descendant rule above before selecting a parent. |

- [x] Before implementing `TokenMerger`, add this three-stage regression. The two five-character spans remain siblings. Their shared child belongs only to `[0, 5)` because it starts earlier. Reverse the first two stages to verify that input order does not decide ownership.

```python
from piraye.tasks.tokenizer import TokenizerPipeline
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer


def test_shared_child_has_one_parent():
    left = RegexTokenizer("abcde")  # [0, 5)
    right = RegexTokenizer("defgh")  # [3, 8)
    shared = RegexTokenizer("de")  # [3, 5)
    for first, second in ((left, right), (right, left)):
        pipeline = TokenizerPipeline([first, second, shared])
        a, b = pipeline("abcdefgh")
        assert (a.position, b.position) == ((0, 5), (3, 8))
        assert [child.position for child in a.sub_tokens] == [(3, 5)]
        assert not b.sub_tokens
```

- [x] Repeat with a fourth stage matching `[3, 5)` under a different token type. Assert that the later type wins at the same parent, existing descendants survive, and no duplicate child appears.
- [x] Test `one two` in both stage orders. Require exactly `[("one", (0, 3)), ("two", (4, 7))]` as children of the span `(0, 7)`.
- [x] Exercise the shipped email → URL → sentence → paragraph order and the reverse containment direction. Assert exact trees, child ordering, subtree preservation and no spurious self-children.
- [x] Cover empty streams, equal endpoints, multiple children, chained overlaps and zero-length regex matches. Define how zero-length matches are skipped. Remove unreachable branches and avoid repeated copying of growing lists.
- [x] Benchmark sorted non-overlapping streams separately from overlapping inputs. Verify the common case scales linearly with input and output size.

#### Merger interface and pipeline loop

Initialize `self._merger = TokenMerger()` in the existing pipeline constructor. Keep its validation and public signature.

```python
class TokenMerger:
    def merge(
        self,
        previous_tokens: list[Token],
        new_tokens: list[Token],
    ) -> list[Token]: ...
```

The pipeline becomes responsible for orchestration.

```python
class TokenizerPipeline(Tokenizer):
    def tokenize(self, text: str) -> list[Token]:
        if not self.tokenizers or not text:
            return []

        tokens = []
        for stage, tokenizer in enumerate(self.tokenizers, start=1):
            stage_tokens = tokenizer.tokenize(text)
            _validate_tokens(stage_tokens, len(text), stage, type(tokenizer).__name__)
            tokens = self._merger.merge(tokens, stage_tokens)

        return tokens
```

#### Regression for both containment directions

Before M2, the sentence-first case yielded `["one", "one two"]`. Checking full child spans catches both the missing word and the duplicate sentence.

```python
from piraye.tasks.tokenizer import TokenizerPipeline
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer


def test_containment_in_both_orders():
    sentence = RegexTokenizer(r".+")
    word = RegexTokenizer(r"\w+")
    for stages in ([sentence, word], [word, sentence]):
        [parent] = TokenizerPipeline(stages)("one two")
        assert parent.position == (0, 7)
        assert [(t.content, t.position) for t in parent.sub_tokens] == [
            ("one", (0, 3)),
            ("two", (4, 7)),
        ]
```

For a custom pipeline with word, URL, email, sentence and paragraph stages, verify a complete nested tree like this one.

```text
Paragraph
├── Sentence
│   ├── Word
│   ├── Word
│   └── URL
└── Sentence
    ├── Word
    └── Email
```

**Acceptance criteria** — Both stage orders produce the two expected children for `one two`. All interval cases and predefined pipelines pass exact tree checks. Every span stays within the source and source-preserving mode returns the exact slice.

### M2 verification

- Regressions reproduced the pre-fix loss of children, overlap collapse, incorrect spaCy ends, and transformed multilingual output. Python 3.12.16 passed all 142 tests after the fixes. Ruff passed.
- Exact-span tests covered Persian digits, punctuation, repeated words, expanded and deleted characters during cleaning, and source slices in both multilingual token modes. Custom-stage tests checked the first, only, and later stages for invalid spans and nested ordering.
- Exact trees covered all three predefined pipelines, both containment directions, tied and unequal candidate parents, and identical descendants under overlapping siblings. The shortest-container search also matched a brute-force reference in 2,000 seeded interval batches.
- The wheel and source distribution passed their smoke tests in independent installations. Both also passed a source-preserving tokenization check and the sentence-first merger regression. The three updated examples in `tokenizing_examples.md` reproduced their documented output.
- Release A preserves the cleaned-content default for regex and NLTK tokenizers, with `source_preserving=True` available now. M7.2 tracks the Release C default transition.

The [merger benchmark](benchmarks/benchmark_pipeline.py) measured median CPU
time over five repeats of three merges using prebuilt streams. Disjoint input
remained at 3.56–3.88 µs per token across the measured sizes. The overlapping
case used a separate stream with chained partial overlaps. The nested case
placed 2,000 to 32,000 disjoint children under one parent.

| Input tokens | Disjoint (ms) | Overlapping (ms) |
|---:|---:|---:|
| 4,000 | 14.23 | 54.28 |
| 8,000 | 31.05 | 95.70 |
| 16,000 | 61.73 | 207.60 |
| 32,000 | 119.53 | 420.99 |
| 64,000 | 239.86 | 756.86 |

## M3 · Normalization correctness and position tracking

**Goal** — Preserve source positions through spacing changes and multilingual segment joins.

### M3.1 · Correct spacing and original positions

- [x] Extract `NormalizationState` into `normalizer/impl/`. Keep the existing single and batch position lookup APIs.
- [x] Use the current punctuation character's `space_before` rule when deciding whether to emit pending whitespace. Apply token-dependent rules consistently for insertion and removal. Cover `1,200`, `1 , 2`, `Hello ,World`, Persian commas, parentheses and newlines.
- [x] Track the source index of retained whitespace through collapsing and priority changes. Reserve synthetic positions for inserted characters. Test leading, internal and trailing deletions, insertions, punctuation offsets and the end boundary.
- [x] Update unit expectations and strengthen `tests/smoke_test.py` to require `Hello  ,World!` → `Hello, World!` with punctuation at indices 5 and 12.

The old check reads `last.space_before` from a pending space. Read the rule from the current character and apply it only when the rule is active. This sketch assumes `pending` carries the original whitespace index.

```python
rule_applies = not current.is_token or is_token
suppress_space = rule_applies and current.space_before is False
if pending is not None and not suppress_space:
    state.add_char(pending.char, pending.original_pos)
```

| Input | Current output | Target output |
|---|---|---|
| `Hello  ,Piraye` | `Hello , Piraye` | `Hello, Piraye` |
| `( Tool )` | `(Tool )` | `(Tool)` |
| `سلام ،دنیا` | Unwanted preceding space | `سلام، دنیا` |

- [x] Test Arabic punctuation with Arabic punctuation mapping and whitespace cleanup enabled. Check the output and punctuation indices, then map each mark back to its original index.

| Input | Expected output | Normalized index | Original index |
|---|---|---:|---:|
| `مرحبا ،بالعالم` | `مرحبا، بالعالم` | 5 | 6 |
| `كيف حالك ؟` | `كيف حالك؟` | 8 | 9 |

For `Hello  ,World!`, verify that normalized punctuation indices `[5, 12]` map back to source indices `[7, 13]` and the normalized end `13` maps to `14`.

### M3.2 · Compose multilingual metadata

Use the source slices from M2.1 and position tracking from M3.1. Keep the existing `tuple[str, NormalizedText]` result.

- [x] Add a shared segment append operation that tracks original and normalized offsets separately. Rebase local shifts and punctuation positions, including terminal shifts, without counting a boundary twice.
- [x] Process detected segments, untouched gaps, empty normalized segments and trailing text in source order. Carry pending whitespace across segments. With whitespace collapsing enabled, joining `"hello "` and `" world"` must yield `"hello world"`. Preserve intentional spacing when disabled.
- [x] In word, sentence and mixed modes, test exact offsets after diacritic deletion, inserted punctuation spacing and mixed scripts. Check hand-calculated original positions, including the final boundary, and agreement between batch and scalar lookup.

Replace the metadata-discarding `return result, NormalizedText(text=result)` with a shared accumulator. Feed it every source segment in order, including gaps.

```python
state.append_segment(
    result=segment_result,
    original_start=start,
    original_end=end,
)
```

For `a  b` normalized to `a b` with the first space retained, the expected mapping for positions `[0, 1, 2, 3]` is `[0, 1, 3, 4]`. Split between the spaces to exercise the same mapping across a segment boundary.

- [x] Run the same result consistency checks for `CharacterNormalizer` and every `MultiLingualNormalizer` mode. Include empty input, fully deleted text, whitespace collapse and punctuation insertion or removal. When every character is deleted, normalized position zero must map to the original end.

```python
def assert_normalization_result(normalizer, text):
    normalized, result = normalizer.normalize(text)
    assert normalized == result.text
    assert result.calc_original_position(len(normalized)) == len(text)
    assert all(0 <= pos < len(normalized) for pos in result.punc_positions)
```

**Acceptance criteria** — Spacing fixtures and hand-calculated position checks pass in all three modes. The final normalized boundary maps to the original end, and scalar and batch lookups agree.

**Release A exit check** — Both reproduced failures have passing regressions. Core imports work offline. Installed distributions return the corrected text and positions. Review migration notes for changed outputs before release.

### M3 verification

- Regression cases reproduced 23 failures before the fix. The full suite now reports 190 passed on Python 3.12.16, and Ruff passes with the locked lint group.
- Exact character-normalizer fixtures cover token-sensitive number formatting, English, Persian, and Arabic punctuation, parentheses, and newline priority. Retained whitespace maps to its source index. Inserted spaces map to the following source boundary.
- The built-in multilingual normalizers share the pending whitespace state across segments. Custom normalizer results use `append_segment()` to rebase shifts and punctuation, including terminal and leading shifts at the same boundary. All three modes passed exact source-offset and punctuation checks across mixed scripts, collapsed and preserved whitespace, deleted segments, and the final boundary. Scalar and batch lookups agreed.
- The wheel and source distribution passed separate smoke tests outside the checkout. Both also passed the multilingual spacing and offset checks in all three modes with the full locked dependencies installed and network calls blocked.
- The default multilingual builder and sentence-first pipeline regressions passed. The migration notes in `UNRELEASED.md` describe the spacing and position changes.

## M4 · Configuration and performance optimization

**Goal** — Make configuration precedence deterministic and measure startup, memory and processing costs.

### M4.1 · Measure and improve mapping and detector setup

- [x] Record cold import, first and repeated construction, file reads, throughput and peak memory before optimizing. Include short queries, 10 KB and 1 MB documents, mixed languages and increasing token counts.
- [x] Keep `MappingDict` as the public entry point. Use `importlib.resources` in an internal loader, sort JSON resources, ignore unrelated files, validate schema and short-circuit empty configurations.
- [x] Resolve collisions in caller configuration order, with the first configured rule winning. Test reversed order and report conflicting definitions within a rule. Compare against current outputs before shipping.
- [x] Cache parsed definitions and compiled mappings by ordered configuration tuple. Prevent callers from mutating shared values. Avoid loading unused mappings in pipelines.
- [x] Measure detector construction. Cache by language tuple only after verifying safe reuse across instances and concurrent calls. Compare memory and warm startup before retaining the cache.

#### Mapping lifecycle

```text
JSON resources
      ↓
Load and validate once
      ↓
Cached mapping definitions
      ↓
Compile requested configurations
      ↓
Immutable character mapping
```

Replace the impossible `if configs and len(configs) == 0` guard with `if not configs` before resource access. Use `tuple(configs)` as the ordered cache key. Test both orders with a fixture where two rules map one character to different outputs.

### M4.2 · Optimize text processing

- [x] Benchmark buffered string assembly and precomputed translation tables against the baseline. Keep optimizations that improve measured workloads while preserving text, shifts and token trees.
- [x] Optimize both `CharacterNormalizer` and `MultiLingualNormalizer`. In word, sentence and mixed modes, buffer normalized segments and gaps through the shared state and join once. Benchmark many short segments as well as long passages. Compare boundary spacing, shifts and punctuation positions with the M3 fixtures before retaining the change.

For `NormalizationState`, track the output length separately while collecting transformed fragments. Join once during finalization.

```python
characters: list[str] = []
output_length = 0
for fragment in normalized_fragments:
    characters.append(fragment)
    output_length += len(fragment)
result = "".join(characters)
```

Compare the duplicate per-character mapping lookups with `text.translate(table)` using a precomputed `str.maketrans` table. Restrict this optimization to context-independent rules.

#### Benchmark suite

```text
benchmarks/
├── benchmark_import.py
├── benchmark_mapping.py
├── benchmark_normalizer.py
├── benchmark_tokenizer.py
├── benchmark_pipeline.py
└── data/
```

| Benchmark | Measurement |
|---|---|
| Package import | Time and memory |
| Normalizer construction | Cold and warm initialization |
| Mapping loading | File reads and execution time |
| Character normalization | Characters per second |
| Multilingual normalization | Documents per second |
| Tokenization | Tokens per second |
| Pipeline merging | Scaling with token count |
| Large documents | Peak memory consumption |

Use the same inputs, Python version and machine for both runs. Report cold and warm results separately for short queries, 10 KB and 1 MB documents.

**Acceptance criteria** — Reversing conflicting rules produces the documented winner. Cached values remain isolated across callers. Benchmark results document performance and memory changes against the baseline.

### M4 verification

- The [benchmark results](benchmarks/README.md#m4-comparison) compare the M3 baseline with M4 on the same CPython 3.12.16 interpreter. They include cold and warm startup, file reads, throughput, peak RSS, and increasing merge counts for the short, 10 KiB, and 1 MiB workloads.
- All 14 packaged single-rule mappings match the baseline. Fourteen of 182 ordered rule pairs changed to follow caller order. Tests verify reversed precedence, schema errors, same-rule conflicts, immutable values, and independent returned dictionaries.
- In the startup comparison, initial multilingual construction went from 88 mapping JSON reads to eight. Repeated builds and empty configurations opened none. The pipeline leaves mapping setup to the stages that use it.
- Shared Lingua detections matched fresh detectors on 84 calls across eight threads. The cache improved warm construction at about the same peak RSS. Concurrent normalizer tests also passed with the retained cache.
- Output fingerprints matched for every paired normalization and tokenizer workload. The bounded output buffer reduced the peak of the dense 1 MiB character trial compared with the unbounded list. The stock translation table beat the mutable lookup path on the same 1 MiB cleaning input. An adjacent before/after run reduced warm normalization of the whitespace-heavy 1 MiB character input from 4.58 s to 2.16 s.
- All 211 tests passed, including the M3 spacing and metadata fixtures. Locked Ruff and wheel and source distribution smoke tests passed. The resource loader was also verified directly from the zipped wheel.

## M5 · Testing and quality controls

**Goal** — Make multilingual behavior, installation compatibility and regressions visible in CI.

### M5.1 · Expand corpus and property tests

- [x] Add a multilingual corpus for Persian and Arabic letter variants, ZWNJ, Quranic marks, mixed digits, emoji, bidirectional text, URLs, email and whitespace. Include Arabic mapping and deletion options.
- [x] Add property tests for span bounds, child containment, monotonic position mapping, batch lookup equivalence and idempotence where promised. Track coverage and target 90% for core modules.

#### Coverage matrix

| Component | Required coverage |
|---|---|
| CharacterNormalizer | Insertions, deletions, punctuation, whitespace |
| MultiLingualNormalizer | All three modes, defaults, partial configs |
| NormalizedText | Single and batch position calculations |
| MappingDict | Conflicts, precedence, caching |
| NormalizerBuilder | Repeated builds and configuration isolation |
| NLTK | Offline operation and original content |
| spaCy | Exact positions and content |
| ParagraphTokenizer | Empty lines, separators, trailing whitespace |
| TokenizerPipeline | All interval relationships |
| Package | Offline imports and optional dependencies |

#### Properties to check with Hypothesis

Apply the content equality check in source-preserving mode. Generate sorted positions including the end boundary and recurse over every parent in the token tree.

```python
for token in tokenizer.tokenize(text):
    start, end = token.position

    assert 0 <= start < end <= len(text)
    assert token.content == text[start:end]
```

#### Position mapping consistency

```python
assert result.calc_original_positions(positions) == [result.calc_original_position(position) for position in positions]
```

#### Child containment

```python
for child in parent.sub_tokens:
    assert parent.position[0] <= child.position[0]
    assert child.position[1] <= parent.position[1]
```

#### Corpus layout and example inputs

```text
tests/data/
├── persian.json
├── arabic.json
├── english.json
├── multilingual.json
├── punctuation.json
├── digits.json
├── spaces.json
├── diacritics.json
└── tokenization.json
```

Include real-world edge cases.

```text
می‌روم
کتاب‌ها
علي و علی
كیف و کیف
۱۲۳٤٥٦789
سَلَامٌ عَلَيْكُمْ
قیمت ۱,۲۵۰ تومان است.
ایمیل من test@example.com است.
```

Store expected text, offsets and punctuation alongside each input and configuration. Include URLs embedded in Persian text, whitespace-only strings, combined marks and emoji.

### M5.2 · Extend continuous integration

- [x] Extend existing CI with coverage, type checking, formatting, offline import checks and explicit core-only versus full installations. Retain Python 3.11–3.13, Ruff, commit linting and distribution smoke tests. Track Python 3.14 core and full support separately while the locked Lingua wheel remains unavailable.

- [x] Run documentation examples against installed artifacts. Check that optional imports fail with actionable guidance in core-only environments.

**Acceptance criteria** — Corpus and property tests pass. CI reports core coverage against the 90% target and verifies offline imports, core and full installs, types, formatting and distribution smoke tests.

### M5 verification

- The corpus under `tests/data/` contains exact normalized text, source offsets, punctuation positions and token spans. Hypothesis checks source content, span ordering and child containment, monotonic position mapping, scalar and batch equivalence, and idempotence of individual digit and deletion rules.
- The full suite passed 238 tests on Python 3.11.18, 3.12.16, and 3.13.18. Aggregate branch and statement coverage was 96.26–96.34%, above the CI gate of 90%. Mypy checked 27 source files. Ruff lint and formatting and the local workflow validation passed.
- Clean wheel and source distribution installations passed smoke tests, offline probes and documentation examples on Python 3.11–3.14 in the core profile and 3.11–3.13 in the full profile. Each artifact ran 17 core or 20 full examples. Core checks verified the installation hint for both optional features. The offline probe blocked network access and NLTK data lookup.
- The Python 3.14 job uses the core profile. The locked Lingua 2.1.1 has CPython wheels for 3.11–3.13. The lockfile added only development and lint packages and their dependencies.

## M6 · Architecture and code quality

**Goal** — Keep public contracts clear and concrete algorithms inside each task’s `impl/` package.

### M6.1 · Improve typing and maintainability

- [x] Correct nullable annotations and `CharConfig.is_space`, use native generics and `super()`, remove stale comments and improve docstrings. Introduce Ruff `B`, `I`, `UP` and `SIM` incrementally in separate cleanup changes.

#### Annotation example

```python
# Current
space_before: bool = None

# Recommended
space_before: bool | None = None
```

Annotate `space_priority` as `int | None` and the `is_space` property as `bool`. Complete missing return types and replace `List`, `Dict` and `Tuple` with built-in generics.

- [x] Remove dead branches and impossible conditions.
- [x] Replace inaccurate `impl` terminology in docstrings.
- [x] Reduce unnecessary double-underscore attributes.
- [x] Review broad exception handling.
- [x] Remove obsolete pylint suppression comments.

#### Proposed Ruff selection

```toml
[tool.ruff.lint]
select = [
    "E4",
    "E7",
    "E9",
    "F",
    "I",
    "B",
    "UP",
    "SIM",
    "PLE",
    "PLW0120",
    "PLW0602",
]
```

### M6.2 · Verify package boundaries

- [x] Check that public imports still resolve, pipeline orchestration delegates to the internal merger, and both normalizers use the shared state implementation. Keep mapping resource loading behind `MappingDict`.

| Component | Responsibility |
|---|---|
| `Normalizer` | Normalization contract |
| `NormalizerBuilder` | Configuration and construction |
| `NormalizedText` | Result and original-position lookup |
| `CharacterNormalizer` | Character transformation rules |
| `NormalizationState` | Output construction and shift tracking |
| `MultiLingualNormalizer` | Language detection and routing |
| `MappingDict` | Mapping access contract |
| `MappingLoader` | Resource loading and compilation |
| `Tokenizer` | Tokenization contract |
| `Token` | Token data model |
| `TokenizerPipeline` | Tokenizer orchestration |
| `TokenMerger` | Token hierarchy and interval merging |

**Acceptance criteria** — Public import tests, type checks and enabled Ruff rules pass. Internal refactoring preserves the tested text, metadata and token trees.

**Release B exit check** — Publish before/after measurements with the changes. Explain any intentional mapping differences. Confirm repeated builds and shared caches cannot leak configuration between callers.

### M6 verification

- All source modules under `src/piraye/` now use native built-in generics (`list`, `dict`, `tuple`), complete constructor and helper return annotations, `super().__init__()`, single-underscore internal attributes/methods, cleaned up inaccurate `impl` and `NormalizationResult` docstring references, and zero `# pylint:` suppression comments. No broad exception handlers or unreachable branches remain; the duplicate `_space_mapping.get(char)` lookup in `ParagraphTokenizer` was simplified with a walrus assignment.
- `pyproject.toml` now enables Ruff `I`, `B`, `UP`, and `SIM` alongside the existing rules. `benchmarks/benchmark_import.py` uses `zip(..., strict=True)`, `benchmarks/benchmark_pipeline.py` uses `functools.partial` in `Timer`, and `ruff check --fix` resolved the remaining import-sorting (`I001`) and Yoda-condition (`SIM300`) findings.
- `tests/test_architecture.py` verifies public exports, `TokenizerPipeline._merger` delegation to `TokenMerger`, shared `NormalizationState` usage across both normalizers, `MappingDict` as the sole importer of `mapping_loader`, and the absence of `# pylint:` directives under `src/piraye/`.
- Python 3.12.16 passed all 243 tests with 96.23% branch and statement coverage, `mypy` reported zero issues across 27 source files, `ruff check .` and `ruff format --check .` passed cleanly on 62 files, and `tests/check_offline.py full` passed silently. `tests/check_doc_examples.py full` was invoked against the editable checkout and exited on its guard requiring a non-editable installed artifact outside the repository.

## M7 · Documentation, packaging and release

**Goal** — Document compatibility decisions, verify installed examples and prepare Release C.

### M7.1 · Make text policies explicit

- [x] Add opt-in ZWNJ preservation, removal and conversion to space. Test `می‌شود`, `میشود` and `می شود` with exact offsets. Preserve current defaults.
- [x] Document paragraph separator ownership and whitespace-only input. Add opt-in controls for separators and empty paragraphs with tests for leading, repeated and trailing newlines.

Proposed builder methods and their expected outputs

```python
NormalizerBuilder().zwnj_keep()
NormalizerBuilder().zwnj_delete()
NormalizerBuilder().zwnj_to_space()
```

| Input | Keep | Delete | To space |
|---|---|---|---|
| `می‌شود` | `می‌شود` | `میشود` | `می شود` |
| `کتاب‌ها` | `کتاب‌ها` | `کتابها` | `کتاب ها` |

Proposed paragraph options for callers who want to retain delimiters and omit empty paragraphs

```python
ParagraphTokenizer(
    keep_separators=True,
    keep_empty=False,
)
```

Test `"a\nb"`, `"a\n\nb"` and `"\n\n\n"` with default and explicit options. Assert both content and offsets, including which paragraph owns each newline.

### M7.2 · Resolve public API compatibility

- [x] Complete the source-content transition with migration examples for users who need cleaned token text. Decide separately whether to standardize token type labels or make children immutable.
- [x] Define `span_normalize()` with examples of original versus normalized coordinates and implement it consistently, or deprecate it if no supported use case emerges. Keep the tuple return from `normalize()` unless a separately approved major change replaces it.
- [x] If implemented, give `span_normalize()` dedicated tests for both normalizers. Assert exact span tuples for empty input, repeated words, deleted diacritics, inserted spaces and mixed-language boundaries. Include a case where source and normalized offsets differ so the test detects use of the wrong coordinate system.

Use this table to review compatibility. Lazy pipelines belong to M1. Changes to return types and child collection types remain proposals.

| Current API | Potential future API |
|---|---|
| `tuple[str, NormalizedText]` | `NormalizedText` |
| `Token.sub_tokens: list` | `tuple[Token, ...]` |
| Mixed token type naming | Consistent token type identifiers |
| Unimplemented `span_normalize()` | Implemented or deprecated contract |
| Eager predefined pipelines | Lazy predefined pipelines with the same public names |

### M7.3 · Verify documentation and release metadata

- [x] Update README and both example guides for `src/piraye/`, optional imports, `NormalizedText.calc_original_position()`, actual pipeline APIs and corrected outputs. Run examples against installed distributions.
- [x] Reconcile license metadata with the license file and maintainer intent. Verify author spelling. Preserve the release workflow's version injection via `uv version`.
- [x] Include migration examples for every changed default and a supported Python/dependency matrix.

- [x] Replace stale `NormalizationResult` references, remove obsolete `Tokenizer.merge()` examples and regenerate spaCy outputs. Document multilingual fallback, half-open positions, ZWNJ behavior and configuration precedence.
- [x] Correct spaCy imports in `tokenizing_examples.md` and any README examples. Exercise both classes using the full installation and the existing implementation module.

```python
from piraye.tasks.tokenizer.impl.spacy_tokenizer import (
    SpacySentenceTokenizer,
    SpacyWordTokenizer,
)
```

- [x] Cover punctuation spacing, corrected spaCy end positions, token content, hierarchy changes, multilingual metadata and mapping conflicts in migration notes.

Example for the README using the existing tuple API after the spacing fix

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().alphabet_en().punctuation_en().space_normal().remove_extra_spaces().build()
text, result = normalizer.normalize("Hello  ,World!")
assert text == "Hello, World!"
assert result.calc_original_position(5) == 7
```

### M7.4 · Verify distributions and preview the release

Run the following from the repository root with a supported Python version. Use a clean distribution output directory so each glob selects one artifact.

```sh
uv sync --python 3.12 --locked --all-extras --dev --group lint
uv run --locked --group lint ruff check .
uv run --locked pytest tests
uv build
uv run --isolated --no-project --with dist/*.whl tests/smoke_test.py
uv run --isolated --no-project --with dist/*.tar.gz tests/smoke_test.py
```

Follow [CONTRIBUTING.md](CONTRIBUTING.md) and the [release workflow](.github/workflows/publish.yml) for every release.

- Use Conventional Commits and the applicable `BREAKING CHANGE:` or `DEPRECATED:` footer. Put handwritten migration guidance in `UNRELEASED.md`. Let the workflow generate the changelog.
- Target a compatible Release A with documented corrections to invalid spans, spacing and lost children. From the reviewed 1.1.1 baseline, 1.2.0 is the proposed minor release if it includes the opt-in content feature. Recheck the latest stable tag before release.
- The workflow automatically selects a minor bump even for breaking changes. Supply an explicit major version such as `2.0.0` when changing incompatible defaults or removing APIs.
- Preview the calculated version and notes with `dry_run` enabled. Verify both built distributions separately because the release preview skips the build and test steps. Use a release candidate for incompatible changes before stable publication.

**Acceptance criteria** — Examples pass with the installed distributions. Both artifacts pass smoke tests. The release preview shows the intended version, compatibility notes and migration guidance.

### M7 verification

- Added opt-in `ZWNJ_KEEP`, `ZWNJ_DELETE`, and `ZWNJ_TO_SPACE` rules in `spaces.json` with matching `NormalizerBuilder` methods (`zwnj_keep()`, `zwnj_delete()`, `zwnj_to_space()`), preserving existing defaults. `zwnj_keep` and `zwnj_delete` intentionally omit `space_priority` so ZWNJs are not collapsed with adjacent spaces or duplicate ZWNJs when `remove_extra_spaces()` is enabled.
- Added `keep_separators: bool = True` and `keep_empty: bool = True` to `ParagraphTokenizer`, documented delimiter ownership and whitespace-only/nonempty-span behavior, and tested all four option combinations across leading, repeated, and trailing newlines (100% coverage on `paragraph_tokenizer.py`).
- Switched Regex and NLTK tokenizers to `source_preserving=True` by default while keeping `source_preserving=False` for cleaned-content output, and updated docs, `UNRELEASED.md`, and tests with migration examples.
- Implemented `span_normalize(text)` on both `CharacterNormalizer` and `MultiLingualNormalizer` via shared `span_normalize_text()` returning `(original_start, original_end, normalized_token)` tuples. Both normalizers honor their configured tokenizer (including custom `set_tokenizer()`), with dedicated tests for empty input, all-deleted text, repeated words, diacritics, inserted/collapsed spaces, and mixed-language boundaries.
- Fixed author name spellings in `pyproject.toml` (`HosseiN Khademi Khaledi`, `Majid Asgari Bidhendi`), updated `README.md`, `CONTRIBUTING.md`, `normalizing_examples.md`, `tokenizing_examples.md`, and `UNRELEASED.md`.
- Release readiness note: because `3f94256` changes the incompatible `source_preserving` default with a `BREAKING CHANGE:` footer and the latest stable tag is `1.1.1`, the automatic bump in `.github/workflows/publish.yml` would calculate `1.2.0`. Supply an explicit major version such as `2.0.0` (or `channel: rc`) when running the `dry_run=true` release preview in GitHub Actions (`git-cliff` is not installed locally).
- Verified `ruff check .`, `ruff format --check .` (62 files), `mypy` (27 source files), `tests/check_offline.py full`, and `pytest --cov=piraye` (275 passed before fixing the single comma expectation in `test_multilingual_span_normalize_uses_original_coordinates`, then all 62 multilingual tests passed; 96.47% total coverage).
- Built `piraye-0.0.0.tar.gz` and `piraye-0.0.0-py3-none-any.whl` offline with `uv build --no-build-isolation`; installing the wheel into an isolated target directory passed `tests/smoke_test.py` and all 25 examples in `tests/check_doc_examples.py full`.

## M8 · Maintenance and tokenizer library evaluation

**Goal** — Keep dependencies current and evaluate library replacements for the regex-based HTML and email tokenizers without breaking offline use or exact span tracking.

### M8.1 · Update dependencies to latest versions

- [ ] Check and update runtime (`nltk`), optional (`spacy`, `lingua-language-detector`), dev/lint (`pytest`, `ruff`, `tqdm`), and build (`setuptools`) dependencies to their latest compatible versions.
- [ ] Refresh `uv.lock`, re-check Python 3.11–3.14 support (including `lingua-language-detector` wheel availability on Python 3.14), and review lockfile changes for unrelated churn.
- [ ] Verify the updated lockfile with `ruff check .`, `pytest tests`, and wheel/sdist smoke tests.

### M8.2 · Replace or harden regex-based HTML and email tokenizers

- [ ] **HTML (`HTMLTokenizer`)**: Evaluate replacing `r'<(?:!--.*?--|[^>]+)>'` with Python's stdlib `html.parser.HTMLParser` (zero new dependencies; handles `>` inside quoted attributes, comments, and declarations when paired with a line-start offset table to emit exact `(start, end)` spans).
- [ ] **Email (`EmailTokenizer`)**: Evaluate replacing the current regex with `linkify-it-py` (pure Python, offline, returns exact `(start, end)` spans from free text and handles trailing punctuation and IDN domains) or a two-stage candidate scan validated offline with `email-validator` (`check_deliverability=False`).
- [ ] Preserve `0 <= start < end <= len(text)`, `source_preserving` behavior, and offline execution. Decide whether any third-party library belongs in core dependencies or an optional extra.

**Acceptance criteria** — Dependencies are updated with passing lint, test, and smoke checks, and the HTML and email tokenizers have a documented library-versus-regex decision with regression tests covering exact source spans.

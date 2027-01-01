<!-- Add handwritten release notes below this line. -->

### Highlights

- **Offline-first imports & lazy pipelines:** Importing `piraye` is now silent,
  loads no mapping JSON files, performs no NLTK downloads, and defers optional
  `spacy`/`lingua` imports until used. Predefined pipelines
  (`word_tokenizer_pipeline`, `sentence_tokenizer_pipeline`,
  `paragraph_tokenizer_pipeline`) initialize lazily on first access.
- **Span normalization:** Implemented `span_normalize(text)` on both
  `CharacterNormalizer` and `MultiLingualNormalizer`. It returns
  `(original_start, original_end, normalized_token)` tuples in half-open
  original-text coordinates and honors the configured tokenizer (including
  custom tokenizers set via `set_tokenizer()`).
- **Explicit ZWNJ & paragraph controls:** Added `zwnj_keep()`, `zwnj_delete()`,
  and `zwnj_to_space()` on `NormalizerBuilder` (`zwnj_keep()` preserves ZWNJ
  even alongside `space_normal().remove_extra_spaces()` when placed before
  `space_normal()`). Added `keep_separators` and `keep_empty` keyword options
  to `ParagraphTokenizer` (both default to `True`).
- **Accurate offsets & spacing:** Whitespace cleanup applies punctuation spacing
  rules on both sides of a mark (for example, `Hello  ,World!` → `Hello, World!`
  with punctuation indices `[5, 12]` mapping to original indices `[7, 13]`),
  preserves line breaks around punctuation, and keeps token-internal punctuation
  like `1,200` intact when tokenization is enabled. Multilingual normalization
  now tracks punctuation positions and original offsets across segments, gaps,
  deletions, and the final boundary.
- **Correct hierarchical merging:** `TokenizerPipeline` preserves both spans
  for partial overlaps, retains complete subtrees in either stage order, picks
  the later stage's type on identical spans, and validates custom tokenizer
  output with stage-specific `ValueError` messages.
- **Multilingual reliability:** Default `MultiLingualNormalizerBuilder` now
  populates Persian, Arabic, and English defaults (fixing `KeyError('fa')`),
  falls back to `main_normalizer_lang` for unknown or undetected languages,
  validates `main_normalizer_lang` at build time, honors custom tokenizers in
  word/sentence modes, and rejects custom tokenizers in `lingua_mode()`.
- **Performance & packaging:** Moved the package to `src/piraye/`, cached
  validated mapping definitions via `importlib.resources`, buffered output
  assembly, and added a translation-table fast path. Missing optional
  dependencies now raise an actionable `pip install 'piraye[full]'` message.

### Breaking Changes & Migration Guide

- **Source-preserving token content by default (`source_preserving=True`):**
  Regex and NLTK tokenizers now return original source slices (`text[start:end]`)
  by default while still matching on cleaned text. Pass `source_preserving=False`
  if you need cleaned token text:

  ```python
  from piraye import NltkWordTokenizer

  # New default: returns original text
  assert NltkWordTokenizer()("سال ۱۴۰۳")[1].content == "۱۴۰۳"

  # Previous behavior: returns cleaned text
  assert NltkWordTokenizer(source_preserving=False)("سال ۱۴۰۳")[1].content == "1403"
  ```

- **First-rule-wins configuration precedence:**
  When multiple rules map the same source character, the first rule configured
  on `NormalizerBuilder` now wins. For example, place `punctuation_fa()` before
  `punctuation_en()` to map `,` to `،`, and place `zwnj_keep()` or
  `zwnj_delete()` before `space_normal()`. Conflicting definitions within a
  single rule raise a `ValueError`.
- **Corrected spaCy word end offsets:**
  `SpacyWordTokenizer` no longer adds an extra `+ 1` character to token slices
  and end positions (e.g. `"toolkit."` produces `("toolkit", (0, 7))` and
  `(".", (7, 8))`).
- **Strict pipeline span validation:**
  Custom tokenizers returning negative, out-of-bounds, reversed, zero-length,
  unsorted, or cyclic spans now raise a `ValueError` identifying the stage and
  position. Built-in regex tokenizers skip zero-length matches.
- **Release versioning note:**
  Because this release changes the `source_preserving` default, supply an
  explicit major version (such as `2.0.0`, or an RC on `channel: rc`) when
  running the GitHub Actions release workflow.

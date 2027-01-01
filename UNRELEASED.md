<!-- Add handwritten release notes below this line. -->

- Piraye imports silently and initializes predefined tokenizer pipelines on
  first access. NLTK word and sentence tokenizers work without downloaded data.
- Multilingual normalization fills in missing Persian, Arabic, and English
  defaults and uses the main normalizer for unknown or undetected languages.
  Word and sentence modes honor the supplied tokenizer. Mixed mode uses
  Lingua's segment boundaries and rejects a custom tokenizer at build time.
- Builders keep caller configurations separate and resolve defaults on each
  build. An unknown main language now raises `ValueError` during construction.
- Token positions are half-open source offsets. spaCy word tokens stop at their
  actual end, and regex tokenizers skip zero-length matches. Regex and NLTK
  tokenizers now return original source slices (`source_preserving=True`) by
  default while still matching on cleaned text. Pass `source_preserving=False`
  to retain the previous cleaned-content output (for example,
  `NltkWordTokenizer(source_preserving=False)("سال ۱۴۰۳")` yields `"1403"` at
  `(4, 8)` instead of `"۱۴۰۳"`).
- Added opt-in ZWNJ policies (`zwnj_keep()`, `zwnj_delete()`, and
  `zwnj_to_space()`) on `NormalizerBuilder`. Place `zwnj_keep()` or
  `zwnj_delete()` before `space_normal()` so the first configured rule wins.
- Added `keep_separators` and `keep_empty` keyword options to
  `ParagraphTokenizer` (both default to `True` to preserve existing behavior).
- Implemented `span_normalize(text)` on both `CharacterNormalizer` and
  `MultiLingualNormalizer`. It returns `(original_start, original_end, token)`
  tuples using half-open original-text coordinates.
- Tokenizer pipelines keep partially overlapping spans as siblings and preserve
  whole subtrees in either stage order. Identical spans take the later stage's
  type and combine their children. Invalid custom spans raise `ValueError` with
  the stage and position.
- Multilingual word and sentence normalization uses the text at the token's
  source offsets, including when the supplied tokenizer returns transformed
  content.
- Whitespace cleanup applies the active punctuation rules on both sides of a
  mark. For example, `Hello  ,World!` becomes `Hello, World!` and the normalized
  punctuation indices `[5, 12]` map to the original indices `[7, 13]`. Cleanup
  preserves line breaks around punctuation and leaves punctuation inside a
  number such as `1,200` alone when tokenization is enabled.
- Multilingual normalization returns punctuation positions and source offsets
  across language segments. With whitespace cleanup enabled, a run split
  across segments is collapsed once and the retained whitespace maps to its
  source character. The final normalized boundary maps to the original length,
  including when normalization deletes the whole input.
- When multiple normalization rules map the same character, the first rule
  configured on the builder wins. For example, `punctuation_en().punctuation_fa()`
  keeps an ASCII comma. Configure Persian punctuation first to produce `،`.
  Conflicting source definitions within a single rule now raise a descriptive
  error. The packaged rules preserve their existing single-rule outputs.
- Importing multilingual normalization or a spaCy tokenizer without its
  optional dependency now explains how to install `piraye[full]`.

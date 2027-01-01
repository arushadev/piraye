# Piraye: Advanced NLP Utilities for Persian, Arabic, and English

<p align="center">
  <a href="https://pypi.org/project/piraye"><img alt="PyPI Version" src="https://img.shields.io/pypi/v/piraye.svg?maxAge=86400" /></a>
  <a href="https://pypi.org/project/piraye"><img alt="Python Versions" src="https://img.shields.io/pypi/pyversions/piraye.svg?maxAge=86400" /></a>
  <a href="https://pypi.org/project/piraye"><img alt="License" src="https://img.shields.io/pypi/l/piraye.svg?maxAge=86400" /></a>
  <a href="https://pepy.tech/project/piraye"><img alt="Downloads" src="https://static.pepy.tech/badge/piraye" /></a>
</p>

---

**Piraye** is a Python library providing **flexible text normalization and tokenization utilities** for Persian, Arabic,
and English NLP tasks. With comprehensive type hints, extensive documentation, and a clean architecture, Piraye is
production-ready for modern NLP pipelines.

---

## 📑 Table of Contents

- [Key Features](#-key-features)
- [Installation](#-installation)
- [Quick Start: Text Normalization](#-quick-start-text-normalization)
- [Normalizer Output](#-normalizer-output)
- [Position Mapping](#-position-mapping-after-normalization)
- [Configuration Options](#-configurations)
- [Tokenization Framework](#-tokenization-framework)
- [Built-in Tokenizers](#-built-in-tokenizers)
- [TokenizerPipeline](#-tokenizerpipeline-hierarchical-tokenization)
- [Project Structure](#-project-structure)
- [License](#-license)
- [Maintainers](#-maintainers)
- [Show Your Support](#-show-your-support)

---

## 🚀 Key Features

| Feature                          | Description                                                                                |
|----------------------------------|--------------------------------------------------------------------------------------------|
| **Multi-Language Normalization** | Normalize alphabets, digits, punctuation, and whitespace for Persian, Arabic, and English. |
| **Advanced Tokenization**        | Regex-based, NLTK-based, Spacy-based, and custom tokenizers with hierarchical support.     |
| **Tokenizer Pipeline**           | Chain multiple tokenizers for sophisticated text processing workflows.                     |
| **Position Tracking**            | Map positions between original and normalized text.                                        |
| **Multi-Lingual Detection**      | Automatic language detection and appropriate normalization.                                |
| **Type Safe**                    | Complete type hints for modern Python development.                                         |
| **Well Documented**              | Comprehensive documentation and usage examples.                                            |
| **Production Ready**             | Clean architecture, extensive testing, and easy integration.                               |

---

## 📦 Installation

### Basic Installation

```bash
pip install piraye 
```

### Full Installation (with spaCy and multilingual language detection)

```bash
pip install 'piraye[full]'
```

**Requirements**: Python 3.11+

CI verifies core installations on Python 3.11–3.14 and installations with the
`full` extra on Python 3.11–3.13. Full testing on Python 3.14 is tracked separately
because the locked Lingua release has no wheel for it.

---

## 🧠 Quick Start: Text Normalization

Normalize Persian text by correcting and standardizing letters, digits, and punctuation, performing tokenization,
and removing extra spaces to produce clean, consistent text ready for NLP processing.

### Basic Normalization (Builder Pattern)

```python
from piraye import NormalizerBuilder

text = "این یک متن تسة اسﺘ       , 24/12/1400 "
normalizer = NormalizerBuilder().alphabet_fa().digit_fa().punctuation_fa().tokenizing().remove_extra_spaces().build()

# normalize() returns tuple: (normalized_text, NormalizedText)
normalized_text, result = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است، ۲۴/۱۲/۱۴۰۰ "
print(normalized_text)
print(result.shifts)  # Position shifts for mapping
print(result.punc_positions)  # Punctuation locations in normalized text
```

### Using Config Constructor

```python
from piraye import NormalizerBuilder
from piraye.tasks.normalizer.normalizer_builder import Config

text = "این یک متن تسة اسﺘ       , 24/12/1400 "
normalizer = NormalizerBuilder(
    configs=[Config.PUNCTUATION_FA, Config.ALPHABET_FA, Config.DIGIT_FA], remove_extra_spaces=True, tokenization=True
).build()

normalized_text, result = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است، ۲۴/۱۲/۱۴۰۰ "
print(normalized_text)
```

> 📖 For more examples and usage patterns, see [Normalizer Examples](normalizing_examples.md).

---

### Multilingual normalization

With the `full` extra installed, `MultiLingualNormalizerBuilder` uses Persian,
Arabic, and English defaults. Use `set_normalizer()` to override individual
languages and `main_normalizer_lang()` to select the fallback for text whose
language is unknown or undetected.

<!-- requires-full -->
```python
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import (
    MultiLingualNormalizerBuilder,
)

normalizer = MultiLingualNormalizerBuilder().word_level().build()
text, result = normalizer.normalize("سَلَام Hello مَرْحَبًا")
assert text == result.text == "سلام Hello مرحبا"
```

Word and sentence modes accept a custom tokenizer through `set_tokenizer()`.
`lingua_mode()` uses Lingua's segment boundaries. Combining it with a custom
tokenizer raises `ValueError` when building.

## 📊 Normalizer Output

`normalize(text)` returns `tuple[str, NormalizedText]`. The result object
contains metadata for the normalized string.

### NormalizedText Properties

| Property         | Type                    | Description                                                                                           |
|------------------|-------------------------|-------------------------------------------------------------------------------------------------------|
| `shifts`         | `list[tuple[int, int]]` | Position shifts tracking character position changes during normalization. Format: `(position, shift)` |
| `punc_positions` | `list[int]`             | List of punctuation character positions in the normalized text                                        |

### Example

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().alphabet_fa().punctuation_fa().digit_fa().remove_extra_spaces().build()

text = "سلام،  این  ۱۲۳  است."
normalized_text, result = normalizer.normalize(text)

assert normalized_text == "سلام، این ۱۲۳ است."
assert result.shifts == [(6, 1), (10, 1), (14, 1)]
assert result.punc_positions == [4, 17]

# Access individual punctuation characters
for pos in result.punc_positions:
    char = normalized_text[pos]
    print(f"Punctuation at position {pos}: '{char}'")
# Output:
# Punctuation at position 4: '،'
# Punctuation at position 17: '.'
```

---

## 🔢 Position Mapping After Normalization

Both character and multilingual normalization return a `NormalizedText` result
with methods for mapping normalized indices back to the source. Pass sorted
indices to `result.calc_original_positions(positions)`, or use
`result.calc_original_position(position)` for a single index. Retained
whitespace maps to the source character that survived cleanup. An inserted
space maps to the following character's source boundary, and the final
normalized boundary maps to the original length.

### Example

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
text = "Hello  ,World!"
normalized_text, result = normalizer.normalize(text)

assert normalized_text == "Hello, World!"
assert result.punc_positions == [5, 12]
assert result.calc_original_positions([5, 12, len(normalized_text)]) == [7, 13, 14]
```

### Span Normalization

Use `span_normalize(text)` on either `CharacterNormalizer` or
`MultiLingualNormalizer` to tokenize the normalized output and map each token's
half-open span back to original-text coordinates:

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().alphabet_en().punctuation_en().space_normal().remove_extra_spaces().build()
assert normalizer.span_normalize("Hello  ,World!") == [
    (0, 7, "Hello"),
    (7, 8, ","),
    (8, 13, "World"),
    (13, 14, "!"),
]
```

### Working with Punctuation Positions

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().alphabet_fa().punctuation_fa().build()

text = "سلام، این یک متن است."
normalized_text, result = normalizer.normalize(text)

# Access punctuation positions
print(f"Punctuation found at positions: {result.punc_positions}")

# Get the actual punctuation characters
punc_chars = [normalized_text[pos] for pos in result.punc_positions]
print(f"Punctuation characters: {punc_chars}")
```

> 💡 **Tip**: Use position mapping to align annotations, highlight text, or track character positions through
> normalization.

## ⚙️ Configurations

When configured rules overlap, the first rule added to the builder wins for
that source character. For example, `digit_fa().digit_en()` maps `4` to `۴`,
and reversing the calls keeps `4`.

Repeated application of a single digit-conversion or deletion rule yields the
same text after the first pass.

Piraye provides various configurations for text normalization:

|      Config      |     Function     |                     Description                     |
|:----------------:|:----------------:|:---------------------------------------------------:|
|   ALPHABET_AR    |   alphabet_ar    |         Maps alphabet characters to Arabic          |
|   ALPHABET_EN    |   alphabet_en    |         Maps alphabet characters to English         |
|   ALPHABET_FA    |   alphabet_fa    |         Maps alphabet characters to Persian         |
|     DIGIT_AR     |     digit_ar     |          Converts digits to Arabic digits           |
|     DIGIT_EN     |     digit_en     |          Converts digits to English digits          |
|     DIGIT_FA     |     digit_fa     |          Converts digits to Persian digits          |
| DIACRITIC_DELETE | diacritic_delete |               Removes all diacritics                |
|   SPACE_DELETE   |   space_delete   |                 Removes all spaces                  |
|   SPACE_NORMAL   |   space_normal   | Normalizes spaces (e.g., NO-BREAK SPACE, Tab, etc.) |
|    SPACE_KEEP    |    space_keep    |          Maps spaces and keeps them as-is           |
|    ZWNJ_KEEP     |    zwnj_keep     |       Preserves zero-width non-joiner (U+200C)      |
|   ZWNJ_DELETE    |   zwnj_delete    |        Removes zero-width non-joiner (U+200C)       |
|  ZWNJ_TO_SPACE   |  zwnj_to_space   | Replaces zero-width non-joiner (U+200C) with space  |
| DELETE_DELETIONS | delete_deletions |       Removes decorative characters (tatweel)       |
|  PUNCTUATION_AR  |  punctuation_ar  |      Maps punctuations to Arabic punctuations       |
|  PUNCTUATION_FA  |  punctuation_fa  |      Maps punctuations to Persian punctuations      |
|  PUNCTUATION_EN  |  punctuation_en  |      Maps punctuations to English punctuations      |

Because the first configured rule wins per source character, place `zwnj_keep()`
or `zwnj_delete()` **before** `space_normal()` when combining them.
`zwnj_keep()` preserves ZWNJ characters even when `remove_extra_spaces()` is
enabled (including adjacent spaces and duplicate ZWNJs).

Other attributes:

* `remove_extra_spaces`: Collapses multiple consecutive spaces into a single space.
* `tokenizing`: Uses a tokenizer (defaults to `NltkWordTokenizer`) to detect
  single-character tokens so token-internal punctuation (such as commas inside
  `1,200`) is left intact instead of converted or spaced as standalone punctuation.

---

## ✂️ Tokenization Framework

All tokenizers inherit from the `Tokenizer` abstract base class and produce `Token` objects with rich metadata.

### Token Structure

| Field        | Type              | Description                                              |
|--------------|-------------------|----------------------------------------------------------|
| `content`    | `str`             | The text content of the token.                           |
| `type`       | `str`             | The type or name of the tokenizer that created it.       |
| `position`   | `tuple[int, int]` | Half-open indices `[start, end)` in the original text.   |
| `sub_tokens` | `list[Token]`     | A list of child tokens (for hierarchical tokenization).  |

Call `tokenize(text)` to get tokens in nondecreasing start order. Child lists
follow the same order, and every child span fits within its parent.

---

## 🔤 Built-in Tokenizers

### NLTK-based Tokenizers

- **`NltkWordTokenizer`** – Word-level tokenization using NLTK
- **`NltkSentenceTokenizer`** – Sentence-level tokenization using Punkt algorithm

Both NLTK tokenizers work offline without downloading NLTK data.

### Spacy-based Tokenizers

- **`SpacyWordTokenizer`** – Word-level tokenization using Spacy
- **`SpacySentenceTokenizer`** – Sentence-level tokenization using Spacy

Requires `pip install 'piraye[full]'`. Import them from their implementation module:

<!-- requires-full -->
```python
from piraye.tasks.tokenizer.impl.spacy_tokenizer import (
    SpacySentenceTokenizer,
    SpacyWordTokenizer,
)

words = SpacyWordTokenizer().tokenize("toolkit.")
assert [(t.content, t.position) for t in words] == [("toolkit", (0, 7)), (".", (7, 8))]
```

### Regex-based Tokenizers

- **`RegexTokenizer`** – Generic regex pattern tokenizer
- **`URLTokenizer`** – Extract URLs from text
- **`EmailTokenizer`** – Extract email addresses from text
- **`HTMLTokenizer`** – Extract HTML tags from text

Regex and NLTK tokenizers return original source slices (`text[start:end]`) by
default (`source_preserving=True`) while still matching on cleaned text. The
offsets always refer to the original text. Pass `source_preserving=False` to
return cleaned token text instead. For example, `NltkWordTokenizer()("سال ۱۴۰۳")`
returns `۱۴۰۳` at `(4, 8)`, while `NltkWordTokenizer(source_preserving=False)("سال ۱۴۰۳")`
returns `1403` at `(4, 8)`. NLTK also accepts `clean_before_tokenize=False` when
matching should use the original text. Regex tokenizers skip zero-length matches.

### Structural Tokenizers

- **`ParagraphTokenizer`** – Split text into paragraphs

---

## 🔄 TokenizerPipeline: Hierarchical Tokenization

The `TokenizerPipeline` class provides a modular and sequential approach to text tokenization. It allows you to chain
multiple tokenizers together, where the output of one tokenizer can be merged or refined by the next. This design makes
it easy to combine tokenizers (e.g., sentences, words, emojis, URLs) into a unified pipeline for flexible and powerful
text preprocessing.

### How It Works

Every stage tokenizes the original text. A shorter span attaches to the
shortest enclosing sibling from the other stage. Ties go to the earlier
start. Identical spans take the later stage's type and retain their distinct
children. Partially overlapping spans keep their original extents as siblings.
A later stage can wrap both siblings in a shared parent and subsequent stages
can attach children to either sibling. Invalid spans raise a `ValueError` that
identifies the stage and coordinates.

### Example Usage

```python
from piraye.tasks.tokenizer import EmailTokenizer, NltkSentenceTokenizer, URLTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline

pipeline = TokenizerPipeline([NltkSentenceTokenizer(), EmailTokenizer(), URLTokenizer()])
text = "Contact us at support@arusha.dev or visit https://www.arusha.dev."
tokens = pipeline(text)

assert [t.content for t in tokens] == [text]
assert [(t.content, t.type) for t in tokens[0].sub_tokens] == [
    ("support@arusha.dev", "EmailTokenizer"),
    ("https://www.arusha.dev.", "URLTokenizer"),
]
```

### Predefined Pipelines

Piraye exports three lazily initialized pipelines from `piraye.tasks.tokenizer`:
`word_tokenizer_pipeline`, `sentence_tokenizer_pipeline`, and
`paragraph_tokenizer_pipeline`. They are created on first access and cached.

```python
from piraye.tasks.tokenizer import (
    paragraph_tokenizer_pipeline,
    sentence_tokenizer_pipeline,
    word_tokenizer_pipeline,
)

text = "Email a@b.com. Visit https://b.com!"
assert len(word_tokenizer_pipeline(text)) == 5
assert len(sentence_tokenizer_pipeline(text)) == 2
assert len(paragraph_tokenizer_pipeline(text)) == 1
```

### Paragraph Tokenizer Example

```python
from piraye.tasks.tokenizer import ParagraphTokenizer

text = "First paragraph.\nSecond paragraph.\nThird paragraph."
tokenizer = ParagraphTokenizer()
tokens = tokenizer.tokenize(text)

assert [(token.content, token.position) for token in tokens] == [
    ("First paragraph.", (0, 16)),
    ("\nSecond paragraph.", (16, 34)),
    ("\nThird paragraph.", (34, 51)),
]
```

By default (`keep_separators=True`, `keep_empty=True`), newline delimiters belong
to the following paragraph and whitespace-only or all-newline inputs emit a token.
Pass `keep_separators=False` to strip delimiters, and `keep_empty=False` to drop
whitespace-only, trailing-newline, and all-newline paragraphs. Zero-length
segments between adjacent newlines are never emitted when delimiters are stripped
because token spans are always nonempty (`start < end`).

> 📖 For more examples and usage patterns, see [Tokenizing Examples](tokenizing_examples.md).

---

## 📁 Project Structure

```
piraye/
├── src/
│   └── piraye/
│       ├── __init__.py
│       └── tasks/
│           ├── normalizer/
│           │   ├── base_normalizer.py
│           │   ├── normalizer_builder.py
│           │   ├── normalized_text.py
│           │   ├── mappings.py
│           │   ├── data/
│           │   └── impl/
│           └── tokenizer/
│               ├── base_tokenizer.py
│               ├── pipeline.py
│               ├── token.py
│               └── impl/
├── tests/
├── pyproject.toml
└── uv.lock
```

## 📄 License

**GNU Lesser General Public License v2.1**  
See [LICENSE](https://github.com/arushadev/piraye/blob/main/LICENSE)

---

## ❤️ Maintainers

Piraye is maintained by [Arusha](https://www.arusha.dev).

**Authors:**

- Hamed Khademi Khaledi
- HosseiN Khademi Khaledi
- Majid Asgari Bidhendi

For questions or support, please open an issue on GitHub or contact us at info@arusha.dev.

---

## 🌟 Show Your Support

If you find Piraye useful, please consider:

- ⭐ Starring the repository on GitHub
- 📢 Sharing it with others who might benefit
- 🐛 Reporting bugs or suggesting features
- 🤝 Contributing to the codebase

Thank you for using Piraye! 🎉

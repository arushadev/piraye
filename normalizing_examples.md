# Normalizing Examples

This document provides comprehensive examples of using Piraye's text normalization features.

## Basic Normalization

```python
from piraye import NormalizerBuilder
from piraye.tasks.normalizer.normalizer_builder import Config

text = "این یک متن تسة اسﺘ       , 24,12,1400 "

# Full normalization with all features
normalizer = NormalizerBuilder([Config.PUNCTUATION_FA]).alphabet_fa().digit_fa().remove_extra_spaces().tokenizing().build()
normalized_text, result = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است، ۲۴,۱۲,۱۴۰۰ "
print(normalized_text)
print(f"Shifts: {result.shifts}")
print(f"Punctuation positions: {result.punc_positions}")

# Without tokenizing
normalizer = NormalizerBuilder([Config.PUNCTUATION_FA]).alphabet_fa().digit_fa().remove_extra_spaces().build()
normalized_text, _ = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است، ۲۴، ۱۲، ۱۴۰۰ "
print(normalized_text)

# Without remove_extra_spaces
normalizer = NormalizerBuilder([Config.PUNCTUATION_FA]).alphabet_fa().digit_fa().tokenizing().build()
normalized_text, _ = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است       ، ۲۴,۱۲,۱۴۰۰ "
print(normalized_text)

# Without changing digits
normalizer = NormalizerBuilder([Config.PUNCTUATION_FA]).alphabet_fa().remove_extra_spaces().tokenizing().build()
normalized_text, _ = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است، 24,12,1400 "
print(normalized_text)

# Without modifying alphabets
normalizer = NormalizerBuilder([Config.PUNCTUATION_FA]).digit_fa().tokenizing().remove_extra_spaces().build()
normalized_text, _ = normalizer.normalize(text)
assert normalized_text == "این یک متن تسة اسﺘ، ۲۴,۱۲,۱۴۰۰ "
print(normalized_text)

# Without changing punctuations
normalizer = NormalizerBuilder().alphabet_fa().digit_fa().remove_extra_spaces().tokenizing().build()
normalized_text, _ = normalizer.normalize(text)
assert normalized_text == "این یک متن تست است , ۲۴,۱۲,۱۴۰۰ "
print(normalized_text)
```

## Diacritic Removal

```python
from piraye import NormalizerBuilder

# Delete diacritics and modify non-Persian alphabets
text = "اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وآلِ مُحَمَّدٍ وعَجِّلْ فَرَجَهُمْ وسَهِّلْ مَخْرَجَهُمْ والعَنْ أعْدَاءَهُم"
normalizer = NormalizerBuilder().alphabet_fa().diacritic_delete().remove_extra_spaces().tokenizing().build()
normalized_text, result = normalizer.normalize(text)
assert normalized_text == "اللهم صل علی محمد وآل محمد وعجل فرجهم وسهل مخرجهم والعن اعداءهم"
print(normalized_text)
```

## Working with Shifts and Punctuation

```python
from piraye import NormalizerBuilder

text = "Hello  ,  World  !  How are you?"
normalizer = NormalizerBuilder().alphabet_en().punctuation_en().space_normal().remove_extra_spaces().build()

normalized_text, result = normalizer.normalize(text)

print(f"Original: '{text}'")
print(f"Normalized: '{normalized_text}'")
print(f"\nShifts: {result.shifts}")
print(f"Punctuation positions: {result.punc_positions}")

# Show punctuation characters
for pos in result.punc_positions:
    char = normalized_text[pos]
    print(f"  Position {pos}: '{char}'")

# Map positions from normalized to original
if result.shifts:
    original_pos = result.calc_original_position(5)
    print(f"\nPosition 5 in normalized text was at position {original_pos} in original")
```

## Mixed-Script Character Normalization

```python
from piraye import NormalizerBuilder

# Normalize mixed language text with a single character normalizer
text = "این یک test است! Hello, سلام"
normalizer = NormalizerBuilder().alphabet_fa().alphabet_en().punctuation_en().punctuation_fa().remove_extra_spaces().build()

normalized_text, result = normalizer.normalize(text)
print(f"Original: '{text}'")
print(f"Normalized: '{normalized_text}'")
print(f"Punctuation at: {result.punc_positions}")
```

## Multilingual Normalization (Automatic Language Detection)

Requires `pip install 'piraye[full]'`. Missing language defaults are filled in
automatically for Persian (`fa`), Arabic (`ar`), and English (`en`).

<!-- requires-full -->
```python
from piraye import NormalizerBuilder
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import (
    MultiLingualNormalizerBuilder,
)

custom_fa = NormalizerBuilder().alphabet_fa().diacritic_delete().space_normal().remove_extra_spaces().build()
normalizer = MultiLingualNormalizerBuilder().word_level().main_normalizer_lang("fa").set_normalizer("fa", custom_fa).build()
normalized_text, result = normalizer.normalize("سَلَام Hello مَرْحَبًا")
assert normalized_text == result.text == "سلام Hello مرحبا"
```

## Custom Configuration

```python
from piraye import NormalizerBuilder
from piraye.tasks.normalizer.normalizer_builder import Config

# Using specific configurations
normalizer = NormalizerBuilder(
    configs=[Config.ALPHABET_FA, Config.DIGIT_FA, Config.PUNCTUATION_FA, Config.SPACE_NORMAL, Config.DIACRITIC_DELETE],
    remove_extra_spaces=True,
    tokenization=True,
).build()

text = "این   یک  متن   است!  ۱۲۳"
normalized_text, result = normalizer.normalize(text)
print(normalized_text)
```

## Accessing NormalizedText Properties

```python
from piraye import NormalizerBuilder

normalizer = NormalizerBuilder().alphabet_fa().punctuation_fa().digit_fa().remove_extra_spaces().build()

text = "سلام، این ۱۲۳ است."
normalized_text, result = normalizer.normalize(text)

# Access result properties
print(f"Normalized text: {normalized_text}")
print(f"Has shifts: {len(result.shifts) > 0}")
print(f"Number of punctuation marks: {len(result.punc_positions)}")
print(f"Shifts data: {result.shifts}")
print(f"Punctuation positions: {result.punc_positions}")

# Iterate over punctuation
for i, pos in enumerate(result.punc_positions, 1):
    char = normalized_text[pos]
    print(f"Punctuation {i}: '{char}' at position {pos}")
```

## ZWNJ Policies

```python
from piraye import NormalizerBuilder

word = "می\u200cشود"
assert NormalizerBuilder().zwnj_keep().build().normalize(word)[0] == "می\u200cشود"
assert NormalizerBuilder().zwnj_delete().build().normalize(word)[0] == "میشود"
assert NormalizerBuilder().zwnj_to_space().build().normalize(word)[0] == "می شود"

# Preserve ZWNJ alongside space_normal() and remove_extra_spaces()
normalizer = NormalizerBuilder().zwnj_keep().space_normal().remove_extra_spaces().build()
assert normalizer.normalize("می\u200c  شود")[0] == "می\u200c شود"
```

## Span Normalization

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

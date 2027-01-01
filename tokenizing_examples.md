# Tokenizing Examples

## ⚙️ Tokenizer Pipeline Example (Sentence & paragraph)
 
```python
from piraye.tasks.tokenizer import NltkSentenceTokenizer
from piraye.tasks.tokenizer import ParagraphTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline

pipeline = TokenizerPipeline([NltkSentenceTokenizer(), ParagraphTokenizer()])

text = "This is a sentence.\nThis is a paragraph."
tokens = pipeline(text)
assert [token.position for token in tokens] == [(0, 19), (19, 40)]
assert [child.position for child in tokens[1].sub_tokens] == [(20, 40)]
print(tokens)

# [Token(content='This is a sentence.', type='Paragraph', position=(0, 19), sub_tokens=[]),
#  Token(content='\nThis is a paragraph.', type='Paragraph', position=(19, 40), sub_tokens=[Token(content='This is a paragraph.', type='NltkSentenceTokenizer', position=(20, 40), sub_tokens=[])])]
```
## ⚙️ Spacy Sentence Tokenizer Example

<!-- requires-full -->
```python
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacySentenceTokenizer

text = "Piraye is powerful. It supports Persian and English."
tokenizer = SpacySentenceTokenizer()
tokens = tokenizer.tokenize(text)
for token in tokens:
    print(token)

assert [token.position for token in tokens] == [(0, 19), (19, 52)]

# Token(type=SpacySentenceTokenizer, content='Piraye is powerful.', position=(0, 19), sub_tokens=0)
# Token(type=SpacySentenceTokenizer, content=' It supports Persian and English.', position=(19, 52), sub_tokens=0)
```
## ⚙️ Spacy Word Tokenizer Example

<!-- requires-full -->
```python
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacyWordTokenizer

text = "Piraye is a multilingual NLP toolkit."
tokenizer = SpacyWordTokenizer()
tokens = tokenizer.tokenize(text)
for token in tokens:
    print(token)

assert [(token.content, token.position) for token in tokens[-2:]] == [("toolkit", (29, 36)), (".", (36, 37))]

# Token(type=SpacyWordTokenizer, content='Piraye', position=(0, 6), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='is', position=(7, 9), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='a', position=(10, 11), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='multilingual', position=(12, 24), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='NLP', position=(25, 28), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='toolkit', position=(29, 36), sub_tokens=0)
# Token(type=SpacyWordTokenizer, content='.', position=(36, 37), sub_tokens=0)
```

## ⚙️ Email Tokenizer Example

```python
from piraye.tasks.tokenizer import EmailTokenizer

text = "Contact us at support@arusha.dev or info@piraye.ai."
tokens = EmailTokenizer().tokenize(text)
for token in tokens:
    print(token)
    
# Token(type=EmailTokenizer, content='support@arusha.dev', position=(14, 32), sub_tokens=0)
# Token(type=EmailTokenizer, content='info@piraye.ai', position=(36, 50), sub_tokens=0)
```

## ⚙️ URL Tokenizer Example

```python
from piraye.tasks.tokenizer import URLTokenizer

text = "Visit https://www.arusha.dev or follow our GitHub at https://github.com/arushadev"
tokens = URLTokenizer().tokenize(text)
for token in tokens:
    print(token)

# Token(type=URLTokenizer, content='https://www.arusha.dev', position=(6, 28), sub_tokens=0)
# Token(type=URLTokenizer, content='https://github.com/arushadev', position=(53, 81), sub_tokens=0)
```

## ⚙️ HTML Tokenizer Example

```python
from piraye.tasks.tokenizer import HTMLTokenizer

text = "This is <b>bold</b> text and <a href='link.html'>a link</a>."
tokens = HTMLTokenizer().tokenize(text)
for token in tokens:
    print(token)

# Token(type=HTMLTokenizer, content='<b>', position=(8, 11), sub_tokens=0)
# Token(type=HTMLTokenizer, content='</b>', position=(15, 19), sub_tokens=0)
# Token(type=HTMLTokenizer, content="<a href='link.html'>", position=(29, 49), sub_tokens=0)
# Token(type=HTMLTokenizer, content='</a>', position=(55, 59), sub_tokens=0)
```

## ⚙️ Predefined Pipelines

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

## ⚙️ Source-Preserving Default & Cleaned Token Migration

```python
from piraye import NltkWordTokenizer

text = "سال ۱۴۰۳"
assert [(t.content, t.position) for t in NltkWordTokenizer()(text)] == [("سال", (0, 3)), ("۱۴۰۳", (4, 8))]
assert [(t.content, t.position) for t in NltkWordTokenizer(source_preserving=False)(text)] == [
    ("سال", (0, 3)),
    ("1403", (4, 8)),
]
```

## ⚙️ Paragraph Tokenizer Options

```python
from piraye import ParagraphTokenizer

text = "   \nFirst\n\nSecond\n   "
assert [(t.content, t.position) for t in ParagraphTokenizer(keep_separators=False, keep_empty=False)(text)] == [
    ("First", (4, 9)),
    ("Second", (11, 17)),
]
```


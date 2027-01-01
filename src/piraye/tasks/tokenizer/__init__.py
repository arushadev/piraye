"""
Tokenizer module providing various tokenization strategies and pre-configured pipelines.

This module exports individual tokenizers and lazily initialized pipelines
for common text processing tasks.
"""

from threading import Lock

from .pipeline import TokenizerPipeline
from .impl.email_tokenizer import EmailTokenizer
from .impl.url_tokenizer import URLTokenizer
from .impl.html_tokenizer import HTMLTokenizer
from .impl.nltk_tokenizer import NltkSentenceTokenizer, NltkWordTokenizer
from .impl.paragraph_tokenizer import ParagraphTokenizer

_PIPELINE_STAGES = {
    "paragraph_tokenizer_pipeline": (EmailTokenizer, URLTokenizer, NltkSentenceTokenizer, ParagraphTokenizer),
    "sentence_tokenizer_pipeline": (EmailTokenizer, URLTokenizer, NltkSentenceTokenizer),
    "word_tokenizer_pipeline": (EmailTokenizer, URLTokenizer, NltkWordTokenizer),
}
_pipeline_lock = Lock()


def __getattr__(name: str) -> TokenizerPipeline:
    if name not in _PIPELINE_STAGES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    with _pipeline_lock:
        if name not in globals():
            globals()[name] = TokenizerPipeline([stage() for stage in _PIPELINE_STAGES[name]])
        return globals()[name]


def __dir__() -> list[str]:
    return sorted(globals().keys() | _PIPELINE_STAGES.keys())


__all__ = [
    # Pipelines
    "paragraph_tokenizer_pipeline",
    "sentence_tokenizer_pipeline",
    "word_tokenizer_pipeline",
    # Tokenizers
    "EmailTokenizer",
    "URLTokenizer",
    "HTMLTokenizer",
    "NltkSentenceTokenizer",
    "NltkWordTokenizer",
    "ParagraphTokenizer",
    # Pipeline class
    "TokenizerPipeline",
]

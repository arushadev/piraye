"""NLTK-based tokenizer implementations."""

from abc import ABC

from nltk import NLTKWordTokenizer
from nltk.tokenize.api import TokenizerI
from nltk.tokenize.punkt import PunktSentenceTokenizer

from ..base_tokenizer import Tokenizer
from ..token import Token


class NltkTokenizer(Tokenizer, ABC):
    """
    Base class for the built-in NLTK tokenizers.

    These tokenizers use NLTK's rules without loading pretrained data.
    """

    def __init__(self, tokenizer: TokenizerI, clean_before_tokenize: bool = True, *, source_preserving: bool = False) -> None:
        super().__init__()
        self._tokenizer = tokenizer
        self._clean_before_tokenize = clean_before_tokenize
        self._source_preserving = source_preserving

    def tokenize(self, text: str) -> list[Token]:
        """
        Tokenize text using NLTK.

        Args:
            text: Input text to tokenize

        Returns:
            List of Token objects
        """
        cleaned = self._clean_with_offsets(text, clean=self._clean_before_tokenize)
        tokens = []
        for start, end in self._tokenizer.span_tokenize(cleaned.text):
            if start == end:
                continue
            source_start, source_end = cleaned.source_span(start, end)
            content = text[source_start:source_end] if self._source_preserving else cleaned.text[start:end]
            tokens.append(Token(content, self.__class__.__name__, (source_start, source_end), []))
        return tokens


class NltkWordTokenizer(NltkTokenizer):
    """
    Word tokenizer using NLTK's word tokenization algorithm.

    This tokenizer splits text into individual words and punctuation marks
    using NLTK's built-in word tokenizer.
    """

    def __init__(self, clean_before_tokenize: bool = True, *, source_preserving: bool = False) -> None:
        super().__init__(NLTKWordTokenizer(), clean_before_tokenize, source_preserving=source_preserving)


class NltkSentenceTokenizer(NltkTokenizer):
    """
    Sentence tokenizer using NLTK's Punkt sentence tokenizer.

    This tokenizer splits text into sentences using NLTK's
    unsupervised sentence boundary detection algorithm.
    """

    def __init__(self, clean_before_tokenize: bool = True, *, source_preserving: bool = False) -> None:
        super().__init__(PunktSentenceTokenizer(), clean_before_tokenize, source_preserving=source_preserving)

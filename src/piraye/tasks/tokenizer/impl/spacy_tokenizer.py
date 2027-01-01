"""Spacy-based tokenizer implementations."""

import sys
from abc import ABC
from typing import List

try:
    from spacy.lang.en import English
    from spacy.pipeline import Sentencizer
except ModuleNotFoundError as exc:
    if exc.name != "spacy":
        raise
    raise ModuleNotFoundError(
        "spaCy tokenizers require spaCy. Install it with pip install 'piraye[full]'.",
        name=exc.name,
    ) from exc

from ..token import Token
from ..base_tokenizer import Tokenizer


# pylint: disable=too-few-public-methods
class SpacyTokenizer(Tokenizer, ABC):
    """
    Base class for Spacy-based impl.

    This abstract class provides common functionality for impl
    that use the Spacy library for natural language processing.
    """

    def __init__(self):
        Tokenizer.__init__(self)
        self._nlp = English()
        # No parser/NER in this pipeline, so the default max_length
        # (a safeguard against parser/NER memory blowup) doesn't apply here.
        # Raise it so long inputs don't get rejected.
        self._nlp.max_length = sys.maxsize


class SpacyWordTokenizer(SpacyTokenizer):
    """
    Word tokenizer using Spacy's tokenization algorithm.

    This tokenizer splits text into individual words and punctuation marks
    using Spacy's built-in tokenizer.
    """

    def __init__(self):
        SpacyTokenizer.__init__(self)
        self.__tokenizer = self._nlp.tokenizer

    def tokenize(self, text: str) -> List[Token]:
        """
        Tokenize text into words using Spacy.

        Args:
            text: Input text to tokenize

        Returns:
            List of Token objects representing words
        """
        cleaned = self._clean_with_offsets(text)
        tokens = []
        for word in self.__tokenizer(cleaned.text):
            start, end = cleaned.source_span(word.idx, word.idx + len(word.text))
            tokens.append(Token(text[start:end], "SpacyWordTokenizer", (start, end), []))
        return tokens


class SpacySentenceTokenizer(SpacyTokenizer):
    """
    Sentence tokenizer using Spacy's Sentencizer.

    This tokenizer splits text into sentences using Spacy's
    rule-based sentence boundary detection.
    """

    def __init__(self):
        SpacyTokenizer.__init__(self)
        self.__sentencizer = Sentencizer()

    def tokenize(self, text: str) -> List[Token]:
        """
        Tokenize text into sentences using Spacy.

        Args:
            text: Input text to tokenize

        Returns:
            List of Token objects representing sentences
        """
        cleaned = self._clean_with_offsets(text)
        spans = self.__sentencizer(self._nlp(cleaned.text))
        tokens = []
        last_index = 0

        for span in spans:
            if span.is_sent_end:
                sentence_end = span.idx + len(span.text)
                start, end = cleaned.source_span(last_index, sentence_end)
                tokens.append(
                    Token(content=text[start:end], position=(start, end), type="SpacySentenceTokenizer", sub_tokens=[])
                )
                last_index = sentence_end

        return tokens

"""Base regex tokenizer class."""

import re
from typing import List

from ..base_tokenizer import Tokenizer
from ..token import Token


# pylint: disable=too-few-public-methods
class RegexTokenizer(Tokenizer):
    """
    Tokenizer that uses regular expressions to identify tokens.

    This class provides a flexible base for creating impl that use
    regex patterns to match specific types of content in text.
    """

    def __init__(self, pattern: str, *, source_preserving: bool = False):
        """
        Initialize the RegexTokenizer with a regex pattern.

        Args:
            pattern: The regex pattern to use for tokenization
            source_preserving: Return original text for each match instead of cleaned text
        """
        Tokenizer.__init__(self)
        self.pattern = pattern
        self._compiled_pattern = re.compile(pattern)
        self._source_preserving = source_preserving

    def tokenize(self, text: str) -> List[Token]:
        """
        Tokenize the input text using the regex pattern.

        Args:
            text: The input text to tokenize

        Returns:
            List of Token objects matching the pattern
        """
        cleaned = self._clean_with_offsets(text)
        tokens: List[Token] = []

        for match in self._compiled_pattern.finditer(cleaned.text):
            start, end = match.span()
            if start == end:
                continue
            source_start, source_end = cleaned.source_span(start, end)
            token = Token(
                content=text[source_start:source_end] if self._source_preserving else match.group(),
                position=(source_start, source_end),
                type=self.__class__.__name__,
                sub_tokens=[],
            )
            tokens.append(token)

        return tokens

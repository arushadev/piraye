"""Base class for all impl."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List

from .token import Token
from ..normalizer.mappings import MappingDict


@dataclass
class _CleanedText:
    text: str
    source_positions: list[int] | None = None

    def source_span(self, start: int, end: int) -> tuple[int, int]:
        """Map a nonempty half-open match to its first and last source characters."""
        if self.source_positions is None:
            return start, end
        return self.source_positions[start], self.source_positions[end - 1] + 1


class Tokenizer(ABC):
    """
    Abstract base class that defines the interface for text tokenization.
    
    Subclasses should implement the tokenize method to split input text into tokens,
    enabling flexible and extensible tokenization strategies for various use cases.
    
    Return nonempty, half-open source spans in nondecreasing start order.
    Apply the same ordering to each list of child tokens.
    """

    def __init__(self):
        """Initialize the tokenizer with English mappings for normalization."""
        self._en_mapping = MappingDict.load_jsons(["digit_en", "punc_en"])
        self._space_mapping = MappingDict.load_jsons(["space_keep"])

    def _clean_text(self, text: str) -> str:
        """
        Clean the input text by normalizing digits and punctuation.
        
        Args:
            text: The input text to clean
            
        Returns:
            Cleaned text with normalized characters
        """
        return self._clean_with_offsets(text).text

    def _clean_with_offsets(self, text: str, *, clean: bool = True) -> _CleanedText:
        if not clean:
            return _CleanedText(text)

        fragments = []
        source_positions = None
        for index, char in enumerate(text):
            config = self._en_mapping.get(char)
            fragment = char if config is None else config.char
            fragments.append(fragment)

            # Until a replacement changes length, cleaned offsets equal source offsets.
            if source_positions is None and len(fragment) != 1:
                source_positions = list(range(index))
            if source_positions is not None:
                source_positions.extend([index] * len(fragment))

        return _CleanedText("".join(fragments), source_positions)

    def __call__(self, text: str) -> List[Token]:
        return self.tokenize(text)

    @abstractmethod
    def tokenize(self, text: str) -> List[Token]:
        """
        Tokenize the input text into a list of tokens.
        
        Args:
            text: The input string to be tokenized
            
        Returns:
            A list of Token objects extracted from the input text
        """

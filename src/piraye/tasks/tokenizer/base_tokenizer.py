"""Base class for all tokenizers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import cache, cached_property

from ..normalizer.char_config import CharConfig
from ..normalizer.mappings import MappingDict
from .token import Token

_ENGLISH_CONFIGS = ("digit_en", "punc_en")


@cache
def _default_cleaning() -> tuple[dict[int, str] | None, dict[str, CharConfig]]:
    mapping = MappingDict.load_jsons(_ENGLISH_CONFIGS)
    table = None
    if all(len(config.char) == 1 for config in mapping.values()):
        table = str.maketrans({char: config.char for char, config in mapping.items()})
    return table, mapping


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

    @cached_property
    def _en_mapping(self) -> dict[str, CharConfig]:
        return MappingDict.load_jsons(_ENGLISH_CONFIGS)

    @cached_property
    def _space_mapping(self) -> dict[str, CharConfig]:
        return MappingDict.load_jsons(("space_keep",))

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

        # Explicit or subclass-provided mappings can change and may expand
        # characters. Use the shared translation only for the stock rules.
        if "_en_mapping" not in vars(self) and type(self)._en_mapping is Tokenizer._en_mapping:
            table, mapping = _default_cleaning()
            if table is not None:
                return _CleanedText(text.translate(table))
        else:
            mapping = self._en_mapping

        fragments = []
        source_positions = None
        for index, char in enumerate(text):
            config = mapping.get(char)
            fragment = char if config is None else config.char
            fragments.append(fragment)

            # Until a replacement changes length, cleaned offsets equal source offsets.
            if source_positions is None and len(fragment) != 1:
                source_positions = list(range(index))
            if source_positions is not None:
                source_positions.extend([index] * len(fragment))

        return _CleanedText("".join(fragments), source_positions)

    def __call__(self, text: str) -> list[Token]:
        return self.tokenize(text)

    @abstractmethod
    def tokenize(self, text: str) -> list[Token]:
        """
        Tokenize the input text into a list of tokens.

        Args:
            text: The input string to be tokenized

        Returns:
            A list of Token objects extracted from the input text
        """

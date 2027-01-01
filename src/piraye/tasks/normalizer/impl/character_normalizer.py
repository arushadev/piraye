"""Character-level text normalizer implementation."""

from __future__ import annotations

from functools import cached_property
from typing import List, Tuple

from ..base_normalizer import Normalizer
from ..char_config import CharConfig
from ..mappings import MappingDict
from ..normalized_text import NormalizedText
from ...tokenizer.base_tokenizer import Tokenizer
from ...tokenizer.impl.nltk_tokenizer import NltkWordTokenizer

from .normalization_state import NormalizationState


# pylint: disable=too-few-public-methods
class CharacterNormalizer(Normalizer):
    """
    Character-level normalizer implementation.

    This normalizer processes text character by character, applying configured
    transformations such as alphabet normalization, digit conversion, and
    punctuation standardization.

    Attributes:
        __configs: List of normalization configuration names
        __remove_extra_spaces: Whether to consolidate multiple spaces
        __tokenizer: Optional tokenizer for token-aware normalization
    """

    def __init__(
        self,
        configs: List[str] | None = None,
        remove_extra_spaces: bool = True,
        tokenization: bool = True,
        tokenizer: Tokenizer | None = None,
    ):
        """
        Initialize the CharacterNormalizer.

        Args:
            configs: List of normalizer configuration names to apply
            remove_extra_spaces: Whether to remove extra spaces during normalization
            tokenization: Whether to use tokenization during normalization
            tokenizer: Custom tokenizer (defaults to NltkWordTokenizer if tokenization is True)
        """
        # Create a blank Tokenizer with just the English vocab
        self.__configs = configs if configs is not None else []
        self.__remove_extra_spaces = remove_extra_spaces
        self.__mapping = MappingDict.load_jsons(self.__configs)

        self.__tokenizer: Tokenizer | None
        if tokenization and tokenizer:
            self.__tokenizer = tokenizer
        elif tokenization:
            self.__tokenizer = NltkWordTokenizer()
        else:
            self.__tokenizer = None

    # pylint: disable=too-many-branches
    def normalize(self, text: str) -> tuple[str, NormalizedText]:
        """
        Normalize the given text according to configured rules.

        This method processes text character by character, applying normalization
        rules while tracking position shifts for mapping back to the original text.

        Args:
            text: Text to be normalized

        Returns:
            A tuple containing:
                - Normalized text
                - NormalizationResult with shifts and punctuation locations
        """
        state = NormalizationState()
        self._append_characters(state, text, original_start=0)
        result = state.finalize(len(text))
        return result.text, result

    def _append_characters(self, state: NormalizationState, text: str, original_start: int) -> None:
        table = self._translation_table
        if table is not None:
            normalized = text.translate(table) if table else text
            state.append_segment(NormalizedText(text=normalized), original_start, original_start + len(text))
            return

        is_token_list = self.__tokenize(text)
        for index, char in enumerate(text):
            current = self.__mapping.get(char)
            if current is None:
                current = CharConfig(char)
            elif current.is_token and not is_token_list[index]:
                current = CharConfig(char, is_punctuation=current.is_punctuation)

            state.append_character(current, original_start + index, collapse_spaces=self.__remove_extra_spaces)

    @cached_property
    def _translation_table(self) -> dict[int, str] | None:
        if self.__remove_extra_spaces or self.__tokenizer is not None:
            return None

        replacements = {}
        for source, config in self.__mapping.items():
            if len(source) != 1 or len(config.char) != 1 or config.is_space or config.is_punctuation or config.is_token:
                return None
            replacements[source] = config.char
        return str.maketrans(replacements)

    def __tokenize(self, text: str) -> List[bool]:
        """
        Create a boolean list indicating which characters are tokens.

        This method uses the configured tokenizer to identify token boundaries
        and returns a boolean list where True indicates the character is part of a token.

        Args:
            text: The input text to analyze

        Returns:
            List of booleans, one per character, indicating token membership
        """
        if not self.__tokenizer:
            return [True] * len(text)
        is_token_list = [False] * len(text)
        spans = self.__tokenizer.tokenize(text)
        for span in spans:
            start = span.position[0]
            end = span.position[1]
            if start + 1 == end:
                is_token_list[start] = True
        return is_token_list

    def span_normalize(self, text: str) -> List[Tuple[int, int, str]]:
        """
        Normalize text and return spans of normalized tokens.

        Args:
            text: The input text to normalize

        Returns:
            List of tuples containing (start, end, normalized_text)
        """
        raise NotImplementedError()

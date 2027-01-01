"""Builder for multi-lingual normalizer configuration."""

from __future__ import annotations

from ...tokenizer.base_tokenizer import Tokenizer
from ..base_normalizer import Normalizer
from .multi_lingual_normalizer import MultiLingualNormalizer, TokenizationLevel


class MultiLingualNormalizerBuilder:
    """
    Builder class for creating MultiLingualNormalizer instances.

    This builder provides a fluent interface for configuring multi-lingual
    text normalization with custom normalizers for each language and
    different tokenization strategies.

    Example:
        >>> builder = MultiLingualNormalizerBuilder()
        >>> normalizer = (builder
        ...     .word_level()
        ...     .main_normalizer_lang('fa')
        ...     .build())
    """

    def __init__(self, configs: dict[str, Normalizer] | None = None) -> None:
        """
        Initialize the MultiLingualNormalizerBuilder.

        Args:
            configs: Custom normalizers keyed by language code. They override
                     the Persian, Arabic, and English defaults.
        """
        self._tokenizer: Tokenizer | None = None
        self._configs = dict(configs) if configs is not None else {}
        self._tokenization_level = TokenizationLevel.SENTENCE_LEVEL
        self._main_normalizer_lang = "fa"

    def build(self) -> MultiLingualNormalizer:
        """
        Build and return a MultiLingualNormalizer instance.

        Returns:
            Configured MultiLingualNormalizer instance
        """
        return MultiLingualNormalizer(self._configs, self._main_normalizer_lang, self._tokenization_level, self._tokenizer)

    def tokenization_level(self, tokenization_level: TokenizationLevel) -> MultiLingualNormalizerBuilder:
        """
        Set the tokenization level for language detection.

        Args:
            tokenization_level: The tokenization level to use

        Returns:
            Self for method chaining
        """
        self._tokenization_level = tokenization_level
        return self

    def word_level(self) -> MultiLingualNormalizerBuilder:
        """
        Set tokenization to word level.

        Returns:
            Self for method chaining
        """
        self._tokenization_level = TokenizationLevel.WORD_LEVEL
        return self

    def sentence_level(self) -> MultiLingualNormalizerBuilder:
        """
        Set tokenization to sentence level.

        Returns:
            Self for method chaining
        """
        self._tokenization_level = TokenizationLevel.SENTENCE_LEVEL
        return self

    def lingua_mode(self) -> MultiLingualNormalizerBuilder:
        """
        Use Lingua's language segment boundaries for tokenization.

        Building in this mode raises ValueError if a custom tokenizer is set.

        Returns:
            Self for method chaining
        """
        self._tokenization_level = TokenizationLevel.LINGUA_MIXED_MODE
        return self

    def main_normalizer_lang(self, main_normalizer_lang: str) -> MultiLingualNormalizerBuilder:
        """
        Set the main normalizer language.

        Args:
            main_normalizer_lang: Language code ('fa', 'ar', or 'en')

        Returns:
            Self for method chaining
        """
        self._main_normalizer_lang = main_normalizer_lang
        return self

    def set_normalizer(self, lang: str, normalizer: Normalizer) -> MultiLingualNormalizerBuilder:
        """
        Set a custom normalizer for a specific language.

        Args:
            lang: Language code
            normalizer: Normalizer instance for the language

        Returns:
            Self for method chaining
        """
        self._configs[lang] = normalizer
        return self

    def set_tokenizer(self, tokenizer: Tokenizer) -> MultiLingualNormalizerBuilder:
        """
        Set a custom tokenizer for word or sentence mode.

        Args:
            tokenizer: Custom tokenizer instance

        Returns:
            Self for method chaining
        """
        self._tokenizer = tokenizer
        return self

"""This module is for config set"""

from __future__ import annotations

import enum

from ..tokenizer.base_tokenizer import Tokenizer
from .base_normalizer import Normalizer
from .impl.character_normalizer import CharacterNormalizer


class Config(enum.Enum):
    """
    List of all available configs in this normalizer
    """

    ALPHABET_AR = "alphabet_ar"
    ALPHABET_EN = "alphabet_en"
    ALPHABET_FA = "alphabet_fa"
    DIGIT_AR = "digit_ar"
    DIGIT_EN = "digit_en"
    DIGIT_FA = "digit_fa"
    DIACRITIC_DELETE = "diacritic_delete"
    SPACE_DELETE = "space_delete"
    SPACE_NORMAL = "space_normal"
    SPACE_KEEP = "space_keep"
    ZWNJ_KEEP = "zwnj_keep"
    ZWNJ_DELETE = "zwnj_delete"
    ZWNJ_TO_SPACE = "zwnj_to_space"
    PUNCTUATION_AR = "punc_ar"
    PUNCTUATION_FA = "punc_fa"
    PUNCTUATION_EN = "punc_en"
    DELETE_DELETIONS = "deletions_delete"


class NormalizerBuilder:
    """
    A class for normalizer configs.
    ...

    Attributes
    ----------
    _configs : list[Config]
        list of desired configs
    _remove_extra_spaces : bool
        that determines spaces stick together or not
    _tokenization : bool
        tokenize text or not

    Methods
    -------
    build():
        build an instance of normalizer with current config
    """

    def __init__(
        self, configs: list[Config] | None = None, remove_extra_spaces: bool = False, tokenization: bool = False
    ) -> None:
        """
        Constructor for NormalizerBuilder.
        :param configs: List of normalizer configs to initialize with.
        :param remove_extra_spaces: Whether to remove extra spaces during normalization
        :param tokenization: Whether to tokenize the text during normalization.
        """
        self._tokenizer: Tokenizer | None = None
        self._configs = list(configs) if configs is not None else []
        self._remove_extra_spaces = remove_extra_spaces
        self._tokenization = tokenization

    def build(self) -> Normalizer:
        """
        Build and return a Normalizer instance with the configured options.
        :return: A Normalizer instance with the configured normalization options.
        """
        configs = list(self._configs)
        space_configs = {Config.SPACE_DELETE, Config.SPACE_KEEP, Config.SPACE_NORMAL}
        if self._remove_extra_spaces and space_configs.isdisjoint(configs):
            configs.append(Config.SPACE_KEEP)
        return CharacterNormalizer(
            [config.value for config in configs],
            self._remove_extra_spaces,
            self._tokenization,
            self._tokenizer,
        )

    def alphabet_ar(self) -> NormalizerBuilder:
        """
        Add Config.ALPHABET_AR to the configuration.
        :return: Self
        """
        self._configs.append(Config.ALPHABET_AR)
        return self

    def alphabet_en(self) -> NormalizerBuilder:
        """
        Add Config.ALPHABET_EN to the configuration.
        :return: Self
        """
        self._configs.append(Config.ALPHABET_EN)
        return self

    def alphabet_fa(self) -> NormalizerBuilder:
        """
        Add Config.ALPHABET_FA to the configuration.
        :return: Self
        """
        self._configs.append(Config.ALPHABET_FA)
        return self

    def digit_ar(self) -> NormalizerBuilder:
        """
        Add Config.DIGIT_AR to the configuration.
        :return: Self
        """
        self._configs.append(Config.DIGIT_AR)
        return self

    def digit_en(self) -> NormalizerBuilder:
        """
        Add Config.DIGIT_EN to the configuration.
        :return: Self
        """
        self._configs.append(Config.DIGIT_EN)
        return self

    def digit_fa(self) -> NormalizerBuilder:
        """
        Add Config.DIGIT_FA to the configuration.
        :return: Self
        """
        self._configs.append(Config.DIGIT_FA)
        return self

    def diacritic_delete(self) -> NormalizerBuilder:
        """
        Add Config.DIACRITIC_DELETE to the configuration.
        :return: Self
        """
        self._configs.append(Config.DIACRITIC_DELETE)
        return self

    def space_delete(self) -> NormalizerBuilder:
        """
        Add Config.SPACE_DELETE to the configuration.
        :return: Self
        """
        self._configs.append(Config.SPACE_DELETE)
        return self

    def space_normal(self) -> NormalizerBuilder:
        """
        Add Config.SPACE_NORMAL to the configuration.
        :return: Self
        """
        self._configs.append(Config.SPACE_NORMAL)
        return self

    def space_keep(self) -> NormalizerBuilder:
        """
        Add Config.SPACE_KEEP to the configuration.
        :return: Self
        """
        self._configs.append(Config.SPACE_KEEP)
        return self

    def zwnj_keep(self) -> NormalizerBuilder:
        """
        Preserve zero-width non-joiner (U+200C) characters.
        :return: Self
        """
        self._configs.append(Config.ZWNJ_KEEP)
        return self

    def zwnj_delete(self) -> NormalizerBuilder:
        """
        Delete zero-width non-joiner (U+200C) characters.
        :return: Self
        """
        self._configs.append(Config.ZWNJ_DELETE)
        return self

    def zwnj_to_space(self) -> NormalizerBuilder:
        """
        Replace zero-width non-joiner (U+200C) characters with spaces.
        :return: Self
        """
        self._configs.append(Config.ZWNJ_TO_SPACE)
        return self

    def punctuation_ar(self) -> NormalizerBuilder:
        """
        Add Config.PUNCTUATION_AR to the configuration.
        :return: Self
        """
        self._configs.append(Config.PUNCTUATION_AR)
        return self

    def punctuation_fa(self) -> NormalizerBuilder:
        """
        Add Config.PUNCTUATION_FA to the configuration.
        :return: Self
        """
        self._configs.append(Config.PUNCTUATION_FA)
        return self

    def punctuation_en(self) -> NormalizerBuilder:
        """
        Add Config.PUNCTUATION_EN to the configuration.
        :return: Self
        """
        self._configs.append(Config.PUNCTUATION_EN)
        return self

    def delete_deletions(self) -> NormalizerBuilder:
        """
        Add Config.DELETE_DELETIONS to the configuration.
        :return: Self
        """
        self._configs.append(Config.DELETE_DELETIONS)
        return self

    def remove_extra_spaces(self, remove_extra_spaces: bool = True) -> NormalizerBuilder:
        """
        Config whether delete remove extra space or not
        :return: Self
        """
        self._remove_extra_spaces = remove_extra_spaces
        return self

    def tokenizing(self, tokenization: bool = True, tokenizer: Tokenizer | None = None) -> NormalizerBuilder:
        """
        Configure whether to tokenize text during normalization.

        Args:
            tokenization: Whether to enable tokenization
            tokenizer: Custom tokenizer to use (defaults to NltkWordTokenizer if None)

        Returns:
            Self for method chaining
        """
        self._tokenization = tokenization
        self._tokenizer = tokenizer
        return self

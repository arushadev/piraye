"""Multi-lingual text normalizer implementation."""
from enum import Enum
from typing import Dict, List, Tuple

# pylint: disable=import-error,no-name-in-module
from lingua import Language, LanguageDetectorBuilder

from ..base_normalizer import Normalizer
from ..normalized_text import NormalizedText
from ..normalizer_builder import NormalizerBuilder
from ...tokenizer.base_tokenizer import Tokenizer
from ...tokenizer.impl.nltk_tokenizer import NltkSentenceTokenizer, NltkWordTokenizer


_LANGUAGE_CODES = {
    Language.PERSIAN: "fa",
    Language.ARABIC: "ar",
    Language.ENGLISH: "en",
}


class TokenizationLevel(Enum):
    """
    Enumeration of tokenization levels for language detection.

    Attributes:
        WORD_LEVEL: Detect language at the word level
        SENTENCE_LEVEL: Detect language at the sentence level
        LINGUA_MIXED_MODE: Use Lingua library's mixed-mode detection
    """
    WORD_LEVEL = 1
    SENTENCE_LEVEL = 2
    LINGUA_MIXED_MODE = 3


class MultiLingualNormalizer(Normalizer):
    """
    Normalizer that handles multiple languages in the same text.

    This normalizer tokenizes text and detects the language of each token,
    then applies the appropriate language-specific normalizer. It supports
    Persian (Farsi), Arabic, and English languages.

    The normalizer can work at different tokenization levels:
    - Word level: Each word is detected and normalized separately
    - Sentence level: Each sentence is detected and normalized separately
    - Lingua mixed mode: Uses Lingua library's advanced language detection
    """

    def __init__(self,
                 configs: Dict[str, Normalizer] | None = None,
                 main_normalizer_lang: str = 'fa',
                 tokenization_level: TokenizationLevel = TokenizationLevel.WORD_LEVEL,
                 tokenizer: Tokenizer | None = None):
        """
        Initialize the MultiLingualNormalizer.

        Args:
            configs: Custom normalizers keyed by language code. Missing
                     Persian, Arabic, and English normalizers use defaults.
            main_normalizer_lang: Language code for undetected text
            tokenization_level: Tokenization strategy for language detection
            tokenizer: Optional custom tokenizer for word and sentence modes

        Raises:
            ValueError: If the main language has no normalizer or mixed mode
                        is combined with a custom tokenizer.
        """
        mixed_mode = tokenization_level is TokenizationLevel.LINGUA_MIXED_MODE
        if mixed_mode and tokenizer is not None:
            raise ValueError("Lingua mixed mode uses Lingua segment boundaries and does not accept a custom tokenizer")

        normalizers = dict(configs) if configs is not None else {}
        defaults = {
            "fa": NormalizerBuilder().alphabet_fa().alphabet_en().digit_fa().punctuation_fa(),
            "ar": NormalizerBuilder().alphabet_ar().alphabet_en().digit_ar().punctuation_ar(),
            "en": NormalizerBuilder().alphabet_en().digit_en().punctuation_en(),
        }
        if main_normalizer_lang not in normalizers and main_normalizer_lang not in defaults:
            raise ValueError(f"Unknown main normalizer language: {main_normalizer_lang!r}")

        for code, builder in defaults.items():
            if code not in normalizers:
                normalizers[code] = builder.diacritic_delete().space_normal().tokenizing().remove_extra_spaces().build()

        self.__configs = normalizers
        self.__main_normalizer = normalizers[main_normalizer_lang]
        if not mixed_mode and tokenizer is None:
            tokenizer = (
                NltkWordTokenizer() if tokenization_level is TokenizationLevel.WORD_LEVEL else NltkSentenceTokenizer()
            )
        self.__tokenizer = tokenizer
        self.__detector = LanguageDetectorBuilder.from_languages(*_LANGUAGE_CODES).build()

    def normalize(self, text: str) -> tuple[str, NormalizedText]:
        """
        Normalize text with multi-language support.

        Args:
            text: The input text to normalize

        Returns:
            A tuple containing:
                - Normalized text
                - NormalizationResult with shifts and punctuation locations
        """
        if self.__tokenizer is None:
            result = self._normalize_lingua_mode(text, self.__main_normalizer)
        else:
            result = self._normalize_token_mode(text, self.__main_normalizer, self.__tokenizer)

        return result, NormalizedText(text=result)

    def _normalize_lingua_mode(self, text: str, main_normalizer: Normalizer) -> str:
        """
        Normalize text using Lingua library's mixed-mode detection.

        Args:
            text: Input text
            main_normalizer: Normalizer for undetected sections

        Returns:
            Normalized text
        """
        result = ''
        lingua = self.__detector.detect_multiple_languages_of(text)
        i = 0

        for det_res in lingua:
            # Normalize text before detected segment
            if det_res.start_index > i:
                result += main_normalizer.normalize(text[i:det_res.start_index])[0]

            # Normalize detected segment
            normalized = self.__normalize_sub_text(
                text[det_res.start_index:det_res.end_index],
                det_res.language
            )
            result += normalized[0]
            i = det_res.end_index

        # Normalize remaining text
        if i < len(text):
            result += main_normalizer.normalize(text[i:])[0]

        return result

    def _normalize_token_mode(self, text: str, main_normalizer: Normalizer, tokenizer: Tokenizer) -> str:
        """
        Normalize text using word or sentence level tokenization.

        Args:
            text: Input text
            main_normalizer: Normalizer for non-token sections
            tokenizer: Tokenizer providing the segment boundaries

        Returns:
            Normalized text
        """
        result = ''

        spans = tokenizer.tokenize(text)

        i = 0
        for span in spans:
            start, end = span.position

            # Normalize text before token
            if start > i:
                result += main_normalizer.normalize(text[i:start])[0]

            # Normalize token
            source = text[start:end]
            language = self.__detector.detect_language_of(source)
            normalized = self.__normalize_sub_text(source, language)
            result += normalized[0]
            i = end

        # Normalize remaining text
        if i < len(text):
            result += main_normalizer.normalize(text[i:])[0]

        return result

    def __normalize_sub_text(self, sub_text: str, language: Language | None) -> tuple[str, NormalizedText]:
        code = _LANGUAGE_CODES.get(language)
        normalizer = self.__configs[code] if code is not None else self.__main_normalizer
        return normalizer.normalize(sub_text)

    def span_normalize(self, text: str) -> List[Tuple[int, int, str]]:
        """
        Normalize text and return spans of normalized tokens.

        Args:
            text: The input text to normalize

        Returns:
            List of tuples containing (start, end, normalized_text)
        """
        raise NotImplementedError()

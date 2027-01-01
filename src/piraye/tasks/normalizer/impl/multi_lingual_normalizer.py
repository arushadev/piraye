"""Multi-lingual text normalizer implementation."""

from collections.abc import Iterator
from dataclasses import replace
from enum import Enum
from functools import lru_cache
from threading import Lock

try:
    from lingua import Language, LanguageDetector, LanguageDetectorBuilder
except ModuleNotFoundError as exc:
    if exc.name != "lingua":
        raise
    raise ModuleNotFoundError(
        "Multilingual normalization requires Lingua. Install it with pip install 'piraye[full]'.",
        name=exc.name,
    ) from exc

from ...tokenizer.base_tokenizer import Tokenizer
from ...tokenizer.impl.nltk_tokenizer import NltkSentenceTokenizer, NltkWordTokenizer
from ..base_normalizer import Normalizer
from ..normalized_text import NormalizedText
from ..normalizer_builder import NormalizerBuilder
from .character_normalizer import CharacterNormalizer
from .normalization_state import NormalizationState, span_normalize_text

_LANGUAGE_CODES = {
    Language.PERSIAN: "fa",
    Language.ARABIC: "ar",
    Language.ENGLISH: "en",
}
_DETECTOR_LOCK = Lock()


@lru_cache(maxsize=8)
def _build_detector(languages: tuple[Language, ...]) -> LanguageDetector:
    return LanguageDetectorBuilder.from_languages(*languages).build()


def _detector_for(languages: tuple[Language, ...]) -> LanguageDetector:
    with _DETECTOR_LOCK:
        return _build_detector(languages)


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

    def __init__(
        self,
        configs: dict[str, Normalizer] | None = None,
        main_normalizer_lang: str = "fa",
        tokenization_level: TokenizationLevel = TokenizationLevel.WORD_LEVEL,
        tokenizer: Tokenizer | None = None,
    ) -> None:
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

        self._configs = normalizers
        self._main_normalizer = normalizers[main_normalizer_lang]
        if not mixed_mode and tokenizer is None:
            tokenizer = NltkWordTokenizer() if tokenization_level is TokenizationLevel.WORD_LEVEL else NltkSentenceTokenizer()
        self._tokenizer = tokenizer
        self._detector = _detector_for(tuple(_LANGUAGE_CODES))

    def normalize(self, text: str) -> tuple[str, NormalizedText]:
        """
        Normalize text with multi-language support.

        Args:
            text: The input text to normalize

        Returns:
            A tuple containing:
                - Normalized text
                - NormalizedText with shifts and punctuation locations
        """
        state = NormalizationState()
        cursor = 0
        for start, end, normalizer in self._detected_segments(text):
            # An earlier token owns any shared source characters.
            start = max(start, cursor)
            end = min(end, len(text))
            if end <= start:
                continue
            if start > cursor:
                self._append_segment(state, text, cursor, start, self._main_normalizer)
            self._append_segment(state, text, start, end, normalizer)
            cursor = end

        if cursor < len(text):
            self._append_segment(state, text, cursor, len(text), self._main_normalizer)

        result = state.finalize(len(text))
        return result.text, result

    def _detected_segments(self, text: str) -> Iterator[tuple[int, int, Normalizer]]:
        if not text:
            return
        if self._tokenizer is None:
            for segment in self._detector.detect_multiple_languages_of(text):
                yield segment.start_index, segment.end_index, self._normalizer_for(segment.language)
        else:
            for token in self._tokenizer.tokenize(text):
                start, end = token.position
                language = self._detector.detect_language_of(text[start:end])
                yield start, end, self._normalizer_for(language)

    def _normalizer_for(self, language: Language | None) -> Normalizer:
        code = _LANGUAGE_CODES.get(language) if language is not None else None
        return self._configs[code] if code is not None else self._main_normalizer

    @staticmethod
    def _append_segment(state: NormalizationState, text: str, start: int, end: int, normalizer: Normalizer) -> None:
        source = text[start:end]
        if type(normalizer) is CharacterNormalizer:
            # Keep spacing context live between built-in segments. Subclasses
            # and custom normalizers retain control of their normalize() output.
            normalizer._append_characters(state, source, original_start=start)
        else:
            normalized, result = normalizer.normalize(source)
            if normalized != result.text:
                result = replace(result, text=normalized)
            state.append_segment(result, original_start=start, original_end=end)

    def span_normalize(self, text: str) -> list[tuple[int, int, str]]:
        """
        Normalize text and return normalized token spans in original-text coordinates.

        Args:
            text: The input text to normalize

        Returns:
            List of tuples containing (original_start, original_end, normalized_token)
        """
        normalized, result = self.normalize(text)
        tokenizer = self._tokenizer if self._tokenizer is not None else NltkWordTokenizer(source_preserving=True)
        return span_normalize_text(normalized, result, tokenizer)

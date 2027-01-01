"""Generated checks for positions, hierarchy, and idempotent mapping rules."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from piraye import (
    EmailTokenizer,
    NltkSentenceTokenizer,
    NltkWordTokenizer,
    NormalizerBuilder,
    ParagraphTokenizer,
    URLTokenizer,
)
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
from piraye.tasks.tokenizer import TokenizerPipeline
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacySentenceTokenizer, SpacyWordTokenizer

from .token_assertions import assert_token_tree

UNICODE_TEXT = st.text(st.characters(exclude_categories=("Cs",)), max_size=60)
MIXED_TEXT = st.text(
    alphabet="آأإءكکیيىۀةؤوئaZ0١۲۴۵۷۹·!؟،,;:(). «»'\n\t\u00a0\u200c\u200d\u2067\u2069َّۖ😀👩💻",
    max_size=70,
)


@pytest.fixture(scope="module")
def source_tokenizers():
    word = NltkWordTokenizer(source_preserving=True)
    sentence = NltkSentenceTokenizer(source_preserving=True)
    email = EmailTokenizer(source_preserving=True)
    url = URLTokenizer(source_preserving=True)
    paragraph = ParagraphTokenizer()
    return (
        RegexTokenizer(r"\w+|[^\w\s]", source_preserving=True),
        word,
        sentence,
        email,
        url,
        paragraph,
        SpacyWordTokenizer(),
        SpacySentenceTokenizer(),
        TokenizerPipeline([email, url, word, sentence, paragraph]),
    )


def assert_content(tokens, text):
    for token in tokens:
        start, end = token.position
        assert token.content == text[start:end]
        assert_content(token.sub_tokens, text)


@given(st.lists(st.one_of(MIXED_TEXT, st.sampled_from(["a@b.org", "https://example.org/۴", "سَلَام!"])), max_size=6))
@settings(max_examples=50, deadline=None)
def test_source_token_spans_remain_ordered_contained_and_exact(source_tokenizers, text_parts):
    text = " ".join(text_parts)
    for tokenizer in source_tokenizers:
        tokens = tokenizer.tokenize(text)
        assert_token_tree(tokens, 0, len(text))
        assert_content(tokens, text)


@pytest.fixture(scope="module")
def position_normalizers():
    character = (
        NormalizerBuilder()
        .alphabet_fa()
        .digit_fa()
        .punctuation_fa()
        .diacritic_delete()
        .space_normal()
        .tokenizing()
        .remove_extra_spaces()
        .build()
    )
    multilingual = MultiLingualNormalizerBuilder()
    return (
        character,
        multilingual.word_level().build(),
        multilingual.sentence_level().build(),
        multilingual.lingua_mode().build(),
    )


@given(st.one_of(MIXED_TEXT, UNICODE_TEXT), st.data())
@settings(max_examples=60, deadline=None)
def test_position_mapping_is_monotone_and_batch_matches_scalar(position_normalizers, text, data):
    for normalizer in position_normalizers:
        normalized, result = normalizer.normalize(text)
        positions = list(range(len(normalized) + 1))
        original = result.calc_original_positions(positions)
        assert normalized == result.text
        assert all(0 <= position < len(normalized) for position in result.punc_positions)
        assert original == sorted(original)
        assert 0 <= original[0] <= original[-1] == len(text)
        samples = sorted([*data.draw(st.lists(st.integers(0, len(normalized)), max_size=20)), len(normalized)])
        assert result.calc_original_positions(samples) == [result.calc_original_position(index) for index in samples]


@pytest.fixture(scope="module")
def idempotent_normalizers():
    return [
        getattr(NormalizerBuilder(), rule)().build()
        for rule in ("digit_fa", "digit_ar", "digit_en", "diacritic_delete", "delete_deletions", "space_delete")
    ]


@given(st.one_of(MIXED_TEXT, UNICODE_TEXT))
def test_digit_conversion_and_deletion_rules_are_idempotent(idempotent_normalizers, text):
    for normalizer in idempotent_normalizers:
        normalized, _ = normalizer.normalize(text)
        repeated, result = normalizer.normalize(normalized)
        assert repeated == result.text == normalized
        assert result.shifts == []

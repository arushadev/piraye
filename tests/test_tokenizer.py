import pytest

from piraye import NltkSentenceTokenizer, NltkWordTokenizer, URLTokenizer
from piraye.tasks.normalizer.char_config import CharConfig
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacySentenceTokenizer, SpacyWordTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token

from .token_assertions import assert_token_tree


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "برای تست شماره ۲.۱ نوشته شده است",
            [
                ("برای", (0, 4)),
                ("تست", (5, 8)),
                ("شماره", (9, 14)),
                ("۲.۱", (15, 18)),
                ("نوشته", (19, 24)),
                ("شده", (25, 28)),
                ("است", (29, 32)),
            ],
        ),
        (
            '\'""تست"',
            [("'", (0, 1)), ('"', (1, 2)), ('"', (2, 3)), ("تست", (3, 6)), ('"', (6, 7))],
        ),
        ("«»", [("«", (0, 1)), ("»", (1, 2))]),
    ],
    ids=["cleaned-digits", "adjacent-quotes", "guillemets"],
)
def test_nltk_word_tokenizer(text, expected):
    assert NltkWordTokenizer().tokenize(text) == [
        Token(content, "NltkWordTokenizer", position, []) for content, position in expected
    ]


@pytest.mark.parametrize(
    ("tokenizer_class", "second_start"),
    [(NltkSentenceTokenizer, 17), (SpacySentenceTokenizer, 14)],
)
def test_sentence_tokenizers(tokenizer_class, second_start):
    text = "sentence1 sad. \n asd asd \n asdasd \n sentence 2."

    assert tokenizer_class().tokenize(text) == [
        Token("sentence1 sad.", tokenizer_class.__name__, (0, 14), []),
        Token(text[second_start:], tokenizer_class.__name__, (second_start, 47), []),
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "برای تست (شماره ۲.۱ نوشته) شده است",
            [
                ("برای", (0, 4)),
                ("تست", (5, 8)),
                ("(", (9, 10)),
                ("شماره", (10, 15)),
                ("۲.۱", (16, 19)),
                ("نوشته", (20, 25)),
                (")", (25, 26)),
                ("شده", (27, 30)),
                ("است", (31, 34)),
            ],
        ),
        (
            "این یک لینک، (تست) است https://www.google.com ",
            [
                ("این", (0, 3)),
                ("یک", (4, 6)),
                ("لینک", (7, 11)),
                ("،", (11, 12)),
                ("(", (13, 14)),
                ("تست", (14, 17)),
                (")", (17, 18)),
                ("است", (19, 22)),
                ("https://www.google.com", (23, 45)),
            ],
        ),
    ],
    ids=["persian-digits", "url-and-punctuation"],
)
def test_spacy_word_tokenizer(text, expected):
    assert SpacyWordTokenizer().tokenize(text) == [
        Token(content, "SpacyWordTokenizer", position, []) for content, position in expected
    ]


def test_link():
    text = "این یک لینک تست است https://www.google.com "
    pipeline = TokenizerPipeline([URLTokenizer(), NltkWordTokenizer()])

    assert [(token.content, token.type, token.position) for token in pipeline(text)] == [
        ("این", "NltkWordTokenizer", (0, 3)),
        ("یک", "NltkWordTokenizer", (4, 6)),
        ("لینک", "NltkWordTokenizer", (7, 11)),
        ("تست", "NltkWordTokenizer", (12, 15)),
        ("است", "NltkWordTokenizer", (16, 19)),
        ("https://www.google.com", "URLTokenizer", (20, 42)),
    ]


@pytest.mark.parametrize(
    ("factory", "positions"),
    [
        (lambda **options: RegexTokenizer(r"1403|[,!]", **options), [(4, 8), (8, 9), (14, 18), (18, 19)]),
        (NltkWordTokenizer, [(0, 3), (4, 8), (8, 9), (10, 13), (14, 18), (18, 19)]),
        (NltkSentenceTokenizer, [(0, 19)]),
    ],
    ids=["regex", "nltk-word", "nltk-sentence"],
)
def test_cleaned_and_source_preserving_tokens_have_same_source_offsets(factory, positions):
    text = "سال ۱۴۰۳، سال ۱۴۰۳!"
    cleaned = "سال 1403, سال 1403!"
    source_tokens = factory().tokenize(text)
    cleaned_tokens = factory(source_preserving=False).tokenize(text)

    for tokens, content in [(source_tokens, text), (cleaned_tokens, cleaned)]:
        assert_token_tree(tokens, 0, len(text))
        assert [(token.content, token.position) for token in tokens] == [
            (content[start:end], (start, end)) for start, end in positions
        ]


@pytest.mark.parametrize(
    ("factory", "expected"),
    [
        (lambda: RegexTokenizer(r"-|YZ", source_preserving=True), [("§", (1, 2)), ("§", (1, 2)), ("Y~Z", (2, 5))]),
        (lambda: NltkWordTokenizer(source_preserving=True), [("X", (0, 1)), ("§", (1, 2)), ("Y~Z", (2, 5))]),
        (lambda: NltkSentenceTokenizer(source_preserving=True), [("X§Y~Z", (0, 5))]),
        (SpacyWordTokenizer, [("X", (0, 1)), ("§", (1, 2)), ("Y~Z", (2, 5))]),
        (SpacySentenceTokenizer, [("X§Y~Z", (0, 5))]),
    ],
    ids=["regex", "nltk-word", "nltk-sentence", "spacy-word", "spacy-sentence"],
)
def test_length_changing_cleaning_maps_expansion_and_deletion(factory, expected):
    tokenizer = factory()
    text = "X§Y~Z"
    tokenizer._en_mapping.update({"§": CharConfig("--"), "~": CharConfig("")})
    tokens = tokenizer.tokenize(text)

    assert_token_tree(tokens, 0, len(text))
    assert [(token.content, token.position) for token in tokens] == expected


def test_spacy_word_positions_end_at_adjacent_punctuation_and_last_character():
    assert SpacyWordTokenizer()("toolkit.") == [
        Token("toolkit", "SpacyWordTokenizer", (0, 7), []),
        Token(".", "SpacyWordTokenizer", (7, 8), []),
    ]


def test_regex_skips_zero_length_matches_and_retains_nonempty_matches():
    tokenizer = RegexTokenizer(r"(?=.)|\w+")

    assert tokenizer("x y") == [
        Token("x", "RegexTokenizer", (0, 1), []),
        Token("y", "RegexTokenizer", (2, 3), []),
    ]


def test_cleaned_content_can_have_a_different_length_than_its_source_span():
    tokenizer = RegexTokenizer("--", source_preserving=False)
    tokenizer._en_mapping["§"] = CharConfig("--")

    assert tokenizer("§") == [Token("--", "RegexTokenizer", (0, 1), [])]


def test_stock_translation_and_mutable_cleaning_mapping_preserve_offsets():
    tokenizer = RegexTokenizer(r"\d+|[,]", source_preserving=True)
    text = "۱۴۰۳،۱۴۰۳"
    stock = tokenizer(text)

    assert stock == tokenizer(text)
    assert tokenizer._en_mapping["۴"].char == "4"
    assert tokenizer(text) == stock

    tokenizer._en_mapping["،"] = CharConfig("")
    assert tokenizer(text) == [Token(text, "RegexTokenizer", (0, len(text)), [])]


def test_regex_subclass_can_preserve_source_content():
    text = "https://example.com/۱۴۰۳"

    assert URLTokenizer()(text) == [
        Token(text, "URLTokenizer", (0, len(text)), []),
    ]
    assert URLTokenizer(source_preserving=False)(text)[0].content == "https://example.com/1403"


def test_nltk_can_skip_cleaning_entirely():
    assert NltkWordTokenizer(False)("۱۴۰۳") == [
        Token("۱۴۰۳", "NltkWordTokenizer", (0, 4), []),
    ]

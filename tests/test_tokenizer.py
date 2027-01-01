import pytest

from piraye import NltkSentenceTokenizer, NltkWordTokenizer, URLTokenizer
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacySentenceTokenizer, SpacyWordTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "برای تست شماره ۲.۱ نوشته شده است",
            [("برای", (0, 4)), ("تست", (5, 8)), ("شماره", (9, 14)), ("2.1", (15, 18)),
             ("نوشته", (19, 24)), ("شده", (25, 28)), ("است", (29, 32))],
        ),
        (
            "'\"\"تست\"",
            [("'", (0, 1)), ('"', (1, 2)), ('"', (2, 3)), ("تست", (3, 6)), ('"', (6, 7))],
        ),
        ("«»", [('"', (0, 1)), ('"', (1, 2))]),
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
            [("برای", (0, 4)), ("تست", (5, 8)), ("(", (9, 10)), ("شماره", (10, 15)),
             ("۲.۱", (16, 19)), ("نوشته", (20, 25)), (")", (25, 26)), ("شده", (27, 30)), ("است", (31, 34))],
        ),
        (
            "این یک لینک، (تست) است https://www.google.com ",
            [("این", (0, 3)), ("یک", (4, 6)), ("لینک", (7, 11)), ("،", (11, 12)), ("(", (13, 14)),
             ("تست", (14, 17)), (")", (17, 18)), ("است", (19, 22)), ("https://www.google.com", (23, 45))],
        ),
    ],
    ids=["persian-digits", "url-and-punctuation"],
)
@pytest.mark.xfail(reason="M2.1 fixes spaCy word end offsets", strict=True, raises=AssertionError)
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

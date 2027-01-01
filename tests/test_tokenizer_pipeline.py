import pytest

from piraye.tasks.tokenizer import (
    EmailTokenizer,
    ParagraphTokenizer,
    TokenizerPipeline,
    URLTokenizer,
    paragraph_tokenizer_pipeline,
    sentence_tokenizer_pipeline,
    word_tokenizer_pipeline,
)
from piraye.tasks.tokenizer.token import Token


def test_missing_tokenizers():
    with pytest.raises(ValueError, match="^Tokenizers list cannot be None$"):
        TokenizerPipeline(None)


def test_empty_pipeline():
    assert TokenizerPipeline([])("Hello world!") == []


def test_single_paragraph_tokenizer():
    pipeline = TokenizerPipeline([ParagraphTokenizer()])

    assert pipeline("Hello world!\nAnother paragraph.") == [
        Token("Hello world!", "Paragraph", (0, 12), []),
        Token("\nAnother paragraph.", "Paragraph", (12, 31), []),
    ]


def test_single_url_tokenizer():
    pipeline = TokenizerPipeline([URLTokenizer()])

    assert pipeline("Check this: https://foo.com and http://bar.com") == [
        Token("https://foo.com", "URLTokenizer", (12, 27), []),
        Token("http://bar.com", "URLTokenizer", (32, 46), []),
    ]


def test_single_email_tokenizer():
    pipeline = TokenizerPipeline([EmailTokenizer()])

    assert pipeline("Emails: a@b.com, x.y@z.org") == [
        Token("a@b.com", "EmailTokenizer", (8, 15), []),
        Token("x.y@z.org", "EmailTokenizer", (17, 26), []),
    ]


def test_chain_paragraph_and_url_tokenizer():
    pipeline = TokenizerPipeline([ParagraphTokenizer(), URLTokenizer()])
    text = "Paragraph 1.\nhttps://example.com\nParagraph 2."

    assert pipeline(text) == [
        Token("Paragraph 1.", "Paragraph", (0, 12), []),
        Token(
            "\nhttps://example.com",
            "Paragraph",
            (12, 32),
            [
                Token("https://example.com", "URLTokenizer", (13, 32), []),
            ],
        ),
        Token("\nParagraph 2.", "Paragraph", (32, 45), []),
    ]


def test_chain_url_and_email_tokenizer():
    pipeline = TokenizerPipeline([URLTokenizer(), EmailTokenizer()])

    assert pipeline("Contact: foo@bar.com and https://bar.com") == [
        Token("foo@bar.com", "EmailTokenizer", (9, 20), []),
        Token("https://bar.com", "URLTokenizer", (25, 40), []),
    ]


@pytest.fixture
def sentence_tokens():
    return [
        Token(
            "Email a@b.com.",
            "NltkSentenceTokenizer",
            (0, 14),
            [
                Token("a@b.com", "EmailTokenizer", (6, 13), []),
            ],
        ),
        Token(
            "Visit https://b.com!",
            "NltkSentenceTokenizer",
            (15, 35),
            [
                Token("https://b.com!", "URLTokenizer", (21, 35), []),
            ],
        ),
    ]


def test_predefined_paragraph_tokenizer_pipeline(sentence_tokens):
    text = "Email a@b.com. Visit https://b.com!"

    assert paragraph_tokenizer_pipeline(text) == [Token(text, "Paragraph", (0, 35), sentence_tokens)]


def test_predefined_sentence_tokenizer_pipeline(sentence_tokens):
    assert sentence_tokenizer_pipeline("Email a@b.com. Visit https://b.com!") == sentence_tokens


def test_predefined_word_tokenizer_pipeline():
    tokens = word_tokenizer_pipeline("Email a@b.com. Visit https://b.com!")

    assert tokens == [
        Token("Email", "NltkWordTokenizer", (0, 5), []),
        Token(
            "a@b.com",
            "EmailTokenizer",
            (6, 13),
            [
                Token("a", "NltkWordTokenizer", (6, 7), []),
                Token("@", "NltkWordTokenizer", (7, 8), []),
            ],
        ),
        Token("b.com.", "NltkWordTokenizer", (8, 14), []),
        Token("Visit", "NltkWordTokenizer", (15, 20), []),
        Token(
            "https://b.com!",
            "URLTokenizer",
            (21, 35),
            [
                Token("https", "NltkWordTokenizer", (21, 26), []),
                Token(":", "NltkWordTokenizer", (26, 27), []),
                Token("//b.com", "NltkWordTokenizer", (27, 34), []),
                Token("!", "NltkWordTokenizer", (34, 35), []),
            ],
        ),
    ]

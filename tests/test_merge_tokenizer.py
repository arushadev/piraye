import pytest

from piraye import NltkSentenceTokenizer, NltkWordTokenizer, ParagraphTokenizer, URLTokenizer
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacySentenceTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token


def test_spacy_sentence_and_url_without_link():
    pipeline = TokenizerPipeline([SpacySentenceTokenizer(), URLTokenizer()])
    text = "Contact us at support@arusha.dev or info@piraye.ai."

    assert pipeline(text) == [Token(text, "SpacySentenceTokenizer", (0, 51), [])]


def test_merge_sentence_and_url():
    pipeline = TokenizerPipeline([NltkSentenceTokenizer(), URLTokenizer()])

    assert [(token.content, token.position) for token in pipeline("Visit https://example.com. This is a test.")] == [
        ("Visit https://example.com.", (0, 26)),
        ("This is a test.", (27, 42)),
    ]


@pytest.mark.parametrize(
    ("sentence_class", "second_start"),
    [(NltkSentenceTokenizer, 20), (SpacySentenceTokenizer, 19)],
)
def test_merge_sentence_and_paragraph(sentence_class, second_start):
    pipeline = TokenizerPipeline([sentence_class(), ParagraphTokenizer()])
    text = "This is a sentence.\nThis is a paragraph."

    assert pipeline(text) == [
        Token(text[:19], "Paragraph", (0, 19), [
            Token(text[:19], sentence_class.__name__, (0, 19), []),
        ]),
        Token(text[19:], "Paragraph", (19, 40), [
            Token(text[second_start:], sentence_class.__name__, (second_start, 40), []),
        ]),
    ]


@pytest.mark.xfail(reason="M2.2 fixes lost children in sentence-first pipelines", strict=True, raises=AssertionError)
def test_sentence_first_preserves_all_words():
    pipeline = TokenizerPipeline([NltkSentenceTokenizer(), NltkWordTokenizer()])

    assert pipeline("one two") == [
        Token("one two", "NltkSentenceTokenizer", (0, 7), [
            Token("one", "NltkWordTokenizer", (0, 3), []),
            Token("two", "NltkWordTokenizer", (4, 7), []),
        ]),
    ]

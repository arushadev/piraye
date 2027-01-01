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

    assert pipeline("Visit https://example.com. This is a test.") == [
        Token(
            "Visit https://example.com.",
            "NltkSentenceTokenizer",
            (0, 26),
            [
                Token("https://example.com.", "URLTokenizer", (6, 26), []),
            ],
        ),
        Token("This is a test.", "NltkSentenceTokenizer", (27, 42), []),
    ]


@pytest.mark.parametrize(
    ("sentence_class", "second_start"),
    [(NltkSentenceTokenizer, 20), (SpacySentenceTokenizer, 19)],
)
def test_merge_sentence_and_paragraph(sentence_class, second_start):
    pipeline = TokenizerPipeline([sentence_class(), ParagraphTokenizer()])
    text = "This is a sentence.\nThis is a paragraph."

    second_children = (
        []
        if second_start == 19
        else [
            Token(text[second_start:], sentence_class.__name__, (second_start, 40), []),
        ]
    )
    assert pipeline(text) == [
        Token(text[:19], "Paragraph", (0, 19), []),
        Token(text[19:], "Paragraph", (19, 40), second_children),
    ]


@pytest.mark.parametrize("reverse", [False, True], ids=["sentence-first", "word-first"])
def test_both_stage_orders_preserve_all_words(reverse):
    stages = [NltkSentenceTokenizer(), NltkWordTokenizer()]
    pipeline = TokenizerPipeline(stages[::-1] if reverse else stages)

    assert pipeline("one two") == [
        Token(
            "one two",
            "NltkSentenceTokenizer",
            (0, 7),
            [
                Token("one", "NltkWordTokenizer", (0, 3), []),
                Token("two", "NltkWordTokenizer", (4, 7), []),
            ],
        ),
    ]

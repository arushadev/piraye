import pytest

from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token


def test_merge_non_overlapping():
    pipeline = TokenizerPipeline([RegexTokenizer("one"), RegexTokenizer("two")])

    assert pipeline("one two") == [
        Token("one", "RegexTokenizer", (0, 3), []),
        Token("two", "RegexTokenizer", (4, 7), []),
    ]


def test_merge_nested_tokens():
    pipeline = TokenizerPipeline([RegexTokenizer(r"one|two"), RegexTokenizer("one two")])

    assert pipeline("one two") == [
        Token(
            "one two",
            "RegexTokenizer",
            (0, 7),
            [
                Token("one", "RegexTokenizer", (0, 3), []),
                Token("two", "RegexTokenizer", (4, 7), []),
            ],
        ),
    ]


@pytest.mark.parametrize("patterns", [("abcde", "defgh"), ("defgh", "abcde")])
def test_merge_partially_overlapping_tokens(patterns):
    pipeline = TokenizerPipeline([RegexTokenizer(pattern) for pattern in patterns])

    assert pipeline("abcdefgh") == [
        Token("abcde", "RegexTokenizer", (0, 5), []),
        Token("defgh", "RegexTokenizer", (3, 8), []),
    ]


def test_merge_empty_previous_tokens():
    pipeline = TokenizerPipeline([RegexTokenizer("missing"), RegexTokenizer(r"\w+")])

    assert pipeline("Only new tokens") == [
        Token("Only", "RegexTokenizer", (0, 4), []),
        Token("new", "RegexTokenizer", (5, 8), []),
        Token("tokens", "RegexTokenizer", (9, 15), []),
    ]


def test_merge_empty_text():
    pipeline = TokenizerPipeline([RegexTokenizer("one"), RegexTokenizer("two")])

    assert pipeline("") == []


def test_adjacent_spans_and_empty_later_stream():
    pipeline = TokenizerPipeline([RegexTokenizer("a"), RegexTokenizer("b"), RegexTokenizer("missing")])

    assert pipeline("ab") == [
        Token("a", "RegexTokenizer", (0, 1), []),
        Token("b", "RegexTokenizer", (1, 2), []),
    ]
    assert TokenizerPipeline([RegexTokenizer("a"), RegexTokenizer("b")])("c") == []

import pytest

from piraye.tasks.tokenizer import EmailTokenizer, NltkSentenceTokenizer, NltkWordTokenizer, ParagraphTokenizer, URLTokenizer
from piraye.tasks.tokenizer.base_tokenizer import Tokenizer
from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token

from .token_assertions import assert_token_tree


class FixedTokenizer(Tokenizer):
    def __init__(self, *tokens):
        self.tokens = list(tokens)

    def tokenize(self, text):
        return self.tokens


@pytest.mark.parametrize("reverse", [False, True])
def test_shared_child_has_one_parent(reverse):
    left, right = RegexTokenizer("abcde"), RegexTokenizer("defgh")
    first, second = (right, left) if reverse else (left, right)
    pipeline = TokenizerPipeline([first, second, RegexTokenizer("de")])

    assert pipeline("abcdefgh") == [
        Token(
            "abcde",
            "RegexTokenizer",
            (0, 5),
            [
                Token("de", "RegexTokenizer", (3, 5), []),
            ],
        ),
        Token("defgh", "RegexTokenizer", (3, 8), []),
    ]


@pytest.mark.parametrize("reverse", [False, True])
def test_identical_shared_child_keeps_parent_and_distinct_descendants(reverse):
    left, right = RegexTokenizer("abcde"), RegexTokenizer("defgh")
    first, second = (right, left) if reverse else (left, right)
    d = Token("d", "Letter", (3, 4), [])
    e = Token("e", "Letter", (4, 5), [])
    early = FixedTokenizer(Token("de", "Early", (3, 5), [d]))
    late = FixedTokenizer(Token("de", "Late", (3, 5), [d, e]))
    pipeline = TokenizerPipeline([first, second, early, late])

    tokens = pipeline("abcdefgh")
    assert tokens == [
        Token(
            "abcde",
            "RegexTokenizer",
            (0, 5),
            [
                Token("de", "Late", (3, 5), [d, e]),
            ],
        ),
        Token("defgh", "RegexTokenizer", (3, 8), []),
    ]
    assert_token_tree(tokens, 0, 8)


def test_shortest_enclosing_sibling_wins():
    text = "abcdefghi"
    pipeline = TokenizerPipeline([RegexTokenizer("abcdef"), RegexTokenizer("efghi"), RegexTokenizer("ef")])

    assert pipeline(text) == [
        Token("abcdef", "RegexTokenizer", (0, 6), []),
        Token("efghi", "RegexTokenizer", (4, 9), [Token("ef", "RegexTokenizer", (4, 6), [])]),
    ]


def test_chained_overlaps_remain_siblings_under_new_parent():
    text = "abcdefghij"
    pipeline = TokenizerPipeline(
        [
            RegexTokenizer("abcd"),
            RegexTokenizer("defg"),
            RegexTokenizer("ghij"),
            RegexTokenizer(".+"),
        ]
    )

    assert pipeline(text) == [
        Token(
            text,
            "RegexTokenizer",
            (0, 10),
            [
                Token("abcd", "RegexTokenizer", (0, 4), []),
                Token("defg", "RegexTokenizer", (3, 7), []),
                Token("ghij", "RegexTokenizer", (6, 10), []),
            ],
        )
    ]


@pytest.mark.parametrize("reverse", [False, True])
def test_email_url_sentence_and_paragraph_preserve_complete_nested_tree(reverse):
    text = "See https://a.io!\nWrite me@a.io."
    stages = [EmailTokenizer(), URLTokenizer(), NltkSentenceTokenizer(), ParagraphTokenizer()]
    pipeline = TokenizerPipeline(stages[::-1] if reverse else stages)

    # The first sentence and its paragraph cover the identical span. The later type wins.
    first_type = "NltkSentenceTokenizer" if reverse else "Paragraph"
    expected = [
        Token(
            "See https://a.io!",
            first_type,
            (0, 17),
            [
                Token("https://a.io!", "URLTokenizer", (4, 17), []),
            ],
        ),
        Token(
            "\nWrite me@a.io.",
            "Paragraph",
            (17, 32),
            [
                Token(
                    "Write me@a.io.",
                    "NltkSentenceTokenizer",
                    (18, 32),
                    [
                        Token("me@a.io", "EmailTokenizer", (24, 31), []),
                    ],
                ),
            ],
        ),
    ]
    tokens = pipeline(text)
    assert tokens == expected
    assert_token_tree(tokens, 0, len(text))


def test_custom_word_pipeline_preserves_words_urls_and_emails_in_sentences():
    text = "Please visit https://a.io! Write me@a.io."
    stages = [
        NltkWordTokenizer(),
        URLTokenizer(),
        EmailTokenizer(),
        NltkSentenceTokenizer(),
        ParagraphTokenizer(),
    ]
    tokens = TokenizerPipeline(stages)(text)
    assert tokens == [
        Token(
            text,
            "Paragraph",
            (0, 41),
            [
                Token(
                    "Please visit https://a.io!",
                    "NltkSentenceTokenizer",
                    (0, 26),
                    [
                        Token("Please", "NltkWordTokenizer", (0, 6), []),
                        Token("visit", "NltkWordTokenizer", (7, 12), []),
                        Token(
                            "https://a.io!",
                            "URLTokenizer",
                            (13, 26),
                            [
                                Token("https", "NltkWordTokenizer", (13, 18), []),
                                Token(":", "NltkWordTokenizer", (18, 19), []),
                                Token("//a.io", "NltkWordTokenizer", (19, 25), []),
                                Token("!", "NltkWordTokenizer", (25, 26), []),
                            ],
                        ),
                    ],
                ),
                Token(
                    "Write me@a.io.",
                    "NltkSentenceTokenizer",
                    (27, 41),
                    [
                        Token("Write", "NltkWordTokenizer", (27, 32), []),
                        Token(
                            "me@a.io",
                            "EmailTokenizer",
                            (33, 40),
                            [
                                Token("me", "NltkWordTokenizer", (33, 35), []),
                                Token("@", "NltkWordTokenizer", (35, 36), []),
                                Token("a.io", "NltkWordTokenizer", (36, 40), []),
                            ],
                        ),
                        Token(".", "NltkWordTokenizer", (40, 41), []),
                    ],
                ),
            ],
        )
    ]
    assert_token_tree(tokens, 0, len(text))


@pytest.mark.parametrize(
    ("tokens", "position", "reason"),
    [
        ([Token("", "bad", (-1, 2), [])], (-1, 2), "outside"),
        ([Token("", "bad", (0, 10), [])], (0, 10), "outside"),
        ([Token("", "bad", (2, 1), [])], (2, 1), "nonempty"),
        ([Token("", "bad", (1, 1), [])], (1, 1), "nonempty"),
        ([Token("", "valid", (2, 3), []), Token("", "bad", (1, 2), [])], (1, 2), "nondecreasing"),
        ([Token("", "parent", (0, 3), [Token("", "bad", (2, 4), [])])], (2, 4), "outside"),
        (
            [Token("", "parent", (0, 5), [Token("", "valid", (2, 3), []), Token("", "bad", (1, 2), [])])],
            (1, 2),
            "nondecreasing",
        ),
    ],
)
@pytest.mark.parametrize("stage", [1, 2])
def test_pipeline_validates_every_stage(stage, tokens, position, reason):
    stages = [FixedTokenizer()] * (stage - 1) + [FixedTokenizer(*tokens)]
    with pytest.raises(ValueError) as exc:
        TokenizerPipeline(stages)("abcde")
    assert f"stage {stage} (FixedTokenizer)" in str(exc.value)
    assert str(position) in str(exc.value)
    assert reason in str(exc.value)


def test_single_stage_allows_equal_starts_and_partially_overlapping_siblings():
    tokens = [
        Token("abc", "custom", (0, 3), []),
        Token("abcd", "custom", (0, 4), []),
        Token("cde", "custom", (2, 5), []),
    ]
    result = TokenizerPipeline([FixedTokenizer(*tokens)])("abcde")
    assert result == tokens
    assert_token_tree(result, 0, 5)


def test_containment_keeps_existing_siblings_and_selects_smallest():
    first = FixedTokenizer(
        Token("abcde", "outer", (0, 5), []),
        Token("abcd", "inner", (0, 4), []),
    )
    later = FixedTokenizer(Token("c", "child", (2, 3), []))

    assert TokenizerPipeline([first, later])("abcde") == [
        Token("abcde", "outer", (0, 5), []),
        Token("abcd", "inner", (0, 4), [Token("c", "child", (2, 3), [])]),
    ]


def test_later_stage_descendant_wins_when_adopting_an_identical_root():
    earlier = FixedTokenizer(
        Token(
            "ab",
            "earlier",
            (0, 2),
            [
                Token("b", "existing descendant", (1, 2), []),
            ],
        )
    )
    later = FixedTokenizer(
        Token(
            "abc",
            "new parent",
            (0, 3),
            [
                Token("ab", "later descendant", (0, 2), []),
            ],
        )
    )

    assert TokenizerPipeline([earlier, later])("abc") == [
        Token(
            "abc",
            "new parent",
            (0, 3),
            [
                Token(
                    "ab",
                    "later descendant",
                    (0, 2),
                    [
                        Token("b", "existing descendant", (1, 2), []),
                    ],
                ),
            ],
        ),
    ]


def test_cyclic_custom_tree_is_rejected():
    token = Token("abc", "custom", (0, 3), [])
    token.sub_tokens.append(token)

    with pytest.raises(ValueError, match=r"stage 1 .*position \(0, 3\).*cyclic"):
        TokenizerPipeline([FixedTokenizer(token)])("abc")


def test_identical_descendant_is_updated_in_its_existing_overlapping_branch():
    left = RegexTokenizer("abcdefgh")
    early = FixedTokenizer(Token("e", "early", (4, 5), []))
    right = RegexTokenizer("efghi")
    later = FixedTokenizer(Token("e", "later", (4, 5), []))

    assert TokenizerPipeline([left, early, right, later])("abcdefghi") == [
        Token("abcdefgh", "RegexTokenizer", (0, 8), [Token("e", "later", (4, 5), [])]),
        Token("efghi", "RegexTokenizer", (4, 9), []),
    ]

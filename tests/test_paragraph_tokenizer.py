import pytest

from piraye.tasks.tokenizer.impl.paragraph_tokenizer import ParagraphTokenizer
from piraye.tasks.tokenizer.token import Token


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", []),
        ("This is a single paragraph.", [("This is a single paragraph.", (0, 27))]),
        ("a\nb", [("a", (0, 1)), ("\nb", (1, 3))]),
        ("a\n\nb", [("a", (0, 1)), ("\n\nb", (1, 4))]),
        ("\n\n\n", [("\n\n\n", (0, 3))]),
        (
            "   \nFirst paragraph.\n   \nSecond paragraph.\n   ",
            [
                ("   \nFirst paragraph.", (0, 20)),
                ("\n   \nSecond paragraph.", (20, 42)),
                ("\n   ", (42, 46)),
            ],
        ),
    ],
    ids=["empty", "single", "newline", "repeated-newline", "only-newlines", "leading-and-trailing-space"],
)
def test_paragraph_delimiters(text, expected):
    assert ParagraphTokenizer().tokenize(text) == [Token(content, "Paragraph", position, []) for content, position in expected]


@pytest.mark.parametrize(
    ("text", "keep_separators", "keep_empty", "expected"),
    [
        ("a\nb", True, False, [("a", (0, 1)), ("\nb", (1, 3))]),
        ("a\nb", False, True, [("a", (0, 1)), ("b", (2, 3))]),
        ("a\nb", False, False, [("a", (0, 1)), ("b", (2, 3))]),
        ("a\n\nb", True, False, [("a", (0, 1)), ("\n\nb", (1, 4))]),
        ("a\n\nb", False, True, [("a", (0, 1)), ("b", (3, 4))]),
        ("a\n\nb", False, False, [("a", (0, 1)), ("b", (3, 4))]),
        ("\n\n\n", True, False, []),
        ("\n\n\n", False, True, []),
        ("\n\n\n", False, False, []),
        ("\na", True, False, [("\na", (0, 2))]),
        ("\na", False, False, [("a", (1, 2))]),
        ("a\n", True, True, [("a", (0, 1)), ("\n", (1, 2))]),
        ("a\n", True, False, [("a", (0, 1))]),
        ("a\n", False, False, [("a", (0, 1))]),
        ("a\n   ", True, False, [("a", (0, 1))]),
        ("a\n   ", False, True, [("a", (0, 1)), ("   ", (2, 5))]),
        ("a\n   ", False, False, [("a", (0, 1))]),
        (
            "   \nFirst\n\nSecond\n   ",
            False,
            True,
            [("   ", (0, 3)), ("First", (4, 9)), ("Second", (11, 17)), ("   ", (18, 21))],
        ),
        (
            "   \nFirst\n\nSecond\n   ",
            False,
            False,
            [("First", (4, 9)), ("Second", (11, 17))],
        ),
    ],
)
def test_paragraph_options(text, keep_separators, keep_empty, expected):
    tokenizer = ParagraphTokenizer(keep_separators=keep_separators, keep_empty=keep_empty)
    assert tokenizer.tokenize(text) == [Token(content, "Paragraph", position, []) for content, position in expected]

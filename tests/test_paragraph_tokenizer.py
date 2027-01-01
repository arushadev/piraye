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
    assert ParagraphTokenizer().tokenize(text) == [
        Token(content, "Paragraph", position, []) for content, position in expected
    ]

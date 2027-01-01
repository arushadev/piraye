import pytest

from piraye import HTMLTokenizer
from piraye.tasks.tokenizer.token import Token


@pytest.mark.parametrize(
    ("text", "tags"),
    [
        ("This is <b>bold</b> and <i>italic</i> text.", ["<b>", "</b>", "<i>", "</i>"]),
        ("Line break here <br/> and image <img src='test.png'/>", ["<br/>", "<img src='test.png'/>"]),
        ('<a href="https://example.com" class="link">Click here</a>', ['<a href="https://example.com" class="link">', "</a>"]),
        ("<!-- This is a comment --> <p>Paragraph</p>", ["<!-- This is a comment -->", "<p>", "</p>"]),
        (
            "<html><head><title>Test</title></head><body><h1>Hello World</h1><p>This is a test.</p></body></html>",
            [
                "<html>",
                "<head>",
                "<title>",
                "</title>",
                "</head>",
                "<body>",
                "<h1>",
                "</h1>",
                "<p>",
                "</p>",
                "</body>",
                "</html>",
            ],
        ),
        ("This is plain text without any HTML tags.", []),
    ],
    ids=["simple", "self-closing", "attributes", "comment", "nested", "plain-text"],
)
def test_html_tokenizer(text, tags):
    assert [token.content for token in HTMLTokenizer().tokenize(text)] == tags


def test_html_tokenizer_position():
    assert HTMLTokenizer().tokenize("Text before <p>paragraph</p> text after") == [
        Token("<p>", "HTMLTokenizer", (12, 15), []),
        Token("</p>", "HTMLTokenizer", (24, 28), []),
    ]

"""HTML tokenizer implementation."""

from .regex_tokenizer import RegexTokenizer


# pylint: disable=too-few-public-methods
class HTMLTokenizer(RegexTokenizer):
    """
    Tokenizer for identifying and extracting HTML tags from text.

    This tokenizer uses a regex pattern to match HTML opening tags, closing tags,
    self-closing tags, and comments.
    """

    def __init__(self, *, source_preserving: bool = False):
        """Initialize the HTMLTokenizer with an HTML tag matching pattern."""
        pattern = r"<(?:!--.*?--|[^>]+)>"
        super().__init__(pattern, source_preserving=source_preserving)

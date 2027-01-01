"""URL tokenizer implementation."""

from .regex_tokenizer import RegexTokenizer


class URLTokenizer(RegexTokenizer):
    """
    Tokenizer for identifying and extracting URLs from text.

    This tokenizer uses a regex pattern to match HTTP and HTTPS URLs.
    """

    def __init__(self, *, source_preserving: bool = False) -> None:
        """Initialize the URLTokenizer with a URL matching pattern."""
        pattern = (
            r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|"
            r"[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        )
        super().__init__(pattern, source_preserving=source_preserving)

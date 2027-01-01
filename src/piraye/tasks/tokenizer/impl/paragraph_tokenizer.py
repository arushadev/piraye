"""Paragraph tokenizer implementation."""

from ..base_tokenizer import Tokenizer
from ..token import Token


class ParagraphTokenizer(Tokenizer):
    """
    Tokenizer that splits text into paragraphs based on newline characters.

    By default (`keep_separators=True`, `keep_empty=True`), newline delimiters
    belong to the following paragraph, an all-newline or trailing-newline input
    produces a paragraph containing those separators, and whitespace-only runs
    between newlines stay attached to the following paragraph.

    Args:
        keep_separators: Whether to retain newline delimiters in emitted tokens.
        keep_empty: With `keep_separators=True`, retain trailing-newline,
            all-newline, and whitespace-only spans. With `keep_separators=False`,
            retain nonempty whitespace-only lines; zero-length segments between
            adjacent newlines are never emitted because token spans satisfy
            `start < end`.
    """

    def __init__(self, *, keep_separators: bool = True, keep_empty: bool = True) -> None:
        super().__init__()
        self._keep_separators = keep_separators
        self._keep_empty = keep_empty

    def _is_space(self, char: str) -> bool:
        space = self._space_mapping.get(char)
        return space is not None and space.is_space

    def tokenize(self, text: str) -> list[Token]:
        """
        Tokenize text into paragraphs.

        Args:
            text: Input text to tokenize

        Returns:
            List of Token objects representing paragraphs
        """
        if not text:
            return []

        if not self._keep_separators:
            paragraphs: list[Token] = []
            segment_start = 0
            for index, char in enumerate(text):
                if char == "\n":
                    if segment_start < index and (
                        self._keep_empty or any(not self._is_space(ch) for ch in text[segment_start:index])
                    ):
                        paragraphs.append(
                            Token(
                                content=text[segment_start:index],
                                position=(segment_start, index),
                                type="Paragraph",
                                sub_tokens=[],
                            )
                        )
                    segment_start = index + 1
            if segment_start < len(text) and (self._keep_empty or any(not self._is_space(ch) for ch in text[segment_start:])):
                paragraphs.append(
                    Token(
                        content=text[segment_start:],
                        position=(segment_start, len(text)),
                        type="Paragraph",
                        sub_tokens=[],
                    )
                )
            return paragraphs

        start = 0
        end = 0
        paragraphs = []

        for i, char in enumerate(text):
            if char == "\n":
                if end > start:
                    paragraphs.append(Token(content=text[start:end], position=(start, end), type="Paragraph", sub_tokens=[]))
                    start = end
            elif self._is_space(char):
                # Skip space characters when determining paragraph boundaries
                pass
            else:
                end = i + 1

        # Add remaining text as final paragraph
        if len(text) > start and (self._keep_empty or end > start):
            paragraphs.append(
                Token(content=text[start : len(text)], position=(start, len(text)), type="Paragraph", sub_tokens=[])
            )

        return paragraphs

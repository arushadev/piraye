"""Paragraph tokenizer implementation."""

from ..base_tokenizer import Tokenizer
from ..token import Token


class ParagraphTokenizer(Tokenizer):
    """
    Tokenizer that splits text into paragraphs based on newline characters.

    Paragraphs are identified by newline separators, with leading/trailing
    spaces handled appropriately.
    """

    def __init__(self) -> None:
        super().__init__()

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

        start = 0
        end = 0
        paragraphs: list[Token] = []

        for i, char in enumerate(text):
            if char == "\n":
                if end > start:
                    paragraphs.append(Token(content=text[start:end], position=(start, end), type="Paragraph", sub_tokens=[]))
                    start = end
            elif (space := self._space_mapping.get(char)) is not None and space.is_space:
                # Skip space characters when determining paragraph boundaries
                pass
            else:
                end = i + 1

        # Add remaining text as final paragraph
        if len(text) > start:
            paragraphs.append(
                Token(content=text[start : len(text)], position=(start, len(text)), type="Paragraph", sub_tokens=[])
            )

        return paragraphs

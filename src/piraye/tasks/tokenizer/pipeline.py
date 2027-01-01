"""Pipeline module for chaining multiple impl."""

from typing import List
from .base_tokenizer import Tokenizer
from .impl.token_merger import TokenMerger
from .token import Token


# pylint: disable=too-few-public-methods
class TokenizerPipeline(Tokenizer):
    """
    Pipeline for sequentially applying multiple impl and merging their outputs.

    This class enables hierarchical tokenization by chaining multiple impl.
    Each tokenizer in the pipeline processes and refines the output of the previous one.

    Example:
        >>> pipeline = TokenizerPipeline([
        ...     SpacySentenceTokenizer(),
        ...     URLTokenizer()
        ... ])
        >>> tokens = pipeline("Visit https://example.com for more info.")
    """

    def __init__(self, tokenizers: List[Tokenizer]):
        """
        Initialize the TokenizerPipeline.

        Args:
            tokenizers: List of impl to apply sequentially

        Raises:
            ValueError: If impl list is None
        """
        Tokenizer.__init__(self)
        if tokenizers is None:
            raise ValueError("Tokenizers list cannot be None")
        self.tokenizers = tokenizers
        self._merger = TokenMerger()

    def tokenize(self, text: str) -> List[Token]:
        """
        Apply the tokenizer pipeline to the input text.

        Args:
            text: Input text to tokenize

        Returns:
            List of Token objects representing the tokenized and merged text
        """
        if not self.tokenizers or not text:
            return []

        tokens: list[Token] = []
        for stage, tokenizer in enumerate(self.tokenizers, start=1):
            stage_tokens = tokenizer.tokenize(text)
            _validate_tokens(stage_tokens, len(text), stage, type(tokenizer).__name__)
            tokens = self._merger.merge(tokens, stage_tokens)
        return tokens


def _validate_tokens(tokens: list[Token], length: int, stage: int, name: str) -> None:
    context = f"Tokenizer pipeline stage {stage} ({name})"
    pending = [(iter(tokens), 0, length, 0, id(tokens))]
    active = {id(tokens)}
    while pending:
        siblings, lower, upper, previous_start, sibling_id = pending[-1]
        try:
            token = next(siblings)
        except StopIteration:
            pending.pop()
            active.remove(sibling_id)
            continue

        if not isinstance(token, Token):
            raise ValueError(f"{context}: expected a Token, got {token!r}")
        position = token.position
        if not isinstance(position, tuple) or len(position) != 2 or not all(isinstance(index, int) for index in position):
            raise ValueError(f"{context}: position {position!r} must be a pair of integers")
        start, end = position
        if start >= end:
            raise ValueError(f"{context}: position {position!r} must be nonempty and forward")
        if start < lower or end > upper:
            raise ValueError(f"{context}: position {position!r} is outside bounds ({lower}, {upper})")
        if start < previous_start:
            raise ValueError(f"{context}: position {position!r} violates nondecreasing start order")

        pending[-1] = (siblings, lower, upper, start, sibling_id)
        if token.sub_tokens:
            child_id = id(token.sub_tokens)
            if child_id in active:
                raise ValueError(f"{context}: position {position!r} contains cyclic child tokens")
            active.add(child_id)
            pending.append((iter(token.sub_tokens), start, end, start, child_id))

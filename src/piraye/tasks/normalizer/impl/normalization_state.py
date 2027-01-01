"""Accumulate normalized text and its original positions across source segments."""

from itertools import chain

from ...tokenizer.base_tokenizer import Tokenizer
from ..char_config import CharConfig
from ..normalized_text import NormalizedText

_FRAGMENTS_PER_CHUNK = 4096


class NormalizationState:
    def __init__(self) -> None:
        self._result = NormalizedText()
        self._chunks: list[str] = []
        self._fragments: list[str] = []
        self._text_length = 0
        self._original_position = 0
        self._previous: CharConfig | None = None
        self._pending: tuple[CharConfig, int, int] | None = None

    def _add_shift(self, position: int, shift: int) -> None:
        if shift:
            shifts = self._result.shifts
            if shifts and shifts[-1][0] == position:
                shift += shifts.pop()[1]
            if shift:
                shifts.append((position, shift))

    def _seek_original(self, position: int) -> None:
        self._add_shift(self._text_length, position - self._original_position)
        self._original_position = position

    def _append_text(self, text: str) -> None:
        if text:
            self._fragments.append(text)
            # Bound the number of individual Unicode objects held for long documents.
            if len(self._fragments) == _FRAGMENTS_PER_CHUNK:
                self._chunks.append("".join(self._fragments))
                self._fragments.clear()
            length = len(text)
            self._text_length += length
            self._original_position += length

    def add_char(self, char: str, original_pos: int | None, is_punctuation: bool | None = False) -> None:
        """Append text with a source anchor, or with the current boundary for an insertion."""
        if original_pos is not None:
            self._seek_original(original_pos)
        if char and is_punctuation:
            self._result.punc_positions.append(self._text_length)
        self._append_text(char)

    def append_character(self, current: CharConfig, original_pos: int, *, collapse_spaces: bool) -> None:
        """Emit a mapped character, allowing spacing rules to span segment boundaries."""
        if not current.char and not (collapse_spaces and current.is_space):
            return

        if not collapse_spaces:
            self._flush_pending()
            self.add_char(current.char, original_pos, current.is_punctuation)
            self._previous = CharConfig(current.char, space_priority=current.space_priority)
            return

        priority = current.space_priority
        if priority is not None:
            if self._pending is None or priority < self._pending[2]:
                self._pending = (current, original_pos, priority)
            return

        previous = self._previous
        after_previous = previous.space_after if previous is not None else None
        if self._pending is not None:
            self._flush_pending(current.space_before)
        elif (
            previous is not None
            and not previous.is_space
            and not previous.char.isspace()
            and after_previous is not False
            and current.space_before is not False
            and (after_previous or current.space_before)
        ):
            # Both the insertion and the following character map to this source boundary.
            self._seek_original(original_pos)
            self.add_char(" ", None)

        self.add_char(current.char, original_pos, current.is_punctuation)
        self._previous = current

    def _flush_pending(self, space_before: bool | None = None) -> None:
        if self._pending is None:
            return
        pending, original_pos, _ = self._pending
        self._pending = None
        after_previous = self._previous.space_after if self._previous is not None else None
        if pending.char and (pending.char in ("\n", "\r") or (space_before is not False and after_previous is not False)):
            self.add_char(pending.char, original_pos)

    def append_segment(self, result: NormalizedText, original_start: int, original_end: int) -> None:
        """Append an already normalized segment with offsets relative to its source slice."""
        if not result.text:
            # A pending space can still represent an index before this deleted segment.
            if self._pending is None:
                self._seek_original(original_end)
            return

        self._flush_pending()
        offset = self._text_length
        self._seek_original(original_start)
        for position, shift in result.shifts:
            self._add_shift(offset + position, shift)
            self._original_position += shift
        self._result.punc_positions.extend(offset + position for position in result.punc_positions)
        self._append_text(result.text)
        self._seek_original(original_end)
        # A custom normalizer has already decided how to space its own output.
        self._previous = CharConfig(result.text[-1])

    def finalize(self, text_length: int | None = None) -> NormalizedText:
        self._flush_pending()
        if text_length is not None:
            self._seek_original(text_length)
        self._result.text = "".join(chain(self._chunks, self._fragments))
        return self._result

    def __str__(self) -> str:
        return f"Actual: {self._original_position}\t Text: {self._text_length}"


def span_normalize_text(normalized: str, result: NormalizedText, tokenizer: Tokenizer) -> list[tuple[int, int, str]]:
    """Tokenize normalized text and map each half-open token span back to original coordinates."""
    if not normalized:
        return []
    tokens = tokenizer.tokenize(normalized)
    if not tokens:
        return []
    # Token spans are sorted by start; sort unique endpoints before batch lookup.
    endpoints = sorted({pos for token in tokens for pos in token.position})
    mapped = dict(zip(endpoints, result.calc_original_positions(endpoints), strict=True))
    return [(mapped[token.position[0]], mapped[token.position[1]], token.content) for token in tokens]

"""Exact normalization and tokenization fixtures for mixed-script inputs."""

import json
from pathlib import Path

import pytest

from piraye import EmailTokenizer, NltkWordTokenizer, NormalizerBuilder, ParagraphTokenizer, URLTokenizer
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacyWordTokenizer
from piraye.tasks.tokenizer.token import Token


DATA = Path(__file__).with_name("data")


def read_cases(path):
    return json.loads(path.read_text(encoding="utf-8"))


NORMALIZATION_CASES = [
    pytest.param(case, mode, id="-".join(filter(None, (path.stem, case["id"], mode))))
    for path in sorted(DATA.glob("*.json"))
    if path.name != "tokenization.json"
    for case in read_cases(path)
    for mode in case.get("modes", [None])
]


@pytest.mark.parametrize(("case", "mode"), NORMALIZATION_CASES)
def test_normalization_corpus(case, mode):
    if mode is None:
        builder = NormalizerBuilder()
        for config in case["configs"]:
            getattr(builder, config)()
    else:
        builder = getattr(MultiLingualNormalizerBuilder(), mode)()
    text, result = builder.build().normalize(case["text"])

    assert text == result.text == case["expected"]
    assert result.punc_positions == case["punctuation"]
    positions = list(range(len(text) + 1))
    assert result.calc_original_positions(positions) == case["offsets"]
    assert [result.calc_original_position(position) for position in positions] == case["offsets"]


@pytest.mark.parametrize("case", read_cases(DATA / "tokenization.json"), ids=lambda case: case["id"])
def test_tokenization_corpus(case):
    factories = {
        "URLTokenizer": lambda: URLTokenizer(source_preserving=True),
        "EmailTokenizer": lambda: EmailTokenizer(source_preserving=True),
        "NltkWordTokenizer": lambda: NltkWordTokenizer(source_preserving=True),
        "SpacyWordTokenizer": SpacyWordTokenizer,
        "Paragraph": ParagraphTokenizer,
    }
    name = case["tokenizer"]
    assert factories[name]().tokenize(case["text"]) == [
        Token(content, name, tuple(position), []) for content, position in case["tokens"]
    ]

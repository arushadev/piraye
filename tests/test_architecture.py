"""Verify public contracts and internal package boundaries."""

import ast
from pathlib import Path

import piraye
import piraye.tasks.tokenizer as tokenizers
from piraye.tasks.normalizer.base_normalizer import Normalizer
from piraye.tasks.normalizer.char_config import CharConfig
from piraye.tasks.normalizer.impl import character_normalizer, multi_lingual_normalizer
from piraye.tasks.normalizer.impl.character_normalizer import CharacterNormalizer
from piraye.tasks.normalizer.impl.multi_lingual_normalizer import MultiLingualNormalizer
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
from piraye.tasks.normalizer.impl.normalization_state import NormalizationState
from piraye.tasks.normalizer.mappings import MappingDict
from piraye.tasks.normalizer.normalized_text import NormalizedText
from piraye.tasks.normalizer.normalizer_builder import NormalizerBuilder
from piraye.tasks.tokenizer.base_tokenizer import Tokenizer
from piraye.tasks.tokenizer.impl.token_merger import TokenMerger
from piraye.tasks.tokenizer.pipeline import TokenizerPipeline
from piraye.tasks.tokenizer.token import Token

SRC_ROOT = Path(__file__).resolve().parent.parent / "src" / "piraye"


def test_public_exports_resolve():
    assert piraye.Normalizer is Normalizer
    assert piraye.NormalizedText is NormalizedText
    assert piraye.NormalizerBuilder is NormalizerBuilder
    assert piraye.Tokenizer is Tokenizer
    for name in (
        "EmailTokenizer",
        "HTMLTokenizer",
        "NltkSentenceTokenizer",
        "NltkWordTokenizer",
        "ParagraphTokenizer",
        "URLTokenizer",
    ):
        assert getattr(piraye, name) is getattr(tokenizers, name)
    for name in (
        "paragraph_tokenizer_pipeline",
        "sentence_tokenizer_pipeline",
        "word_tokenizer_pipeline",
    ):
        assert isinstance(getattr(tokenizers, name), TokenizerPipeline)
    assert issubclass(CharacterNormalizer, Normalizer)
    assert issubclass(MultiLingualNormalizer, Normalizer)
    assert isinstance(MultiLingualNormalizerBuilder().build(), MultiLingualNormalizer)
    assert isinstance(MappingDict.load_jsons(["digit_fa"])["0"], CharConfig)
    assert Token("a", "Word", (0, 1), []).position == (0, 1)


def test_pipeline_delegates_merging_to_token_merger():
    pipeline = TokenizerPipeline([])
    assert isinstance(pipeline._merger, TokenMerger)


def test_normalizers_share_normalization_state():
    assert character_normalizer.NormalizationState is NormalizationState
    assert multi_lingual_normalizer.NormalizationState is NormalizationState


def test_mapping_loader_only_imported_by_mappings():
    importers = []
    for path in sorted(SRC_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.endswith("mapping_loader"):
                importers.append(path.relative_to(SRC_ROOT).as_posix())
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.endswith("mapping_loader"):
                        importers.append(path.relative_to(SRC_ROOT).as_posix())

    assert importers == ["tasks/normalizer/mappings.py"]


def test_no_pylint_directives_in_source():
    found = [
        path.relative_to(SRC_ROOT).as_posix()
        for path in sorted(SRC_ROOT.rglob("*.py"))
        if "# pylint:" in path.read_text(encoding="utf-8")
    ]
    assert found == []

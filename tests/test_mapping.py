from dataclasses import FrozenInstanceError
import json

import pytest

from piraye import NltkWordTokenizer, NormalizerBuilder, ParagraphTokenizer
from piraye.tasks.normalizer.char_config import CharConfig
from piraye.tasks.normalizer.mappings import MappingDict
from piraye.tasks.tokenizer import TokenizerPipeline
from piraye.tasks.tokenizer import base_tokenizer


def definition(rule, source, output, **clean):
    return {"map": {rule: {"char": output}}, "others": [{"char": source}], "clean": clean}


@pytest.mark.parametrize(
    ("rules", "expected"),
    [
        (("digit_fa", "digit_en"), "۴"),
        (("digit_en", "digit_fa"), "4"),
        (("punc_en", "punc_fa"), ","),
        (("punc_fa", "punc_en"), "،"),
    ],
)
def test_first_requested_rule_wins(rules, expected):
    source = "4" if rules[0].startswith("digit") else ","
    assert MappingDict.load_jsons(rules)[source].char == expected


def test_custom_definitions_honor_requested_rule_order():
    definitions = [definition("latin", "a", "x"), definition("other", "a", "y")]
    assert MappingDict.get_mapping(["other", "latin"], definitions)["a"].char == "y"
    assert MappingDict.get_mapping(["latin", "other"], definitions)["a"].char == "x"


def test_reports_conflicting_explicit_definitions_within_one_rule():
    definitions = [definition("rule", "a", "x"), definition("rule", "a", "y")]
    with pytest.raises(ValueError, match="rule.*'a'.*conflicts"):
        MappingDict.get_mapping(["rule"], definitions)


def test_identical_aliases_and_canonical_output_defaults_are_allowed():
    definitions = [
        definition("rule", " ", " ", space_priority=2),
        definition("rule", "\t", " ", space_priority=3),
        definition("rule", "\t", " ", space_priority=3),
    ]
    mapping = MappingDict.get_mapping(["rule"], definitions)
    assert mapping[" "].space_priority == 2
    assert mapping["\t"].space_priority == 3


def test_empty_config_skips_resource_discovery(monkeypatch):
    from importlib import resources

    def unexpected_resources(*args, **kwargs):
        pytest.fail("Empty configurations must not use resources")

    monkeypatch.setattr(resources, "files", unexpected_resources)
    assert MappingDict.load_jsons([]) == {}


def test_compiled_mapping_is_isolated_from_caller_mutation():
    first = MappingDict.load_jsons(["digit_en"])
    config = first["۴"]
    with pytest.raises(FrozenInstanceError):
        config.char = "!"
    first["۴"] = CharConfig("!")
    first.clear()

    second = MappingDict.load_jsons(["digit_en"])
    assert second["۴"] is config
    assert second["۴"].char == "4"


def test_normalizer_builder_respects_order_through_a_warm_cache():
    persian_first = NormalizerBuilder().digit_fa().digit_en()
    english_first = NormalizerBuilder().digit_en().digit_fa()
    for _ in range(2):
        assert persian_first.build().normalize("4")[0] == "۴"
        assert english_first.build().normalize("4")[0] == "4"


def test_pipeline_and_stages_load_only_the_mappings_they_use(monkeypatch):
    loaded = []
    original = MappingDict.load_jsons

    def track(configs):
        loaded.append(tuple(configs))
        return original(configs)

    monkeypatch.setattr(MappingDict, "load_jsons", track)
    base_tokenizer._default_cleaning.cache_clear()
    try:
        pipeline = TokenizerPipeline([NltkWordTokenizer(clean_before_tokenize=False), ParagraphTokenizer()])
        assert loaded == []
        assert pipeline("a b")[0].content == "a b"
        assert loaded == [("space_keep",)]
        assert NltkWordTokenizer()("۴")[0].content == "4"
        assert loaded == [("space_keep",), ("digit_en", "punc_en")]
        assert NltkWordTokenizer()("۴")[0].content == "4"
        assert loaded == [("space_keep",), ("digit_en", "punc_en")]
    finally:
        base_tokenizer._default_cleaning.cache_clear()


def test_packaged_mapping_resources_are_sorted_validated_and_cached(tmp_path, monkeypatch):
    from piraye.tasks.normalizer.impl import mapping_loader

    data = tmp_path / "data"
    data.mkdir()
    (data / "z.json").write_text(json.dumps([definition("other", "a", "b")]))
    (data / "a.json").write_text(json.dumps([definition("rule", "a", "z")]))
    (data / "README.txt").write_text("Unrelated to mapping definitions")
    opened = []
    original_open = type(data).open

    def tracked_open(path, *args, **kwargs):
        opened.append(path.name)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(mapping_loader.resources, "files", lambda package: tmp_path)
    monkeypatch.setattr(type(data), "open", tracked_open)
    mapping_loader._packaged_rules.cache_clear()
    mapping_loader._compile_packaged.cache_clear()
    try:
        assert MappingDict.load_jsons(["rule", "other"])["a"].char == "z"
        assert MappingDict.load_jsons(["other", "rule"])["a"].char == "b"
        assert MappingDict.load_jsons(["rule", "other"])["a"].char == "z"
        assert opened == ["a.json", "z.json"]

        (data / "bad.json").write_text(json.dumps([definition("bad", "ab", "c")]))
        mapping_loader._packaged_rules.cache_clear()
        mapping_loader._compile_packaged.cache_clear()
        with pytest.raises(ValueError, match=r"bad\.json.*others.*single character"):
            MappingDict.load_jsons(["bad"])
    finally:
        mapping_loader._packaged_rules.cache_clear()
        mapping_loader._compile_packaged.cache_clear()


@pytest.mark.parametrize(
    ("records", "field"),
    [
        ({"map": {}}, "array"),
        ([{}], "map"),
        ([{"map": {"r": {"char": 1}}, "others": []}], "map.r.char"),
        ([{"map": {"r": {"char": "a"}}, "others": ["b"]}], "others"),
        ([definition("r", "a", "b", is_token="yes")], "is_token"),
        ([definition("r", "a", "b", space_priority=True)], "space_priority"),
    ],
)
def test_invalid_mapping_schema_names_the_problem(records, field):
    with pytest.raises(ValueError, match=field):
        MappingDict.get_mapping(["r"], records)


def test_read_json_accepts_a_caller_supplied_path(tmp_path):
    path = tmp_path / "mapping.json"
    records = [definition("letter", "a", "b")]
    path.write_text(json.dumps(records), encoding="utf-8")

    assert MappingDict.read_json(path) == records

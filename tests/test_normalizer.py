import pytest

from piraye import NormalizedText, NormalizerBuilder
from piraye.tasks.normalizer.mappings import MappingDict
from piraye.tasks.normalizer.normalizer_builder import Config
from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacyWordTokenizer


def test_not_changing_input():
    text = "این یک متن فارسی ، English می‌باشد. این متن نباید تغییر کند.سال ۱۴۰۰ (1400)"
    norm = NormalizerBuilder().build()
    assert norm.normalize(text) == (text, NormalizedText(text=text))


def test_number():
    text = "1.2"
    norm = NormalizerBuilder().digit_fa().build()
    normalized, result = norm.normalize(text)
    assert normalized == "۱.۲"
    assert result.text == normalized


def test_number_tokenize():
    text = "1,200 , "
    norm = NormalizerBuilder().punctuation_fa().tokenizing().build()
    assert "1,200 ، " == norm.normalize(text)[0]


def test_add_space_after_comma():
    text = "i,am"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    assert "i, am" == norm.normalize(text)[0]


def test_space():
    text = "Hello  ,Piraye(   NLP Tool   )  .  \n   \n"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    assert "Hello , Piraye (NLP Tool ) .\n" == norm.normalize(text)[0]


def test_shift():
    text = "0,3  5 \t\n.9.x.y.z"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    text2, result = norm.normalize(text)
    assert "0, 3 5\n. 9. x. y. z" == text2
    assert result.shifts == [(3, -1), (5, 1), (7, 2), (9, -1), (12, -1), (15, -1), (18, -1)]
    assert result.calc_original_position(3) == 2
    assert result.calc_original_position(13) == 13
    assert result.calc_original_position(15) == 14
    assert result.calc_original_position(19) == 17
    assert result.calc_original_positions([3, 13, 15, 19]) == [2, 13, 14, 17]
    assert result.punc_positions == [1, 7, 10, 13, 16]
    with pytest.raises(ValueError, match="^The position list is not sorted$"):
        result.calc_original_positions([13, 3, 15, 19])


@pytest.mark.parametrize("use_spacy", [False, True], ids=["nltk", "spacy"])
@pytest.mark.parametrize(
    ("text", "expected", "positions"),
    [
        ("«", '"', [0]),
        (" «««« تست ", ' """" تست ', [1, 2, 3, 4]),
        (" \" تست '' تست «««« تست ", " \" تست '' تست \"\"\"\" تست ", [1, 7, 8, 14, 15, 16, 17]),
    ],
)
def test_quotes(use_spacy, text, expected, positions):
    builder = NormalizerBuilder().digit_en().punctuation_en().alphabet_fa().remove_extra_spaces()
    normalizer = builder.tokenizing(tokenizer=SpacyWordTokenizer() if use_spacy else None).build()
    assert normalizer.normalize(text) == (expected, NormalizedText(text=expected, punc_positions=positions))


@pytest.mark.parametrize(
    ("configs", "text", "expected", "positions"),
    [
        (("alphabet_en", "punctuation_en"), "Hello, World!", "Hello, World!", [5, 12]),
        (("alphabet_fa", "punctuation_fa"), "سلام، این یک متن است.", "سلام، این یک متن است.", [4, 20]),
        (
            ("alphabet_en", "punctuation_en", "remove_extra_spaces"),
            "Hello, World! How are you? I'm fine; thanks.",
            "Hello, World! How are you? I'm fine; thanks.",
            [5, 12, 25, 28, 35, 43],
        ),
        (("alphabet_en",), "HelloWorld", "HelloWorld", []),
        (("punctuation_en",), "...!!!", "...!!!", [0, 1, 2, 3, 4, 5]),
        (
            ("alphabet_en", "alphabet_fa", "punctuation_en", "punctuation_fa"),
            "Hello, سلام! World؟",
            "Hello، سلام! World؟",
            [5, 11, 18],
        ),
        (
            ("alphabet_en", "punctuation_en", "space_normal", "remove_extra_spaces"),
            "Hello  ,  World  !",
            "Hello , World !",  # M3.1 fixes the retained spaces before punctuation.
            [6, 14],
        ),
        (
            ("alphabet_en", "punctuation_en", "remove_extra_spaces"),
            "Hello (World) [Test]",
            "Hello (World) [Test]",
            [6, 12, 14, 19],
        ),
        (("alphabet_fa", "punctuation_fa"), "این است؛ آن است.", "این است؛ آن است.", [7, 15]),
        (
            ("alphabet_en", "digit_en", "punctuation_en", "remove_extra_spaces"),
            "Price: $123.45, Total: $678.90",
            "Price: $123. 45, Total: $678. 90",
            [5, 7, 11, 15, 22, 24, 28],
        ),
        (
            ("alphabet_en", "punctuation_en", "remove_extra_spaces"),
            "First, second; third. Fourth! Fifth?",
            "First, second; third. Fourth! Fifth?",
            [5, 13, 20, 28, 35],
        ),
        (("alphabet_en", "punctuation_en"), "", "", []),
    ],
    ids=[
        "english", "persian", "multiple-marks", "no-marks", "marks-only", "mixed-languages",
        "whitespace", "brackets", "persian-semicolon", "decimals", "source-order", "empty",
    ],
)
def test_punc_positions(configs, text, expected, positions):
    builder = NormalizerBuilder()
    for config in configs:
        getattr(builder, config)()
    normalized, result = builder.build().normalize(text)

    assert isinstance(result, NormalizedText)
    assert normalized == result.text == expected
    assert result.punc_positions == positions


def test_builder_copies_configs():
    configs = [Config.DIGIT_FA]
    builder = NormalizerBuilder(configs)
    configs.clear()
    builder.diacritic_delete()

    assert configs == []
    assert builder.build().normalize("سَلَام 12")[0] == "سلام ۱۲"


def test_build_does_not_add_implicit_space_mapping_to_builder(monkeypatch):
    load_jsons = MappingDict.load_jsons
    requested_configs = []

    def record_configs(configs):
        requested_configs.append(tuple(configs))
        return load_jsons(configs)

    monkeypatch.setattr(MappingDict, "load_jsons", record_configs)
    builder = NormalizerBuilder([Config.DIGIT_FA, Config.ALPHABET_FA]).remove_extra_spaces()
    first = builder.build()
    assert builder.build().normalize("a\u00a0\u00a0b") == first.normalize("a\u00a0\u00a0b")

    builder.space_delete()
    builder.build()
    assert requested_configs == [
        ("digit_fa", "alphabet_fa", "space_keep"),
        ("digit_fa", "alphabet_fa", "space_keep"),
        ("digit_fa", "alphabet_fa", "space_delete"),
    ]
    assert first.normalize("a\u00a0\u00a0b")[0] == "a b"

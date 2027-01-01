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
    assert norm.normalize(text)[0] == "1,200 ، "


def test_add_space_after_comma():
    text = "i,am"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    assert norm.normalize(text)[0] == "i, am"


def test_space():
    text = "Hello  ,Piraye(   NLP Tool   )  .  \n   \n"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    assert norm.normalize(text)[0] == "Hello, Piraye (NLP Tool).\n"


def test_shift():
    text = "0,3  5 \t\n.9.x.y.z"
    norm = NormalizerBuilder().space_normal().remove_extra_spaces().alphabet_en().punctuation_en().build()
    text2, result = norm.normalize(text)
    assert text2 == "0, 3 5\n. 9. x. y. z"
    assert result.shifts == [(3, -1), (5, 1), (6, 2), (9, -1), (12, -1), (15, -1), (18, -1)]
    assert result.calc_original_position(6) == 8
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
        (" \" تست '' تست «««« تست ", ' " تست \'\' تست """" تست ', [1, 7, 8, 14, 15, 16, 17]),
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
            "Hello, سلام! World؟",
            [5, 11, 18],
        ),
        (
            ("alphabet_en", "punctuation_en", "space_normal", "remove_extra_spaces"),
            "Hello  ,  World  !",
            "Hello, World!",
            [5, 12],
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
        "english",
        "persian",
        "multiple-marks",
        "no-marks",
        "marks-only",
        "mixed-languages",
        "whitespace",
        "brackets",
        "persian-semicolon",
        "decimals",
        "source-order",
        "empty",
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


@pytest.mark.parametrize(
    ("language", "text", "expected", "positions", "source_positions"),
    [
        ("en", "Hello  ,World!", "Hello, World!", [5, 12], [7, 13]),
        ("en", "Hello ,World", "Hello, World", [5], [6]),
        ("en", "1,200", "1,200", [1], [1]),
        ("en", "1 , 2", "1, 2", [1], [2]),
        ("en", "( Tool )", "(Tool)", [0, 5], [0, 7]),
        ("fa", "سلام ،دنیا", "سلام، دنیا", [4], [5]),
        ("ar", "مرحبا ،بالعالم", "مرحبا، بالعالم", [5], [6]),
        ("ar", "كيف حالك ؟", "كيف حالك؟", [8], [9]),
        ("en", "a  \n ,b", "a\n, b", [2], [5]),
    ],
)
def test_token_aware_punctuation_spacing(language, text, expected, positions, source_positions):
    builder = NormalizerBuilder().space_normal().remove_extra_spaces().tokenizing()
    normalizer = getattr(builder, f"punctuation_{language}")().build()

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == expected
    assert result.punc_positions == positions
    assert result.calc_original_positions([*positions, len(expected)]) == [*source_positions, len(text)]


def test_retained_whitespace_keeps_its_source_index():
    normalizer = NormalizerBuilder().diacritic_delete().space_normal().remove_extra_spaces().build()
    text = "\u064ea\t \nb  c\u064e"

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == "a\nb c"
    assert result.calc_original_positions(list(range(6))) == [1, 4, 5, 6, 8, 10]


def test_explicit_space_deletion_before_and_after_punctuation():
    normalizer = NormalizerBuilder().punctuation_en().space_delete().remove_extra_spaces().tokenizing().build()

    result = normalizer.normalize("1 , 2")[1]

    assert result.text == "1,2"
    assert result.punc_positions == [1]
    assert result.calc_original_positions([0, 1, 2, 3]) == [0, 2, 4, 5]


def test_buffer_chunk_boundary_preserves_shifts_and_punctuation():
    prefix = "a" * 4095
    text = prefix + "  ,b"
    normalizer = NormalizerBuilder().punctuation_en().remove_extra_spaces().build()

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == prefix + ", b"
    assert result.punc_positions == [4095]
    assert result.calc_original_positions([4095, 4096, 4097, 4098]) == [4097, 4098, 4098, 4099]


@pytest.mark.parametrize(
    ("method", "text", "expected", "positions"),
    [
        ("zwnj_keep", "می\u200cشود", "می\u200cشود", [0, 1, 2, 3, 4, 5, 6]),
        ("zwnj_delete", "می\u200cشود", "میشود", [0, 1, 3, 4, 5, 6]),
        ("zwnj_to_space", "می\u200cشود", "می شود", [0, 1, 2, 3, 4, 5, 6]),
        ("zwnj_keep", "کتاب\u200cها", "کتاب\u200cها", [0, 1, 2, 3, 4, 5, 6, 7]),
        ("zwnj_delete", "کتاب\u200cها", "کتابها", [0, 1, 2, 3, 5, 6, 7]),
        ("zwnj_to_space", "کتاب\u200cها", "کتاب ها", [0, 1, 2, 3, 4, 5, 6, 7]),
    ],
)
def test_zwnj_policies_and_offsets(method, text, expected, positions):
    builder = getattr(NormalizerBuilder(), method)()
    normalized, result = builder.build().normalize(text)

    assert normalized == result.text == expected
    assert result.calc_original_positions(list(range(len(normalized) + 1))) == positions


def test_zwnj_keep_precedes_space_normal():
    normalizer = NormalizerBuilder().zwnj_keep().space_normal().remove_extra_spaces().build()

    normalized, result = normalizer.normalize("می\u200cشود  کتاب\u200cها")

    assert normalized == result.text == "می\u200cشود کتاب\u200cها"


@pytest.mark.parametrize(
    ("builder", "text", "expected", "positions"),
    [
        (
            NormalizerBuilder().zwnj_keep().remove_extra_spaces(),
            "می\u200c شود",
            "می\u200c شود",
            [0, 1, 2, 3, 4, 5, 6, 7],
        ),
        (
            NormalizerBuilder().zwnj_keep().space_normal().remove_extra_spaces(),
            "می\u200c  شود",
            "می\u200c شود",
            [0, 1, 2, 3, 5, 6, 7, 8],
        ),
        (
            NormalizerBuilder().zwnj_keep().remove_extra_spaces(),
            "می\u200c\u200cشود",
            "می\u200c\u200cشود",
            [0, 1, 2, 3, 4, 5, 6, 7],
        ),
        (
            NormalizerBuilder().zwnj_delete().space_normal().remove_extra_spaces(),
            "می \u200c شود",
            "می شود",
            [0, 1, 2, 5, 6, 7, 8],
        ),
    ],
    ids=["keep-adjacent-space", "keep-with-space-normal", "keep-duplicate-zwnj", "delete-between-spaces"],
)
def test_zwnj_policies_with_space_collapsing(builder, text, expected, positions):
    normalized, result = builder.build().normalize(text)

    assert normalized == result.text == expected
    assert result.calc_original_positions(list(range(len(normalized) + 1))) == positions


@pytest.mark.parametrize(
    ("builder", "text", "expected"),
    [
        (NormalizerBuilder().alphabet_fa().diacritic_delete().space_normal().remove_extra_spaces(), "", []),
        (NormalizerBuilder().diacritic_delete(), "\u064e\u064f", []),
        (
            NormalizerBuilder().alphabet_fa().space_normal().remove_extra_spaces(),
            "سلام  سلام",
            [(0, 4, "سلام"), (6, 10, "سلام")],
        ),
        (
            NormalizerBuilder().alphabet_fa().diacritic_delete().space_normal().remove_extra_spaces(),
            "سَلَامٌ عَلَيْكُمْ",
            [(0, 7, "سلام"), (8, 18, "علیکم")],
        ),
        (
            NormalizerBuilder().alphabet_en().punctuation_en().space_normal().remove_extra_spaces(),
            "Hello,World!",
            [(0, 5, "Hello"), (5, 6, ","), (6, 11, "World"), (11, 12, "!")],
        ),
        (
            NormalizerBuilder().alphabet_en().punctuation_en().space_normal().remove_extra_spaces(),
            "Hello  ,World!",
            [(0, 7, "Hello"), (7, 8, ","), (8, 13, "World"), (13, 14, "!")],
        ),
    ],
    ids=["empty", "all-deleted", "repeated-words", "diacritics", "inserted-space", "collapsed-and-inserted"],
)
def test_character_normalizer_span_normalize(builder, text, expected):
    assert builder.build().span_normalize(text) == expected

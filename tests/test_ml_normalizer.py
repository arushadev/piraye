from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from lingua import Language

from piraye import NormalizedText, NormalizerBuilder, Tokenizer
from piraye.tasks.normalizer.char_config import CharConfig
from piraye.tasks.normalizer.impl import multi_lingual_normalizer as multilingual
from piraye.tasks.normalizer.impl.multi_lingual_normalizer import MultiLingualNormalizer, TokenizationLevel
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
from piraye.tasks.normalizer.mappings import MappingDict
from piraye.tasks.tokenizer.token import Token

fa_normalizer = (
    NormalizerBuilder()
    .alphabet_fa()
    .alphabet_en()
    .digit_fa()
    .punctuation_fa()
    .diacritic_delete()
    .space_normal()
    .tokenizing()
    .remove_extra_spaces()
    .build()
)
ar_normalizer = (
    NormalizerBuilder()
    .alphabet_ar()
    .alphabet_en()
    .digit_ar()
    .punctuation_ar()
    .diacritic_delete()
    .space_normal()
    .tokenizing()
    .remove_extra_spaces()
    .build()
)


def test_multi_lingual_normalization():
    text = "در این آیه کمی تفکر کنید.\nالَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید.\nالذین یقیمون الصلاة ویؤتون الزکاة"
    norm = (
        MultiLingualNormalizerBuilder()
        .set_normalizer("fa", fa_normalizer)
        .set_normalizer("ar", ar_normalizer)
        .main_normalizer_lang("fa")
        .build()
    )
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید: الذین یقیمون الصلات ویوتون الزکات"
    norm = (
        MultiLingualNormalizerBuilder()
        .set_normalizer("fa", fa_normalizer)
        .set_normalizer("ar", ar_normalizer)
        .main_normalizer_lang("fa")
        .sentence_level()
        .build()
    )
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید: الذین یقیمون الصلاة ویؤتون الزکاة"
    norm = (
        MultiLingualNormalizerBuilder()
        .set_normalizer("fa", fa_normalizer)
        .set_normalizer("ar", ar_normalizer)
        .main_normalizer_lang("fa")
        .word_level()
        .build()
    )
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این 1 آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این ۱ آیه کمی تفکر کنید: الذین یقیمون الصلاة ویؤتون الزکاة"
    norm = (
        MultiLingualNormalizerBuilder()
        .set_normalizer("fa", fa_normalizer)
        .set_normalizer("ar", ar_normalizer)
        .main_normalizer_lang("fa")
        .word_level()
        .build()
    )
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target


def test_default_builder_normalizes_mixed_text():
    normalizer = MultiLingualNormalizerBuilder().build()

    normalized, result = normalizer.normalize("سلام Hello مرحبا")

    assert normalized == result.text == "سلام Hello مرحبا"


class RecordingTokenizer(Tokenizer):
    def __init__(self, positions):
        self.positions = positions
        self.calls = []

    def tokenize(self, text):
        self.calls.append(text)
        return [Token(text[start:end], "recorded", (start, end), []) for start, end in self.positions]

    def __bool__(self):
        return False


@pytest.fixture
def install_detector(monkeypatch):
    def install(*, tokens=(), segments=()):
        calls = []
        token_languages = dict(tokens)

        def detect_language_of(text):
            calls.append(("token", text))
            return token_languages[text]

        def detect_multiple_languages_of(text):
            calls.append(("mixed", text))
            return [SimpleNamespace(start_index=start, end_index=end, language=language) for start, end, language in segments]

        detector = SimpleNamespace(
            detect_language_of=detect_language_of,
            detect_multiple_languages_of=detect_multiple_languages_of,
        )
        monkeypatch.setattr(
            multilingual,
            "_detector_for",
            lambda languages: detector,
        )
        return calls

    return install


def test_detector_reuse_is_safe_for_concurrent_normalizers():
    languages = (Language.PERSIAN, Language.ARABIC, Language.ENGLISH)
    assert multilingual._detector_for(languages) is multilingual._detector_for(languages)
    assert multilingual._detector_for(languages) is not multilingual._detector_for(languages[::-1])
    texts = ["Hello! سلام دنیا! مرحبًا بالعالم.", "This is English.", "كيف حالك؟", " "]
    word = MultiLingualNormalizerBuilder().word_level().build()
    mixed = MultiLingualNormalizerBuilder().lingua_mode().build()
    jobs = [(normalizer, text) for text in texts for normalizer in (word, mixed)]

    def normalize(job):
        normalizer, text = job
        return normalizer.normalize(text)

    expected = [normalize(job) for job in jobs]
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(normalize, jobs * 5)) == expected * 5


@pytest.mark.parametrize("mode", ["word_level", "sentence_level", "lingua_mode"])
def test_build_with_default_normalizers_in_all_modes(mode):
    builder = MultiLingualNormalizerBuilder()
    normalizer = getattr(builder, mode)().build()
    text, result = normalizer.normalize("سَلَام. Hello. مَرْحَبًا.")

    assert text == result.text == "سلام. Hello. مرحبا."


@pytest.mark.parametrize("configs", [None, {}], ids=["none", "empty"])
@pytest.mark.parametrize("factory", [MultiLingualNormalizerBuilder, MultiLingualNormalizer])
def test_explicit_empty_configs_match_omitted_configs(configs, factory, install_detector):
    install_detector(
        segments=[
            (0, 1, Language.PERSIAN),
            (2, 3, Language.ARABIC),
            (4, 5, Language.ENGLISH),
        ]
    )

    def build(**kwargs):
        if factory is MultiLingualNormalizerBuilder:
            return factory(**kwargs).lingua_mode().build()
        return factory(tokenization_level=TokenizationLevel.LINGUA_MIXED_MODE, **kwargs)

    omitted = build().normalize("1 2 ٣")
    assert build(configs=configs).normalize("1 2 ٣") == omitted == ("۱ ٢ 3", NormalizedText(text="۱ ٢ 3"))
    if configs is not None:
        assert configs == {}


@pytest.mark.parametrize("languages", [("fa",), ("fa", "ar")], ids=["persian", "persian-and-arabic"])
def test_partial_overrides_keep_english_default(languages, install_detector):
    install_detector(tokens=[("Year ۱۲.", Language.ENGLISH)])
    configs = {lang: NormalizerBuilder().digit_fa().build() for lang in languages}

    normalizer = MultiLingualNormalizerBuilder(configs).build()

    assert normalizer.normalize("Year ۱۲.") == ("Year 12.", NormalizedText(text="Year 12.", punc_positions=[7]))
    assert tuple(configs) == languages


def test_configurations_are_isolated(install_detector):
    install_detector(tokens=[("1", Language.PERSIAN)])
    persian_digits = NormalizerBuilder().digit_fa().build()
    arabic_digits = NormalizerBuilder().digit_ar().build()
    english_digits = NormalizerBuilder().digit_en().build()
    configs = {"fa": persian_digits}
    builder = MultiLingualNormalizerBuilder(configs)
    direct = MultiLingualNormalizer(configs)
    configs["fa"] = arabic_digits

    first = builder.build()
    assert first.normalize("1")[0] == builder.build().normalize("1")[0] == "۱"
    builder.set_normalizer("fa", english_digits)
    assert builder.build().normalize("1")[0] == "1"
    assert configs == {"fa": arabic_digits}
    assert first.normalize("1")[0] == direct.normalize("1")[0] == "۱"


def test_unknown_main_language_is_rejected_on_build():
    builder = MultiLingualNormalizerBuilder().main_normalizer_lang("de")

    with pytest.raises(ValueError, match="Unknown main normalizer language: 'de'"):
        builder.build()
    with pytest.raises(ValueError, match="Unknown main normalizer language: 'de'"):
        MultiLingualNormalizer(main_normalizer_lang="de")


@pytest.mark.parametrize(
    ("level", "builder_mode"),
    [(TokenizationLevel.WORD_LEVEL, "word_level"), (TokenizationLevel.SENTENCE_LEVEL, "sentence_level")],
)
def test_custom_tokenizer_and_token_routing(level, builder_mode, install_detector, monkeypatch):
    def unexpected_tokenizer():
        pytest.fail("A default routing tokenizer was constructed despite the custom tokenizer")

    monkeypatch.setattr(multilingual, "NltkWordTokenizer", unexpected_tokenizer)
    monkeypatch.setattr(multilingual, "NltkSentenceTokenizer", unexpected_tokenizer)
    calls = install_detector(
        tokens=[
            ("1", Language.PERSIAN),
            ("2", Language.ENGLISH),
            ("3", Language.GERMAN),
            ("4", None),
        ]
    )
    text = "1 2 3 4"
    tokenizer = RecordingTokenizer([(0, 1), (2, 3), (4, 5), (6, 7)])
    builder = MultiLingualNormalizerBuilder().main_normalizer_lang("ar").set_tokenizer(tokenizer)
    normalizer = getattr(builder, builder_mode)().build()
    expected = "۱ 2 ٣ ٤"
    assert normalizer.normalize(text) == (expected, NormalizedText(text=expected))
    assert tokenizer.calls == [text]
    assert calls == [("token", value) for value in "1234"]

    direct = MultiLingualNormalizer(main_normalizer_lang="ar", tokenization_level=level, tokenizer=tokenizer)
    assert direct.normalize(text) == (expected, NormalizedText(text=expected))
    assert tokenizer.calls == [text, text]


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (TokenizationLevel.WORD_LEVEL, "word"),
        (TokenizationLevel.SENTENCE_LEVEL, "sentence"),
        (TokenizationLevel.LINGUA_MIXED_MODE, None),
    ],
)
def test_selects_only_required_default_routing_tokenizer(level, expected, install_detector, monkeypatch):
    constructed = []

    def construct(mode):
        constructed.append(mode)
        return RecordingTokenizer([(0, 1)])

    monkeypatch.setattr(multilingual, "NltkWordTokenizer", lambda: construct("word"))
    monkeypatch.setattr(multilingual, "NltkSentenceTokenizer", lambda: construct("sentence"))
    install_detector(tokens=[("1", Language.ENGLISH)], segments=[(0, 1, Language.ENGLISH)])

    assert MultiLingualNormalizer(tokenization_level=level).normalize("1")[0] == "1"
    assert constructed == ([expected] if expected else [])


def test_mixed_mode_routes_lingua_segments_and_falls_back_for_gaps(install_detector):
    calls = install_detector(
        segments=[
            (2, 3, Language.PERSIAN),
            (4, 5, Language.GERMAN),
            (6, 7, None),
            (8, 9, Language.ENGLISH),
        ]
    )
    normalizer = MultiLingualNormalizerBuilder().main_normalizer_lang("ar").lingua_mode().build()

    normalized, result = normalizer.normalize("0 1 2 3 4 5")

    assert normalized == result.text == "٠ ۱ ٢ ٣ 4 ٥"
    assert calls == [("mixed", "0 1 2 3 4 5")]


def test_mixed_mode_rejects_custom_tokenizer():
    tokenizer = RecordingTokenizer([(0, 1)])
    builder = MultiLingualNormalizerBuilder().lingua_mode().set_tokenizer(tokenizer)
    message = "Lingua mixed mode uses Lingua segment boundaries and does not accept a custom tokenizer"

    with pytest.raises(ValueError, match=f"^{message}$"):
        builder.build()
    with pytest.raises(ValueError, match=f"^{message}$"):
        MultiLingualNormalizer(tokenization_level=TokenizationLevel.LINGUA_MIXED_MODE, tokenizer=tokenizer)


@pytest.mark.parametrize("mode", ["word_level", "sentence_level"])
def test_token_mode_normalizes_source_slice_not_transformed_token_content(mode, install_detector):
    class TransformingTokenizer(RecordingTokenizer):
        def tokenize(self, text):
            self.calls.append(text)
            return [Token("replaced", "transformed", (0, len(text)), [])]

    tokenizer = TransformingTokenizer([])
    builder = MultiLingualNormalizerBuilder().set_tokenizer(tokenizer)
    calls = install_detector(tokens=[("۱۲", Language.ENGLISH), ("replaced", Language.ENGLISH)])

    assert getattr(builder, mode)().build().normalize("۱۲") == ("12", NormalizedText(text="12"))
    assert tokenizer.calls == ["۱۲"]
    assert calls == [("token", "۱۲")]


@pytest.fixture(params=["word_level", "sentence_level", "lingua_mode"])
def segmented_normalizer(request, install_detector):
    def build(text, spans, configs=None):
        tokens = [(text[start:end], language) for start, end, language in spans]
        install_detector(tokens=tokens, segments=spans)
        builder = getattr(MultiLingualNormalizerBuilder(configs), request.param)()
        if request.param != "lingua_mode":
            builder.set_tokenizer(RecordingTokenizer([(start, end) for start, end, _ in spans]))
        return builder.build()

    return build


def test_segment_metadata_tracks_mixed_scripts_and_insertions(segmented_normalizer):
    text = "سَلام  ,world!\u064e"
    normalizer = segmented_normalizer(text, [(0, 5, Language.PERSIAN), (7, 13, Language.ENGLISH)])

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == "سلام, world!"
    assert result.punc_positions == [4, 11]
    positions = list(range(len(normalized) + 1))
    expected = [0, 2, 3, 4, 7, 8, 8, 9, 10, 11, 12, 13, 15]
    assert result.calc_original_positions(positions) == expected
    assert [result.calc_original_position(pos) for pos in positions] == expected


@pytest.mark.parametrize(
    ("text", "expected", "offsets"),
    [
        ("", "", [0]),
        ("\u064e", "", [1]),
        ("\u064e\u064e", "", [2]),
        ("a  b", "a b", [0, 1, 3, 4]),
        ("hello  world", "hello world", [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12]),
        ("a ,b", "a, b", [0, 2, 3, 3, 4]),
    ],
)
def test_result_consistency_in_both_normalizers(segmented_normalizer, text, expected, offsets):
    config = NormalizerBuilder().diacritic_delete().punctuation_en().space_normal().remove_extra_spaces().build()
    split = 6 if text.startswith("hello") else 2
    spans = [(0, split, Language.ENGLISH), (split, len(text), Language.ENGLISH)] if len(text) > split else []
    multilang = segmented_normalizer(text, spans, configs={"fa": config, "en": config})

    for normalizer in (config, multilang):
        normalized, result = normalizer.normalize(text)
        assert normalized == result.text == expected
        assert all(0 <= pos < len(normalized) for pos in result.punc_positions)
        positions = list(range(len(normalized) + 1))
        assert result.calc_original_positions(positions) == offsets
        assert [result.calc_original_position(pos) for pos in positions] == offsets
        assert offsets[-1] == len(text)


def test_multilingual_preserves_boundary_spaces_when_collapse_disabled(segmented_normalizer):
    text = "hello  world"
    config = NormalizerBuilder().build()
    normalizer = segmented_normalizer(
        text,
        [(0, 6, Language.ENGLISH), (6, len(text), Language.ENGLISH)],
        configs={"en": config},
    )

    assert normalizer.normalize(text) == (text, NormalizedText(text=text))


def test_custom_segment_metadata_is_rebased_between_built_in_gaps(segmented_normalizer):
    def punctuation_only(text):
        assert text == "x!\u064e"
        return "!", NormalizedText("!", [(0, 1), (1, 1)], [0])

    def delete(text):
        assert text == "z"
        return "", NormalizedText("", [(0, 1)])

    text = "A x!\u064ez؟b"
    normalizer = segmented_normalizer(
        text,
        [(2, 5, Language.ENGLISH), (5, 6, Language.ARABIC)],
        configs={"en": SimpleNamespace(normalize=punctuation_only), "ar": SimpleNamespace(normalize=delete)},
    )

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == "A !؟ b"
    assert result.punc_positions == [2, 3]
    assert result.calc_original_positions(list(range(7))) == [0, 1, 3, 6, 7, 7, 8]


def test_pending_space_survives_an_empty_custom_segment(segmented_normalizer):
    text = "a x b"
    config = NormalizerBuilder().remove_extra_spaces().build()
    delete = SimpleNamespace(normalize=lambda text: ("", NormalizedText("", [(0, len(text))])))
    normalizer = segmented_normalizer(
        text,
        [(0, 2, Language.ENGLISH), (2, 3, Language.ARABIC), (3, 5, Language.ENGLISH)],
        configs={"en": config, "ar": delete},
    )

    normalized, result = normalizer.normalize(text)

    assert normalized == result.text == "a b"
    assert result.calc_original_positions([0, 1, 2, 3]) == [0, 1, 4, 5]


def test_overlapping_segments_emit_each_source_character_once(segmented_normalizer):
    text = "ab cd"
    normalizer = segmented_normalizer(text, [(0, 3, Language.ENGLISH), (1, 5, Language.ENGLISH)])

    assert normalizer.normalize(text) == (text, NormalizedText(text))


def test_deleted_punctuation_has_no_output_position(segmented_normalizer, monkeypatch):
    load_jsons = MappingDict.load_jsons

    def mapping_with_deleted_punctuation(configs):
        return {**load_jsons(configs), "!": CharConfig("", is_punctuation=True)}

    monkeypatch.setattr(MappingDict, "load_jsons", mapping_with_deleted_punctuation)
    config = NormalizerBuilder().space_normal().remove_extra_spaces().build()
    text = "a! b"
    multilang = segmented_normalizer(
        text,
        [(0, 2, Language.ENGLISH), (2, 4, Language.ENGLISH)],
        configs={"en": config},
    )

    for normalizer in (config, multilang):
        normalized, result = normalizer.normalize(text)
        assert normalized == result.text == "a b"
        assert result.punc_positions == []
        assert result.calc_original_positions([0, 1, 2, 3]) == [0, 2, 3, 4]
        assert [result.calc_original_position(index) for index in range(4)] == [0, 2, 3, 4]


@pytest.mark.parametrize("mode", ["word_level", "sentence_level", "lingua_mode"])
def test_multilingual_span_normalize_uses_original_coordinates(mode, install_detector):
    text = "سَلَام  ,World!\u064e"
    install_detector(
        tokens=[
            ("سَلَام", Language.PERSIAN),
            (",", Language.ENGLISH),
            ("World", Language.ENGLISH),
            ("!", Language.ENGLISH),
            ("!\u064e", Language.ENGLISH),
            ("\u064e", Language.PERSIAN),
            (text, Language.PERSIAN),
        ],
        segments=[(0, 6, Language.PERSIAN), (8, 15, Language.ENGLISH)],
    )
    builder = getattr(MultiLingualNormalizerBuilder(), mode)()
    normalizer = builder.build()

    assert normalizer.span_normalize("") == []
    if mode == "sentence_level":
        assert normalizer.span_normalize(text) == [(0, 16, "سلام، World!")]
    elif mode == "word_level":
        assert normalizer.span_normalize(text) == [
            (0, 8, "سلام"),
            (8, 9, ","),
            (9, 14, "World"),
            (14, 16, "!"),
        ]
    else:
        assert normalizer.span_normalize(text) == [
            (0, 8, "سلام"),
            (8, 9, ","),
            (9, 14, "World"),
            (14, 16, "!"),
        ]


def test_multilingual_span_normalize_uses_custom_tokenizer(install_detector):
    from piraye.tasks.tokenizer.impl.regex_tokenizer import RegexTokenizer

    text = "سَلَام  ,World!\u064e"
    install_detector(tokens=[("سَلَام", Language.PERSIAN), (",World!\u064e", Language.ENGLISH)])
    normalizer = MultiLingualNormalizerBuilder().word_level().set_tokenizer(RegexTokenizer(r"\S+")).build()

    assert normalizer.span_normalize(text) == [
        (0, 9, "سلام,"),
        (9, 16, "World!"),
    ]

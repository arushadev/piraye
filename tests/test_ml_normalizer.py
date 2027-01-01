from types import SimpleNamespace

import pytest
from lingua import Language

from piraye import NormalizedText, NormalizerBuilder, Tokenizer
from piraye.tasks.normalizer.impl import multi_lingual_normalizer as multilingual
from piraye.tasks.normalizer.impl.multi_lingual_normalizer import MultiLingualNormalizer, TokenizationLevel
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
from piraye.tasks.tokenizer.token import Token

fa_normalizer = NormalizerBuilder().alphabet_fa().alphabet_en().digit_fa().punctuation_fa() \
    .diacritic_delete().space_normal().tokenizing().remove_extra_spaces().build()
ar_normalizer = NormalizerBuilder().alphabet_ar().alphabet_en().digit_ar().punctuation_ar() \
    .diacritic_delete().space_normal().tokenizing().remove_extra_spaces().build()


def test_multi_lingual_normalization():
    text = "در این آیه کمی تفکر کنید.\nالَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید.\nالذین یقیمون الصلاة ویؤتون الزکاة"
    norm = MultiLingualNormalizerBuilder().set_normalizer('fa', fa_normalizer) \
        .set_normalizer('ar', ar_normalizer).main_normalizer_lang('fa').build()
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید: الذین یقیمون الصلات ویوتون الزکات"
    norm = MultiLingualNormalizerBuilder().set_normalizer('fa', fa_normalizer) \
        .set_normalizer('ar', ar_normalizer).main_normalizer_lang('fa') \
        .sentence_level().build()
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این آیه کمی تفکر کنید: الذین یقیمون الصلاة ویؤتون الزکاة"
    norm = MultiLingualNormalizerBuilder().set_normalizer('fa', fa_normalizer) \
        .set_normalizer('ar', ar_normalizer).main_normalizer_lang('fa') \
        .word_level().build()
    normalized, result = norm.normalize(text)
    assert normalized == result.text == target

    text = "در این 1 آیه کمی تفکر کنید: الَّذِينَ يُقِيمُونَ الصَّلاةَ وَيُؤْتُونَ الزَّكَاةَ"
    target = "در این ۱ آیه کمی تفکر کنید: الذین یقیمون الصلاة ویؤتون الزکاة"
    norm = MultiLingualNormalizerBuilder().set_normalizer('fa', fa_normalizer) \
        .set_normalizer('ar', ar_normalizer).main_normalizer_lang('fa').word_level().build()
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
            return [
                SimpleNamespace(start_index=start, end_index=end, language=language)
                for start, end, language in segments
            ]

        detector = SimpleNamespace(
            detect_language_of=detect_language_of,
            detect_multiple_languages_of=detect_multiple_languages_of,
        )
        monkeypatch.setattr(
            multilingual, "LanguageDetectorBuilder",
            SimpleNamespace(from_languages=lambda *languages: SimpleNamespace(build=lambda: detector)),
        )
        return calls

    return install


@pytest.mark.parametrize("mode", ["word_level", "sentence_level", "lingua_mode"])
def test_build_with_default_normalizers_in_all_modes(mode):
    builder = MultiLingualNormalizerBuilder()
    normalizer = getattr(builder, mode)().build()
    text, result = normalizer.normalize("سَلَام. Hello. مَرْحَبًا.")

    assert text == result.text == "سلام. Hello. مرحبا."


@pytest.mark.parametrize("configs", [None, {}], ids=["none", "empty"])
@pytest.mark.parametrize("factory", [MultiLingualNormalizerBuilder, MultiLingualNormalizer])
def test_explicit_empty_configs_match_omitted_configs(configs, factory, install_detector):
    install_detector(segments=[
        (0, 1, Language.PERSIAN),
        (2, 3, Language.ARABIC),
        (4, 5, Language.ENGLISH),
    ])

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

    assert normalizer.normalize("Year ۱۲.") == ("Year 12.", NormalizedText(text="Year 12."))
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
    calls = install_detector(tokens=[
        ("1", Language.PERSIAN), ("2", Language.ENGLISH), ("3", Language.GERMAN), ("4", None),
    ])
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
    calls = install_detector(segments=[
        (2, 3, Language.PERSIAN),
        (4, 5, Language.GERMAN),
        (6, 7, None),
        (8, 9, Language.ENGLISH),
    ])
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

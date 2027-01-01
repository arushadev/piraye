import pytest

from piraye import NormalizerBuilder
from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder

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


@pytest.mark.xfail(reason="M1.2 supplies the missing default normalizers", strict=True, raises=KeyError)
def test_default_builder_normalizes_mixed_text():
    normalizer = MultiLingualNormalizerBuilder().build()

    normalized, result = normalizer.normalize("سلام Hello مرحبا")

    assert normalized == result.text == "سلام Hello مرحبا"

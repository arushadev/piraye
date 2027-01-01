"""Check the installed distribution from outside the checkout."""

from importlib.metadata import distribution
from pathlib import Path


MAPPING_FILES = {
    "alphabets/ar.json",
    "alphabets/en.json",
    "alphabets/fa.json",
    "digits/digits.json",
    "others/deletions.json",
    "others/diacritics.json",
    "others/spaces.json",
    "puncs/puncs.json",
}


def run_smoke_test():
    import piraye
    from piraye import NormalizerBuilder
    from piraye.tasks.normalizer.mappings import MappingDict

    installed = distribution("piraye")
    package = Path(piraye.__file__).resolve()
    assert package == Path(installed.locate_file("piraye/__init__.py")).resolve()
    assert not package.is_relative_to(Path(__file__).resolve().parents[1])
    assert not any(path.parts[0] in {"src", "tests"} for path in installed.files)

    data_dir = package.parent / "tasks" / "normalizer" / "data"
    assert {path.relative_to(data_dir).as_posix() for path in data_dir.rglob("*.json")} == MAPPING_FILES
    for relative_path in MAPPING_FILES:
        assert MappingDict.read_json(data_dir / relative_path), relative_path

    normalizer = (
        NormalizerBuilder()
        .alphabet_en()
        .punctuation_en()
        .space_normal()
        .remove_extra_spaces()
        .build()
    )
    normalized, result = normalizer.normalize("Hello  ,World!")

    assert normalized == result.text == "Hello, World!"
    assert result.punc_positions == [5, 12]
    assert result.calc_original_positions([5, 12, len(normalized)]) == [7, 13, 14]
    assert [result.calc_original_position(pos) for pos in (5, 12, len(normalized))] == [7, 13, 14]
    print(f"Smoke test passed for {package}")


if __name__ == "__main__":
    run_smoke_test()

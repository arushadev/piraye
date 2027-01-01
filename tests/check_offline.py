"""Run core or full offline checks in a fresh interpreter."""

import argparse
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory


def check_offline(data_dir: Path, *, full: bool) -> None:
    from importlib import import_module
    from importlib.util import find_spec

    import nltk

    for dependency in ("spacy", "lingua"):
        assert (find_spec(dependency) is not None) == full
    nltk.data.path[:] = [str(data_dir)]
    failures = []
    constructions = []
    watching_import = True

    def unexpected_nltk_data(*args, **kwargs):
        failures.append(args)
        raise AssertionError(f"Unexpected NLTK data request: {args!r}")

    def offline(event, args):
        if event.startswith(("socket.connect", "socket.getaddrinfo", "socket.gethostby")):
            failures.append(event)
            raise AssertionError(f"Unexpected network access: {event}")

    def track_import(event, args):
        if watching_import and event == "open" and isinstance(args[0], (str, bytes)):
            path = os.fsdecode(args[0])
            if f"normalizer{os.sep}data{os.sep}" in path and path.endswith(".json"):
                failures.append(path)
                raise AssertionError(f"Mapping read during import: {path}")

    def track_pipelines(frame, event, arg):
        if event == "call" and frame.f_code.co_qualname == "TokenizerPipeline.__init__":
            constructions.append(frame.f_code.co_qualname)

    nltk.data.find = nltk.download = unexpected_nltk_data
    sys.addaudithook(offline)
    sys.addaudithook(track_import)
    sys.setprofile(track_pipelines)
    with redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()) as stderr:
        import piraye
        import piraye.tasks.tokenizer as tokenizers
    assert stdout.getvalue() == stderr.getvalue() == ""
    watching_import = False

    assert not failures
    assert not constructions
    assert "spacy" not in sys.modules
    assert "lingua" not in sys.modules

    names = (
        "paragraph_tokenizer_pipeline",
        "sentence_tokenizer_pipeline",
        "word_tokenizer_pipeline",
    )
    assert all(name in tokenizers.__all__ and name in dir(tokenizers) for name in names)
    assert all(name not in vars(tokenizers) for name in names)
    assert not hasattr(tokenizers, "missing_pipeline")
    for index, name in enumerate(names, start=1):
        pipeline = getattr(tokenizers, name)
        assert isinstance(pipeline, tokenizers.TokenizerPipeline)
        assert getattr(tokenizers, name) is pipeline
        assert len(constructions) == index

    from piraye.tasks.tokenizer import (
        paragraph_tokenizer_pipeline,
        sentence_tokenizer_pipeline,
        word_tokenizer_pipeline,
    )

    assert paragraph_tokenizer_pipeline is tokenizers.paragraph_tokenizer_pipeline
    assert sentence_tokenizer_pipeline is tokenizers.sentence_tokenizer_pipeline
    assert word_tokenizer_pipeline is tokenizers.word_tokenizer_pipeline
    assert len(constructions) == len(names)
    sys.setprofile(None)

    text = "One. Two."
    assert [(t.content, t.position) for t in piraye.NltkWordTokenizer()(text)] == [
        ("One.", (0, 4)),
        ("Two", (5, 8)),
        (".", (8, 9)),
    ]
    assert [(t.content, t.position) for t in piraye.NltkSentenceTokenizer()(text)] == [
        ("One.", (0, 4)),
        ("Two.", (5, 9)),
    ]
    assert "spacy" not in sys.modules
    assert "lingua" not in sys.modules

    if full:
        from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacyWordTokenizer

        assert SpacyWordTokenizer and "spacy" in sys.modules and "lingua" not in sys.modules
        from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder

        assert MultiLingualNormalizerBuilder and "lingua" in sys.modules
    else:
        for dependency, module in (
            ("spacy", "piraye.tasks.tokenizer.impl.spacy_tokenizer"),
            ("lingua", "piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder"),
        ):
            try:
                import_module(module)
            except ModuleNotFoundError as exc:
                assert exc.name == dependency
                assert "pip install 'piraye[full]'" in str(exc), str(exc)
            else:
                raise AssertionError(f"Imported {module} without {dependency}")

        normalizer = piraye.NormalizerBuilder().digit_fa().build()
        assert normalizer.normalize("123")[0] == "۱۲۳"

    assert not failures
    assert not list(data_dir.iterdir())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("core", "full"))
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        check_offline(Path(directory), full=args.profile == "full")

import subprocess
import sys
from textwrap import dedent


def test_import_and_tokenization_offline(tmp_path):
    result = subprocess.run(
        [
            sys.executable, "-c", dedent("""
                from importlib.util import find_spec
                import os
                import sys

                import nltk

                assert find_spec("spacy") is not None
                assert find_spec("lingua") is not None
                nltk.data.path[:] = [sys.argv[1]]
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
                import piraye
                import piraye.tasks.tokenizer as tokenizers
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
                    ("One.", (0, 4)), ("Two", (5, 8)), (".", (8, 9)),
                ]
                assert [(t.content, t.position) for t in piraye.NltkSentenceTokenizer()(text)] == [
                    ("One.", (0, 4)), ("Two.", (5, 9)),
                ]
                assert "spacy" not in sys.modules
                assert "lingua" not in sys.modules

                from piraye.tasks.tokenizer.impl.spacy_tokenizer import SpacyWordTokenizer
                assert SpacyWordTokenizer and "spacy" in sys.modules and "lingua" not in sys.modules
                from piraye.tasks.normalizer.impl.multi_lingual_normalizer_builder import MultiLingualNormalizerBuilder
                assert MultiLingualNormalizerBuilder and "lingua" in sys.modules

                assert not failures
            """), str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == result.stderr == ""
    assert not list(tmp_path.iterdir())

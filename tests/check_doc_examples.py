"""Execute standalone Python examples against an installed Piraye distribution."""

import argparse
from pathlib import Path
import re

import piraye


DOCS = ("README.md", "normalizing_examples.md", "tokenizing_examples.md")
EXAMPLE = re.compile(r"(?m)^(?:(<!-- requires-full -->)\n)?```python[^\S\n]*\n(.*?)^```[^\S\n]*$", re.S)


def run_examples(profile: str) -> int:
    repository = Path(__file__).resolve().parents[1]
    assert not Path(piraye.__file__).resolve().is_relative_to(repository)
    count = 0
    for name in DOCS:
        path = repository / name
        source = path.read_text(encoding="utf-8")
        examples = list(EXAMPLE.finditer(source))
        assert examples, f"No executable examples in {name}"
        for match in examples:
            full_only, example = match.groups()
            if full_only and profile == "core":
                continue
            prefix = "\n" * source[: match.start(2)].count("\n")
            exec(compile(prefix + example, str(path), "exec"), {"__name__": "__main__"})
            count += 1
    print(f"Passed {count} documentation examples using the {profile} installation.")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("core", "full"))
    run_examples(parser.parse_args().profile)

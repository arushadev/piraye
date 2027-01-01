"""Read and compile validated character mappings from package resources."""

import json
from collections.abc import Iterable, Iterator, Mapping
from functools import cache, lru_cache
from importlib import resources
from importlib.resources.abc import Traversable
from threading import Lock
from types import MappingProxyType

from ..char_config import CharConfig

_PACKAGED_RULES_LOCK = Lock()
_BOOLEAN_FIELDS = ("space_before", "space_after", "is_token", "is_punctuation")


def _json_resources(directory: Traversable, label: str) -> Iterator[tuple[str, Traversable]]:
    for item in sorted(directory.iterdir(), key=lambda child: child.name):
        name = f"{label}/{item.name}"
        if item.is_dir():
            yield from _json_resources(item, name)
        elif item.is_file() and item.name.endswith(".json"):
            yield name, item


def _rules_from_documents(documents: Iterable[tuple[str, object]]) -> dict[str, Mapping[str, CharConfig]]:
    explicit: dict[str, dict[str, CharConfig]] = {}
    aliases: dict[str, dict[str, tuple[CharConfig, str]]] = {}
    alias_conflicts: list[tuple[str, str, str, str]] = []

    for label, records in documents:
        if not isinstance(records, list):
            raise ValueError(f"{label}: expected an array of mapping definitions")
        for index, record in enumerate(records, start=1):
            location = f"{label}: entry {index}"
            if not isinstance(record, dict) or not isinstance(record.get("map"), dict) or not record["map"]:
                raise ValueError(f"{location}: map must be a nonempty object")
            others = record.get("others")
            if not isinstance(others, list):
                raise ValueError(f"{location}: others must be an array")
            if any(
                not isinstance(alias, dict) or not isinstance(alias.get("char"), str) or len(alias["char"]) != 1
                for alias in others
            ):
                raise ValueError(f"{location}: each others.char must be a single character")

            clean = record.get("clean")
            if clean is not None:
                if not isinstance(clean, dict):
                    raise ValueError(f"{location}: clean must be an object")
                for field in _BOOLEAN_FIELDS:
                    if clean.get(field) is not None and type(clean[field]) is not bool:
                        raise ValueError(f"{location}: clean.{field} must be a boolean or null")
                if clean.get("space_priority") is not None and type(clean["space_priority"]) is not int:
                    raise ValueError(f"{location}: clean.space_priority must be an integer or null")

            for rule, replacement in record["map"].items():
                if not isinstance(rule, str) or not rule:
                    raise ValueError(f"{location}: map rule names must be nonempty strings")
                if not isinstance(replacement, dict) or not isinstance(replacement.get("char"), str):
                    raise ValueError(f"{location}: map.{rule}.char must be a string")
                config = CharConfig.from_dict(record, rule)
                inputs = explicit.setdefault(rule, {})
                for alias in others:
                    source = alias["char"]
                    if inputs.setdefault(source, config) != config:
                        raise ValueError(f"{location}: rule {rule!r} for {source!r} conflicts with an earlier definition")

                # Replacement characters are identity aliases unless explicitly
                # defined as input. An empty replacement is never a source character.
                targets = aliases.setdefault(rule, {})
                earlier, previous_location = targets.setdefault(config.char, (config, location))
                if len(config.char) == 1 and earlier != config:
                    alias_conflicts.append((rule, config.char, location, previous_location))

    for rule, source, location, previous_location in alias_conflicts:
        if source not in explicit[rule]:
            raise ValueError(f"{location}: rule {rule!r} for {source!r} conflicts with {previous_location}")

    rules: dict[str, Mapping[str, CharConfig]] = {}
    for rule, inputs in explicit.items():
        for source, (config, _) in aliases[rule].items():
            inputs.setdefault(source, config)
        rules[rule] = MappingProxyType(inputs)
    return rules


def _compile(configs: Iterable[str], rules: Mapping[str, Mapping[str, CharConfig]]) -> dict[str, CharConfig]:
    mapping: dict[str, CharConfig] = {}
    for rule in configs:
        for source, config in rules.get(rule, {}).items():
            mapping.setdefault(source, config)
    return mapping


@cache
def _packaged_rules() -> Mapping[str, Mapping[str, CharConfig]]:
    def documents() -> Iterator[tuple[str, object]]:
        data = resources.files("piraye.tasks.normalizer").joinpath("data")
        for label, resource in _json_resources(data, "data"):
            with resource.open("r", encoding="utf-8") as stream:
                try:
                    yield label, json.load(stream)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{label}: invalid JSON: {exc}") from exc

    return MappingProxyType(_rules_from_documents(documents()))


@lru_cache(maxsize=128)
def _compile_packaged(configs: tuple[str, ...]) -> MappingProxyType[str, CharConfig]:
    with _PACKAGED_RULES_LOCK:
        rules = _packaged_rules()
    return MappingProxyType(_compile(configs, rules))


def load_mapping(configs: Iterable[str]) -> dict[str, CharConfig]:
    ordered = tuple(configs)
    return _compile_packaged(ordered).copy() if ordered else {}


def compile_mapping(configs: Iterable[str], definitions: object) -> dict[str, CharConfig]:
    ordered = tuple(configs)
    return _compile(ordered, _rules_from_documents([("mapping definitions", definitions)])) if ordered else {}

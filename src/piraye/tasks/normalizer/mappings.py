"""Public entry point for character mapping definitions."""

from collections.abc import Iterable
import json
from os import PathLike

from .char_config import CharConfig
from .impl.mapping_loader import compile_mapping, load_mapping


class MappingDict:
    @staticmethod
    def load_jsons(configs: Iterable[str]) -> dict[str, CharConfig]:
        """Return an independent mapping with the first configured rule taking precedence."""
        return load_mapping(configs) if configs else {}

    @staticmethod
    def get_mapping(configs: Iterable[str], all_configs: list[dict]) -> dict[str, CharConfig]:
        """Compile caller-provided definitions with the same precedence as packaged rules."""
        return compile_mapping(configs, all_configs) if configs else {}

    @staticmethod
    def read_json(address: str | PathLike[str]):
        """Read JSON from an explicitly supplied file path."""
        with open(address, encoding="utf-8") as json_file:
            return json.load(json_file)

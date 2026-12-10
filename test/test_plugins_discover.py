from email.message import Message
from pathlib import Path
from typing import Generic, TypeVar

import pytest

from embgen.plugin import GeneratedFile, Generator, Schema
from embgen.plugins.discover import discover_plugins


class _SampleSchema(Schema):
    name: str


class _SampleGenerator(Generator[_SampleSchema]):
    def generate(self, input: _SampleSchema) -> list[GeneratedFile]:
        return [GeneratedFile(path=Path("out.txt"), content=input.name)]


class _UnparameterizedGenerator(Generator):
    def generate(self, input: Schema) -> list[GeneratedFile]:
        return []


class _StubDist:
    def __init__(self, metadata: Message) -> None:
        self.metadata = metadata


class _StubEntryPoint:
    def __init__(
        self,
        name: str,
        value: str,
        target: object,
        metadata: Message | None = None,
    ) -> None:
        self.name = name
        self.value = value
        self._target = target
        self.dist = _StubDist(metadata) if metadata is not None else None

    def load(self) -> object:
        if isinstance(self._target, Exception):
            raise self._target
        return self._target


def _make_metadata(**headers: str | list[str]) -> Message:
    msg = Message()
    for key, val in headers.items():
        if isinstance(val, list):
            for item in val:
                msg[key] = item
        else:
            msg[key] = val
    return msg


def test_discover_installed_workspace_plugins():
    plugins = discover_plugins()

    assert "demo" in plugins
    assert "registers" in plugins

    demo = plugins["demo"]
    assert demo.id == "demo"
    assert demo.version == "0.1.0"
    assert demo.description == "Demo plugin for embgen"
    assert demo.generator_class.__name__ == "PluginOkGenerator"
    assert demo.schema_class.__name__ == "PluginOkSchema"

    registers = plugins["registers"]
    assert registers.id == "registers"
    assert registers.version == "0.1.0"
    assert registers.description == "Registers plugin for embgen"
    assert registers.generator_class.__name__ == "RegmapGenerator"
    assert registers.schema_class.__name__ == "RegmapSchema"


def test_discover_extracts_full_metadata(monkeypatch: pytest.MonkeyPatch):
    meta = _make_metadata(
        **{
            "Version": "1.2.3rc1",
            "Summary": "A sample plugin",
            "Author-email": "Cedric Hirschi <cedr02@live.com>",
            "Project-URL": [
                "Documentation, https://example.com/docs",
                "Repository, https://github.com/CedricHirschi/embgen",
            ],
        }
    )
    ep = _StubEntryPoint("sample", "sample:Generator", _SampleGenerator, meta)
    monkeypatch.setattr("embgen.plugins.discover.entry_points", lambda group: [ep])

    plugins = discover_plugins()
    assert list(plugins) == ["sample"]

    plugin = plugins["sample"]
    assert plugin.version == "1.2.3rc1"
    assert plugin.description == "A sample plugin"
    assert plugin.contact.author == "Cedric Hirschi"
    assert plugin.contact.email == "cedr02@live.com"
    assert plugin.contact.repository == "https://github.com/CedricHirschi/embgen"
    assert plugin.generator_class is _SampleGenerator
    assert plugin.schema_class is _SampleSchema


def test_discover_resolves_schema_through_generic_bases(
    monkeypatch: pytest.MonkeyPatch,
):
    OptionsT = TypeVar("OptionsT", bound=Schema)
    InputT = TypeVar("InputT", bound=Schema)

    class OptionsSchema(Schema):
        verbose: bool

    class GenericGenerator(Generator[InputT], Generic[OptionsT, InputT]):
        def generate(self, input: InputT) -> list[GeneratedFile]:
            return []

    class ForwardingGenerator(GenericGenerator[OptionsT, InputT]):
        pass

    class ConcreteGenerator(ForwardingGenerator[OptionsSchema, _SampleSchema]):
        pass

    ep = _StubEntryPoint("sample", "sample:Generator", ConcreteGenerator)
    monkeypatch.setattr("embgen.plugins.discover.entry_points", lambda group: [ep])

    assert discover_plugins()["sample"].schema_class is _SampleSchema


def test_discover_skips_non_generator(monkeypatch: pytest.MonkeyPatch):
    ep = _StubEntryPoint("bad", "bad:obj", object())
    monkeypatch.setattr("embgen.plugins.discover.entry_points", lambda group: [ep])

    assert discover_plugins() == {}


def test_discover_skips_unparameterized_generator(monkeypatch: pytest.MonkeyPatch):
    ep = _StubEntryPoint("bad", "bad:Gen", _UnparameterizedGenerator)
    monkeypatch.setattr("embgen.plugins.discover.entry_points", lambda group: [ep])

    assert discover_plugins() == {}


def test_discover_skips_failing_entry_point(monkeypatch: pytest.MonkeyPatch):
    ep = _StubEntryPoint("broken", "broken:Gen", ImportError("missing dep"))
    monkeypatch.setattr("embgen.plugins.discover.entry_points", lambda group: [ep])

    assert discover_plugins() == {}


def test_discover_duplicate_plugin_id_raises(monkeypatch: pytest.MonkeyPatch):
    ep1 = _StubEntryPoint("dup", "a:Gen", _SampleGenerator)
    ep2 = _StubEntryPoint("dup", "b:Gen", _SampleGenerator)
    monkeypatch.setattr(
        "embgen.plugins.discover.entry_points", lambda group: [ep1, ep2]
    )

    with pytest.raises(ValueError, match="Duplicate plugin ID: 'dup'"):
        discover_plugins()

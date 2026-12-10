from collections.abc import Sequence
from pathlib import Path

from .load import Loader
from .plugin import GeneratedFile
from .plugins.discover import discover_plugins
from .plugins.models import Plugin


class Generator:
    def __init__(
        self,
        output_dir: Path,
        plugins: dict[str, Plugin] | None = None,
        log_fail: bool = True,
    ) -> None:
        self.output_dir = output_dir
        self.log_fail = log_fail
        self.plugins: dict[str, Plugin] = (
            dict(plugins) if plugins is not None else discover_plugins()
        )

    def generate(
        self,
        plugin_id: str,
        config: Path | str | dict | Sequence[Path | str],
        format: str | None = None,
        all: bool = False,
        template: bool = False,
        context: dict | None = None,
        env: bool = True,
    ) -> list[GeneratedFile]:
        if plugin_id not in self.plugins:
            raise ValueError(f"Plugin ID not found: {plugin_id}")

        loader = Loader(self.plugins[plugin_id].schema_class, log_fail=self.log_fail)

        if isinstance(config, Path) or (
            isinstance(config, str) and Path(config).exists()
        ):
            if all:
                config_data = loader.load_all(
                    config, template=template, context=context, env=env
                )
            else:
                config_data = loader.load(
                    config, template=template, context=context, env=env
                )
        elif isinstance(config, str):
            if format is None:
                raise ValueError("Format must be specified when loading from a string")
            if all:
                config_data = loader.load_all_string(
                    config, template=template, context=context, env=env, format=format
                )
            else:
                config_data = loader.load_string(
                    config, format=format, template=template, context=context, env=env
                )
        elif isinstance(config, dict):
            config_data = loader.load_dict(config)
        elif isinstance(config, Sequence):
            if all:
                raise ValueError("Cannot use 'all' with a multi-file config")
            config_data = loader.load_multi(
                config, template=template, context=context, env=env
            )
        else:
            raise ValueError(
                f"Invalid config type: {type(config).__name__}. Must be Path, str, dict, or Sequence."
            )

        generator = self.plugins[plugin_id].generator_class()

        files: list[GeneratedFile] = []
        if isinstance(config_data, list):
            for item in config_data:
                files.extend(generator.generate(item))
        else:
            files = generator.generate(config_data)

        return files

    def write(self, files: list[GeneratedFile]) -> None:
        output_dir = self.output_dir.resolve()
        destinations = [(output_dir / file.path).resolve() for file in files]
        seen: set[Path] = set()
        for file, destination in zip(files, destinations, strict=True):
            if file.path.is_absolute():
                raise ValueError(f"File path must be relative: {file.path}")
            if destination == output_dir or not destination.is_relative_to(output_dir):
                raise ValueError(
                    f"File path must resolve to a file inside the output directory: {file.path}"
                )
            if destination in seen:
                raise ValueError(f"Duplicate file path detected: {destination}")
            seen.add(destination)

        for file, output_path in zip(files, destinations, strict=True):
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if isinstance(file.content, bytes):
                output_path.write_bytes(file.content)
            else:
                output_path.write_text(file.content, encoding="utf-8")

    def run(
        self,
        plugin_id: str,
        config: Path | str | dict | Sequence[Path | str],
        format: str | None = None,
        all: bool = False,
        template: bool = False,
        context: dict | None = None,
        env: bool = True,
    ) -> list[GeneratedFile]:
        files = self.generate(
            plugin_id=plugin_id,
            config=config,
            format=format,
            all=all,
            template=template,
            context=context,
            env=env,
        )
        self.write(files)
        return files

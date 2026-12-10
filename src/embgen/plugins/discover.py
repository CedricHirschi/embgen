import logging
from email.utils import parseaddr
from importlib.metadata import EntryPoint, PackageMetadata, entry_points
from typing import TypeVar, get_args, get_origin

from pydantic import ValidationError

from ..common import log_validation_error
from ..plugin import Generator, Schema
from .models import Plugin, PluginContact

log = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "embgen.plugins"


def _extract_schema_class(generator_class: type[Generator]) -> type[Schema]:
    """Extract the Schema subclass from a Generator[SchemaT] specialization."""

    def resolve(cls: type[Generator], args: tuple[object, ...]) -> type[Schema] | None:
        if cls is Generator:
            schema = args[0] if args else None
            if (
                isinstance(schema, type)
                and issubclass(schema, Schema)
                and schema is not Schema
            ):
                return schema
            return None

        bindings = dict(zip(cls.__dict__.get("__parameters__", ()), args))
        for base in cls.__dict__.get("__orig_bases__", cls.__bases__):
            origin = get_origin(base) or base
            if not isinstance(origin, type) or not issubclass(origin, Generator):
                continue

            base_args = tuple(
                bindings.get(arg, arg) if isinstance(arg, TypeVar) else arg
                for arg in get_args(base)
            )
            schema = resolve(origin, base_args)
            if schema is not None:
                return schema

        return None

    schema = resolve(generator_class, ())
    if schema is not None:
        return schema

    raise ValueError(
        f"Generator '{generator_class.__name__}' must parameterize Generator[SchemaT] with a Schema subclass"
    )


def _meta_get(metadata: PackageMetadata | None, key: str) -> str | None:
    """Safely read a single header value from package metadata."""
    if metadata is None or key not in metadata:
        return None
    return metadata[key] or None


def _extract_contact(metadata: PackageMetadata | None) -> PluginContact:
    """Extract author, email, and repository URL from package metadata."""
    if metadata is None:
        return PluginContact()

    author = _meta_get(metadata, "Author")
    email: str | None = None

    author_email = _meta_get(metadata, "Author-email")
    if author_email:
        parsed_name, parsed_addr = parseaddr(author_email)
        if parsed_name and not author:
            author = parsed_name
        if parsed_addr:
            email = parsed_addr

    repository: str | None = None
    for project_url in metadata.get_all("Project-URL") or []:
        if "," not in project_url:
            continue
        label, url = project_url.split(",", 1)
        if label.strip().lower() in {"repository", "source", "homepage"}:
            repository = url.strip() or None
            break

    return PluginContact(author=author, email=email, repository=repository)


def load_plugin(ep: EntryPoint) -> Plugin:
    """Load and validate a single plugin from an entry point."""
    obj = ep.load()
    if not (
        isinstance(obj, type) and issubclass(obj, Generator) and obj is not Generator
    ):
        raise TypeError(
            f"Entry point '{ep.name}' must reference a Generator subclass, got {obj!r}"
        )

    schema_class = _extract_schema_class(obj)
    metadata = ep.dist.metadata if ep.dist is not None else None
    version = _meta_get(metadata, "Version") or "0.0.0"
    description = _meta_get(metadata, "Summary") or ""

    return Plugin.model_validate(
        {
            "id": ep.name,
            "version": version,
            "description": description,
            "contact": _extract_contact(metadata),
            "generator_class": obj,
            "schema_class": schema_class,
        }
    )


def discover_plugins(group: str = ENTRY_POINT_GROUP) -> dict[str, Plugin]:
    """Discover and load all installed plugins registered under `group`."""
    result: dict[str, Plugin] = {}

    for ep in entry_points(group=group):
        try:
            plugin = load_plugin(ep)
        except ValidationError as e:
            log.warning(f"Invalid plugin metadata for '{ep.name}':")
            log_validation_error(log, e, logging.WARNING)
            continue
        except Exception as e:
            log.warning(f"Error loading plugin '{ep.name}' ({ep.value}): {e}")
            continue

        if plugin.id in result:
            raise ValueError(f"Duplicate plugin ID: '{plugin.id}'")

        result[plugin.id] = plugin
        log.debug(f"Discovered plugin '{plugin.id}' ({ep.value})")

    return result


if __name__ == "__main__":
    for plugin in discover_plugins().values():
        print(f"{plugin.id} ({plugin.version}) -> {plugin.generator_class.__name__}")

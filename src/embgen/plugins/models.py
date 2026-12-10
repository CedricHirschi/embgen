from pydantic import Field

from ..common import StrictModel
from ..plugin import Generator, Schema


class PluginContact(StrictModel):
    author: str | None = None
    email: str | None = None
    repository: str | None = None


class Plugin(StrictModel):
    id: str
    version: str
    description: str = ""
    contact: PluginContact = Field(default_factory=PluginContact)
    generator_class: type[Generator]
    schema_class: type[Schema]

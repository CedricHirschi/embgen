from pprint import pformat

from embgen.common import setup_logging
from embgen.plugins.discover import discover_plugins

log = setup_logging("DEBUG")

for plugin in discover_plugins().values():
    log.info(pformat(plugin.model_dump(), sort_dicts=False))

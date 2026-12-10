from pathlib import Path

from embgen.common import setup_logging
from embgen.generator import Generator

OUTPUT_DIR = Path(__file__).parent / "output"
CONFIG_FILE = (
    Path(__file__).resolve().parents[1] / "plugins/embgen-demo/example/example.yml"
)

log = setup_logging("DEBUG")

gen = Generator(OUTPUT_DIR)
files = gen.generate("demo", CONFIG_FILE)

log.info(f"Generated {len(files)} files")
for file in files:
    log.info(f"Generated file: {file.path.as_posix()}")
    log.info(f"Content:\n{file.content}")

gen.write(files)

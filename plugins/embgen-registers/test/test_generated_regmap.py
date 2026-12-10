import subprocess
import sys
from pathlib import Path

from embgen.generator import Generator


class TestGeneratedRegisterMap:
    def test_example_python_access_and_reset(self, tmp_path: Path):
        example = Path(__file__).resolve().parents[1] / "example"
        Generator(tmp_path).run(
            "registers", [example / "example.yml", example / "extensions.yml"]
        )

        subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                """
import pytest
from regmap import ExampleRegisters, ExampleRegistersEnums
from regmap_memory import MemoryInterface

registers = ExampleRegisters(MemoryInterface())
assert registers.control.mode is ExampleRegistersEnums.ControlMode.ACTIVE
registers.control.mode = ExampleRegistersEnums.ControlMode.IDLE
assert registers.control.mode is ExampleRegistersEnums.ControlMode.IDLE
assert registers.status.ready == 0
with pytest.raises(ValueError, match="Cannot write"):
    registers.status.ready = 1
""",
            ],
            cwd=tmp_path,
            check=True,
        )

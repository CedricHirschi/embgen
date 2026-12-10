import io
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from embgen.cli import main


def run_cli(*args: str) -> tuple[int, str, str]:
    """Run CLI in-process and capture output.

    Returns:
        tuple of (exit_code, stdout, stderr)
    """
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    exit_code = 0
    with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
        try:
            main(list(args))
        except SystemExit as e:
            exit_code = e.code if isinstance(e.code, int) else 1

    return exit_code, stdout_capture.getvalue(), stderr_capture.getvalue()


class TestCLIPlugins:
    def test_cli_list_from_any_directory(self, tmp_path: Path):
        orig_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            exit_code, stdout, stderr = run_cli("list")
            assert exit_code == 0
            assert "registers" in stdout
            assert "demo" in stdout
        finally:
            os.chdir(orig_cwd)

    def test_cli_info_registers(self):
        exit_code, stdout, stderr = run_cli("info", "registers")
        assert exit_code == 0
        assert "Plugin: registers" in stdout
        assert "Registers plugin for embgen" in stdout

    def test_cli_info_not_found(self):
        exit_code, stdout, stderr = run_cli("info", "nonexistent")
        assert exit_code == 0
        assert "Plugin 'nonexistent' not found" in stdout

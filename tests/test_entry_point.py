"""Check the module entry point without touching native backends."""

import os
import subprocess
import sys
from pathlib import Path


def test_module_help():
    source = Path(__file__).resolve().parents[1] / "src"
    result = subprocess.run(
        [sys.executable, "-m", "passphrase_gen", "--help"],
        env={**os.environ, "PYTHONPATH": str(source)},
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    assert "passphrase-gen" in result.stdout
    assert result.stderr == ""

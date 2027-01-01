import subprocess
import sys
from pathlib import Path


def test_import_and_tokenization_offline():
    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("check_offline.py")), "full"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == result.stderr == ""

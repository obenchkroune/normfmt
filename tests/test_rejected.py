"""Rejected C sources must survive every normfmt mode byte for byte."""

import os
import subprocess
from pathlib import Path

import pytest

REJECTED = Path(__file__).with_name("fixtures") / "rejected"


@pytest.mark.parametrize("mode", [(), ("--check",), ("--write",)])
@pytest.mark.parametrize(
    ("filename", "detail"),
    [
        ("nested_syntax.c", "expected"),
        ("conflicting_prototype.c", "find_separator"),
        ("undeclared_identifier.c", "idx"),
        ("missing_include.c", "line_reader_config.h"),
    ],
)
def test_rejected_source(tmp_path, mode, filename, detail):
    source = (REJECTED / filename).read_bytes()
    path = tmp_path / filename
    path.write_bytes(source)

    run = subprocess.run(
        ["normfmt", *mode, filename],
        cwd=tmp_path,
        env={**os.environ, "LC_ALL": "C"},
        capture_output=True,
        text=True,
        check=False,
    )

    assert path.read_bytes() == source
    assert run.returncode == 2, run.stderr
    assert run.stdout == ""
    assert any(
        filename in line and "error:" in line and detail in line
        for line in run.stderr.splitlines()
    ), run.stderr

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from normfmt.checker import CheckerError, Diagnostic, check


def test_real_trailing_spaces():
    source = b"int\tmain(void)\n{\n\treturn (0);  \n}\n"
    header = Diagnostic("INVALID_HEADER", 1, 1, "Missing or invalid 42 header")
    assert check("main.c", source) == [
        header,
        Diagnostic("CONSECUTIVE_SPC", 3, 16, "Two or more consecutives spaces"),
        Diagnostic("SPC_BEFORE_NL", 3, 16, "Space before newline"),
    ]
    assert check("main.c", source.replace(b"  \n", b"\n")) == [header]


def test_real_success():
    assert check("example.c", b"/* comment */\n") == []


def test_real_header_guard():
    source = b"#ifndef SAMPLE_H\n# define SAMPLE_H\n\n#endif\n"
    errors = check("include/sample.h", source)
    assert [error.code for error in errors] == ["INVALID_HEADER"]


def test_real_parser_failure():
    with pytest.raises(CheckerError, match="PARSING_ERROR.*not correctly closed"):
        check("broken.c", b"int\tmain(\n")


def test_isolated_snapshots(monkeypatch, tmp_path):
    original = tmp_path / "-my file.c"
    original.write_bytes(b"unchanged")
    paths = []
    sources = [b"first\r\n", b"second\n"]

    def run(args, **kwargs):
        assert args[:-1] == [sys.executable, "-I", "-m", "norminette", "-f", "json"]
        path = Path(args[-1])
        assert path.name == original.name
        assert path.read_bytes() == sources[len(paths)]
        paths.append(path)
        return subprocess.CompletedProcess(args, 0, b'{"files":[{"errors":[]}]}', b"")

    monkeypatch.setattr(subprocess, "run", run)
    for source in sources:
        assert check(str(original), source) == []
    assert paths[0].parent != paths[1].parent
    assert all(not path.parent.exists() for path in paths)
    assert original.read_bytes() == b"unchanged"


@pytest.mark.parametrize(
    "failure",
    [
        FileNotFoundError("missing executable"),
        subprocess.TimeoutExpired("norminette", 30),
    ],
)
def test_execution_failure(monkeypatch, failure):
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=failure))
    with pytest.raises(CheckerError, match="Could not run Norminette"):
        check("test.c", b"")


@pytest.mark.parametrize(
    ("status", "stdout"),
    [
        (0, b"not JSON"),
        (1, b"\xff"),
        (0, b'{"files":[]}'),
        (0, b'{"files":[{},{}]}'),
        (0, b'{"files":[{"errors":null}]}'),
        (1, b'{"files":[{"errors":[]}]}'),
        (2, b'{"files":[{"errors":[]}]}'),
    ],
)
def test_unreliable_result(monkeypatch, status, stdout):
    result = subprocess.CompletedProcess([], status, stdout, b"failure")
    monkeypatch.setattr(subprocess, "run", Mock(return_value=result))
    with pytest.raises(CheckerError):
        check("test.c", b"")


@pytest.mark.parametrize("highlights", [[], [{}], [{"lineno": True, "column": 2}]])
def test_invalid_highlight(monkeypatch, highlights):
    error = {"name": "RULE", "text": "message", "highlights": highlights}
    stdout = json.dumps({"files": [{"errors": [error]}]}).encode()
    result = subprocess.CompletedProcess([], 1, stdout, b"")
    monkeypatch.setattr(subprocess, "run", Mock(return_value=result))
    with pytest.raises(CheckerError, match="highlight"):
        check("test.c", b"")

import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from normfmt.compiler import CompilerError, check_compiles


@pytest.fixture
def system_cc(monkeypatch):
    if not shutil.which("cc"):
        pytest.skip("cc unavailable")
    monkeypatch.delenv("CC", raising=False)


def test_real_includes_and_defines(system_cc, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    local = tmp_path / "source dir"
    local.mkdir()
    (local / "local.h").write_bytes(b"typedef int number;\n")
    (tmp_path / "local.h").write_bytes(b"#error wrong header\n")
    (tmp_path / "external.h").write_bytes(b"#define VALUE 42\n")
    source = (
        b'#include "local.h"\n#include <external.h>\nnumber answer = VALUE + OFFSET;\n'
    )
    files = set(tmp_path.rglob("*"))
    check_compiles(
        str(local / "example.c"), source, ("-I", str(tmp_path), "-DOFFSET=1")
    )
    assert set(tmp_path.rglob("*")) == files


def test_real_invalid_source(system_cc):
    with pytest.raises(CompilerError) as error:
        check_compiles("src/broken.c", b"int value = ;\n")
    assert "src/broken.c:1:" in str(error.value)
    assert "<stdin>" not in str(error.value)


def test_compiler_command(monkeypatch):
    monkeypatch.setenv("CC", 'wrapper "my compiler" -std=c11')
    run = Mock(return_value=subprocess.CompletedProcess([], 0, b"", b"warning"))
    monkeypatch.setattr(subprocess, "run", run)
    source = b"/* \xff */\r\n"
    check_compiles("src/example.h", source, ("-Iinc dir", "-DNAME=1"))
    snapshot = Path(run.call_args.args[0][-1])
    assert snapshot.name == "example.h"
    assert not snapshot.exists()
    run.assert_called_once_with(
        [
            "wrapper",
            "my compiler",
            "-std=c11",
            "-iquote",
            str(Path("src").absolute()),
            "-Iinc dir",
            "-DNAME=1",
            "-fsyntax-only",
            "-x",
            "c",
            str(snapshot),
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )


def test_compiler_details(monkeypatch):
    def run(args, **kwargs):
        path = args[-1].encode()
        stderr = b"%s:2: error: invalid \xff\n%s:1: note: declared here\n" % (
            path,
            path,
        )
        return subprocess.CompletedProcess(args, 1, b"", stderr)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(CompilerError) as error:
        check_compiles("my file.c", b"")
    assert "my file.c:2: error: invalid �\nmy file.c:1: note: declared here" in str(
        error.value
    )


@pytest.mark.parametrize("command", [" ", "''", '"unterminated'])
def test_invalid_cc(monkeypatch, command):
    monkeypatch.setenv("CC", command)
    with pytest.raises(CompilerError, match="Invalid CC"):
        check_compiles("example.c", b"")


@pytest.mark.parametrize(
    "failure",
    [FileNotFoundError("missing executable"), subprocess.TimeoutExpired("cc", 30)],
)
def test_execution_failure(monkeypatch, failure):
    monkeypatch.setenv("CC", "custom-cc")
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=failure))
    with pytest.raises(CompilerError, match="Could not run C compiler 'custom-cc'"):
        check_compiles("example.c", b"")

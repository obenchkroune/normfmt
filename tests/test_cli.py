import os
import stat
import sys
from types import SimpleNamespace

import pytest

from normfmt import cli


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["normfmt", *map(str, args)])
        return cli.main()

    return invoke


def result(output, *diagnostics):
    return SimpleNamespace(output=output, diagnostics=list(diagnostics))


@pytest.mark.parametrize("args", [(), ("--check", "--write", ".")])
def test_usage_errors(run, args):
    with pytest.raises(SystemExit) as exc:
        run(*args)
    assert exc.value.code == 2


def test_preview(run, tmp_path, monkeypatch, capsysbinary):
    path = tmp_path / "x.h"
    source = b"// \xff\r\nint x;  "
    path.write_bytes(source)
    diagnostic = SimpleNamespace(code="INVALID_HEADER", line=1, column=2, message="bad")

    def process(name, data, flags):
        assert (name, data) == ("x.h", source)
        return result(b"// \xff\r\nint x;\r\n", diagnostic)

    monkeypatch.setattr(cli, "process", process)
    assert run("x.h") == 1
    out, err = capsysbinary.readouterr()
    assert out == (
        b"--- a/x.h\n+++ b/x.h\n@@ -1,2 +1,2 @@\n // \xff\r\n"
        b"-int x;  \n\\ No newline at end of file\n+int x;\r\n"
    )
    assert err == b"x.h:1:2: INVALID_HEADER: bad\n"
    assert path.read_bytes() == source


def test_check_write_and_clean_second_pass(run, tmp_path, monkeypatch, capsys):
    path = tmp_path / "main.c"
    path.write_bytes(b"int x; \r\n")
    path.chmod(0o751)
    inode = path.stat().st_ino
    monkeypatch.setattr(cli, "process", lambda name, data, flags: result(b"int x;\r\n"))
    assert run("--check", path) == 1
    assert capsys.readouterr() == ("", f"{path}: would reformat\n")
    assert path.read_bytes() == b"int x; \r\n"
    assert run("--write", path) == 0
    assert path.read_bytes() == b"int x;\r\n"
    assert stat.S_IMODE(path.stat().st_mode) == 0o751
    assert path.stat().st_ino != inode
    updated = path.stat().st_ino
    assert run("--write", path) == run(path) == run("--check", path) == 0
    assert path.stat().st_ino == updated
    assert capsys.readouterr() == ("", "")


def test_write_reports_remaining_violations(run, tmp_path, monkeypatch, capsys):
    path = tmp_path / "x.c"
    path.write_bytes(b"int x; ")
    diag = SimpleNamespace(code="INVALID_HEADER", line=1, column=1, message="bad")
    monkeypatch.setattr(
        cli, "process", lambda name, data, flags: result(b"int x;\n", diag)
    )
    assert run("--write", path) == 1
    assert path.read_bytes() == b"int x;\n"
    assert "INVALID_HEADER" in capsys.readouterr().err


def test_discovery(run, tmp_path, monkeypatch):
    for name in ["z.c", "a/b.h", "a/c/d.c", ".git/x.h", ".venv/y.c", "doc.txt"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (tmp_path / "link.c").symlink_to("z.c")
    (tmp_path / "loop").symlink_to(tmp_path)
    (tmp_path / "broken.h").symlink_to("missing")
    seen = []

    def process(name, data, flags):
        seen.append(name)
        return result(data)

    monkeypatch.setattr(cli, "process", process)
    assert run("--write", "z.c", ".", "a", "link.c", "loop") == 0
    assert seen == ["a/b.h", "a/c/d.c", "z.c"]


@pytest.mark.parametrize("failure", ["process", "replace", "edit", "symlink"])
def test_failed_write(run, tmp_path, monkeypatch, capsys, failure):
    path = tmp_path / "x.c"
    path.write_bytes(b"old")

    def process(name, data, flags):
        if failure == "process":
            raise cli.ProcessingError("invalid source")
        if failure == "edit":
            path.write_bytes(b"edited concurrently")
        if failure == "symlink":
            path.unlink()
            path.symlink_to("elsewhere")
        return result(b"new")

    def fail_replace(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(cli, "process", process)
    if failure == "replace":
        monkeypatch.setattr(os, "replace", fail_replace)
    assert run("--write", path) == 2
    assert "x.c" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == [path]
    if failure == "symlink":
        assert path.is_symlink()
    else:
        assert path.read_bytes() == (
            b"edited concurrently" if failure == "edit" else b"old"
        )


def test_discovery_failure_takes_priority_and_continues(
    run, tmp_path, monkeypatch, capsys
):
    (tmp_path / "valid.c").touch()
    monkeypatch.setattr(cli, "process", lambda name, data, flags: result(b"\n"))
    assert run("missing.c", "valid.c") == 2
    out, err = capsys.readouterr()
    assert "missing.c" in err
    assert "valid.c" in out

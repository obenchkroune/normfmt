"""Exercise compiler validation through the installed normfmt command."""

import os
import subprocess

import pytest


def cli(cwd, *args):
    return subprocess.run(
        ["normfmt", *args],
        cwd=cwd,
        env={**os.environ, "LC_ALL": "C"},
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("mode", [(), ("--check",), ("--write",)])
@pytest.mark.parametrize(
    ("statement", "diagnostic"),
    [("return (0)", "expected"), ("return (missing_value);", "undeclared")],
)
def test_compile_error_blocks_formatting(tmp_path, mode, statement, diagnostic):
    path = tmp_path / "src" / "broken.c"
    path.parent.mkdir()
    source = f"int\tmain(void)\n{{\n\t{statement}  \n}}\n".encode()
    path.write_bytes(source)
    before = path.stat()

    run = cli(tmp_path, *mode, path)

    assert run.returncode == 2, run.stderr
    assert str(path) in run.stderr
    assert "error:" in run.stderr
    assert diagnostic in run.stderr
    assert run.stdout == ""
    assert "would reformat" not in run.stderr
    assert "@@ " not in run.stderr
    assert path.read_bytes() == source
    assert path.stat().st_ino == before.st_ino
    assert path.stat().st_mtime_ns == before.st_mtime_ns


def test_quoted_include_from_outside_source_directory(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "local.h").write_text("#define VALUE 42\n")
    path = src / "main.c"
    source = '#include "local.h"\n\nint\tmain(void)\n{\n\treturn (VALUE);  \n}\n'
    path.write_text(source)

    run = cli(tmp_path, "--write", "src/main.c")

    assert run.returncode == 1, run.stderr  # Missing 42 header.
    assert path.read_text() == source.replace(";  \n", ";\n")


def test_include_directory_and_define(tmp_path):
    include = tmp_path / "include"
    include.mkdir()
    (include / "settings.h").write_text("#define VALUE CONFIG_VALUE\n")
    path = tmp_path / "main.c"
    source = "#include <settings.h>\n\nint\tmain(void)\n{\n\treturn (VALUE);  \n}\n"
    path.write_text(source)

    missing_header = cli(tmp_path, "--write", path)
    assert missing_header.returncode == 2
    assert "settings.h" in missing_header.stderr
    assert path.read_text() == source

    missing_define = cli(tmp_path, "--write", "-I", "include", path)
    assert missing_define.returncode == 2
    assert "CONFIG_VALUE" in missing_define.stderr
    assert path.read_text() == source

    run = cli(tmp_path, "--write", "-I", "include", "-D", "CONFIG_VALUE=42", path)
    assert run.returncode == 1, run.stderr
    assert path.read_text() == source.replace(";  \n", ";\n")


def test_compile_error_does_not_block_later_file(tmp_path):
    bad = tmp_path / "bad.c"
    good = tmp_path / "good.c"
    source = "int\tmain(void)\n{\n\treturn (missing_value);  \n}\n"
    bad.write_text(source)
    good.write_text(source.replace("missing_value", "0"))

    run = cli(tmp_path, "--write", bad, good)

    assert run.returncode == 2, run.stderr
    assert str(bad) in run.stderr
    assert "undeclared" in run.stderr
    assert bad.read_text() == source
    assert good.read_text() == "int\tmain(void)\n{\n\treturn (0);\n}\n"

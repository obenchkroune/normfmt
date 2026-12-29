"""Exercise the installed commands and the pipeline against real C files."""

import stat
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from normfmt.pipeline import process
from normfmt.validation import validate

FIXTURES = Path(__file__).with_name("fixtures")
INPUT = FIXTURES / "input"
MANUAL = {
    "missing.c": ["INVALID_HEADER"],
    "map_values.c": ["INVALID_HEADER"],
    "bounded_sum.c": ["FORBIDDEN_CS", "INVALID_HEADER", "TERNARY_FBIDDEN"],
}
ALGORITHMS = [
    "buffer_move.c",
    "line_wrap.c",
    "list_remove.c",
    "map_values.c",
    "parse_decimal.c",
    "permissions.c",
    "quoted_fields.c",
    "bounded_sum.c",
]


def compile_c(source: bytes) -> None:
    subprocess.run(
        ["cc", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-x", "c", "-"],
        input=source,
        check=True,
    )


@pytest.mark.parametrize(
    "name", sorted(p.name for p in INPUT.glob("*.[ch]") if p.name != "invalid.c")
)
def test_pipeline(name, tmp_path, norm_errors):
    source = (INPUT / name).read_bytes()
    compile_c(source)
    before = norm_errors(INPUT / name)
    if name in ALGORITHMS:
        assert len(set(before)) >= 5, "fixture should combine several formatting rules"

    result = process(name, source)
    candidate = tmp_path / name
    candidate.write_bytes(result.output)
    after = norm_errors(candidate)
    assert after == MANUAL.get(name, [])
    assert sorted(d.code for d in result.diagnostics) == after
    if name == "clean.c":
        assert not before
        assert result.output == source
    else:
        assert Counter(after) < Counter(before)
    validate(source, result.output)
    compile_c(result.output)
    assert process(name, result.output) == result


def cli(*args):
    return subprocess.run(["normfmt", *args], capture_output=True, check=False)


def test_line_sensitive_macro_preserves_original_location(tmp_path, norm_errors):
    path = tmp_path / "source_location.c"
    source = (FIXTURES / "functions" / path.name).read_bytes()
    path.write_bytes(source)
    compile_c(source)
    before = norm_errors(path)
    run = cli("--write", path)
    assert run.returncode == 1
    assert b"MACRO_FUNC_FORBIDDEN" in run.stderr
    assert path.read_bytes() == source
    assert norm_errors(path) == before


def test_algorithm_behavior_before_and_after_write(tmp_path, norm_errors):
    # Compile and run only the explicitly listed, reviewed test sources.
    sources = [tmp_path / name for name in ALGORITHMS]
    for path in sources:
        path.write_bytes((INPUT / path.name).read_bytes())
    executable = tmp_path / "exercise"
    for stage in ("before", "after"):
        if stage == "after":
            run = cli("--write", tmp_path)
            assert run.returncode == 1, run.stderr  # Remaining manual findings.
            for path in sources:
                assert norm_errors(path) == MANUAL.get(path.name, [])
        subprocess.run(
            [
                "cc",
                "-Wall",
                "-Wextra",
                "-Werror",
                *sources,
                FIXTURES / "runtime.c",
                "-o",
                executable,
            ],
            check=True,
        )
        subprocess.run([executable], check=True, timeout=5, cwd=tmp_path)


def test_preview_and_write_with_remaining_violation(tmp_path, norm_errors):
    path = tmp_path / "missing.c"
    source = (INPUT / path.name).read_bytes()
    path.write_bytes(source)
    preview = cli(path)
    assert preview.returncode == 1, preview.stderr
    assert preview.stdout.startswith(b"--- ")
    assert b"\n+++ " in preview.stdout
    assert b"\n@@ " in preview.stdout
    assert b"-\treturn (0);  \n+\treturn (0);\n" in preview.stdout
    assert b"INVALID_HEADER" in preview.stderr
    assert b"INVALID_HEADER" not in preview.stdout
    assert path.read_bytes() == source

    written = cli("--write", path)
    assert written.returncode == 1, written.stderr
    assert b"INVALID_HEADER" in written.stderr
    assert norm_errors(path) == ["INVALID_HEADER"]
    again = cli(path)
    assert again.returncode == 1
    assert again.stdout == b""
    assert b"INVALID_HEADER" in again.stderr


def test_check_and_write_directory(tmp_path, norm_errors):
    path = tmp_path / "include" / "sample.h"
    path.parent.mkdir()
    source = (INPUT / path.name).read_bytes()
    path.write_bytes(source)
    path.chmod(0o640)
    pending = cli("--check", tmp_path)
    assert pending.returncode == 1, pending.stderr
    assert pending.stdout == b""
    assert path.read_bytes() == source

    written = cli("--write", tmp_path)
    assert written.returncode == 0, written.stderr
    assert norm_errors(path) == []
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    clean = cli("--check", tmp_path)
    assert clean.returncode == 0, clean.stderr


def test_invalid_c_is_never_written(tmp_path):
    path = tmp_path / "invalid.c"
    source = (INPUT / path.name).read_bytes()
    path.write_bytes(source)
    run = cli("--write", path)
    assert run.returncode == 2, run.stderr
    assert b"invalid.c" in run.stderr
    assert path.read_bytes() == source


def test_compact_function(tmp_path, norm_errors):
    source = b"int calc(int a,int b){int result;result=a+b;return (result);}\n"
    compile_c(source)
    path = tmp_path / "calc.c"
    path.write_bytes(source)
    assert "TOO_MANY_INSTR" in norm_errors(path)
    result = process("calc.c", source)
    path.write_bytes(result.output)
    assert norm_errors(path) == ["INVALID_HEADER"]
    assert [d.code for d in result.diagnostics] == ["INVALID_HEADER"]
    compile_c(result.output)


def test_untouched_macro_and_crlf(tmp_path, norm_errors):
    # A macro can make whitespace observable in the compiled result.
    path = tmp_path / "stringify.c"
    source = (
        b"#define STR(x) #x\r\n"
        b"const char\t*show(void)\r\n{\r\n\treturn (STR(a+b));  \r\n}\r\n"
    )
    path.write_bytes(source)
    before = norm_errors(path)
    run = cli("--write", path)
    output = path.read_bytes()
    assert run.returncode == 1, run.stderr
    after = norm_errors(path)
    assert Counter(after) < Counter(before)
    assert "MACRO_FUNC_FORBIDDEN" in after
    assert "SPC_BEFORE_NL" not in after
    assert b"\n" not in output.replace(b"\r\n", b"")
    compile_c(output)
    expanded = subprocess.check_output(["cc", "-E", "-P", path])
    assert b'"a+b"' in expanded

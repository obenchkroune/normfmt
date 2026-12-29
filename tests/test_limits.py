"""Check Norminette boundaries that require manual changes to C code."""

import subprocess
from pathlib import Path

import pytest

from normfmt.pipeline import process

LIMITS = Path(__file__).with_name("fixtures") / "limits"
FUNCTIONS = LIMITS.parent / "functions"


def run_cli(*args):
    return subprocess.run(
        ["normfmt", *args], capture_output=True, text=True, check=False
    )


@pytest.mark.parametrize("lines", [24, 25, 26, 44])
def test_function_length_boundary(lines, tmp_path, norm_errors):
    name = "parse_endpoint.c" if lines == 44 else "parse_port.c"
    source = (FUNCTIONS / name).read_bytes()
    if lines <= 25:
        # The final value == 0 check also handles an empty string.
        source = source.replace(b"\tif (!text[i])\n\t\treturn (0);\n", b"")
    if lines == 25:
        source = source.replace(b"\ti = 0;", b"\t*port = 0;\n\ti = 0;")
    body = source.split(b"\n{\n", 1)[1].rsplit(b"\n}", 1)[0]
    assert len(body.splitlines()) == lines
    path = tmp_path / name
    path.write_bytes(source)
    expected = ["TOO_MANY_LINES"] if lines > 25 else []
    assert norm_errors(path) == expected
    run = run_cli("--write", path)
    assert path.read_bytes() == source
    assert norm_errors(path) == expected
    assert run.returncode == int(lines > 25), run.stderr
    if lines > 25:
        assert f"{name}:{len(source.splitlines())}:1: TOO_MANY_LINES" in run.stderr
        assert f"Function '{path.stem}' has more than 25 lines" in run.stderr
        assert "manually" in run.stderr
    else:
        assert not run.stderr


@pytest.mark.parametrize("options", [[], ["--check"], ["--write"]])
def test_long_function_still_reports_manual_work_after_spacing_fix(
    tmp_path, options, norm_errors
):
    path = tmp_path / "parse_port.c"
    expected = (FUNCTIONS / path.name).read_bytes()
    source = expected.replace(b"value * 10 + digit", b"value*10+digit")
    path.write_bytes(source)
    before = [
        "SPACE_AFTER_KW",
        "SPC_AFTER_OPERATOR",
        "SPC_AFTER_OPERATOR",
        "SPC_BFR_OPERATOR",
        "SPC_BFR_OPERATOR",
        "TOO_MANY_LINES",
    ]
    assert norm_errors(path) == before
    run = run_cli(*options, path)
    assert run.returncode == 1, run.stderr
    assert "TOO_MANY_LINES" in run.stderr
    assert "parse_port" in run.stderr and "manually" in run.stderr
    assert path.read_bytes() == (expected if "--write" in options else source)
    assert norm_errors(path) == (["TOO_MANY_LINES"] if "--write" in options else before)
    if not options:
        assert "+\t\tvalue = value * 10 + digit;" in run.stdout


def test_expansion_would_exceed_limit(tmp_path, norm_errors):
    path = tmp_path / "parse_port.c"
    source = (
        (FUNCTIONS / path.name)
        .read_bytes()
        .replace(b"\ti = 0;\n\tvalue = 0;", b"\ti = 0; value = 0;")
    )
    path.write_bytes(source)
    expected = ["TOO_FEW_TAB", "TOO_MANY_INSTR"]
    assert norm_errors(path) == expected
    run = run_cli("--write", path)
    assert run.returncode == 2
    assert "Formatting skipped" in run.stderr
    assert "Function 'parse_port' has more than 25 lines" in run.stderr
    assert "manually" in run.stderr
    assert path.read_bytes() == source
    assert norm_errors(path) == expected


def test_multiple_long_functions_use_correct_names(tmp_path, norm_errors):
    source = (FUNCTIONS / "parse_port.c").read_bytes()
    other = (FUNCTIONS / "parse_endpoint.c").read_bytes()
    source += b"\n" + other[other.index(b"int\tparse_endpoint") :]
    path = tmp_path / "parse_port.c"
    path.write_bytes(source)
    expected = ["TOO_MANY_LINES"] * 2
    assert norm_errors(path) == expected
    result = process(path.name, source)
    assert result.output == source
    path.write_bytes(result.output)
    assert norm_errors(path) == expected
    assert [d.code for d in result.diagnostics] == expected
    assert "'parse_port'" in result.diagnostics[0].message
    assert "'parse_endpoint'" in result.diagnostics[1].message


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("parameters_4.c", []),
        ("parameters_5.c", ["TOO_MANY_ARGS"]),
        ("variables_5.c", []),
        ("variables_6.c", ["TOO_MANY_VARS_FUNC"]),
        ("functions_5.c", []),
        ("functions_6.c", ["TOO_MANY_FUNCS"]),
        ("width_80.c", []),
        ("width_81.c", ["LINE_TOO_LONG"]),
    ],
)
def test_manual_limits(filename, expected, tmp_path, norm_errors):
    path = LIMITS / filename
    source = path.read_bytes()
    if filename.startswith("width_"):
        (line,) = (line for line in source.splitlines() if b"return (" in line)
        assert len(line.expandtabs(4)) == int(path.stem.removeprefix("width_"))

    subprocess.run(
        ["cc", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", path], check=True
    )
    assert norm_errors(path) == expected

    result = process(filename, source)
    assert result.output == source
    output = tmp_path / filename
    output.write_bytes(result.output)
    assert norm_errors(output) == expected
    assert [diagnostic.code for diagnostic in result.diagnostics] == expected
    assert process(filename, result.output) == result

"""Check a source snapshot with Norminette without touching the input file."""

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import tree_sitter_c
from tree_sitter import Language, Parser


class CheckerError(Exception):
    """Norminette could not provide a reliable result."""


@dataclass(frozen=True)
class Diagnostic:
    code: str
    line: int
    column: int
    message: str


def _explain_long_functions(source: bytes, diagnostics: list[Diagnostic]) -> None:
    """Norminette points at the closing brace. Identify its enclosing function."""
    if not any(d.code == "TOO_MANY_LINES" for d in diagnostics):
        return
    root = Parser(Language(tree_sitter_c.language())).parse(source).root_node
    for index, d in enumerate(diagnostics):
        if d.code != "TOO_MANY_LINES":
            continue
        point = (d.line - 1, d.column - 1)
        node = root.descendant_for_point_range(point, point)
        while node and node.type != "function_definition":
            node = node.parent
        while node and node.type != "identifier":
            node = node.child_by_field_name("declarator")
        name = f" '{node.text.decode(errors='replace')}'" if node else ""
        diagnostics[index] = Diagnostic(
            d.code,
            d.line,
            d.column,
            f"Function{name} has more than 25 lines. Refactor it manually.",
        )


def _diagnostic(error: object) -> Diagnostic:
    match error:
        case {"name": "PARSING_ERROR", "text": str(message)}:
            raise CheckerError(f"Norminette PARSING_ERROR: {message}")
        case {
            "name": str(code),
            "text": str(message),
            "highlights": [{"lineno": line, "column": column}, *_],
        } if code and message and type(line) is int and type(column) is int:
            return Diagnostic(code, line, column, message)
        case _:
            raise CheckerError("Invalid Norminette diagnostic or highlight")


def check(filename: str, source: bytes) -> list[Diagnostic]:
    """Run one isolated check, retaining the basename for header guard rules."""
    name = Path(filename).name
    if Path(name).suffix not in {".c", ".h"}:
        raise CheckerError(f"Expected a .c or .h filename: {filename!r}")
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / name
            path.write_bytes(source)
            result = subprocess.run(
                # Use the project's pinned package even in a uv tool environment.
                [sys.executable, "-I", "-m", "norminette", "-f", "json", str(path)],
                check=False,
                capture_output=True,
                timeout=30,
            )
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise CheckerError(f"Could not run Norminette: {exc}") from exc

    stderr = result.stderr.decode(errors="replace").strip()
    if result.returncode not in (0, 1):
        raise CheckerError(f"Norminette exited with {result.returncode}: {stderr}")
    try:
        report = json.loads(result.stdout)
    except (ValueError, RecursionError) as exc:
        raise CheckerError(f"Invalid Norminette JSON: {stderr or exc}") from exc

    match report:
        case {"files": [{"errors": list(errors)}]}:
            diagnostics = [_diagnostic(error) for error in errors]
        case _:
            raise CheckerError("Invalid Norminette output: expected one file report")
    if result.returncode and not diagnostics:
        raise CheckerError(f"Norminette failed without diagnostics: {stderr}")
    _explain_long_functions(source, diagnostics)
    return diagnostics

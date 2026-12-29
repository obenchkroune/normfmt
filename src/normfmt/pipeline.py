"""Turn a proposed formatting change into a checked, writeable result."""

from collections import Counter
from dataclasses import dataclass

from .checker import CheckerError, Diagnostic, check
from .compiler import CompilerError, check_compiles
from .formatter import format_source
from .validation import ValidationError, validate


class ProcessingError(Exception):
    """The file could not be checked or the suggested edits were unsafe."""


@dataclass(frozen=True)
class Result:
    output: bytes
    diagnostics: list[Diagnostic]


def process(filename: str, source: bytes, flags: tuple[str, ...] = ()) -> Result:
    """Only return edits that reduce violations without introducing others."""
    try:
        check_compiles(filename, source, flags)
        before = check(filename, source)
        if not before:
            return Result(source, before)

        candidate = format_source(source)
        validate(source, candidate)
        if candidate == source:
            return Result(source, before)

        check_compiles(filename, candidate, flags)
        after = check(filename, candidate)
        # Edits may move diagnostics, so compare multiplicities, not locations.
        original = Counter(d.code for d in before)
        remaining = Counter(d.code for d in after)
        added = remaining - original
        if added["TOO_MANY_LINES"]:
            details = " ".join(d.message for d in after if d.code == "TOO_MANY_LINES")
            raise ProcessingError(f"Formatting skipped (TOO_MANY_LINES): {details}")
        if added:
            codes = ", ".join(sorted(added))
            raise ProcessingError(f"formatting increased diagnostics: {codes}")
        if remaining == original:
            return Result(source, before)
        if format_source(candidate) != candidate:
            raise ProcessingError("formatting was not stable on a second pass")
        return Result(candidate, after)
    except (CompilerError, CheckerError, ValidationError) as exc:
        raise ProcessingError(str(exc)) from exc

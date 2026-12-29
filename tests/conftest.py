"""Independent compliance checks using the pinned Norminette Python package."""

from collections.abc import Callable
from pathlib import Path

import pytest
from norminette.context import Context
from norminette.file import File
from norminette.lexer import Lexer
from norminette.registry import Registry


@pytest.fixture
def norm_errors() -> Callable[[Path], list[str]]:
    def inspect(path: Path) -> list[str]:
        # Follow Norminette's CLI pipeline without going through normfmt's
        # subprocess adapter. Parser exceptions intentionally fail the test.
        file = File(str(path))
        context = Context(file, list(Lexer(file)), 0, None)
        Registry().run(context)
        codes = sorted(error.name for error in file.errors)
        if not codes:
            assert file.errors.status == "OK", path
        return codes

    return inspect

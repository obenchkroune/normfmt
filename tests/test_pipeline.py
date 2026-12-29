from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from normfmt import pipeline

SOURCE = b"int  x;\n"
OUTPUT = b"int\tx;\n"


def diagnostics(*codes):
    return [SimpleNamespace(code=code) for code in codes]


@pytest.fixture
def checker(monkeypatch):
    check = Mock()
    monkeypatch.setattr(pipeline, "check", check)
    monkeypatch.setattr(pipeline, "format_source", lambda _: OUTPUT)
    return check


def test_compile_failure_stops_before_lint_or_format(checker, monkeypatch):
    monkeypatch.setattr(pipeline, "format_source", Mock(side_effect=AssertionError))
    with pytest.raises(pipeline.ProcessingError, match="error"):
        pipeline.process("bad.c", b"int x = ;\n")
    checker.assert_not_called()


def test_candidate_must_compile_with_same_options(checker, monkeypatch):
    compiler = Mock(side_effect=[None, pipeline.CompilerError("candidate failed")])
    monkeypatch.setattr(pipeline, "check_compiles", compiler)
    checker.return_value = diagnostics("SPACE")
    flags = ("-Iinclude", "-DDEBUG")
    with pytest.raises(pipeline.ProcessingError, match="candidate failed"):
        pipeline.process("src/x.c", SOURCE, flags)
    assert [c.args for c in compiler.call_args_list] == [
        ("src/x.c", data, flags) for data in (SOURCE, OUTPUT)
    ]
    checker.assert_called_once_with("src/x.c", SOURCE)


def test_clean_file_skips_formatting(checker, monkeypatch):
    checker.return_value = []
    monkeypatch.setattr(pipeline, "format_source", Mock(side_effect=AssertionError))
    assert pipeline.process("x.c", SOURCE).output == SOURCE


def test_reduced_count_retains_remaining_diagnostics(checker):
    after = diagnostics("SPACE", "INVALID_HEADER")
    checker.side_effect = [diagnostics("SPACE", "SPACE", "INVALID_HEADER"), after]
    assert pipeline.process("x.h", SOURCE) == pipeline.Result(OUTPUT, after)
    checker.assert_called_with("x.h", OUTPUT)


@pytest.mark.parametrize("after", [("NEW_ERROR",), ("HEADER", "HEADER")])
def test_rejects_regressions_even_if_total_improves(checker, after):
    checker.side_effect = [diagnostics("SPACE", "SPACE", "HEADER"), diagnostics(*after)]
    with pytest.raises(pipeline.ProcessingError, match="increased"):
        pipeline.process("x.c", SOURCE)


def test_no_gain_preserves_original(checker):
    checker.return_value = diagnostics("HEADER")
    assert pipeline.process("x.c", SOURCE).output == SOURCE


def test_unstable_output_rejected(checker, monkeypatch):
    checker.side_effect = [diagnostics("SPACE"), []]
    monkeypatch.setattr(pipeline, "format_source", Mock(side_effect=[OUTPUT, SOURCE]))
    with pytest.raises(pipeline.ProcessingError, match="stable"):
        pipeline.process("x.c", SOURCE)


def test_checker_failure_never_returns_candidate(checker):
    checker.side_effect = [diagnostics("SPACE"), pipeline.CheckerError("broken")]
    with pytest.raises(pipeline.ProcessingError, match="broken"):
        pipeline.process("x.c", SOURCE)


def test_changed_token_rejected_before_recheck(checker, monkeypatch):
    checker.return_value = diagnostics("SPACE")
    monkeypatch.setattr(pipeline, "format_source", lambda _: b"int\ty;\n")
    with pytest.raises(pipeline.ProcessingError):
        pipeline.process("x.c", SOURCE)
    assert checker.call_count == 1

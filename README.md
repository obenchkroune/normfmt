# normfmt

Preview and apply whitespace fixes to C source and header files using
[the 42 Norm v4.1](https://github.com/obenchkroune/normfmt/blob/main/en.norm.pdf).
`normfmt` uses Tree-sitter C for syntax
and checks proposed edits with Norminette 3.3.60.

## Installation

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and a
C compiler such as GCC or Clang on Linux or macOS. Use Python 3.12 or later.
To install the published package:

```sh
uv tool install normfmt
```

To install from a local checkout instead, run `uv tool install .` in the
repository root. Run `uv tool update-shell` if the command isn't on your PATH.

## Usage

```sh
normfmt --help
normfmt path/to/main.c           # preview a unified diff
normfmt --check path/to/src/     # check without writing
normfmt --write path/to/src/     # apply validated changes
```

Pass one or more files or directories. Directory searches include `.c` and `.h`
files recursively, skipping symlinks, `.git` and `.venv`. `--check` lists files
that would change on stderr. Review the preview and keep a backup or commit your work
before using `--write`. Files are processed independently.

| Exit | Meaning |
| --- | --- |
| 0 | Clean, or all reported issues fixed by `--write` |
| 1 | Changes pending or Norminette findings remain |
| 2 | Compilation, usage, file, tool or validation error |

For example, a file with trailing spaces and no 42 header can have the spaces
removed and still exit with code 1. Add the header using your editor's
42 header command. The formatter never invents author details.

### Functions longer than 25 lines

`normfmt` reports the function name at the closing brace:

```text
parse_port.c:41:1: TOO_MANY_LINES: Function 'parse_port' has more than 25 lines. Refactor it manually.
```

The limit excludes the function's own braces. `--write` can fix spacing
while leaving this diagnostic in place (exit 1). It never splits functions.
If expanding compact code would introduce a new length violation, validation
rejects the proposed edit and keeps the original file (exit 2).

## Compilation errors

Every mode checks each input with `cc -fsyntax-only` before running Norminette
or proposing changes. If compilation fails, `normfmt` prints the compiler
diagnostic, skips that file and continues with the others. Changed output
must also pass the compiler check. The command never links or runs the program.

Each `.c` or `.h` file is checked independently. For projects with custom
include paths, macros or compiler settings, match the build environment:

```sh
CC=clang normfmt -I include -D DEBUG=1 src/
```

`-I` and `-D` can be repeated. Missing headers and headers that depend on
declarations from another file can cause the check to fail. Warnings follow
your compiler settings. Linker and project-wide build errors require a full build.

## What gets written

For example, this compact function:

```c
int calc(int a,int b){int result;result=a+b;return (result);}
```

should become:

```c
int	calc(int a, int b)
{
	int	result;

	result = a + b;
	return (result);
}
```

Use four-column tab stops to view the output.

Already compliant files stay unchanged. For other files, the formatter
compares C syntax and token spellings before and after the proposed edits.
It requires fewer Norminette findings, no increase in any diagnostic code,
and identical output on a second formatting pass. If a proposed edit adds
a finding, the whole file is left alone.

These checks cannot guarantee equivalent behavior after C preprocessing,
especially with macros from external headers. Review diffs and run your
project’s build and tests. Renaming symbols, inserting parentheses around
return expressions, rewriting loops, splitting functions and other token
changes are outside the scope of the whitespace formatter.

## Development

Use Python 3.12 and a C compiler (`cc`) for the integration fixtures.
Integration tests call the pinned Norminette Python package directly on
compilable files in `tests/fixtures/input/` before and after formatting.
Formatted files must pass Norminette except for explicitly listed manual
findings. Tests also check token preservation, compilation and second-pass
stability. The suite runs `tests/fixtures/runtime.c`
against eight reviewed algorithms before and after formatting. Only the
test suite runs the fixture programs. The `functions/`, `limits/` and
`rejected/` directories contain boundary cases and compile failures.

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv build
```

To add a formatting case, place a compilable `.c` or `.h` file with formatting
violations in `tests/fixtures/input/`. Pytest discovers it automatically.
Document any unavoidable findings in `MANUAL` in `tests/test_integration.py`.

"""Discover C sources, preview validated edits, or apply them atomically."""

import argparse
import difflib
import io
import os
import stat
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

from .pipeline import ProcessingError, process


def _discover(paths: list[Path]) -> tuple[list[Path], bool]:
    files: dict[Path, Path] = {}
    failed = False

    def visit(path: Path, explicit: bool = False) -> None:
        nonlocal failed
        try:
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                return
            if stat.S_ISDIR(mode):
                if path.name not in {".git", ".venv"}:
                    for child in sorted(path.iterdir()):
                        visit(child)
            elif stat.S_ISREG(mode) and path.suffix in {".c", ".h"}:
                files.setdefault(path.absolute(), path)
            elif explicit:
                raise OSError("expected a .c file, .h file or directory")
        except OSError as error:
            print(f"{path}: {error}", file=sys.stderr)
            failed = True

    for path in paths:
        visit(path, explicit=True)
    return [files[key] for key in sorted(files)], failed


def _read(path: Path) -> tuple[bytes, os.stat_result]:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise OSError("expected a regular file")
        return file.read(), info


def _version(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
        info.st_mode,
    )


def _write(path: Path, output: bytes, original: os.stat_result) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete_on_close=False) as temp:
        temp.write(output)
        temp.flush()
        os.fchmod(temp.fileno(), stat.S_IMODE(original.st_mode))
        os.fsync(temp.fileno())
        temp.close()
        if _version(path.lstat()) != _version(original):
            raise OSError("file changed since it was read; refusing to overwrite")
        os.replace(temp.name, path)


def _preview(path: Path, source: bytes, output: bytes) -> None:
    name = os.fsencode(path)
    diff = difflib.diff_bytes(
        difflib.unified_diff,
        io.BytesIO(source).readlines(),
        io.BytesIO(output).readlines(),
        b"a/" + name,
        b"b/" + name,
    )
    for line in diff:
        sys.stdout.buffer.write(line)
        if not line.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n\\ No newline at end of file\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="normfmt",
        description="Preview formatting changes to .c and .h files as a unified diff.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('normfmt')}"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="check without printing diffs"
    )
    mode.add_argument("--write", action="store_true", help="apply validated changes")
    parser.add_argument(
        "-I",
        action="append",
        default=[],
        metavar="DIR",
        help="add an include directory",
    )
    parser.add_argument(
        "-D", action="append", default=[], metavar="NAME[=VALUE]", help="define a macro"
    )
    parser.add_argument("paths", nargs="+", type=Path, help="files or directories")
    args = parser.parse_args()
    flags = tuple(f"-I{d}" for d in args.I) + tuple(f"-D{d}" for d in args.D)

    files, failed = _discover(args.paths)
    status = 2 if failed else 0
    for path in files:
        try:
            source, info = _read(path)
            result = process(str(path), source, flags)
            if result.output != source:
                if args.write:
                    _write(path, result.output, info)
                else:
                    status = max(status, 1)
                    if args.check:
                        print(f"{path}: would reformat", file=sys.stderr)
                    else:
                        _preview(path, source, result.output)
            for diag in result.diagnostics:
                print(
                    f"{path}:{diag.line}:{diag.column}: {diag.code}: {diag.message}",
                    file=sys.stderr,
                )
                status = max(status, 1)
        except (OSError, ProcessingError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 2
    return status

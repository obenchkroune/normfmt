"""Check C source snapshots without linking or executing them."""

import os
import shlex
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


class CompilerError(Exception):
    """The compiler rejected the source or could not check it."""


def check_compiles(filename: str, source: bytes, flags: tuple[str, ...] = ()) -> None:
    """Check the supplied bytes, resolving quoted includes beside the input."""
    try:
        compiler = shlex.split(os.environ.get("CC", "cc"))
    except ValueError as exc:
        raise CompilerError(f"Invalid CC: {exc}") from exc
    if not compiler or not compiler[0]:
        raise CompilerError("Invalid CC: expected a compiler command")

    try:
        # stdin searches the working directory before -iquote. An isolated
        # snapshot avoids accidentally selecting an unrelated local header.
        with TemporaryDirectory() as directory:
            snapshot = Path(directory) / Path(filename).name
            snapshot.write_bytes(source)
            result = subprocess.run(
                [
                    *compiler,
                    "-iquote",
                    str(Path(filename).parent.absolute()),
                    *flags,
                    "-fsyntax-only",
                    "-x",
                    "c",
                    str(snapshot),
                ],
                capture_output=True,
                check=False,
                timeout=30,
            )
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise CompilerError(f"Could not run C compiler {compiler[0]!r}: {exc}") from exc

    if result.returncode:
        details = result.stderr.decode(errors="replace").rstrip()
        message = f"C compiler exited with {result.returncode}"
        if details:
            message += "\n" + details.replace(str(snapshot), filename)
        raise CompilerError(message)

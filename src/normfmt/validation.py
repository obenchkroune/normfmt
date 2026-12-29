"""Independent safety checks for whitespace-only C formatting."""

import re
from collections.abc import Iterator
from itertools import zip_longest

import tree_sitter_c
from tree_sitter import Language, Node, Parser


class ValidationError(ValueError):
    """The proposed formatting could change the meaning of the source."""


_C = Language(tree_sitter_c.language())
_ATOMIC = {"comment", "string_literal", "char_literal", "system_lib_string"}
_NEWLINE = re.compile(rb"\r\n?|\n")
_SPLICE = re.compile(rb"(?:\\|\?\?/)[ \t]*\r?\n$")
_LINE_SENSITIVE = re.compile(rb"\b__LINE__\b|#[ \t]*(?:line\b|\d)")


def _check_endings(original: bytes, candidate: bytes) -> None:
    before = _NEWLINE.findall(original)
    after = _NEWLINE.findall(candidate)
    # In a mixed-ending file there is no unambiguous style for inserted lines.
    if before != after and (
        len(set(before)) > 1 or set(after) - (set(before) or {b"\n"})
    ):
        raise ValidationError("line ending style changed")


def _protected_lines(source: bytes) -> Iterator[bytes]:
    continued = False
    for line in source.splitlines(keepends=True):
        splice = bool(_SPLICE.search(line))
        if continued or splice or line.lstrip().startswith((b"#", b"%:", b"??=")):
            yield line
        continued = splice


def _walk(root: Node) -> Iterator[Node]:
    """Preorder plus child counts encodes nesting, including anonymous tokens."""
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        if node.type not in _ATOMIC:
            stack.extend(reversed(node.children))


def _signature(source: bytes, label: str, sensitive: bool) -> Iterator[tuple]:
    root = Parser(_C).parse(source).root_node
    if root.has_error:
        raise ValidationError(f"malformed C syntax in {label}")

    end = 0
    previous = None
    previous_end = 0
    macro_depth = 0
    for node in _walk(root):
        yield node.type, node.child_count
        if node.child_count and node.type not in _ATOMIC:
            continue
        if node.type == "translation_unit":
            continue  # Empty or whitespace-only file.

        gap = source[end : node.start_byte]
        text = source[node.start_byte : node.end_byte]
        end = node.end_byte
        # Tree-sitter can skip bytes such as backslash-newlines and a BOM.
        # Keep any such gap intact, at the same token boundary.
        yield text, gap if gap.strip(b" \t\r\n") else None
        if sensitive:
            yield (node.start_point.row,)
        if text.startswith(b"#"):
            # A directive can also follow a block comment on the same line.
            start = source.rfind(b"\n", 0, node.start_byte) + 1
            stop = source.find(b"\n", node.start_byte)
            yield (source[start : stop + 1 if stop >= 0 else None],)

        # A function-like macro may come from an unseen header. Stringification
        # collapses runs of whitespace to one space, but observes its presence.
        if node.type == "comment":
            continue
        if macro_depth:
            if macro_depth > 1 or (previous != "(" and text != b")"):
                # Comments between tokens also become whitespace in phase 3.
                yield (node.start_byte != previous_end,)
            if text == b"(":
                macro_depth += 1
            elif text == b")":
                macro_depth -= 1
        elif (
            text == b"("
            and previous in {"identifier", "type_identifier"}
            and node.parent.type != "parameter_list"
        ):
            macro_depth = 1
        previous = node.type
        previous_end = end

    tail = source[end:]
    yield (tail if tail.strip(b" \t\r\n") else None,)


def validate(original: bytes, candidate: bytes) -> None:
    """Raise ValidationError unless both sources pass the safety checks."""
    _check_endings(original, candidate)
    if list(_protected_lines(original)) != list(_protected_lines(candidate)):
        raise ValidationError("preprocessor directive or continued line changed")
    sensitive = bool(_LINE_SENSITIVE.search(original))
    before = _signature(original, "original", sensitive)
    after = _signature(candidate, "candidate", sensitive)
    for left, right in zip_longest(before, after):
        if left != right:
            raise ValidationError(
                "C syntax, token spelling or sensitive spacing changed"
            )

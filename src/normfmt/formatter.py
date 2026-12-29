"""Plan C whitespace edits using the original tree's byte offsets."""

import re
from dataclasses import dataclass

import tree_sitter_c
from tree_sitter import Language, Node, Parser

_C = Language(tree_sitter_c.language())
_BLOCKS = {"compound_statement", "field_declaration_list", "enumerator_list"}
_DECLS = {"declaration", "field_declaration", "type_definition"}
_TYPES = {"struct_specifier", "enum_specifier", "union_specifier"}
_CONTROLS = {
    "if_statement",
    "else_clause",
    "while_statement",
    "for_statement",
    "do_statement",
    "switch_statement",
}
_OPAQUE = {"comment", "string_literal", "char_literal", "system_lib_string"}
_PREFIX = {
    "unary_expression",
    "pointer_expression",
    "pointer_declarator",
    "abstract_pointer_declarator",
}


@dataclass
class _Token:
    node: Node
    depth: int
    argument: bool = False
    gap: bytes = b""

    @property
    def parent(self):
        return self.node.parent.type

    @property
    def infix(self):
        return self.parent in {"binary_expression", "assignment_expression"} and (
            self.node.parent.child_by_field_name("operator") == self.node
        )


def _space(left: _Token, right: _Token) -> bytes:
    a, b = left.node.type, right.node.type
    if a in {"return", "break", "continue"}:
        return b" "
    if b in {",", ";", ")", "]", ".", "->"} or a in {"(", "[", ".", "->"}:
        return b""
    if (
        b == "["
        or (a == "sizeof" and b == "(")
        or (
            b == "("
            and right.parent
            in {
                "argument_list",
                "parameter_list",
                "sizeof_expression",
            }
        )
    ):
        return b""
    if a == ")" and left.parent == "cast_expression":
        return b""
    if a in {"++", "--"} and left.node == left.node.parent.children[0]:
        return b""
    if b in {"++", "--"} and right.node == right.node.parent.children[-1]:
        return b""
    if left.parent in _PREFIX and not left.node.is_named:
        # Don't turn two unary signs into an increment/decrement or &&.
        if a in {"+", "-", "&"} and right.node.text.startswith(a.encode()):
            return b" "
        return b""
    if a == "{" or b == "}":
        return b""
    return b" "


def _protected_rows(source: bytes) -> set[int]:
    rows = set()
    for i, line in enumerate(source.split(b"\n")):
        if line.lstrip().startswith((b"#", b"%:", b"??=")):
            rows.add(i)
        if line.rstrip().endswith((b"\\", b"??/")):
            rows.update((i, i + 1))
    return rows


class _Layout:
    def __init__(self, source: bytes):
        self.source = source
        self.nl = b"\r\n" if b"\r\n" in source else b"\n"
        self.protected = _protected_rows(source)
        self.macros = set(re.findall(rb"(?m)^[ \t]*#[ \t]*define\s+(\w+)", source))
        self.tokens: list[_Token] = []
        self.breaks: dict[int, int] = {}
        self.tabs: dict[int, bytes] = {}

    def align(self, scope: Node):
        widths = {}
        for decl in scope.named_children:
            if decl.type in _TYPES and not decl.child_by_field_name("body"):
                if name := decl.child_by_field_name("name"):
                    widths[name.start_byte] = len(decl.children[0].text) // 4
                continue
            if decl.type not in _DECLS | {"function_definition"}:
                continue
            name = decl.child_by_field_name("declarator")
            if not name:
                continue
            if decl.type == "function_definition":
                self.tabs[name.start_byte] = b"\t"
                continue
            prefix = self.source[decl.start_byte : name.start_byte]
            if b"{" in prefix:
                self.tabs[name.start_byte] = b"\t"
                continue
            if b"/*" in prefix:
                continue
            widths[name.start_byte] = len(b" ".join(prefix.split())) // 4
        target = max(widths.values(), default=0) + 1
        for offset, width in widths.items():
            self.tabs[offset] = b"\t" * (target - width)

    def walk(self, node: Node, depth: int = 0, argument: bool = False):
        kind = node.type
        if kind.startswith("#"):
            self.protected.add(node.start_point.row)
        if kind == "call_expression":
            callee = node.child_by_field_name("function")
            if callee and (callee.text in self.macros or callee.text.isupper()):
                self.tokens.append(_Token(node, depth, argument))
                return
        if not node.child_count or kind in _OPAQUE:
            if node.text.strip():
                self.tokens.append(_Token(node, depth, argument))
            return
        top = kind == "translation_unit" or kind.startswith("preproc_")
        if top or kind in _BLOCKS:
            self.align(node)
        previous = None
        for child in node.children:
            subdepth = depth
            start = child.start_byte
            c = child.type
            if kind in _BLOCKS:
                if c not in {"{", "}"}:
                    subdepth += 1
                if c not in {",", "comment"}:
                    blank = (
                        kind == "compound_statement"
                        and previous in _DECLS
                        and c not in _DECLS | {"}"}
                    )
                    self.breaks[start] = 2 if blank else 1
            elif top and (
                c in _DECLS | _TYPES
                or c == "function_definition"
                or c.endswith("_statement")
            ):
                self.breaks[start] = 2 if previous == "function_definition" else 1
            elif c == "else_clause":
                self.breaks[start] = 1
            elif (
                kind in _CONTROLS
                and c.endswith("_statement")
                and c != "compound_statement"
                and not (kind == "else_clause" and c == "if_statement")
            ):
                self.breaks[start] = 1
                subdepth += 1
            self.walk(child, subdepth, argument or kind == "argument_list")
            previous = c

    def gap(self, left: _Token | None, right: _Token, old: bytes) -> bytes:
        node = right.node
        row = node.start_point.row
        indent = b"\t" * right.depth
        if row in self.protected:
            if left and left.node.end_point.row not in self.protected and b"\n" in old:
                # Strip trailing whitespace from ordinary code, keeping the
                # directive's leading whitespace and its entire line intact.
                _, _, prefix = old.rpartition(b"\n")
                gap = self.nl * min(old.count(b"\n"), 2) + prefix
                return (
                    gap.removeprefix(b"\r") if left.node.text.endswith(b"\r") else gap
                )
            return old
        if left is None:
            return indent
        prev = left.node
        if prev.end_point.row in self.protected:
            return old.rstrip(b" \t") + indent if b"\n" in old else old
        if "comment" in {prev.type, node.type}:
            if b"\n" not in old:
                return old
            gap = self.nl * min(old.count(b"\n"), 2) + indent
            return gap.removeprefix(b"\r") if prev.text.endswith(b"\r") else gap
        if count := self.breaks.get(node.start_byte):
            if (
                right.depth == 0
                and node.type not in {"{", "}"}
                and old.count(b"\n") > 1
            ):
                count = 2
            return self.nl * count + indent
        if node.start_byte in self.tabs:
            return self.tabs[node.start_byte]
        if b"\n" in old and (right.infix or prev.type == ","):
            return self.nl + indent + b"\t"
        return _space(left, right)

    def wrap(self):
        """Prefer the last expression boundary that fits on the current line."""
        column = 0
        split = None
        for i, token in enumerate(self.tokens):
            if b"\n" in token.gap:
                column = 0
                split = None
            elif (
                i
                and token.gap == b" "
                and (token.infix or self.tokens[i - 1].node.type == ",")
                and token.node.start_point.row not in self.protected
            ):
                split = i
            text = token.gap + token.node.text
            if b"\n" in text:
                column = 0
                split = None
                text = text.rsplit(b"\n", 1)[1]
            column += len((b" " * (column % 4) + text).expandtabs(4)) - column % 4
            if column > 80 and split is not None:
                first = self.tokens[split]
                first.gap = self.nl + b"\t" * (first.depth + 1)
                line = b"".join(t.gap + t.node.text for t in self.tokens[split : i + 1])
                column = len(line.split(b"\n")[-1].expandtabs(4))
                split = None

    def render(self) -> bytes:
        if not self.tokens:
            return (
                self.nl
                if self.source and not self.source.strip(b" \t\r\n")
                else self.source
            )
        end = 0
        left = None
        for token in self.tokens:
            old = self.source[end : token.node.start_byte]
            if old.strip(b" \t\r\n"):
                # Escaped newlines and other non-whitespace extras are immutable.
                token.gap = old
            else:
                token.gap = self.gap(left, token, old)
                # Even lowercase calls may be stringifying macros from headers.
                if (
                    left
                    and left.argument
                    and token.argument
                    and bool(token.gap) != bool(old)
                ):
                    token.gap = old
            end = token.node.end_byte
            left = token
        self.wrap()
        tail = self.source[end:]
        if left.node.end_point.row not in self.protected and not tail.strip(b" \t\r\n"):
            tail = b"\n" if left.node.text.endswith(b"\r") else self.nl
        result = bytearray(self.source)
        result[end:] = tail
        for i in reversed(range(len(self.tokens))):
            token = self.tokens[i]
            start = self.tokens[i - 1].node.end_byte if i else 0
            if start > token.node.start_byte:
                return self.source
            if token.gap != self.source[start : token.node.start_byte]:
                result[start : token.node.start_byte] = token.gap
        return bytes(result)


def _same_tree(a: Node, b: Node) -> bool:
    if a.type != b.type or a.child_count != b.child_count:
        return False
    if not a.child_count and a.type != "translation_unit":
        return a.text == b.text
    return all(_same_tree(x, y) for x, y in zip(a.children, b.children))


def format_source(source: bytes) -> bytes:
    """Return a whitespace-only formatting candidate, or the input if unsafe."""
    if (
        re.search(rb"\b__LINE__\b|#[ \t]*(?:line\b|\d)", source)
        or b"\0" in source
        or b"\r" in source.replace(b"\r\n", b"")
    ):
        return source
    if b"\r\n" in source and b"\n" in source.replace(b"\r\n", b""):
        return source
    parser = Parser(_C)
    root = parser.parse(source).root_node
    if root.has_error:
        return source
    try:
        layout = _Layout(source)
        layout.walk(root)
        candidate = layout.render()
        if candidate != source:
            after = parser.parse(candidate).root_node
            if after.has_error or not _same_tree(root, after):
                return source
        return candidate
    except RecursionError:
        return source

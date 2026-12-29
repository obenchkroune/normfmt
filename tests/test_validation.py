import pytest

from normfmt.validation import ValidationError, validate


@pytest.mark.parametrize(
    ("original", "candidate"),
    [
        (b"", b"\n"),
        (b"int x;  \r\n\t\r\n", b"int\tx;\r\n\r\n"),
        (b"int f(){return(0);  }", b"int f()\n{\n\treturn (0);\n}\n"),
        (b"int f(int a,int b);", b"int f(int a, int b);"),
        (b'#include "a.h"\nint x;  \n', b'#include "a.h"\nint x;\n'),
        (b"#ifndef H\nint x;  \n#endif\n", b"#ifndef H\nint x;\n#endif\n"),
        (b'char *s = "a  b";  \n', b'char *s = "a  b";\n'),
        (b"int x; /* note */  \n", b"int x; /* note */\n"),
        (b"int x = __LINE__;  \n", b"int x = __LINE__;\n"),
        (b"int x = f(a  + b);", b"int x = f(a + b);"),
        (b"int x = f(a/**/ + b);", b"int x = f(a/**/+ b);"),
        (b"int x = 1 + \\\n  2;\nint y;  \n", b"int x = 1 + \\\n  2;\nint y;\n"),
    ],
)
def test_safe_whitespace(original, candidate):
    assert validate(original, candidate) is None


@pytest.mark.parametrize(
    ("original", "candidate"),
    [
        (b"int x;", b"int y;"),
        (b"int x = 1;", b"int x = 01;"),
        (b"int x = a + b;", b"int x = a - b;"),
        (b"int x = a + +b;", b"int x = a++ + b;"),
        (b"int x = 1 + 2;", b"int x = (1 + 2);"),
        (b"int x;\r\n", b"int x;\n"),
        (b"int x;\nint y;\r\n", b"int x;\r\nint y;\n"),
        (b"/* 42  header */\n", b"/* 42 header */\n"),
        (b"int x; // note  \n", b"int x; // note\n"),
        (b'char *s = "a  b";', b'char *s = "a b";'),
        (b"char c = ' ';", b"char c = '\\t';"),
        (b"#define X 1  \n", b"#define X 1\n"),
        (b"/* note */ #define X  1\n", b"/* note */ #define X 1\n"),
        (b" #include <a.h>\n", b"#include <a.h>\n"),
        (b"#define X(a) (a)\n", b"#define X (a) (a)\n"),
        (b"#define X \\\r\n  1\r\n", b"#define X \\\r\n 1\r\n"),
        (b"int x = 1 + \\\n  2;\n", b"int x = 1 + \\\n 2;\n"),
        (b"int x = 1 + \\\n 2;", b"int x = 1 + 2;"),
        (b"// note \\  \nint x;\n", b"// note \\\nint x;\n"),
        (b"int x = __LINE__;\n", b"\nint x = __LINE__;\n"),
        (b"\nint x = __LINE__;", b"int x = __LINE__;\n"),
        (b"#line 5\nint x;\n", b"#line 5\n\nint x;\n"),
        (b"char *x = str(a+b);", b"char *x = str(a + b);"),
        (b"char *x = STR((a+b));", b"char *x = STR((a + b));"),
        (
            b"#define STR(x) #x\nchar *s = STR(a + b);\n",
            b"#define STR(x) #x\nchar *s = STR(a+b);\n",
        ),
    ],
)
def test_rejects_unsafe_change(original, candidate):
    with pytest.raises(ValidationError):
        validate(original, candidate)


@pytest.mark.parametrize("broken", [b"int x", b"int x = ;", b"int f( {"])
def test_rejects_malformed_trees_even_if_unchanged(broken):
    with pytest.raises(ValidationError, match="original"):
        validate(broken, broken)
    with pytest.raises(ValidationError, match="candidate"):
        validate(b"int x;", broken)

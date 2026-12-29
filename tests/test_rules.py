"""Byte-exact, idempotent examples for the five whitespace rule families."""

import pytest

from normfmt.formatter import format_source


def assert_format(source: bytes, expected: bytes) -> None:
    assert format_source(source) == expected
    assert format_source(expected) == expected


@pytest.mark.parametrize("nl", [b"\n", b"\r\n"])
def test_whitespace_and_line_endings(nl):
    source = nl.join([b"int\tf(void) ", b"{", b"  \t", b"    return (0);  ", b"}"])
    assert_format(source, nl.join([b"int\tf(void)", b"{", b"\treturn (0);", b"}", b""]))
    assert_format(b" \t" + nl, nl)


def test_nested_blocks_and_function_separator():
    assert_format(
        b"void f(void){int i;char * str;while (i<3){if(str[i])i++;else break;}"
        b"\n\nreturn;\n\n}int g(void){return (0);}",
        b"void\tf(void)\n{\n\tint\t\ti;\n\tchar\t*str;\n\n"
        b"\twhile (i < 3)\n\t{\n\t\tif (str[i])\n\t\t\ti++;\n"
        b"\t\telse\n\t\t\tbreak ;\n\t}\n\treturn ;\n}\n\n"
        b"int\tg(void)\n{\n\treturn (0);\n}\n",
    )


def test_aggregate_and_type_braces():
    assert_format(
        b"typedef struct s_item{int i;char *s;}t_item;\n"
        b"void f(void){const int ids[]={1,2,3};x=ids[1];}",
        b"typedef struct s_item\n{\n\tint\t\ti;\n\tchar\t*s;\n}\tt_item;\n"
        b"void\tf(void)\n{\n\tconst int\tids[] = {1, 2, 3};\n\n\tx = ids[1];\n}\n",
    )


def test_operators_depend_on_syntax():
    assert_format(
        b"int f(int * p,int b){int * x;x=&b;*p= *x*b+-b;if(!*p&&b!=0)++b;"
        b"return(sizeof(*p)+b);}",
        b"int\tf(int *p, int b)\n{\n\tint\t*x;\n\n\tx = &b;\n\t*p = *x * b + -b;\n"
        b"\tif (!*p && b != 0)\n\t\t++b;\n\treturn (sizeof(*p) + b);\n}\n",
    )
    assert_format(
        b"int f(int a){return (- -a);}",
        b"int\tf(int a)\n{\n\treturn (- -a);\n}\n",
    )


def test_prototypes_inside_guard():
    prefix = b"#ifndef SAMPLE_H\n# define SAMPLE_H\n\n"
    suffix = b"\n\n#endif\n"
    assert_format(
        prefix + b"int * f(int a,char * b);  \nchar ** g(void);  " + suffix,
        prefix + b"int\t\t*f(int a, char *b);\nchar\t**g(void);" + suffix,
    )


def test_alignment_is_local_to_each_function():
    assert_format(
        b"void f(void){unsigned long count;int i;}void g(void){int j;}",
        b"void\tf(void)\n{\n\tunsigned long\tcount;\n\tint\t\t\t\ti;\n}\n\n"
        b"void\tg(void)\n{\n\tint\tj;\n}\n",
    )


def test_operator_wrap_uses_visual_columns():
    name = b"a" * 33
    source = b"int f(void){return (" + name + b"+" + name + b");}"
    expected = b"int\tf(void)\n{\n\treturn (" + name + b"\n\t\t+ " + name + b");\n}\n"
    assert_format(source, expected)
    assert all(len(line.expandtabs(4)) <= 80 for line in expected.splitlines())


def test_long_literal_has_no_break_point():
    literal = b'"' + b"a  b" * 30 + b'"'
    assert_format(
        b"char *f(void){return (" + literal + b");}",
        b"char\t*f(void)\n{\n\treturn (" + literal + b");\n}\n",
    )


def test_comments_literals_and_crlf():
    header = b"/*  keep  \r\n *   this  */\r\n\r\n"
    assert_format(
        header + b"char*x=\"a   b\";  //  keep  \r\nchar c=' ';\r\n",
        header + b"char\t*x = \"a   b\";  //  keep  \r\nchar\tc = ' ';\r\n",
    )


def test_macro_invocations_and_splices():
    prefix = b"# define stringify(x) #x\n#define INC(x) \\\n    ((x) + 1)   \n"
    continued = b"  x = x + \\\n    2;  \n"
    assert_format(
        prefix
        + b"void f(void){\n"
        + continued
        + b"stringify(a +b);PRINT(a+b);unknown(a+b);}",
        prefix
        + b"void\tf(void)\n{\n"
        + continued
        + b"\tstringify(a +b);\n\tPRINT(a+b);\n\tunknown(a+b);\n}\n",
    )


@pytest.mark.parametrize(
    "source",
    [
        b"",
        b"int broken( {  \n",
        b"int f(void){return (__LINE__);}",
        b"#line 123\nint g(void){return (1);}",
        b"int x;\r\nint y;\n",
        b"int x;\0int y;",
        b"#define X   42  \n",
    ],
)
def test_unsafe_or_protected_input(source):
    assert_format(source, source)

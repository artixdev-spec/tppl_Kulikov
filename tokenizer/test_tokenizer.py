import sys
import runpy

import pytest

from main import Lexer, LexicalError, main

def test_identifiers():
    assert Lexer("hello_123 _x abc").tokenizer() == [
        ("IDENT", "hello_123", 1, 1),
        ("IDENT", "_x", 1, 11),
        ("IDENT", "abc", 1, 14),
    ]


@pytest.mark.parametrize(
    "word", ["if", "else", "while", "return", "for", "def"]
)
def test_keywords(word):
    assert Lexer(word).tokenizer() == [
        ("KEYWORD", word, 1, 1)
    ]


def test_integer():
    assert Lexer("123").tokenizer() == [
        ("INT", "123", 1, 1)
    ]


def test_float():
    assert Lexer("3.14").tokenizer() == [
        ("FLOAT", "3.14", 1, 1)
    ]


@pytest.mark.parametrize(
    "operator",
    ["+", "-", "*", "/", "=", "<", ">", "==", "<=", ">="]
)
def test_operators(operator):
    assert Lexer(operator).tokenizer() == [
        ("OP", operator, 1, 1)
    ]


@pytest.mark.parametrize(
    "separator", ["(", ")", "{", "}", ",", ";"]
)
def test_separators(separator):
    assert Lexer(separator).tokenizer() == [
        ("SEP", separator, 1, 1)
    ]


def test_string():
    assert Lexer('"hello"').tokenizer() == [
        ("STRING", '"hello"', 1, 1)
    ]


def test_comment():
    assert Lexer("x # comment\ny").tokenizer() == [
        ("IDENT", "x", 1, 1),
        ("IDENT", "y", 2, 1),
    ]


def test_comment_at_end():
    assert Lexer("# comment").tokenizer() == []


def test_whitespace():
    assert Lexer(" \t\n").tokenizer() == []


def test_empty_source():
    assert Lexer("").tokenizer() == []


def test_multiline():
    assert Lexer("x\n  y").tokenizer() == [
        ("IDENT", "x", 1, 1),
        ("IDENT", "y", 2, 3),
    ]


def test_unexpected_character():
    with pytest.raises(LexicalError) as error:
        Lexer("a @ b").tokenizer()

    assert str(error.value) == (
        "1:3: lexical: unexpected character '@'"
    )


def test_unterminated_string():
    with pytest.raises(LexicalError):
        Lexer('"hello').tokenizer()


@pytest.mark.parametrize("source", ["12.", "12.a"])
def test_invalid_float(source):
    with pytest.raises(LexicalError):
        Lexer(source).tokenizer()


def test_main_success(tmp_path, monkeypatch, capsys):
    file = tmp_path / "input.txt"
    file.write_text("x = 25", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 0
    assert capsys.readouterr().out == (
        "(IDENT, x, 1:1)\n"
        "(OP, =, 1:3)\n"
        "(INT, 25, 1:5)\n"
    )


def test_main_lexical_error(tmp_path, monkeypatch, capsys):
    file = tmp_path / "input.txt"
    file.write_text("a @ b", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1
    assert capsys.readouterr().err == (
        f"{file}:1:3: lexical: unexpected character '@'\n"
    )


def test_main_missing_argument(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])

    assert main() == 2
    assert "Usage:" in capsys.readouterr().err


def test_main_missing_file(tmp_path, monkeypatch, capsys):
    file = tmp_path / "missing.txt"

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1
    assert capsys.readouterr().err != ""


def test_main_invalid_encoding(tmp_path, monkeypatch):
    file = tmp_path / "input.txt"
    file.write_bytes(b"\xff\xfe")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1


def test_script_entrypoint(tmp_path, monkeypatch):
    file = tmp_path / "input.txt"
    file.write_text("123", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    with pytest.raises(SystemExit) as error:
        runpy.run_module("main", run_name="__main__")

    assert error.value.code == 0
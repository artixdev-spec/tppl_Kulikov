import sys
import runpy
import pytest

from main import (
    Lexer,
    Parser,
    Interpreter,
    LexicalError,
    SyntaxError,
    RuntimeError,
    main,
)


def execute(source):
    tokens = Lexer(source).tokenizer()
    tree = Parser(tokens).program()
    return Interpreter().interpret(tree)


def test_empty_program():
    assert execute("BEGIN END.") == {}


def test_empty_statements():
    assert execute("BEGIN ; ; END.") == {}


def test_arithmetic():
    source = """
    BEGIN
        x := 2 + 3 * (2 + 3);
        y := 2 / 2 - 2 + 3 * ((1 + 1) + (1 + 1));
    END.
    """
    assert execute(source) == {"x": 17, "y": 11.0}


def test_nested_block():
    source = """
    BEGIN
        y := 2;
        BEGIN
            a := 3;
            a := a;
            b := 10 + a + 10 * y / 4;
            c := a - b
        END;
        x := 11;
    END.
    """
    assert execute(source) == {"x": 11, "y": 2}


def test_unary_operators():
    assert execute("BEGIN a := -7 / 2; b := +3 * -2; END.") == {
        "a": -3.5,
        "b": -6,
    }


def test_float_numbers():
    source = """
    BEGIN
        a := 1.5;
        b := a * 2;
        c := 1 / 4;
        d := a + 1;
        e := 4 / 2
    END.
    """
    result = execute(source)

    assert result == {
        "a": 1.5,
        "b": 3.0,
        "c": 0.25,
        "d": 2.5,
        "e": 2.0,
    }

    assert all(type(value) is float for value in result.values())


def test_outer_scope():
    source = """
    BEGIN
        x := 1;
        BEGIN
            x := x + 1;
            y := 10
        END;
        z := x
    END.
    """
    assert execute(source) == {"x": 2, "z": 2}


def test_case_insensitive_keywords():
    assert execute("Begin x := 5; eNd.") == {"x": 5}


def test_case_sensitive_variables():
    assert execute("BEGIN x := 1; X := 2 END.") == {
        "x": 1,
        "X": 2,
    }


def test_underscore():
    assert execute("BEGIN _ := 5 END.") == {"_": 5}


def test_left_associativity():
    assert execute("BEGIN x := 10 - 5 - 2 END.") == {"x": 3}


def test_division_associativity():
    assert execute("BEGIN x := 20 / 2 / 2 END.") == {"x": 5.0}


def test_multiple_unary():
    assert execute("BEGIN x := --5 END.") == {"x": 5}


def test_integer_type():
    result = execute("BEGIN x := 2 + 3 * 4 END.")
    assert type(result["x"]) is int


def test_local_variable_disappears():
    with pytest.raises(RuntimeError, match="undefined variable"):
        execute("BEGIN BEGIN x := 1 END; y := x END.")


@pytest.mark.parametrize("source", [
    "BEGIN x := @ END.",
    "BEGIN x : 1 END.",
    "BEGIN abc := 1 END.",
    "BEGIN # comment END.",
])
def test_lexical_errors(source):
    with pytest.raises(LexicalError):
        execute(source)


@pytest.mark.parametrize("source", [
    "",
    "BEGIN",
    "BEGIN END",
    "BEGIN END. 1",
    "BEGIN x := END.",
    "BEGIN x := (1 + 2 END.",
    "BEGIN x 1 END.",
    "BEGIN x := 1 y := 2 END.",
    "BEGIN x := 1 BEGIN END END.",
    "BEGIN x := *2 END.",
    "BEGIN x := .5 END.",
    "BEGIN x := 5. END.",
])
def test_syntax_errors(source):
    with pytest.raises(SyntaxError):
        execute(source)


def test_undefined_variable():
    with pytest.raises(RuntimeError, match="undefined variable 'y'"):
        execute("BEGIN x := y + 1 END.")


@pytest.mark.parametrize("zero", ["0", "0.0", "(2 - 2)"])
def test_division_by_zero(zero):
    with pytest.raises(RuntimeError, match="division by zero"):
        execute(f"BEGIN x := 1 / {zero} END.")


def test_lexer_number_and_dot():
    assert Lexer("5.").tokenizer() == [
        ("NUMBER", "5", 1, 1),
        ("DOT", ".", 1, 2),
        ("EOF", "", 1, 3),
    ]


def test_lexer_dot_and_number():
    assert Lexer(".5").tokenizer() == [
        ("DOT", ".", 1, 1),
        ("NUMBER", "5", 1, 2),
        ("EOF", "", 1, 3),
    ]


def test_eof_position():
    assert Lexer("BEGIN\n").tokenizer()[-1] == (
        "EOF", "", 2, 1
    )


def test_main_success(tmp_path, monkeypatch, capsys):
    file = tmp_path / "input.pas"
    file.write_text("BEGIN y := 2; x := 1 END.", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 0
    captured = capsys.readouterr()

    assert captured.out == '{"x": 1, "y": 2}\n'
    assert captured.err == ""


@pytest.mark.parametrize("source, category", [
    ("BEGIN x := @ END.", "lexical"),
    ("BEGIN END", "syntax"),
    ("BEGIN x := y END.", "runtime"),
])
def test_main_errors(tmp_path, monkeypatch, capsys, source, category):
    file = tmp_path / "input.pas"
    file.write_text(source, encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1

    captured = capsys.readouterr()
    assert f": {category}: " in captured.err
    assert captured.out == ""


def test_missing_argument(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])

    assert main() == 1
    assert capsys.readouterr().err != ""


def test_missing_file(tmp_path, monkeypatch, capsys):
    file = tmp_path / "missing.pas"

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1
    assert capsys.readouterr().err != ""


def test_invalid_encoding(tmp_path, monkeypatch):
    file = tmp_path / "input.pas"
    file.write_bytes(b"\xff\xfe")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    assert main() == 1


def test_script_entrypoint(tmp_path, monkeypatch):
    file = tmp_path / "input.pas"
    file.write_text("BEGIN END.", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["main.py", str(file)])

    with pytest.raises(SystemExit) as error:
        runpy.run_module("main", run_name="__main__")

    assert error.value.code == 0
def test_unknown_expression():
    interpreter = Interpreter()

    with pytest.raises(ValueError, match="Unknown expression"):
        interpreter.evaluate(("UNKNOWN",))


def test_unknown_operator():
    interpreter = Interpreter()

    node = (
        "BINOP",
        "%",
        ("NUMBER", 10),
        ("NUMBER", 2),
        1, 1
    )

    with pytest.raises(ValueError, match="Unknown operator"):
        interpreter.evaluate(node)


def test_unknown_statement():
    interpreter = Interpreter()

    with pytest.raises(ValueError, match="Unknown statement"):
        interpreter.execute(("UNKNOWN",))
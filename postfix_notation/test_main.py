from main import Stack
import pytest
from main import Stack, StackMachine
import runpy
import sys
from main import main
def test_stack_creation():
    stack = Stack()

    assert stack.size() == 0
def test_stack_push():
    stack=Stack()
    stack.push(10)
    assert stack.size()==1
    assert stack.pop()==10
    assert stack.size()==0
def test_stack_pop():
    stack=Stack()
    stack.push(10)
    stack.push(20)
    stack.push(30)
    assert stack.pop()==30
    assert stack.pop()==20
    assert stack.pop()==10
    assert stack.size()==0
def test_stack_sum():
    stack = Stack()
    stack.push(10)
    stack.push(20)
    stack.push(30)

    assert stack.sum() == 60
    assert stack.size() == 3
def test_stack_sum_empty():
    stack=Stack()
    assert stack.sum()==0
def test_pop_empty_stack():
    stack=Stack()
    with pytest.raises(IndexError):
        stack.pop()
def test_addition():
    machine=StackMachine()
    assert machine.calculate("2 3 +")==5
def test_substraction():
    machine=StackMachine()
    assert machine.calculate("10 3 -")==7
def test_multiplication():
    machine = StackMachine()
    assert machine.calculate("5 8 *") == 40
def test_division():
    machine = StackMachine()

    assert machine.calculate("10 2 /") == 5
def test_special_operator_nonzero():
    machine = StackMachine()

    assert machine.calculate("10 3 ~") == 7
def test_special_operator_with_zero():
    machine = StackMachine()

    assert machine.calculate("3 0 4 ~") == 49
def test_first_example():
    machine = StackMachine()

    assert machine.calculate("3 0 4 ~ 2 ~") == 47
def test_second_example():
    machine = StackMachine()

    assert machine.calculate("2 2 + 4 - 4 ~ 2 3 * +") == 22
def test_stack_state_output(capsys):
    machine = StackMachine()

    machine.calculate("2 3 +")

    captured = capsys.readouterr()

    assert "Стек после '2': [2]" in captured.out
    assert "Стек после '3': [2, 3]" in captured.out
    assert "Стек после '+': [5]" in captured.out
def test_not_enough_operands():
    machine = StackMachine()

    with pytest.raises(ValueError):
        machine.calculate("2 +")
def test_extra_operands():
    machine = StackMachine()

    with pytest.raises(ValueError):
        machine.calculate("2 3 4 +")
def test_division_by_zero():
    machine = StackMachine()

    with pytest.raises(ValueError, match="Деление на ноль"):
        machine.calculate("10 0 /")
def test_main(monkeypatch,capsys):
    monkeypatch.setattr(sys,"argv",['main.py','2 3 +'])
    main()
    captured=capsys.readouterr()
    assert "2 3 + = 5" in captured.out
def test_entry_point(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "2 3 +"])

    runpy.run_path("main.py", run_name="__main__")

    assert "2 3 + = 5" in capsys.readouterr().out
def test_main_division_by_zero(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "10 0 /"])

    with pytest.raises(SystemExit) as exc:
        main()

    captured = capsys.readouterr()

    assert "Ошибка: Деление на ноль" in captured.err
    assert exc.value.code == 1
def test_invalid_token():
    machine=StackMachine()
    with pytest.raises(ValueError,match='Неизвестный токен'):
        machine.calculate("2 abc +")
def test_stack_resets_after_invalid_expression():
    machine=StackMachine()
    with pytest.raises(ValueError,match='Неизвестный токен'):
            machine.calculate("2 abc +")
    assert machine.calculate("3 4 +") == 7
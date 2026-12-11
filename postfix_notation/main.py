import argparse
import sys
class Stack:
    def __init__(self):
        self.items = []

    def push(self, value):
        self.items.append(value)

    def pop(self):
        return self.items.pop()

    def size(self):
        return len(self.items)
    def sum(self):
        return sum(self.items)
class StackMachine:
    def __init__(self):
        self.stack=Stack()
    def calculate(self,expresions):
        self.stack = Stack()
        tokens=expresions.split()
        for token in tokens:
            if token in ('+', '-', '*', '/', '~') and self.stack.size() < 2:
                raise ValueError("Недостаточно операндов для выполнения операции")
            if token in ('+', '-', '*', '/'):
                right = self.stack.pop()
                left = self.stack.pop()

                if token == '+':
                    result = left + right
                elif token == '-':
                    result = left - right
                elif token == '*':
                    result = left * right
                else:
                    if right == 0:
                        raise ValueError("Деление на ноль")
                    result = left / right

                self.stack.push(result)
            elif token == '~':
                right = self.stack.pop()
                left = self.stack.pop()

                if left != 0 and right != 0:
                    result = abs(left - right)
                    self.stack.push(result)
                else:
                    total = left + right + self.stack.sum()

                    while self.stack.size() > 0:
                        self.stack.pop()

                    self.stack.push(total ** 2)
            else:
                try:
                    value = int(token)
                except ValueError:
                    raise ValueError(f"Неизвестный токен '{token}'")

                self.stack.push(value)
            print(f"Стек после '{token}': {self.stack.items}")
        if self.stack.size() != 1:
            raise ValueError("Некорректное выражение")
        return self.stack.pop()
def main():
    parser=argparse.ArgumentParser(
        description="Вычисление выражений в постфиксной нотации"
    )
    parser.add_argument("expression",help="Постфиксное выражение")
    args=parser.parse_args()
    stc=StackMachine()
    try:
        result = stc.calculate(args.expression)
        print(f"{args.expression} = {result}")
    except ValueError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        sys.exit(1)
if __name__=="__main__":
    main()

        

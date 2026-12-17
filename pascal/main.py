import sys
import json
from pprint import pprint


class LexicalError(Exception):
    pass
class RuntimeError(Exception):
    pass


class Interpreter:
    def __init__(self):
        self.scopes = []
    def get_variable(self, name, line, column):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        raise RuntimeError(
            f"{line}:{column}: runtime: undefined variable '{name}'"
        )


    def set_variable(self, name, value):
        for scope in reversed(self.scopes):
            if name in scope:
                scope[name] = value
                return

        self.scopes[-1][name] = value
    def evaluate(self, node):
        node_type = node[0]

        if node_type == "NUMBER":
            return node[1]

        elif node_type == "VAR":
            return self.get_variable(node[1], node[2], node[3])

        elif node_type == "UNARY":
            operator = node[1]
            value = self.evaluate(node[2])

            if operator == "+":
                return +value

            return -value

        elif node_type == "BINOP":
            operator = node[1]
            left = self.evaluate(node[2])
            right = self.evaluate(node[3])

            if operator == "+":
                return left + right

            elif operator == "-":
                return left - right

            elif operator == "*":
                return left * right

            elif operator == "/":
                if right == 0:
                    raise RuntimeError(
                        f"{node[4]}:{node[5]}: runtime: division by zero"
                    )

                return left / right

            else:
                raise ValueError(f"Unknown operator: {operator}")

        else:
            raise ValueError(f"Unknown expression: {node_type}")
    def interpret(self, tree):
        return self.execute(tree)
    def execute(self, node):
        node_type = node[0]

        if node_type == "ASSIGN":
            name = node[1]
            value = self.evaluate(node[2])
            self.set_variable(name, value)

        elif node_type == "BLOCK":
            self.scopes.append({})

            for statement in node[1]:
                self.execute(statement)

            return self.scopes.pop()

        elif node_type == "EMPTY":
            pass

        else:
            raise ValueError(f"Unknown statement: {node_type}")

class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1

    def peek(self):
        if self.pos < len(self.source):
            return self.source[self.pos]
        return ""

    def advance(self):
        symbol = self.peek()
        self.pos += 1
        if symbol == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return symbol

    def tokenizer(self):
        tokens = []
        KEYWORDS = {"BEGIN", "END"}
        OPERATORS = {"+", "-", "*", "/"}
        SEPARATORS = {";": "SEMI", "(": "LPAREN", ")": "RPAREN", ".": "DOT"}

        while self.pos < len(self.source):
            el = self.peek()
            start_line = self.line
            start_column = self.column

            if el.isspace():
                self.advance()
                continue
            elif el.isalpha() or el == "_":
                word = ""
                while self.peek().isalpha() or self.peek() == "_":
                    word += self.advance()
                if word.upper() in KEYWORDS:
                    token_type = word.upper()
                elif len(word) == 1:
                    token_type = "ID"
                else:
                    raise LexicalError(
                        f"{start_line}:{start_column}: lexical: "
                        f"invalid identifier '{word}'"
                    )
                value = word
            elif el.isdigit():
                number = ""
                while self.peek().isdigit():
                    number += self.advance()
                if (
                    self.peek() == "."
                    and self.pos + 1 < len(self.source)
                    and self.source[self.pos + 1].isdigit()
                ):
                    number += self.advance()
                    while self.peek().isdigit():
                        number += self.advance()
                token_type = "NUMBER"
                value = number
            elif el in OPERATORS:
                token_type = "OPERATOR"
                value = self.advance()
            elif el == ":":
                self.advance()
                if self.peek() != "=":
                    raise LexicalError(
                        f"{start_line}:{start_column}: lexical: "
                        "unexpected character ':'"
                    )
                self.advance()
                token_type = "ASSIGN"
                value = ":="
            elif el in SEPARATORS:
                token_type = SEPARATORS[el]
                value = self.advance()
            else:
                raise LexicalError(
                    f"{start_line}:{start_column}: lexical: "
                    f"unexpected character '{el}'"
                )
            tokens.append((token_type, value, start_line, start_column))

        tokens.append(("EOF", "", self.line, self.column))
        return tokens


class SyntaxError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        token = self.peek()
        self.pos += 1
        return token

    def expect(self, token_type):
        token = self.peek()
        if token[0] != token_type:
            raise SyntaxError(
                f"{token[2]}:{token[3]}: syntax: expected {token_type}"
            )
        return self.advance()

    def factor(self):
        token_type, value, line, column = self.peek()
        if token_type == "NUMBER":
            self.advance()
            if "." in value:
                return ("NUMBER", float(value))
            return ("NUMBER", int(value))
        elif token_type == "ID":
            self.advance()
            return ("VAR", value, line, column)
        elif token_type == "OPERATOR" and value in {"+", "-"}:
            self.advance()
            return ("UNARY", value, self.factor())
        elif token_type == "LPAREN":
            self.advance()
            node = self.expr()
            self.expect("RPAREN")
            return node
        else:
            raise SyntaxError(
                f"{line}:{column}: syntax: unexpected token '{value}'"
            )

    def term(self):
        node = self.factor()
        while self.peek()[0] == "OPERATOR" and self.peek()[1] in {"*", "/"}:
            token = self.advance()
            right = self.factor()
            node = ("BINOP", token[1], node, right, token[2], token[3])
        return node

    def expr(self):
        node = self.term()
        while self.peek()[0] == "OPERATOR" and self.peek()[1] in {"+", "-"}:
            token = self.advance()
            right = self.term()
            node = ("BINOP", token[1], node, right, token[2], token[3])
        return node

    def assignment(self):
        variable = self.expect("ID")
        self.expect("ASSIGN")
        expression = self.expr()
        return ("ASSIGN", variable[1], expression)

    def statement(self):
        token_type = self.peek()[0]
        if token_type == "BEGIN":
            return self.complex_statement()
        elif token_type == "ID":
            return self.assignment()
        return ("EMPTY",)

    def statement_list(self):
        statements = [self.statement()]
        while self.peek()[0] == "SEMI":
            self.advance()
            statements.append(self.statement())
        if self.peek()[0] in {"ID", "BEGIN"}:
            token = self.peek()
            raise SyntaxError(
                f"{token[2]}:{token[3]}: syntax: expected ';'"
            )
        return statements

    def complex_statement(self):
        self.expect("BEGIN")
        statements = self.statement_list()
        self.expect("END")
        return ("BLOCK", statements)

    def program(self):
        node = self.complex_statement()
        self.expect("DOT")
        self.expect("EOF")
        return node


def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <file>", file=sys.stderr)
        return 1

    filename = sys.argv[1]

    try:
        with open(filename, "r", encoding="utf-8") as file:
            source = file.read()

        lexer = Lexer(source)
        tokens = lexer.tokenizer()

        parser = Parser(tokens)
        tree = parser.program()

        interpreter = Interpreter()
        result = interpreter.interpret(tree)

        print(json.dumps(result, sort_keys=True))

    except (LexicalError, SyntaxError, RuntimeError) as error:
        print(f"{filename}:{error}", file=sys.stderr)
        return 1

    except (OSError, UnicodeError) as error:
        print(f"{filename}: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
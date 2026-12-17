import sys
class LexicalError(Exception):
    pass
class Lexer:
    def __init__(self,source):
        self.source=source
        self.pos=0
        self.line=1
        self.column=1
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
        KEYWORDS = {"if", "else", "while", "return", "for", "def"}
        OPERATORS = {"+", "-", "*", "/", "=", "<", ">"}
        SEPARATORS = {"(", ")", "{", "}", ",", ";"}
        while self.pos < len(self.source):
            el = self.peek()

            if el.isalpha() or el == "_":
                word = ""
                start_column = self.column

                while self.pos < len(self.source) and (
                    self.peek().isalnum() or self.peek() == "_"
                ):
                    word += self.advance()
                if word in KEYWORDS:
                    tokens.append(("KEYWORD", word, self.line, start_column))
                else:
                    tokens.append(("IDENT", word, self.line, start_column))
            elif el.isdigit():
                number = ""
                start_column = self.column

                while self.peek().isdigit():
                    number += self.advance()

                token_type = "INT"

                if (
                    self.peek() == "."
                    and self.pos + 1 < len(self.source)
                    and self.source[self.pos + 1].isdigit()
                ):
                    number += self.advance()

                    while self.peek().isdigit():
                        number += self.advance()

                    token_type = "FLOAT"

                tokens.append((token_type, number, self.line, start_column))

            elif el.isspace():
                self.advance()
                continue
            elif el in OPERATORS:
                start_column = self.column
                operator = self.advance()

                if operator in {"=", "<", ">"} and self.peek() == "=":
                    operator += self.advance()

                tokens.append(("OP", operator, self.line, start_column))
            elif el in SEPARATORS:
                tokens.append(("SEP", el, self.line, self.column))
                self.advance()
            elif el == "#":
                while self.peek() and self.peek() != "\n":
                    self.advance()
            elif el == '"':
                start_column = self.column
                string = self.advance()

                while self.peek() and self.peek() not in ('"', "\n"):
                    string += self.advance()

                if self.peek() != '"':
                    raise LexicalError(
                        f"{self.line}:{start_column}: lexical: unterminated string literal"
                    )

                string += self.advance()

                tokens.append(("STRING", string, self.line, start_column))
            else:
                raise LexicalError(
                    f"{self.line}:{self.column}: lexical: unexpected character '{el}'"
                )

        return tokens

def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <file>", file=sys.stderr)
        return 2

    filename = sys.argv[1]

    try:
        with open(filename, "r", encoding="utf-8") as file:
            source = file.read()

        lexer = Lexer(source)

        for token_type, value, line, column in lexer.tokenizer():
            print(f"({token_type}, {value}, {line}:{column})")

    except LexicalError as error:
        print(f"{filename}:{error}", file=sys.stderr)
        return 1

    except (OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
"""Glow DSL interpreter (Python standard library only)."""
import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

MAX_DURATION = 2**31 - 1  # milliseconds per wait
MAX_LEDS = 8  # physical device only


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


class GlowError(Exception):
    def __init__(self, token, message):
        super().__init__(f'Строка {token.line}, столбец {token.column}: {message}')


KEYWORDS = set('leds set all color brightness on off wait repeat ms s'.split())


def tokenize(source):
    tokens = []
    i, line, col = 0, 1, 1
    while i < len(source):
        ch = source[i]
        if ch in '\r\n':
            i += 2 if source[i:i+2] == '\r\n' else 1
            line, col = line + 1, 1
            continue
        if ch.isspace():
            i, col = i + 1, col + 1
            continue
        if source.startswith('//', i):
            while i < len(source) and source[i] not in '\r\n':
                i += 1
                col += 1
            continue
        if ch in ';%{}':
            value, kind = ch, ch
        elif ch == '#':
            value = re.match(r'#[A-Za-z0-9_]*', source[i:]).group()
            kind = 'COLOR'
            if not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
                raise GlowError(Token(kind, value, line, col), 'ожидается цвет #RRGGBB')
        elif '0' <= ch <= '9':
            value = re.match(r'[0-9]+', source[i:]).group()
            kind = 'INT'
        elif ch.isalpha() or ch == '_':
            value = re.match(r'\w+', source[i:]).group()
            kind = value
            if value not in KEYWORDS:
                raise GlowError(Token(kind, value, line, col), f'неизвестное слово {value!r}')
        else:
            raise GlowError(Token('INVALID', ch, line, col), f'недопустимый символ {ch!r}')
        tokens.append(Token(kind, value, line, col))
        i += len(value)
        col += len(value)
    tokens.append(Token('EOF', '', line, col))
    return tokens


def number(token):
    try:
        return int(token.value)
    except ValueError:
        raise GlowError(token, 'слишком большое целое число') from None


@dataclass(frozen=True)
class Statement:
    kind: str
    token: Token
    target: Token = None
    value: Token = None
    unit: str = ''
    body: tuple = ()


@dataclass(frozen=True)
class Program:
    count: Token
    body: tuple


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    @property
    def current(self):
        return self.tokens[self.i]

    def take(self, *kinds):
        token = self.current
        if token.kind not in kinds:
            raise GlowError(token, f'ожидается {" или ".join(kinds)}, получено {token.value or "EOF"!r}')
        self.i += 1
        return token

    def parse(self):
        self.take('leds')
        count = self.take('INT')
        self.take(';')
        body = self.block('EOF')
        self.take('EOF')
        return Program(count, body)

    def block(self, end):
        result = []
        while self.current.kind != end:
            if self.current.kind == 'EOF':
                raise GlowError(self.current, 'незакрытый блок repeat: ожидается }')
            result.append(self.statement())
        return tuple(result)

    def statement(self):
        token = self.take('set', 'on', 'off', 'wait', 'repeat')
        kind = token.kind
        if kind == 'repeat':
            value = self.take('INT')
            self.take('{')
            body = self.block('}')
            self.take('}')
            # The command table permits a trailing semicolon; EBNF omits it.
            if self.current.kind == ';':
                self.take(';')
            return Statement(kind, token, value=value, body=body)
        if kind == 'wait':
            value = self.take('INT')
            unit = self.take('ms', 's').kind
            result = Statement(kind, token, value=value, unit=unit)
        else:
            target = self.take('all', 'INT')
            if kind == 'set':
                kind = self.take('color', 'brightness').kind
                value = self.take('COLOR' if kind == 'color' else 'INT')
                if kind == 'brightness':
                    self.take('%')
                result = Statement(kind, token, target, value)
            else:
                result = Statement(kind, token, target)
        self.take(';')
        return result


def duration(statement):
    return number(statement.value) * (1000 if statement.unit == 's' else 1)


def validate(program, device=False):
    errors = []
    count = number(program.count)
    def error(token, message):
        errors.append(str(GlowError(token, message)))
    if count <= 0:
        error(program.count, 'количество светодиодов должно быть положительным')
    if device and count > MAX_LEDS:
        error(program.count, 'устройство поддерживает не более 8 светодиодов')
    def visit(body):
        for stmt in body:
            if stmt.target and stmt.target.kind == 'INT':
                index = number(stmt.target)
                if not 0 <= index < count:
                    error(stmt.target, f'индекс светодиода {index} вне диапазона 0..{count-1}')
            if stmt.kind == 'brightness':
                value = number(stmt.value)
                if not 0 <= value <= 100:
                    error(stmt.value, f'яркость {value}% вне диапазона 0-100%')
            elif stmt.kind == 'wait' and duration(stmt) > MAX_DURATION:
                error(stmt.value, f'длительность превышает {MAX_DURATION}ms')
            elif stmt.kind == 'repeat':
                number(stmt.value)
                visit(stmt.body)
    visit(program.body)
    return errors


@dataclass(frozen=True)
class LED:
    on: bool = False
    color: str = '#000000'
    brightness: int = 100

    def effective(self):
        if not self.on:
            return '000000'
        return ''.join(f'{(int(self.color[i:i+2], 16)*self.brightness+99)//100:02X}' for i in (1, 3, 5))


def frame(states):
    if len(states) > MAX_LEDS:
        raise ValueError('слишком много светодиодов для кадра')
    return 'F' + ''.join(led.effective() for led in states) + '000000' * (MAX_LEDS-len(states)) + '\n'


def execute(program, emit, sleep=None):
    from dataclasses import replace
    states = [LED()] * number(program.count)
    elapsed = 0
    def snapshot():
        emit(elapsed, tuple(states))
    def visit(body):
        nonlocal elapsed
        for stmt in body:
            kind = stmt.kind
            if kind == 'repeat':
                if stmt.body:
                    for _ in range(number(stmt.value)):
                        visit(stmt.body)
            elif kind == 'wait':
                delay = duration(stmt)
                if sleep is not None:
                    sleep(delay / 1000)
                elapsed += delay
            else:
                indices = range(len(states)) if stmt.target.kind == 'all' else (number(stmt.target),)
                for i in indices:
                    if kind == 'color':
                        states[i] = replace(states[i], color=stmt.value.value.upper())
                    elif kind == 'brightness':
                        states[i] = replace(states[i], brightness=number(stmt.value))
                    else:
                        states[i] = replace(states[i], on=(kind == 'on'))
                snapshot()
    snapshot()
    visit(program.body)
    return elapsed


def print_trace(elapsed, states):
    print(f'{elapsed}ms: ' + '; '.join(f'LED {i} {"on" if led.on else "off"}, color {led.color}, brightness {led.brightness}%' for i, led in enumerate(states)))


class SerialDevice:
    """POSIX serial port, 115200 baud, 8N1, without external libraries."""
    def __init__(self, path, timeout=2.0):
        self.path, self.timeout = path, timeout
        self.fd = None
        self.buffer = b''

    def __enter__(self):
        import termios
        import tty
        self.fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            tty.setraw(self.fd)
            attrs = termios.tcgetattr(self.fd)
            attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
            attrs[4] = attrs[5] = termios.B115200
            termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        except BaseException:
            os.close(self.fd)
            raise
        return self

    def __exit__(self, *args):
        os.close(self.fd)

    def send(self, states):
        import select
        data = frame(states).encode('ascii')
        deadline = time.monotonic() + self.timeout
        while data:
            if not select.select([], [self.fd], [], max(0, deadline-time.monotonic()))[1]:
                raise OSError('тайм-аут записи кадра')
            data = data[os.write(self.fd, data):]
        while True:
            if b'\n' in self.buffer:
                response, self.buffer = self.buffer.split(b'\n', 1)
                response = response.strip()
                if response == b'READY':
                    continue
                if response == b'OK':
                    return
                raise OSError(f'ответ устройства: {response.decode("ascii", errors="replace")}')
            remaining = deadline-time.monotonic()
            if remaining <= 0 or not select.select([self.fd], [], [], remaining)[0]:
                raise OSError('тайм-аут ожидания ответа устройства')
            chunk = os.read(self.fd, 4096)
            if not chunk:
                raise OSError('устройство отключено')
            self.buffer += chunk


def main(argv=None):
    cli = argparse.ArgumentParser(description='Glow DSL interpreter')
    cli.add_argument('source', type=Path)
    cli.add_argument('--mode', choices=('simulation', 'device'), default='simulation')
    cli.add_argument('--port', help='POSIX serial port, e.g. /dev/pts/13')
    args = cli.parse_args(argv)
    if args.mode == 'device' and not args.port:
        cli.error('--mode device требует --port')
    try:
        program = Parser(tokenize(args.source.read_text(encoding='utf-8'))).parse()
        errors = validate(program, args.mode == 'device')
        if errors:
            print('\n'.join(errors), file=sys.stderr)
            return 1
        if args.mode == 'device':
            if os.name != 'posix':
                raise OSError('режим устройства требует POSIX (Linux/macOS)')
            with SerialDevice(args.port) as device:
                elapsed = execute(program, lambda t, states: device.send(states), time.sleep)
        else:
            elapsed = execute(program, print_trace)
        print(f'Время завершения программы: {elapsed}ms')
        return 0
    except (GlowError, OSError, UnicodeError, RecursionError, MemoryError) as exc:
        print(f'Ошибка: {exc}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Исполнение прервано', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())

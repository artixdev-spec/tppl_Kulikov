import contextlib
import io
import os
import tempfile
import pytest
from pathlib import Path
from unittest.mock import patch
from main import *

def parse(s):
    return Parser(tokenize(s)).parse()

def run(s, sleep=None):
    p = parse(s)
    assert not validate(p)
    trace = []
    end = execute(p, lambda t, states: trace.append((t, states)), sleep)
    return (end, trace)

def test_tokens():
    t = tokenize('leds 2; // hi\r\nwait 500ms;\rset all color #aBc123;\n')
    assert [x.kind for x in t] == ['leds', 'INT', ';', 'wait', 'INT', 'ms', ';', 'set', 'all', 'color', 'COLOR', ';', 'EOF']
    assert (t[3].line, t[3].column) == (2, 1)
    assert t[5].column == 9

def test_lex_errors():
    for s in ('#12345', '#1234567', '#GG0000', 'LEDS', '@', '-1'):
        with pytest.raises(GlowError):
            tokenize(s)

def test_syntax():
    for s in ('leds 1;\non 0', 'leds 1; repeat 1 { on all;', 'on all;', 'leds 1; set all on;', 'leds 1; wait 1;', 'leds 1; leds 2;'):
        with pytest.raises(GlowError, match='Строка'):
            parse(s)
    with pytest.raises(GlowError, match='Строка 2, столбец 5'):
        parse('leds 1;\non 0')

def test_semantics():
    errors = validate(parse('leds 3; repeat 0 { set 5 brightness 150%; wait 2147484s; }'))
    assert len(errors) == 3
    assert 'индекс' in errors[0]
    assert 'яркость' in errors[1]
    assert 'длительность' in errors[2]
    assert validate(parse('leds 0;'))
    assert validate(parse('leds 9;'), True)
    assert not validate(parse('leds 9;'))
    assert not validate(parse('leds 1; wait 2147483647ms;'))

def test_state():
    end, trace = run('leds 1; set 0 color #ff0100; set 0 brightness 50%; on 0; wait 500ms; off 0; on 0;')
    assert end == 500
    assert trace[0][1][0] == LED()
    assert not trace[2][1][0].on
    assert trace[-1][1][0] == LED(True, '#FF0100', 50)
    assert trace[-2][1][0].effective() == '000000'
    assert trace[-1][1][0].effective() == '800100'

def test_loops_and_all():
    delays = []
    end, trace = run('leds 3; repeat 0 { on all; } repeat 2 { repeat 3 { on all; wait 1s; off all; wait 0 ms; }; } repeat 2 {}', delays.append)
    assert end == 6000
    assert len(trace) == 13
    assert delays == [1, 0] * 6
    assert all((x.on for x in trace[1][1]))
    assert all((not x.on for x in trace[-1][1]))
    assert trace[-1][0] == 6000

def test_frame():
    assert frame([LED(True, '#FF0000', 100)]) == 'F' + 'FF0000' + '000000' * 7 + '\n'
    assert len(frame([LED()] * 8)) == 50
    with pytest.raises(ValueError):
        frame([LED()] * 9)

def test_cli():
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
        p = Path(d) / 'p.glow'
        assert main([str(p)]) == 1
        p.write_text('leds 1; on 2;')
        assert main([str(p)]) == 1
        p.write_text('leds 1; on all; wait 1s;')
        assert main([str(p)]) == 0
        assert '1000ms' in out.getvalue()
        assert 'индекс' in err.getvalue()
        with pytest.raises(SystemExit):
            main([str(p), '--mode', 'device'])
        with patch('main.SerialDevice') as dev, patch('main.time.sleep') as sleep:
            assert main([str(p), '--mode', 'device', '--port', 'fake']) == 0
            assert dev.return_value.__enter__.return_value.send.call_count == 2
            sleep.assert_called_once_with(1)

@pytest.mark.skipif(os.name != 'posix', reason='POSIX only')
def test_serial():
    import pty
    master, slave = pty.openpty()
    try:
        with SerialDevice(os.ttyname(slave), 0.1) as dev:
            os.write(master, b'READY\nOK\n')
            dev.send([LED()])
            assert os.read(master, 50) == frame([LED()]).encode()
            os.write(master, b'ERR\n')
            with pytest.raises(OSError, match='ERR'):
                dev.send([LED()])
            with pytest.raises(OSError, match='тайм-аут'):
                dev.send([LED()])
    finally:
        os.close(master)
        os.close(slave)

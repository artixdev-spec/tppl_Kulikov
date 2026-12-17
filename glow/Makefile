PYTHON ?= python3
PROGRAM ?= examples/blink.glow
PORT ?= /dev/pts/13

.PHONY: all run test coverage html device simulator install clean

all: test

run:
	$(PYTHON) main.py $(PROGRAM)

test:
	$(PYTHON) -m pytest -v

coverage:
	$(PYTHON) -m pytest --cov=main --cov-branch --cov-report=term-missing -v

html:
	$(PYTHON) -m pytest --cov=main --cov-branch --cov-report=html

device:
	$(PYTHON) main.py $(PROGRAM) --mode device --port $(PORT)

simulator:
	$(PYTHON) simulator.py $(PORT)

install:
	$(PYTHON) -m pip install pytest pytest-cov pyserial

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov
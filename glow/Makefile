PYTHON ?= .venv/bin/python
PROGRAM ?= examples/blink.glow
PORT ?= /dev/pts/13

.PHONY: all run test coverage html device simulator emulator install clean help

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

emulator:
	@set -e; \
	dir=$$(mktemp -d); \
	socat_pid=""; \
	sim_pid=""; \
	trap 'kill $$sim_pid $$socat_pid 2>/dev/null || true; rm -rf "$$dir"' EXIT; \
	trap 'exit 130' INT TERM; \
	socat -d -d PTY,raw,echo=0,link=$$dir/port1 PTY,raw,echo=0,link=$$dir/port2 & \
	socat_pid=$$!; \
	for i in $$(seq 1 50); do \
		if [ -e "$$dir/port1" ] && [ -e "$$dir/port2" ]; then break; fi; \
		sleep 0.1; \
	done; \
	$(PYTHON) -u simulator.py "$$dir/port1" > "$$dir/simulator.log" 2>&1 & \
	sim_pid=$$!; \
	for i in $$(seq 1 50); do \
		if grep -q "Send: READY" "$$dir/simulator.log"; then break; fi; \
		sleep 0.1; \
	done; \
	cat "$$dir/simulator.log"; \
	grep -q "Send: READY" "$$dir/simulator.log"; \
	$(PYTHON) main.py $(PROGRAM) --mode device --port "$$dir/port2"

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov

help:
	@echo "Доступные команды:"
	@echo "make install"
	@echo "make run"
	@echo "make test"
	@echo "make coverage"
	@echo "make html"
	@echo "make device PORT=/dev/ttyUSB0"
	@echo "make simulator PORT=/dev/pts/3"
	@echo "make emulator"
	@echo "make clean"

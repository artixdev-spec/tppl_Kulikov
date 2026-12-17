.PHONY: install run test coverage clean

PYTHON = python
FILE = input.pas

install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) main.py $(FILE)

test:
	$(PYTHON) -m pytest -v

coverage:
	$(PYTHON) -m pytest --cov=main --cov-branch --cov-report=term-missing

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov
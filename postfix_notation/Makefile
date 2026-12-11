PYTHON = .venv/bin/python 
.PHONY: test coverage
test:
	$(PYTHON) -m pytest -v
coverage:
	$(PYTHON) -m coverage run --branch --source=main -m pytest
	$(PYTHON) -m coverage report -m
help:
	@echo "Доступные команды:"
	@echo "make test"
	@echo "make coverage"
	@echo "make clean"
	@echo "make help"
clean:
	@rm -rf .pytest_cache __pycache__ .coverage htmlcov
install:
	$(PYTHON) -m pip install -r requirements.txt
run:
	$(PYTHON)  main.py "$(EXPRESSION)"
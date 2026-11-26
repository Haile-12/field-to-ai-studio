.PHONY: setup validate film showcase clean

VENV_PY := .venv/Scripts/python.exe
ifeq ($(OS),Windows_NT)
	PYTHON := $(VENV_PY)
else
	PYTHON := .venv/bin/python
endif

setup:
	python -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

validate:
	$(PYTHON) -m pipeline.validator

film:
	$(PYTHON) -m pipeline.run

showcase:
	$(PYTHON) app.py

clean:
	$(PYTHON) -m pipeline.clean

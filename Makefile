.PHONY: film validate clean showcase install

PYTHON ?= python

# Primary assignment target: runs the full studio pipeline end-to-end
film:
	$(PYTHON) -m pipeline.run

# Validate storyboard contract against JSON Schema
validate:
	$(PYTHON) -m pipeline.validator

# Launch local Hugging Face Gradio showcase web app
showcase:
	$(PYTHON) app.py

# Install project dependencies
install:
	pip install -r requirements.txt

# Remove generated intermediate outputs while preserving raw source assets
clean:
	python -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in [pathlib.Path('outputs/audio'), pathlib.Path('outputs/keyframes'), pathlib.Path('outputs/video')]]"

PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test demo vectors check

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) -m bqrp demo

vectors:
	$(PYTHON) -m bqrp vectors > test-vectors/bqrp-test-vectors.json

check:
	$(PYTHON) -m compileall -q src tests examples
	$(PYTHON) -m unittest discover -s tests

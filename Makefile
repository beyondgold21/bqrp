PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test demo vectors check migration-check migration-vectors migration-regtest

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) -m bqrp demo

vectors:
	$(PYTHON) -m bqrp vectors > test-vectors/bqrp-test-vectors.json

check:
	$(PYTHON) -m compileall -q src tests examples
	$(PYTHON) -m unittest discover -s tests

# Strict v3 checks: unavailable cryptography / Core is an error, never a PASS.
migration-check:
	BQRP_REQUIRE_PQ=1 $(PYTHON) -m unittest discover -s tests
	$(PYTHON) examples/migration_vectors.py | diff - test-vectors/migration-v3.json

migration-vectors:
	$(PYTHON) examples/migration_vectors.py | diff - test-vectors/migration-v3.json

migration-regtest:
	$(PYTHON) examples/migration_regtest.py

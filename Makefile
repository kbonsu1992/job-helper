.PHONY: check
PYTHON ?= python

check:
	$(PYTHON) -m ruff check job_apply scripts
	$(PYTHON) -m compileall -q job_apply scripts
	$(PYTHON) scripts/sanity_check.py

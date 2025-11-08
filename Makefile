PY = .venv/bin/python

.PHONY: setup data notebooks test

setup:
	uv venv --python 3.12 .venv
	uv pip install --python $(PY) -r requirements.txt

data:
	$(PY) scripts/build_dataset.py

notebooks:
	cd notebooks && for n in *.ipynb; do ../$(PY) -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.record_timing=False $$n || exit 1; done

test:
	$(PY) -m pytest -q

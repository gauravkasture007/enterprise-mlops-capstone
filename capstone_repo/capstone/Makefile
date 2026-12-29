# Capstone project Makefile
.PHONY: data train serve test chaos pdf clean

data:
	python scripts/generate_dataset.py

train:
	python -m src.models.train_all

serve:
	docker-compose up --build

test:
	pytest -q tests/

chaos:
	python scripts/chaos.py

pdf:
	python scripts/gen_concepts_pdf.py

clean:
	rm -rf data/*.parquet data/*.csv __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} +

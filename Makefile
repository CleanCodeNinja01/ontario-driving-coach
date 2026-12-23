PYTHON ?= .venv/bin/python

.PHONY: up down ingest test serve eval web

up:
	docker compose up -d

down:
	docker compose down

ingest:
	$(PYTHON) services/ai/ingest.py

test:
	cd services/ai && ../../$(PYTHON) -m unittest test_ingest.py test_retrieve.py
	cd evals && ../$(PYTHON) -m unittest test_judge.py

serve:
	cd services/ai && ../../$(PYTHON) server.py

eval:
	$(PYTHON) evals/run.py

web:
	cd web && npm run dev

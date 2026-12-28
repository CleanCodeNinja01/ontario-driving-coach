PYTHON ?= .venv/bin/python

.PHONY: up down ingest test serve eval web start

up:
	docker compose up -d

start: up
	docker compose exec -T ollama ollama pull qwen2.5:7b-instruct
	docker compose exec -T ollama ollama pull nomic-embed-text
	$(MAKE) ingest
	@echo "Start the service with make serve, then make web in another shell."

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

# Ontario Driving Coach

A local coach for Ontario driving practice. It answers from stored handbook material: Postgres with pgvector holds the text and embeddings, and Ollama runs the chat and embedding models. Nothing is sent to a hosted model unless `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` is set.

Ask a question in the web page. The AI service embeds it, retrieves nearby notes, keeps the sections that match the question, and answers from those notes using `prompts/answer.md`. If those sections do not cover the question, it says it does not have that material. The same page can practise a question and then show the stored section, or open the notes.

## Layout

| Path | Role |
| --- | --- |
| `docker-compose.yml` | Postgres and Ollama |
| `services/ai` | Ingest script, schema, and the `/ask` service |
| `web` | Next.js page: Ask, Practice, and Notes |
| `prompts` | Prompt files |
| `evals` | Eval cases; reports go in `evals/reports/` and stay untracked |
| `docs` | Design notes and ADRs |

## Prerequisites

- Docker
- A copy of `.env` from the template:

```bash
cp .env.example .env
```

Defaults match `docker-compose.yml`: database `driving_coach`, user `postgres`, password `postgres`, port `5432`.

## Run

```bash
docker compose up -d
```

| Service | URL |
| --- | --- |
| Postgres | `localhost:5432` |
| Ollama | `http://localhost:11434` |

Pull the models named in `.env.example` (`CHAT_MODEL`, `EMBED_MODEL`) before calling Ollama:

```bash
docker compose exec ollama ollama pull qwen2.5:7b-instruct
docker compose exec ollama ollama pull nomic-embed-text
```

`EMBED_DIM` must match the embedding model (768 for `nomic-embed-text`). Embeddings always use `LLM_BASE_URL`. Answers follow `CHAT_PROVIDER`: `ollama` (default), `openai`, or `anthropic`. For OpenAI set `CHAT_BASE_URL` and `OPENAI_API_KEY`. For Anthropic set `ANTHROPIC_API_KEY` and a `CHAT_MODEL` that provider serves. `CHAT_BASE_URL` overrides the chat host when you set it.

Load the notes, then start the service from `services/ai` so imports resolve:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r services/ai/requirements.txt
python services/ai/ingest.py
cd services/ai && python server.py
```

`POST /ask` with `{"question": "..."}` listens on `http://127.0.0.1:8000`. `GET /health` reports the chunk count and whether the chat model is reachable. `GET /sources` lists stored titles, sections, and text. `GET /practice` lists the practice questions. The same steps are `make start`, `make test`, `make serve`, `make eval`, and `make web`. In another shell, with the service already running:

```bash
python evals/run.py
cd web && npm install && npm run dev
```

The page is at `http://localhost:3000` and calls the service directly. It shows whether the coach is reachable and how many sections are stored. Ask a question, practise from `evals/practice.json`, or open a stored section. Set `NEXT_PUBLIC_AI_BASE_URL` if the service is not on port 8000. A full `python services/ai/ingest.py` removes sections that are no longer in `services/ai/data`.

Stop the stack with `docker compose down`. The `pgdata` and `ollama` volumes keep the database and downloaded models.

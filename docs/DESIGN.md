# Design

One local coach. The browser asks `services/ai`. That service embeds the question, retrieves nearby chunks from Postgres, and asks the chat model to answer only from those chunks.

## Pieces

- `docker-compose.yml` runs Postgres 16 with pgvector and Ollama.
- `services/ai/ingest.py` reads markdown in `services/ai/data`. The H1 is the source title. Each H2 is one section. Each section is one chunk with an embedding. A full ingest removes stored sections that are no longer in those files.
- `services/ai/server.py` serves `GET /health`, `GET /sources`, `GET /practice`, and `POST /ask`.
- `prompts/answer.md` is the answer prompt.
- `evals/practice.json` is the practice question list.
- `web` is one page with Ask, Practice, and Notes. Ask shows the answer and the cited section text. Practice shows a question, then the stored section. Notes opens a stored section.

## Retrieval

The service takes the eight nearest chunks, drops any whose cosine distance is above `RETRIEVAL_MAX_DISTANCE` (default `0.40`), then keeps the chunks whose section title and text share the most question words. If no question word matches, it keeps hits within `RETRIEVAL_MAX_GAP` (default `0.05`) of the nearest remaining chunk. If none remain, or the kept sections contain fewer than half of the question words, it returns that it does not have that material and does not call the chat model.

## Models

Embeddings always use `LLM_BASE_URL` and `EMBED_MODEL`. Answers follow `CHAT_PROVIDER`: `ollama`, `openai`, or `anthropic`. Hosted keys stay empty unless you choose to use them.

## Notes

The files in `services/ai/data` are original practice notes on stops, speed, signals, right of way, parking, highway driving, night driving, winter, occupants, sharing the road, and crossings. They are not the official Ontario driver's handbook.

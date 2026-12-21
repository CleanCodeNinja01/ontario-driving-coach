# Ontario Driving Coach

A local coach for Ontario driving practice. It answers from stored handbook material: Postgres with pgvector holds the text and embeddings, and Ollama runs the chat and embedding models. Nothing is sent to a hosted model unless `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` is set.

The AI service lives in `services/ai`. The Next.js app lives in `web`. Do not add a second service until the answer path is trustworthy.

## Working in this repo

- Copy `.env.example` to `.env`. Never commit `.env`.
- Start Postgres and Ollama with `docker compose up -d`. Model names and `EMBED_DIM` live in `.env.example` (`qwen2.5:7b-instruct`, `nomic-embed-text`, 768).
- Keep prompts in `prompts/` and eval cases in `evals/`. `evals/reports/` is generated and gitignored.
- Design notes and ADRs go in `docs/`.

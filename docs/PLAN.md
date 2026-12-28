# How to proceed

Build one local coach that answers Ontario driving questions from handbook text. Do the steps in order. Each step should work before the next one starts.

## Already in place

- Postgres 16 with pgvector and Ollama in `docker-compose.yml`
- Model settings in `.env.example`: `qwen2.5:7b-instruct`, `nomic-embed-text`, `EMBED_DIM=768`
- `services/ai` ingests markdown notes and answers `POST /ask` from retrieved chunks
- `web` is a single page that shows the answer and the cited sections
- `prompts/answer.md` is the only copy of the answer prompt
- `evals/cases.json` covers questions the notes can answer, questions they cannot, and a refusal
- Hosted keys stay empty unless you choose to use them
- `CHAT_PROVIDER` selects Ollama, OpenAI, or Anthropic for answers. Embeddings stay on `LLM_BASE_URL`
- Original notes in `services/ai/data` cover stops, speed, signals, right of way, parking, highway driving, night driving, and winter. They are not the official handbook
- `GET /health` and `GET /sources` report the store. The page lists stored sections. `make test` checks the markdown loader. Design notes and the first ADR are in `docs/`
- Retrieval keeps chunks that match the question words, so a stop-sign question cites Stop signs and not No parking
- A question is refused when the kept sections cover fewer than half of its question words. Original notes also cover night driving
- A full ingest removes sections that are no longer in the notes. The page shows whether the coach is reachable and how many sections are stored
- Original notes also cover occupants, sharing the road, and crossings
- The page has Ask, Practice, and Notes. Cited sections and stored notes can be read. Practice questions live in `evals/practice.json`

## 1. Prove the local stack

Start the containers, pull both models, and confirm Ollama’s OpenAI-compatible API answers a one-line chat request and returns a 768-dimension embedding. Fix the stack before writing application code.

## 2. Store handbook chunks

Add a schema in Postgres: a source table and a chunk table with a `vector(768)` column and an index suited to the expected corpus size. Ingest a small, clearly sourced slice of Ontario handbook text (one chapter is enough). Record the source title and section with every chunk so answers can cite them. Keep the loader as a script under `services/ai` so you can re-run it.

## 3. One AI service

Put a single HTTP service in `services/ai`. One endpoint is enough: accept a question, embed it, retrieve the nearest chunks, and ask the chat model to answer only from those chunks. The prompt lives in `prompts/`, not inlined as the only copy. If retrieval is empty or weak, the service says it does not have that material.

Do not add a second service, auth, or the Next.js app in this step.

## 4. Evals before the UI

Add a short set of cases in `evals/`: questions the chapter can answer, questions it cannot, and one case that should refuse to invent a rule. Run them against the service and write reports to `evals/reports/` (gitignored). Change the prompt or retrieval only when a case fails for a reason you can name.

## 5. Web app

After the service and evals are stable, add a Next.js app in `web` with one page: a question box, the answer, and the cited sections. The browser talks to `services/ai`. No accounts and no extra screens until that loop is solid.

## 6. Show what is stored

Add `GET /health` and `GET /sources`. The page lists stored sections so you can see which notes the coach can cite. Keep a unit test for the markdown loader. Write the design note and the first ADR. Run ingest, the service, and the evals against the local stack.

## 7. Cite the section that answers the question

A stop-sign question was retrieving No parking first, because both notes use the words stop and sign. Re-rank the nearest chunks by question-word overlap, drop hits past `RETRIEVAL_MAX_DISTANCE`, and add an eval that fails if No parking is cited for that question. Run the unit tests and the evals.

## 8. Refuse a question the kept sections do not cover

A red-light fine question was still retrieving Traffic lights, because the notes mention a red light and not a fine. Refuse when the kept sections contain fewer than half of the question words. Add night-driving notes, one answer case, and one refusal case. Run the unit tests and the evals.

## 9. Keep the store and the page in step with the notes

Re-running ingest replaced a section's chunks, but a renamed or deleted section stayed in Postgres. A full ingest now removes sections that are no longer in `services/ai/data`. The page shows the health check so you can see the store before you ask. Add winter notes, one answer case, and one refusal case. Run ingest, the unit tests, and the evals.

## 10. Finish the local coach

Add the remaining original chapters for occupants, sharing the road, and crossings. Let the page read a stored section, practise a question, and then show the notes for that section. `GET /health` reports whether the chat model is reachable. `make start` brings up the stack, pulls the models, and loads the notes.

## Leave for later

- Accounts and saved progress. The local coach does not need them to ask, practise, or read the notes.
- A sourced official handbook chapter, if you have text you are allowed to store.

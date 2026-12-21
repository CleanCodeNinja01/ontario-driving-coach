# Start with one AI service

## Status

Accepted

## Context

The coach needs a place to store handbook chunks, retrieve them, and answer a question. A second service, auth, or extra screens would make that path harder to prove.

## Decision

Keep one HTTP service in `services/ai`. Ingest is a script in the same folder. The web app talks only to that service.

## Consequences

`POST /ask` is the answer path. `GET /health` and `GET /sources` report whether the store is ready. Accounts, progress, and practice tests wait until that path is trustworthy.

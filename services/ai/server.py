"""Ask from stored notes, and report what is stored.

GET  /health
GET  /sources
GET  /practice
POST /ask  {"question": "..."}
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import psycopg
from dotenv import load_dotenv

from ingest import embed
from retrieve import select_hits, supported

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

PROMPT = (ROOT / "prompts" / "answer.md").read_text()
PRACTICE = json.loads((ROOT / "evals" / "practice.json").read_text())
TOP_K = 8
MAX_DISTANCE = float(os.environ.get("RETRIEVAL_MAX_DISTANCE", "0.40"))
MAX_GAP = float(os.environ.get("RETRIEVAL_MAX_GAP", "0.05"))
MISSING = "I do not have that material."
PORT = int(os.environ.get("PORT", "8000"))


def chat_provider() -> str:
    return os.environ.get("CHAT_PROVIDER", "ollama").strip().lower() or "ollama"


def chat_base() -> str:
    override = os.environ.get("CHAT_BASE_URL", "").strip()
    if override:
        return override.rstrip("/")
    if chat_provider() == "anthropic":
        return "https://api.anthropic.com/v1"
    return os.environ["LLM_BASE_URL"].rstrip("/")


def nearest(conn: psycopg.Connection, vector: list[float]) -> list[dict]:
    literal = "[" + ",".join(str(v) for v in vector) + "]"
    rows = conn.execute(
        """
        SELECT s.title, s.section, c.content,
               c.embedding <=> %s::vector AS distance
        FROM chunks c
        JOIN sources s ON s.id = c.source_id
        ORDER BY c.embedding <=> %s::vector
        LIMIT %s
        """,
        (literal, literal, TOP_K),
    ).fetchall()
    return [
        {"title": title, "section": section, "content": content, "distance": distance}
        for title, section, content, distance in rows
    ]


def chat(client: httpx.Client, context: str, question: str) -> str:
    provider = chat_provider()
    model = os.environ["CHAT_MODEL"]
    base = chat_base()
    prompt = PROMPT.format(context=context, question=question)
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY is empty")
        response = client.post(
            f"{base}/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
            json={
                "model": model,
                "max_tokens": 1024,
                "temperature": 0,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=180,
        )
        response.raise_for_status()
        parts = response.json().get("content", [])
        return "".join(part.get("text", "") for part in parts if part.get("type") == "text").strip()
    if provider not in {"ollama", "openai"}:
        raise RuntimeError(f"unknown CHAT_PROVIDER {provider}")
    headers: dict[str, str] = {}
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("OPENAI_API_KEY is empty")
        headers["Authorization"] = f"Bearer {key}"
    response = client.post(
        f"{base}/chat/completions",
        headers=headers,
        json={
            "model": model,
            "temperature": 0,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


def list_sources() -> list[dict]:
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        rows = conn.execute(
            """
            SELECT s.title, s.section, c.content
            FROM sources s
            JOIN chunks c ON c.source_id = s.id
            ORDER BY s.title, s.section, c.ordinal
            """
        ).fetchall()
    return [
        {"title": title, "section": section, "content": content}
        for title, section, content in rows
    ]


def ollama_ready() -> bool:
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    root = base[:-3] if base.endswith("/v1") else base
    try:
        response = httpx.get(f"{root}/api/tags", timeout=3)
        response.raise_for_status()
        return True
    except httpx.HTTPError:
        return False


def health() -> dict:
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        count = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    model_ready = ollama_ready()
    return {
        "ok": model_ready and count > 0,
        "chunks": count,
        "chat_provider": chat_provider(),
        "model_ready": model_ready,
    }


def write_json(handler: BaseHTTPRequestHandler, status: int, payload: dict | list) -> None:
    raw = json.dumps(payload).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header(
        "Access-Control-Allow-Origin", local_origin(handler.headers.get("Origin", ""))
    )
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def answer(question: str) -> dict:
    question = question.strip()
    if not question:
        return {"answer": MISSING, "citations": []}
    with httpx.Client() as http, psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        hits = select_hits(question, nearest(conn, embed(http, question)), MAX_DISTANCE, MAX_GAP)
        if not hits or not supported(question, hits):
            return {"answer": MISSING, "citations": []}
        context = "\n\n".join(
            f"[{hit['title']} — {hit['section']}]\n{hit['content']}" for hit in hits
        )
        return {
            "answer": chat(http, context, question),
            "citations": [{"title": hit["title"], "section": hit["section"]} for hit in hits],
        }


def local_origin(origin: str) -> str:
    if origin.startswith("http://localhost:") or origin.startswith("http://127.0.0.1:"):
        return origin
    return ""


class Handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", local_origin(self.headers.get("Origin", "")))
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        try:
            if self.path == "/health":
                write_json(self, 200, health())
                return
            if self.path == "/sources":
                write_json(self, 200, {"sources": list_sources()})
                return
            if self.path == "/practice":
                write_json(self, 200, {"questions": PRACTICE})
                return
            self.send_error(404)
        except Exception as exc:
            write_json(self, 500, {"error": str(exc)})

    def do_POST(self) -> None:
        if self.path != "/ask":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            payload = answer(str(body.get("question", "")))
            status = 200
        except Exception as exc:
            payload = {"error": str(exc)}
            status = 500
        write_json(self, status, payload)

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}")


if __name__ == "__main__":
    print(f"listening on {PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

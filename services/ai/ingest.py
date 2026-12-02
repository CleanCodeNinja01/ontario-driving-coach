"""Load markdown sections into Postgres with Ollama embeddings.

Each H2 heading becomes one source section. Re-running replaces that section's chunks.
"""

import os
import re
import sys
from pathlib import Path

import httpx
import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

TITLE = "Starter notes"
EMBED_DIM = int(os.environ.get("EMBED_DIM", "768"))


def sections(markdown: str) -> list[tuple[str, str]]:
    parts = re.split(r"^## ", markdown, flags=re.M)
    found = []
    for part in parts[1:]:
        heading, _, body = part.partition("\n")
        text = body.strip()
        if heading.strip() and text:
            found.append((heading.strip(), text))
    return found


def embed(client: httpx.Client, text: str) -> list[float]:
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    model = os.environ["EMBED_MODEL"]
    response = client.post(
        f"{base}/embeddings",
        json={"model": model, "input": text},
        timeout=120,
    )
    response.raise_for_status()
    vector = response.json()["data"][0]["embedding"]
    if len(vector) != EMBED_DIM:
        raise SystemExit(f"expected {EMBED_DIM} dimensions, got {len(vector)}")
    return vector


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data" / "starter-notes.md"
    chunks = sections(path.read_text())
    if not chunks:
        raise SystemExit(f"no ## sections in {path}")

    schema = (Path(__file__).parent / "schema.sql").read_text()
    with httpx.Client() as http, psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(schema)
        for ordinal, (section, content) in enumerate(chunks):
            vector = embed(http, content)
            literal = "[" + ",".join(str(v) for v in vector) + "]"
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO sources (title, section)
                    VALUES (%s, %s)
                    ON CONFLICT (title, section) DO UPDATE SET title = EXCLUDED.title
                    RETURNING id
                    """,
                    (TITLE, section),
                )
                source_id = cur.fetchone()[0]
                cur.execute("DELETE FROM chunks WHERE source_id = %s", (source_id,))
                cur.execute(
                    """
                    INSERT INTO chunks (source_id, ordinal, content, embedding)
                    VALUES (%s, %s, %s, %s::vector)
                    """,
                    (source_id, ordinal, content, literal),
                )
            print(f"stored {section}")
        conn.commit()


if __name__ == "__main__":
    main()

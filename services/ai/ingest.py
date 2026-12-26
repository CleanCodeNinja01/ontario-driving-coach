"""Load markdown sections into Postgres with Ollama embeddings.

The H1 is the source title. Each H2 becomes one section. With no path argument, every file in data/ is loaded. Re-running replaces that section's chunks.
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

EMBED_DIM = int(os.environ.get("EMBED_DIM", "768"))
DATA = Path(__file__).parent / "data"


def title_and_sections(markdown: str) -> tuple[str, list[tuple[str, str]]]:
    heading = re.search(r"^# (.+)$", markdown, flags=re.M)
    title = heading.group(1).strip() if heading else "Notes"
    parts = re.split(r"^## ", markdown, flags=re.M)
    found = []
    for part in parts[1:]:
        section, _, body = part.partition("\n")
        text = body.strip()
        if section.strip() and text:
            found.append((section.strip(), text))
    return title, found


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


def paths() -> list[Path]:
    if len(sys.argv) > 1:
        return [Path(sys.argv[1])]
    return sorted(DATA.glob("*.md"))


def sections_in(files: list[Path]) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for path in files:
        title, chunks = title_and_sections(path.read_text())
        for section, _content in chunks:
            found.add((title, section))
    return found


def prune(conn: psycopg.Connection, keep: set[tuple[str, str]]) -> None:
    rows = conn.execute("SELECT id, title, section FROM sources").fetchall()
    for source_id, title, section in rows:
        if (title, section) not in keep:
            conn.execute("DELETE FROM sources WHERE id = %s", (source_id,))
            print(f"removed {title} — {section}")


def main() -> None:
    files = paths()
    if not files:
        raise SystemExit(f"no markdown in {DATA}")

    schema = (Path(__file__).parent / "schema.sql").read_text()
    with httpx.Client() as http, psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(schema)
        for path in files:
            title, chunks = title_and_sections(path.read_text())
            if not chunks:
                raise SystemExit(f"no ## sections in {path}")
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
                        (title, section),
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
                print(f"stored {title} — {section}")
        if len(sys.argv) == 1:
            prune(conn, sections_in(files))
        conn.commit()


if __name__ == "__main__":
    main()

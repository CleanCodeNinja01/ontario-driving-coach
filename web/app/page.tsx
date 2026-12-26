"use client";

import { FormEvent, useEffect, useState } from "react";

const AI_BASE = process.env.NEXT_PUBLIC_AI_BASE_URL ?? "http://127.0.0.1:8000";

type Citation = { title: string; section: string };

type AskResponse = {
  answer?: string;
  citations?: Citation[];
  error?: string;
};

type SourcesResponse = {
  sources?: Citation[];
  error?: string;
};

export default function Page() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [sources, setSources] = useState<Citation[]>([]);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("Checking the coach…");

  useEffect(() => {
    fetch(`${AI_BASE}/health`)
      .then(async (response) => {
        const payload = (await response.json()) as { ok?: boolean; chunks?: number; error?: string };
        if (!response.ok || payload.error || !payload.ok) {
          throw new Error(payload.error || "The coach is not ready.");
        }
        setStatus(`${payload.chunks ?? 0} sections stored.`);
      })
      .catch(() => {
        setStatus("The coach could not be reached.");
      });
    fetch(`${AI_BASE}/sources`)
      .then(async (response) => {
        const payload = (await response.json()) as SourcesResponse;
        if (!response.ok || payload.error) {
          throw new Error(payload.error || `The coach returned ${response.status}.`);
        }
        setSources(payload.sources ?? []);
      })
      .catch(() => {
        setSources([]);
      });
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const text = question.trim();
    if (!text) return;
    setPending(true);
    setError("");
    setAnswer("");
    setCitations([]);
    try {
      const response = await fetch(`${AI_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
      });
      const payload = (await response.json()) as AskResponse;
      if (!response.ok || payload.error) {
        throw new Error(payload.error || `The coach returned ${response.status}.`);
      }
      setAnswer(payload.answer ?? "");
      setCitations(payload.citations ?? []);
    } catch (err) {
      const message = err instanceof Error ? err.message : "";
      setError(
        message && message !== "Failed to fetch" ? message : "The coach could not be reached.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <main>
      <h1>Ontario Driving Coach</h1>
      <p className="lead">Ask from the notes that are stored locally.</p>
      <p className={status === "The coach could not be reached." ? "status error" : "status"}>{status}</p>
      <form onSubmit={onSubmit}>
        <label htmlFor="question">Question</label>
        <textarea
          id="question"
          name="question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="What should I do at a stop sign?"
        />
        <button type="submit" disabled={pending || question.trim() === ""}>
          {pending ? "Asking…" : "Ask"}
        </button>
      </form>
      {error ? <p className="answer error">{error}</p> : null}
      {answer ? (
        <section className="answer">
          <h2>Answer</h2>
          <p>{answer}</p>
          {citations.length > 0 ? (
            <>
              <h2>Cited sections</h2>
              <ul>
                {citations.map((item) => (
                  <li key={`${item.title}-${item.section}`}>
                    {item.title} — {item.section}
                  </li>
                ))}
              </ul>
            </>
          ) : null}
        </section>
      ) : null}
      {sources.length > 0 ? (
        <section className="sources">
          <h2>Stored sections</h2>
          <ul>
            {sources.map((item) => (
              <li key={`${item.title}-${item.section}`}>
                {item.title} — {item.section}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </main>
  );
}

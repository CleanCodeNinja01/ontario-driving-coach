"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

const AI_BASE = process.env.NEXT_PUBLIC_AI_BASE_URL ?? "http://127.0.0.1:8000";

type Citation = { title: string; section: string; content?: string };

type AskResponse = {
  answer?: string;
  citations?: Citation[];
  error?: string;
};

type SourcesResponse = {
  sources?: Citation[];
  error?: string;
};

type PracticeQuestion = {
  id: string;
  question: string;
  title: string;
  section: string;
};

type PracticeResponse = {
  questions?: PracticeQuestion[];
  error?: string;
};

type Mode = "ask" | "practice" | "notes";

export default function Page() {
  const [mode, setMode] = useState<Mode>("ask");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [sources, setSources] = useState<Citation[]>([]);
  const [openSection, setOpenSection] = useState("");
  const [practice, setPractice] = useState<PracticeQuestion[]>([]);
  const [practiceIndex, setPracticeIndex] = useState(0);
  const [practiceAnswer, setPracticeAnswer] = useState("");
  const [revealed, setRevealed] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("Checking the coach…");

  useEffect(() => {
    fetch(`${AI_BASE}/health`)
      .then(async (response) => {
        const payload = (await response.json()) as {
          ok?: boolean;
          chunks?: number;
          model_ready?: boolean;
          error?: string;
        };
        if (!response.ok || payload.error) {
          throw new Error(payload.error || "The coach is not ready.");
        }
        if (!payload.model_ready) {
          setStatus("The chat model is not reachable.");
          return;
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
    fetch(`${AI_BASE}/practice`)
      .then(async (response) => {
        const payload = (await response.json()) as PracticeResponse;
        if (!response.ok || payload.error) {
          throw new Error(payload.error || `The coach returned ${response.status}.`);
        }
        setPractice(payload.questions ?? []);
      })
      .catch(() => {
        setPractice([]);
      });
  }, []);

  const currentPractice = practice[practiceIndex];
  const practiceNote = useMemo(() => {
    if (!currentPractice) return undefined;
    return sources.find(
      (item) => item.title === currentPractice.title && item.section === currentPractice.section,
    );
  }, [currentPractice, sources]);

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

  function citationText(item: Citation) {
    return sources.find((source) => source.title === item.title && source.section === item.section)
      ?.content;
  }

  function nextPractice() {
    setPracticeIndex((index) => (practice.length === 0 ? 0 : (index + 1) % practice.length));
    setPracticeAnswer("");
    setRevealed(false);
  }

  const unreachable =
    status === "The coach could not be reached." || status === "The chat model is not reachable.";

  return (
    <main>
      <h1>Ontario Driving Coach</h1>
      <p className="lead">Ask from the notes that are stored locally, or practise a section.</p>
      <p className={unreachable ? "status error" : "status"}>{status}</p>
      <nav className="modes">
        <button type="button" className={mode === "ask" ? "active" : ""} onClick={() => setMode("ask")}>
          Ask
        </button>
        <button
          type="button"
          className={mode === "practice" ? "active" : ""}
          onClick={() => setMode("practice")}
        >
          Practice
        </button>
        <button
          type="button"
          className={mode === "notes" ? "active" : ""}
          onClick={() => setMode("notes")}
        >
          Notes
        </button>
      </nav>

      {mode === "ask" ? (
        <>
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
                        <strong>
                          {item.title} — {item.section}
                        </strong>
                        {citationText(item) ? <p>{citationText(item)}</p> : null}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}
            </section>
          ) : null}
        </>
      ) : null}

      {mode === "practice" ? (
        <section className="practice">
          {currentPractice ? (
            <>
              <p className="status">
                Question {practiceIndex + 1} of {practice.length}
              </p>
              <h2>{currentPractice.question}</h2>
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  if (practiceAnswer.trim()) setRevealed(true);
                }}
              >
                <label htmlFor="practice-answer">Your answer</label>
                <textarea
                  id="practice-answer"
                  value={practiceAnswer}
                  onChange={(event) => setPracticeAnswer(event.target.value)}
                />
                <button type="submit" disabled={practiceAnswer.trim() === ""}>
                  Show the notes
                </button>
              </form>
              {revealed ? (
                <div className="answer">
                  <h2>
                    {currentPractice.title} — {currentPractice.section}
                  </h2>
                  <p>{practiceNote?.content ?? "That section is not stored."}</p>
                  <button type="button" onClick={nextPractice}>
                    Next question
                  </button>
                </div>
              ) : null}
            </>
          ) : (
            <p>No practice questions are loaded.</p>
          )}
        </section>
      ) : null}

      {mode === "notes" ? (
        <section className="sources">
          <h2>Stored sections</h2>
          {sources.length === 0 ? <p>No sections are stored.</p> : null}
          <ul>
            {sources.map((item) => {
              const key = `${item.title}-${item.section}`;
              const open = openSection === key;
              return (
                <li key={key}>
                  <button type="button" className="link" onClick={() => setOpenSection(open ? "" : key)}>
                    {item.title} — {item.section}
                  </button>
                  {open && item.content ? <p>{item.content}</p> : null}
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}
    </main>
  );
}

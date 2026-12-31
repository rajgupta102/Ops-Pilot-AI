import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function App() {
  const [csvFile, setCsvFile] = useState(null);
  const [docFile, setDocFile] = useState(null);
  const [question, setQuestion] = useState("");
  const [analytics, setAnalytics] = useState(null);
  const [answer, setAnswer] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function uploadCsv(event) {
    event.preventDefault();
    if (!csvFile) return;
    setBusy(true);
    setMessage("");
    setAnalytics(null);
    try {
      const body = new FormData();
      body.append("file", csvFile);
      const response = await fetch(`${API_BASE}/analytics/csv`, { method: "POST", body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "CSV analysis failed");
      setAnalytics(data);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function ingestDocument(event) {
    event.preventDefault();
    if (!docFile) return;
    setBusy(true);
    setMessage("");
    try {
      const body = new FormData();
      body.append("file", docFile);
      const response = await fetch(`${API_BASE}/documents/ingest`, { method: "POST", body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Document indexing failed");
      setMessage(`Indexed ${data.chunks} text chunks from ${data.filename}.`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function askQuestion(event) {
    event.preventDefault();
    if (!question.trim()) return;
    setBusy(true);
    setMessage("");
    setAnswer(null);
    try {
      const response = await fetch(`${API_BASE}/documents/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Question failed");
      setAnswer(data);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <header className="hero">
        <div className="eyebrow">BUSINESS INTELLIGENCE WORKSPACE</div>
        <h1>OpsPilot <span>AI</span></h1>
        <p>Turn business files into useful insights and grounded answers.</p>
        <div className="status"><i /> API workspace · Local development</div>
      </header>

      {message && <div className="notice" role="status">{message}</div>}

      <section className="grid">
        <article className="panel">
          <div className="number">01 / ANALYTICS</div>
          <h2>Explore a dataset</h2>
          <p>Upload a CSV to inspect its shape, missing values, and numeric columns.</p>
          <form onSubmit={uploadCsv}>
            <label className="file-input">
              <span>{csvFile ? csvFile.name : "Choose a CSV file"}</span>
              <input type="file" accept=".csv,text/csv" onChange={(e) => setCsvFile(e.target.files?.[0] || null)} />
            </label>
            <button disabled={!csvFile || busy}>{busy ? "Working…" : "Analyze dataset"}</button>
          </form>
          {analytics && (
            <div className="results">
              <div className="metrics">
                <div><strong>{analytics.rows.toLocaleString()}</strong><small>Rows</small></div>
                <div><strong>{analytics.columns_count}</strong><small>Columns</small></div>
              </div>
              <h3>Columns</h3>
              <p>{analytics.columns.join(", ")}</p>
              <h3>Missing values</h3>
              <ul>{Object.entries(analytics.missing_values).map(([key, value]) => <li key={key}>{key}: <b>{value}</b></li>)}</ul>
              <h3>Preview</h3>
              <pre>{JSON.stringify(analytics.preview.slice(0, 3), null, 2)}</pre>
            </div>
          )}
        </article>

        <article className="panel">
          <div className="number">02 / DOCUMENT INTELLIGENCE</div>
          <h2>Ask your documents</h2>
          <p>Index a TXT or Markdown file, then ask a question about its contents.</p>
          <form onSubmit={ingestDocument}>
            <label className="file-input">
              <span>{docFile ? docFile.name : "Choose a TXT or Markdown file"}</span>
              <input type="file" accept=".txt,.md,text/plain,text/markdown" onChange={(e) => setDocFile(e.target.files?.[0] || null)} />
            </label>
            <button className="secondary" disabled={!docFile || busy}>{busy ? "Working…" : "Index document"}</button>
          </form>
          <form className="question-form" onSubmit={askQuestion}>
            <label htmlFor="question">Your question</label>
            <textarea id="question" rows="3" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="What are the key points in this document?" />
            <button disabled={!question.trim() || busy}>Ask OpsPilot</button>
          </form>
          {answer && <div className="answer"><h3>Answer</h3><p>{answer.answer}</p><small>Sources: {answer.sources.join(", ") || "No source metadata"}</small></div>}
        </article>
      </section>
      <footer>OpsPilot AI · Portfolio project · Built with React and FastAPI</footer>
    </main>
  );
}

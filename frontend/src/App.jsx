import { useEffect, useState } from "react";

const REGIONS = [
  { value: "", label: "Any / not specified" },
  { value: "ncert", label: "India (NCERT/CBSE)" },
  { value: "common_core", label: "United States (Common Core)" },
];

const LANGUAGES = [
  { value: "en", label: "English" },
  { value: "hi", label: "Hindi" },
  { value: "es", label: "Spanish" },
];

export default function App() {
  const [form, setForm] = useState({
    topic: "",
    region: "",
    grade: "",
    subject: "",
    language: "en",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [activeTab, setActiveTab] = useState("lesson_plan");
  const [history, setHistory] = useState([]);

  const update = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function loadHistory() {
    try {
      const res = await fetch("/api/history");
      if (res.ok) setHistory(await res.json());
    } catch {
      // history is non-critical; ignore fetch errors
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  async function openHistoryItem(id) {
    setError("");
    try {
      const res = await fetch(`/api/history/${id}`);
      if (!res.ok) throw new Error("Could not load that item.");
      const record = await res.json();
      setResult(record.artifacts);
      setActiveTab("lesson_plan");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(err.message);
    }
  }

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    setResult(null);
    if (!form.topic.trim()) {
      setError("Please enter a topic.");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `Request failed (${res.status})`);
      }
      const data = await res.json();
      setResult(data);
      setActiveTab("lesson_plan");
      loadHistory();
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  const TABS = [
    { id: "lesson_plan", label: "Lesson plan" },
    { id: "worksheet", label: "Worksheet" },
    { id: "explainer", label: "Low-bandwidth explainer" },
    { id: "research_notes", label: "Research notes" },
  ];

  const activeLabel = TABS.find((t) => t.id === activeTab)?.label || "Content";
  const activeContent = result ? result[activeTab] || "" : "";
  const baseName = `${(form.topic || "lesson").trim().replace(/\s+/g, "_")}-${activeTab}`;

  function download(filename, text, type) {
    const blob = new Blob([text], { type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function downloadText() {
    download(`${baseName}.txt`, activeContent, "text/plain;charset=utf-8");
  }

  // Tiny, self-contained, image/JS-free printable HTML for low bandwidth.
  function downloadHtml() {
    const safe = activeContent
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
    const html = `<!doctype html><html><head><meta charset="utf-8">` +
      `<meta name="viewport" content="width=device-width,initial-scale=1">` +
      `<title>${activeLabel} - ${form.topic}</title>` +
      `<style>body{font:16px/1.5 system-ui,sans-serif;max-width:40em;margin:1.5em auto;padding:0 1em;color:#111}h1{font-size:1.3em}pre{white-space:pre-wrap;font-family:inherit}</style>` +
      `</head><body><h1>${activeLabel}: ${form.topic}</h1><pre>${safe}</pre></body></html>`;
    download(`${baseName}.html`, html, "text/html;charset=utf-8");
  }

  return (
    <div className="page">
      <header className="hero">
        <h1>Curriculum Gap Agent</h1>
        <p>Turn any topic into a ready-to-teach lesson plan for under-resourced classrooms.</p>
      </header>

      <form className="card form" onSubmit={onSubmit}>
        <label className="field">
          <span>Topic *</span>
          <input
            type="text"
            placeholder="e.g. Photosynthesis"
            value={form.topic}
            onChange={update("topic")}
          />
        </label>

        <div className="row">
          <label className="field">
            <span>Region / curriculum</span>
            <select value={form.region} onChange={update("region")}>
              {REGIONS.map((r) => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </label>

          <label className="field">
            <span>Grade</span>
            <input
              type="text"
              placeholder="e.g. 7"
              value={form.grade}
              onChange={update("grade")}
            />
          </label>
        </div>

        <div className="row">
          <label className="field">
            <span>Subject</span>
            <input
              type="text"
              placeholder="e.g. Science"
              value={form.subject}
              onChange={update("subject")}
            />
          </label>

          <label className="field">
            <span>Language</span>
            <select value={form.language} onChange={update("language")}>
              {LANGUAGES.map((l) => (
                <option key={l.value} value={l.value}>{l.label}</option>
              ))}
            </select>
          </label>
        </div>

        <button type="submit" disabled={loading}>
          {loading ? "Generating…" : "Generate lesson plan"}
        </button>
      </form>

      {error && <div className="card error">{error}</div>}

      {loading && (
        <div className="card muted">
          The agents are working: researching, planning, building a worksheet, and
          writing a low-bandwidth explainer. This usually takes 20-40 seconds.
        </div>
      )}

      {result && (
        <article className="card result">
          <div className="tabs">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`tab ${activeTab === t.id ? "active" : ""}`}
                onClick={() => setActiveTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          <div className="toolbar">
            <button type="button" className="ghost" onClick={downloadText}>
              Download .txt
            </button>
            <button type="button" className="ghost" onClick={downloadHtml}>
              Download printable HTML
            </button>
            <button type="button" className="ghost" onClick={() => window.print()}>
              Print / Save PDF
            </button>
          </div>
          <pre className="printable">{result[activeTab] || "(empty)"}</pre>
        </article>
      )}

      {history.length > 0 && (
        <section className="card history">
          <h2>History</h2>
          <ul>
            {history.map((h) => (
              <li key={h.id}>
                <button type="button" onClick={() => openHistoryItem(h.id)}>
                  <span className="h-topic">{h.topic}</span>
                  <span className="h-meta">
                    {[h.grade, h.subject, h.language].filter(Boolean).join(" · ")}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

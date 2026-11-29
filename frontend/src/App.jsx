import { useCallback, useEffect, useState } from 'react';

const API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

const initialHealth = {
  backend: { state: 'checking', detail: 'Checking API…' },
  mongodb: { state: 'checking', detail: 'Checking MongoDB Atlas…' },
  copilot: { state: 'checking', detail: 'Checking Copilot server…' },
};

function HealthCard({ title, state, detail, icon }) {
  const label = state === 'online' ? 'Connected' : state === 'offline' ? 'Unavailable' : 'Checking';
  return (
    <div className={`health-card ${state}`}>
      <div className="health-icon">{icon}</div>
      <div className="health-copy">
        <span className="health-title">{title}</span>
        <strong>{label}</strong>
        <small>{detail}</small>
      </div>
      <span className={`health-indicator ${state}`} aria-label={label} />
    </div>
  );
}

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('chat');
  const [health, setHealth] = useState(initialHealth);
  const [healthCheckedAt, setHealthCheckedAt] = useState('');

  const checkHealth = useCallback(async () => {
    setHealth({
      backend: { state: 'checking', detail: 'Checking API…' },
      mongodb: { state: 'checking', detail: 'Checking MongoDB Atlas…' },
      copilot: { state: 'checking', detail: 'Checking Copilot server…' },
    });

    try {
      const response = await fetch(`${API}/health`, { cache: 'no-store' });
      if (!response.ok) throw new Error(`Backend returned HTTP ${response.status}`);
      const data = await response.json();

      setHealth({
        backend: {
          state: data.backend?.connected ? 'online' : 'offline',
          detail: data.backend?.service || 'FastAPI service',
        },
        mongodb: {
          state: data.mongodb?.connected ? 'online' : 'offline',
          detail: data.mongodb?.database
            ? `Atlas · database ${data.mongodb.database}`
            : (data.mongodb?.error || 'MongoDB Atlas'),
        },
        copilot: {
          state: data.copilot?.connected ? 'online' : 'offline',
          detail: data.copilot?.connected
            ? (data.copilot.service || 'Copilot Runtime')
            : (data.copilot?.configured === false
                ? 'Runtime URL is not configured'
                : 'Runtime is sleeping or unavailable'),
        },
      });
      setHealthCheckedAt(new Date().toLocaleTimeString());
    } catch (e) {
      setHealth({
        backend: { state: 'offline', detail: e.message || 'FastAPI is unreachable' },
        mongodb: { state: 'offline', detail: 'Cannot check until backend responds' },
        copilot: { state: 'offline', detail: 'Cannot check until backend responds' },
      });
      setHealthCheckedAt(new Date().toLocaleTimeString());
    }
  }, []);

  async function loadDocuments() {
    try {
      const r = await fetch(`${API}/api/documents`);
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      setDocuments(data.documents || []);
    } catch {
      setError('Could not connect to the backend. Check the Backend status below.');
    }
  }

  useEffect(() => {
    checkHealth();
    loadDocuments();
  }, [checkHealth]);

  async function runIndexing() {
    setBusy(true); setError('');
    try {
      const r = await fetch(`${API}/api/indexing/run`, { method: 'POST' });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Indexing failed');
      await loadDocuments();
      alert(`Indexing complete: ${data.completed} completed, ${data.skipped} skipped, ${data.failed} failed.`);
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  async function ask(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setBusy(true); setError(''); setAnswer(''); setSources([]);
    try {
      const r = await fetch(`${API}/api/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, top_k: 5 })
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Question failed');
      setAnswer(data.answer); setSources(data.sources || []);
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brandmark">D</div><div><b>DocuMind AI</b><small>Oracle Knowledge Base</small></div></div>
      <button className={tab === 'chat' ? 'nav active' : 'nav'} onClick={() => setTab('chat')}>✦ Ask documents</button>
      <button className={tab === 'docs' ? 'nav active' : 'nav'} onClick={() => setTab('docs')}>▤ Document library</button>
      <div className="sidebottom"><span className="dot"></span> Atlas RAG workspace</div>
    </aside>
    <main className="main">
      <header>
        <div>
          <span className="eyebrow">DOCUMENT INTELLIGENCE</span>
          <h1>{tab === 'chat' ? 'Ask your Oracle documents' : 'Document library'}</h1>
          <p>Search across Oracle technology guides using natural language.</p>
        </div>
        <div className="header-actions">
          <div className="account-pill"><span className="avatar">C</span><span><small>Account</small><b>Christina</b></span></div>
          <button className="outline" onClick={() => { checkHealth(); loadDocuments(); }}>↻ Refresh</button>
        </div>
      </header>

      <section className="system-status" aria-label="System connection status">
        <div className="status-heading">
          <div><span className="eyebrow">SYSTEM STATUS</span><h2>Service connections</h2></div>
          <span className="checked-at">{healthCheckedAt ? `Last checked ${healthCheckedAt}` : 'Checking services…'}</span>
        </div>
        <div className="health-grid">
          <HealthCard title="Backend API" state={health.backend.state} detail={health.backend.detail} icon="API" />
          <HealthCard title="MongoDB Atlas" state={health.mongodb.state} detail={health.mongodb.detail} icon="DB" />
          <HealthCard title="Copilot Server" state={health.copilot.state} detail={health.copilot.detail} icon="AI" />
        </div>
      </section>

      {error && <div className="error">{error}</div>}
      {tab === 'chat' ? <section className="chatpanel">
        <div className="welcome"><div className="spark">✦</div><h2>What would you like to know?</h2><p>Ask questions about Oracle Fusion, EBS, APEX, PL/SQL, OCI and more.</p>
        <div className="suggestions">{['How do I troubleshoot a long-running ESS job?','Explain Oracle Fusion job and duty roles','What is the difference between INNER JOIN and LEFT JOIN?'].map(q => <button key={q} onClick={() => setQuestion(q)}>{q} ↗</button>)}</div></div>
        {answer && <div className="answer"><h3>Answer</h3><p>{answer}</p><h3>Sources</h3>{sources.map((s, i) => <div className="source" key={s.document_id || i}><b>{s.title}</b><span>{s.category} · {s.author}</span></div>)}</div>}
        <form className="askbar" onSubmit={ask}><textarea value={question} onChange={e => setQuestion(e.target.value)} placeholder="Ask a question about your documents..." rows="2"/><button disabled={busy}>{busy ? 'Working…' : 'Ask DocuMind ↑'}</button></form>
      </section> : <section className="library">
        <div className="libraryhead"><div><h2>{documents.length} documents</h2><p>Metadata is stored separately from original file blobs.</p></div><button onClick={runIndexing} disabled={busy}>{busy ? 'Indexing…' : 'Index documents'}</button></div>
        <div className="docgrid">{documents.map(d => <article className="doc" key={d.document_id}><div className="fileicon">{(d.file_format || 'DOC').toUpperCase()}</div><div className="category">{d.category}</div><h3>{d.title}</h3><p>{d.author}</p><div className="docfoot"><span>{d.file_format?.toUpperCase()}</span><span className={d.indexing_status === 'completed' ? 'status done' : 'status'}>{d.indexing_status}</span></div></article>)}</div>
        <button className="indexwide" onClick={runIndexing} disabled={busy}>{busy ? 'Indexing documents…' : 'Run RAG indexing'}</button>
      </section>}
      <footer>DocuMind AI · MongoDB Atlas Vector Search + Voyage AI + GitHub Copilot SDK</footer>
    </main>
  </div>;
}

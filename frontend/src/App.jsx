import { useEffect, useState } from 'react';

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('chat');

  async function loadDocuments() {
    try {
      const r = await fetch(`${API}/api/documents`);
      const data = await r.json();
      setDocuments(data.documents || []);
    } catch { setError('Could not connect to the backend. Start FastAPI on port 8000.'); }
  }
  useEffect(() => { loadDocuments(); }, []);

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
      <header><div><span className="eyebrow">DOCUMENT INTELLIGENCE</span><h1>{tab === 'chat' ? 'Ask your Oracle documents' : 'Document library'}</h1><p>Search across Oracle technology guides using natural language.</p></div>
      <button className="outline" onClick={loadDocuments}>↻ Refresh</button></header>
      {error && <div className="error">{error}</div>}
      {tab === 'chat' ? <section className="chatpanel">
        <div className="welcome"><div className="spark">✦</div><h2>What would you like to know?</h2><p>Ask questions about Oracle Fusion, EBS, APEX, PL/SQL, OCI and more.</p>
        <div className="suggestions">{['How do I troubleshoot a long-running ESS job?','Explain Oracle Fusion job and duty roles','What is the difference between INNER JOIN and LEFT JOIN?'].map(q => <button key={q} onClick={() => setQuestion(q)}>{q} ↗</button>)}</div></div>
        {answer && <div className="answer"><h3>Answer</h3><p>{answer}</p><h3>Sources</h3>{sources.map(s => <div className="source" key={s.document_id}><b>{s.title}</b><span>{s.category} · {s.author}</span></div>)}</div>}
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

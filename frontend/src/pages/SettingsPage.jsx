import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, KeyRound, Server, Settings2 } from "lucide-react";
import { api } from "../api/client";
import { Badge, Button, Card, Skeleton } from "../components/ui";

export default function SettingsPage() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");

  async function loadStatus() {
    setError("");
    try {
      setStatus(await api.getStatus());
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  useEffect(() => { loadStatus(); }, []);

  return (
    <section className="settings-page">
      <div className="date-line"><span className="date-rule" /> WORKSPACE PREFERENCES</div>
      <div className="settings-heading"><span className="tool-page-icon"><Settings2 size={19} /></span><div><h1>Settings</h1><p className="page-intro">Check service configuration. Secrets stay in the backend environment.</p></div></div>
      {error && <div className="inline-error" role="alert"><AlertCircle size={16} />{error}<Button variant="secondary" type="button" onClick={loadStatus}>Try again</Button></div>}
      <div className="settings-grid">
        <Card className="settings-card"><div className="settings-card-heading"><span className="settings-icon"><KeyRound size={17} /></span><div><h2>AI provider</h2><p>Backend-only model access</p></div>{status ? <Badge tone={status.llm_configured ? "green" : "amber"}>{status.llm_configured ? "Connected" : "Not configured"}</Badge> : <Skeleton className="badge-skeleton" />}</div>
          {status ? <><div className="settings-detail"><span>Configured model</span><strong>{status.llm_model}</strong></div><div className="settings-explainer"><p>{status.llm_configured ? "The backend has an API key configured. Generated content is returned by the configured provider and should be reviewed before use." : "AI generation is unavailable until an LLM_API_KEY is set in the backend .env file. The interface will show a clear error instead of substituting mock AI output."}</p><code>LLM_API_KEY=your_provider_key</code><small>Do not add provider keys to frontend files or Vite environment variables.</small></div></> : <Skeleton className="settings-skeleton" />}
        </Card>
        <Card className="settings-card"><div className="settings-card-heading"><span className="settings-icon settings-icon-blue"><Server size={17} /></span><div><h2>Knowledge retrieval</h2><p>Sentence Transformers and ChromaDB</p></div>{status ? <Badge tone={status.knowledge_ready ? "green" : "amber"}>{status.knowledge_ready ? "Ready" : "Setup needed"}</Badge> : <Skeleton className="badge-skeleton" />}</div>
          {status ? <><div className="settings-detail"><span>RAG packages</span><strong>{status.rag_dependencies_installed ? "Installed" : "Not installed"}</strong></div><div className="settings-detail"><span>Knowledge files / indexed chunks</span><strong>{status.knowledge_documents} / {status.knowledge_indexed_documents}</strong></div><div className="settings-explainer"><p>Only ingested reference documents can ground answers. The knowledge assistant does not present general LLM output as retrieved evidence.</p><code>python -m pip install -r backend\requirements-rag.txt</code><small>Add approved .md or .txt references to backend/data/knowledge, then from the backend folder run <code>python -m app.rag.ingest</code>.</small></div></> : <Skeleton className="settings-skeleton" />}
        </Card>
        <Card className="settings-card status-summary-card"><div className="settings-card-heading"><span className="settings-icon settings-icon-green"><CheckCircle2 size={17} /></span><div><h2>Workspace status</h2><p>Connection and local persistence</p></div><Badge tone="green">Available</Badge></div><div className="settings-explainer"><p>Projects and saved deliverables are stored by the DesignMate API in its configured SQLite database.</p><Button variant="secondary" type="button" onClick={loadStatus}>Refresh service status</Button></div></Card>
      </div>
    </section>
  );
}

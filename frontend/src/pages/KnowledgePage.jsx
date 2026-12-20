import { useCallback, useEffect, useState } from "react";
import { AlertCircle, ArrowUp, BookOpen, FileSearch, Info, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/ToastProvider";
import { Badge, Button, Card, EmptyState, Field, Skeleton } from "../components/ui";

export default function KnowledgePage() {
  const [status, setStatus] = useState(null);
  const [sources, setSources] = useState([]);
  const [indexedChunks, setIndexedChunks] = useState(0);
  const [embeddingModel, setEmbeddingModel] = useState("");
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState("");
  const [statusError, setStatusError] = useState("");
  const [loading, setLoading] = useState(false);
  const [reindexing, setReindexing] = useState(false);
  const { notify } = useToast();

  const refreshKnowledge = useCallback(async () => {
    setStatusError("");
    const results = await Promise.allSettled([api.getStatus(), api.getKnowledgeSources()]);
    const errors = [];
    if (results[0].status === "fulfilled") {
      setStatus(results[0].value);
    } else {
      errors.push(results[0].reason.message);
    }
    if (results[1].status === "fulfilled") {
      setSources(results[1].value.sources);
      setIndexedChunks(results[1].value.indexed_chunks);
      setEmbeddingModel(results[1].value.embedding_model);
    } else {
      errors.push(results[1].reason.message);
    }
    setStatusError(errors.join(" "));
  }, []);

  useEffect(() => { refreshKnowledge(); }, [refreshKnowledge]);

  async function ask(event) {
    event.preventDefault();
    const question = prompt.trim();
    if (question.length < 4) {
      setError("Enter a question with at least 4 characters.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await api.queryKnowledge(question);
      setMessages((current) => [...current, { question, result }]);
      setPrompt("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  async function reindex() {
    setReindexing(true);
    setError("");
    try {
      const result = await api.reindexKnowledge();
      await refreshKnowledge();
      notify(`Indexed ${result.chunk_count} chunks from ${result.source_count} sources.`);
    } catch (requestError) {
      setError(requestError.message);
      notify(requestError.message, "error");
    } finally {
      setReindexing(false);
    }
  }

  const hasIndex = indexedChunks > 0;

  return (
    <section className="knowledge-page">
      <div className="date-line"><span className="date-rule" /> SEMANTIC KNOWLEDGE ASSISTANT</div>
      <div className="knowledge-heading"><span className="tool-page-icon"><BookOpen size={19} /></span><div><h1>Design knowledge assistant</h1><p className="page-intro">Ask questions grounded in indexed UX and accessibility references. Answers show the actual source sections and excerpts used.</p></div></div>
      <div className="knowledge-layout">
        <div className="knowledge-main">
          <Card className="knowledge-chat-card">
            <div className="knowledge-chat-head"><div><span className="section-kicker">ASK YOUR KNOWLEDGE BASE</span><h2>What would you like to understand?</h2></div><Badge tone={hasIndex ? "green" : "amber"}>{hasIndex ? "Semantic retrieval ready" : "Index not ready"}</Badge></div>
            {!status?.llm_configured && <div className="knowledge-setup-notice" role="status"><Info size={16} /><span><strong>LLM not configured.</strong> Add a backend-only <code>LLM_API_KEY</code> to generate answers. Embedding and retrieval can be configured independently.</span></div>}
            {!hasIndex && status && <div className="knowledge-setup-notice" role="status"><FileSearch size={16} /><span><strong>The knowledge index is empty.</strong> Install the RAG dependencies, then re-index the curated documents. Queries with no relevant evidence will not receive a fabricated answer.</span></div>}
            <form className="knowledge-form" onSubmit={ask}>
              <Field id="knowledge-question" label="Your question" as="textarea" rows={3} value={prompt} onChange={(event) => { setPrompt(event.target.value); setError(""); }} placeholder="How can I make keyboard focus easier to track in a multi-step registration form?" maxLength={4000} required />
              <Button type="submit" disabled={loading || prompt.trim().length < 4}>{loading ? <><span className="button-spinner" /> Retrieving evidence…</> : <>Ask the knowledge base <ArrowUp size={15} /></>}</Button>
            </form>
            {error && <div className="inline-error" role="alert"><AlertCircle size={16} />{error}</div>}
            {messages.length > 0 ? <div className="knowledge-conversation" aria-live="polite">{messages.map(({ question, result }, index) => <article className="knowledge-turn" key={`${index}-${question}`}>
              <div className="knowledge-question-bubble"><span className="section-kicker">YOUR QUESTION</span><p>{question}</p></div>
              <div className="knowledge-answer"><span className="section-kicker">{result.insufficient_evidence ? "EVIDENCE CHECK" : "ANSWER GROUNDED IN YOUR LIBRARY"}</span><p>{result.answer}</p>
                {result.sourced_principles.length > 0 && <section className="sourced-principles"><h3>Sourced principles</h3>{result.sourced_principles.map((principle, principleIndex) => <p key={`${principleIndex}-${principle.text}`}>{principle.text} {principle.citation_ids.map((citationId) => <a className="inline-citation" key={citationId} href={`#${citationId}`} aria-label={`See source ${citationId}`}>[{citationId}]</a>)}</p>)}</section>}
                {result.additional_suggestions.length > 0 && <section className="additional-suggestions"><h3>Additional suggestions <span>Not directly stated in the cited sources</span></h3><ul>{result.additional_suggestions.map((suggestion, suggestionIndex) => <li key={`${suggestionIndex}-${suggestion}`}>{suggestion}</li>)}</ul></section>}
                {result.citations.length > 0 && <section className="citation-list"><h3>Retrieved sources</h3>{result.citations.map((citation) => <article className="citation-card" id={citation.citation_id} key={citation.citation_id}><div className="citation-heading"><Badge tone="blue">{citation.citation_id}</Badge><div><strong>{citation.title}</strong><small>{citation.section} · {citation.source}</small></div>{citation.source_url && <a href={citation.source_url} target="_blank" rel="noreferrer" className="citation-link">Original source</a>}</div><blockquote>{citation.excerpt}</blockquote>{citation.retrieval_date && <small className="citation-date">Source metadata retrieved {citation.retrieval_date}</small>}</article>)}</section>}
              </div>
            </article>)}</div> : <EmptyState icon={FileSearch} title="Start with your curated library" description="Index the starter UX and accessibility summaries, then ask a question. If the retrieved evidence does not support an answer, DesignMate will say so." />}
          </Card>
        </div>
        <aside className="knowledge-sidebar">
          <Card className="service-card"><div className="service-card-title"><BookOpen size={17} /><h2>Retrieval status</h2></div>
            {statusError ? <div className="inline-error" role="alert">{statusError}</div> : status ? <>
              <div className="service-stat"><span>Curated files</span><strong>{status.knowledge_documents}</strong></div>
              <div className="service-stat"><span>Indexed chunks</span><strong>{indexedChunks}</strong></div>
              <div className="service-stat"><span>Embedding model</span><strong className="model-name">{embeddingModel || status.embedding_model || "Not available"}</strong></div>
              <div className="service-stat"><span>Vector search</span><Badge tone={status.knowledge_ready ? "green" : "amber"}>{status.knowledge_ready ? "Ready" : status.rag_dependencies_installed ? "Index empty" : "Dependencies missing"}</Badge></div>
              <div className="service-stat"><span>Answer generation</span><Badge tone={status.llm_configured ? "green" : "amber"}>{status.llm_configured ? status.llm_model : "LLM not configured"}</Badge></div>
              <Button variant="secondary" className="reindex-button" type="button" disabled={reindexing || !status.rag_dependencies_installed} onClick={reindex}><RefreshCw size={14} className={reindexing ? "spin-icon" : ""} />{reindexing ? "Re-indexing…" : "Re-index documents"}</Button>
            </> : <Skeleton className="status-skeleton" />}
            <div className="rag-explainer"><Info size={15} /><div><p><strong>Three distinct steps</strong></p><ol><li>Embeddings convert each text chunk into a vector using the configured Sentence Transformers model.</li><li>Retrieval compares your question vector with stored chunk vectors in ChromaDB.</li><li>Answer generation sends only the retrieved evidence to the backend LLM.</li></ol></div></div>
          </Card>
          <Card className="service-card sources-card"><div className="service-card-title"><FileSearch size={17} /><h2>Indexed sources</h2></div>{sources.length ? <div className="indexed-source-list">{sources.map((source) => <article className="indexed-source" key={source.source}><strong>{source.title}</strong><small>{source.chunk_count} chunks · {source.content_type.replaceAll("_", " ")}</small>{source.source_url && <a href={source.source_url} target="_blank" rel="noreferrer">{source.source_url}</a>}</article>)}</div> : <p className="no-sources">No indexed source documents yet. Re-index after installing the retrieval dependencies.</p>}</Card>
        </aside>
      </div>
    </section>
  );
}

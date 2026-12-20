import { useMemo, useState } from "react";
import { Check, Clipboard, RefreshCw } from "lucide-react";
import { Button, Card } from "./ui";
import { useToast } from "./ToastProvider";

function formatText(output) {
  return Object.entries(output)
    .map(([key, value]) => {
      const title = key.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
      if (Array.isArray(value)) {
        const items = value.map((item) => {
          if (typeof item !== "object" || item === null) return `- ${item}`;
          const name = item.title || item.severity || "Item";
          const details = Object.entries(item)
            .filter(([field]) => !["title", "severity"].includes(field))
            .map(([field, detail]) => `${field.replaceAll("_", " ")}: ${Array.isArray(detail) ? detail.join(", ") : detail}`)
            .join("; ");
          return `- ${name}${details ? ` — ${details}` : ""}`;
        });
        return `${title}\n${items.join("\n")}`;
      }
      return `${title}\n${value}`;
    })
    .join("\n\n");
}

function FlowDiagram({ steps }) {
  return (
    <ol className="flow-diagram" aria-label="Generated user flow diagram">
      {steps.map((step, index) => (
        <li className={`flow-node flow-node-${step.node_type}`} key={`${index}-${step.title}`}>
          <span className="flow-node-position">{index + 1}</span>
          <div className="flow-node-content"><span className="flow-node-type">{step.node_type}</span><strong>{step.title}</strong><p>{step.description}</p>
            {step.decision_options?.length > 0 && <div className="flow-options">{step.decision_options.map((option) => <span key={option}>{option}</span>)}</div>}
          </div>
        </li>
      ))}
    </ol>
  );
}

function DetailList({ title, values }) {
  return <section className="generated-section"><h3>{title}</h3><ul>{values.map((value, index) => <li key={`${index}-${value}`}>{value}</li>)}</ul></section>;
}

function ReviewFindings({ findings }) {
  const order = { critical: 0, high: 1, medium: 2, low: 3 };
  return <div className="review-findings">{[...findings].sort((a, b) => order[a.severity] - order[b.severity]).map((finding, index) => <article className="review-finding" key={`${finding.severity}-${index}`}><span className={`severity-badge severity-${finding.severity}`}>{finding.severity}</span><h3>{finding.affected_user}</h3><p>{finding.explanation}</p><div className="finding-fix"><strong>Recommended fix</strong><p>{finding.recommended_fix}</p></div><small>{finding.wcag_reference ? `WCAG reference: ${finding.wcag_reference}${finding.wcag_source ? ` · Source: ${finding.wcag_source}` : ""}` : "No WCAG reference was grounded in the available knowledge base."}</small></article>)}</div>;
}

export default function OutputPanel({ output, kind, savedOutput, loading, onRegenerate }) {
  const [copied, setCopied] = useState(false);
  const { notify } = useToast();
  const copyText = useMemo(() => formatText(output), [output]);

  async function copyOutput() {
    try {
      await navigator.clipboard.writeText(copyText);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      notify("Clipboard access was denied by the browser.", "error");
      setCopied(false);
    }
  }

  return (
    <Card className="output-panel">
      <div className="output-header"><div><span className="section-kicker">DESIGNMATE OUTPUT</span><h2>Your deliverable</h2></div><span className="output-source">Saved · AI-generated · review before use</span></div>
      {kind === "brief" && <div className="structured-output">
        <section className="generated-section brief-problem"><h3>Problem statement</h3><p>{output.problem_statement}</p></section>
        <div className="generated-grid"><DetailList title="Goals" values={output.goals} /><DetailList title="Target users" values={output.target_users} /><DetailList title="Key features" values={output.key_features} /><DetailList title="Assumptions" values={output.assumptions} /><DetailList title="Scope" values={output.scope} /><DetailList title="Success metrics" values={output.success_metrics} /><DetailList title="Open questions" values={output.open_questions} /></div>
      </div>}
      {kind === "persona" && <div className="structured-output">
        <div className="persona-hypothesis">{output.validation_notice}</div><section className="generated-section persona-intro"><span className="section-kicker">SYNTHETIC PERSONA</span><h3>{output.persona_name}</h3><p>{output.context}</p></section>
        <div className="generated-grid"><DetailList title="Goals" values={output.goals} /><DetailList title="Behaviors" values={output.behaviors} /><DetailList title="Motivations" values={output.motivations} /><DetailList title="Frustrations" values={output.frustrations} /><DetailList title="Needs" values={output.needs} /><DetailList title="Design implications" values={output.design_implications} /></div>
      </div>}
      {kind === "flow" && <div className="structured-output">
        <FlowDiagram steps={output.steps} />
        <div className="generated-grid"><DetailList title="Alternate paths" values={output.alternate_paths} /><DetailList title="Error and recovery states" values={output.error_recovery_states} /></div>
      </div>}
      {kind === "review" && <div className="structured-output">
        <p className="review-summary">{output.overall_summary}</p><ReviewFindings findings={output.findings} />
        <p className="review-limitation">{output.review_limitations}</p>
      </div>}
      <div className="output-footer"><span className="saved-output-state"><Check size={14} /> Saved{savedOutput?.project_id ? " to project" : " to your library"}{savedOutput?.created_at ? ` · ${new Date(savedOutput.created_at).toLocaleString()}` : ""}</span><div className="output-actions"><Button variant="secondary" type="button" onClick={copyOutput} disabled={loading}>{copied ? <Check size={15} /> : <Clipboard size={15} />}{copied ? "Copied" : "Copy"}</Button><Button variant="quiet" type="button" onClick={onRegenerate} disabled={loading}><RefreshCw size={15} />{loading ? "Regenerating…" : "Regenerate"}</Button></div></div>
    </Card>
  );
}

import { useCallback, useEffect, useState } from "react";
import { ArrowRight, CircleAlert, FileText, Plus } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { useToast } from "../components/ToastProvider";
import { Badge, Button, Card, EmptyState, Skeleton } from "../components/ui";

const projectTools = [
  ["Product brief", "brief"],
  ["User persona", "persona"],
  ["User flow", "flow"],
  ["Usability review", "review"],
];

export default function ProjectWorkspacePage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [outputs, setOutputs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updating, setUpdating] = useState(false);
  const { notify } = useToast();

  const loadProject = useCallback(async () => {
    setLoading(true);
    try {
      const [nextProject, nextOutputs] = await Promise.all([
        api.getProject(projectId),
        api.getProjectOutputs(projectId),
      ]);
      setProject(nextProject);
      setOutputs(nextOutputs);
      setError("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => { loadProject(); }, [loadProject]);

  async function changeStatus(event) {
    setUpdating(true);
    try {
      const updated = await api.updateProject(project.id, { status: event.target.value });
      setProject(updated);
      notify("Project status updated.");
    } catch (requestError) {
      setError(requestError.message);
      notify(requestError.message, "error");
    } finally {
      setUpdating(false);
    }
  }

  if (loading) return <section className="project-workspace-page"><Skeleton className="workspace-skeleton" /><Skeleton className="workspace-skeleton" /></section>;
  if (error && !project) return <div className="inline-error" role="alert"><CircleAlert size={16} />{error}<Button variant="secondary" type="button" onClick={loadProject}>Retry</Button></div>;

  return (
    <section className="project-workspace-page">
      <div className="date-line"><span className="date-rule" /> PROJECT WORKSPACE</div>
      <div className="workspace-title-row"><div><div className="project-title-badges">{project.is_sample && <Badge tone="blue">Sample content · CampusConnect demo</Badge>}<Badge tone={project.status === "Complete" ? "green" : "neutral"}>{project.status}</Badge></div><h1>{project.title}</h1><p className="page-intro">{project.description || "Add a product description to make your project context clearer."}</p></div><label className="status-select-label" htmlFor="project-status">Project status<select id="project-status" value={project.status} disabled={updating} onChange={changeStatus}><option>Planning</option><option>In progress</option><option>On hold</option><option>Complete</option></select></label></div>
      {error && <div className="inline-error" role="alert">{error}</div>}
      {project.is_sample && <div className="sample-callout"><strong>Demonstration project</strong><span>This is example content to show how a college community app project can be organized. It is not user research or a real customer project.</span></div>}

      <div className="workspace-columns">
        <div>
          <div className="section-heading"><div><span className="section-kicker">BUILD THE EXPERIENCE</span><h2>Design tools</h2></div></div>
          <div className="workspace-tool-list">{projectTools.map(([label, kind]) => <Link className="workspace-tool-row" to={`/tools/${kind}?projectId=${project.id}`} key={kind}><span className="tool-launch-icon"><FileText size={16} /></span><span><strong>{label}</strong><small>Open tool with this project context</small></span><ArrowRight size={15} /></Link>)}</div>
        </div>
        <Card className="workspace-info-card"><span className="section-kicker">PROJECT DETAILS</span><h2>At a glance</h2><dl><div><dt>Created</dt><dd>{new Date(project.created_at).toLocaleDateString()}</dd></div><div><dt>Status</dt><dd>{project.status}</dd></div><div><dt>Saved deliverables</dt><dd>{outputs.length}</dd></div></dl><Button variant="secondary" type="button" onClick={loadProject}><Plus size={15} /> Refresh project</Button></Card>
      </div>

      <div className="section-heading deliverables-heading"><div><span className="section-kicker">SAVED WORK</span><h2>Deliverables</h2></div><Link className="text-button" to={`/tools/brief?projectId=${project.id}`}>Create a deliverable <ArrowRight size={14} /></Link></div>
      {outputs.length ? <div className="deliverable-list">{outputs.map((output) => <Card className="deliverable-card" key={output.id}><div><Badge tone="neutral">Saved deliverable</Badge><h3>{output.title}</h3><time dateTime={output.created_at}>{new Date(output.created_at).toLocaleString()}</time></div><p>{output.content}</p></Card>)}</div> : <Card><EmptyState icon={FileText} title="No deliverables saved yet" description="Use one of the design tools above, then save your output here to keep it with the project." action={<Link className="button button-secondary" to={`/tools/brief?projectId=${project.id}`}>Start with a product brief <ArrowRight size={14} /></Link>} /></Card>}
    </section>
  );
}

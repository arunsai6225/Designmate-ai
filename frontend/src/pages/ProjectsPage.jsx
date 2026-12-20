import { useCallback, useEffect, useState } from "react";
import { ArrowRight, CircleAlert, FolderKanban, Plus, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useToast } from "../components/ToastProvider";
import { Badge, Button, Card, EmptyState, Field, Modal, Skeleton } from "../components/ui";

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [form, setForm] = useState({ title: "", description: "" });
  const { notify } = useToast();

  const loadProjects = useCallback(async () => {
    setLoading(true);
    try {
      setProjects(await api.getProjects());
      setError("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadProjects(); }, [loadProjects]);

  async function createProject(event) {
    event.preventDefault();
    if (!form.title.trim()) {
      setFormError("Add a project name to continue.");
      return;
    }
    setSaving(true);
    setFormError("");
    try {
      await api.createProject({ title: form.title.trim(), description: form.description.trim(), status: "Planning" });
      setForm({ title: "", description: "" });
      setModalOpen(false);
      notify("Project created.");
      await loadProjects();
    } catch (requestError) {
      setFormError(requestError.message);
    } finally {
      setSaving(false);
    }
  }

  async function deleteProject() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.deleteProject(deleteTarget.id);
      notify(`${deleteTarget.title} deleted.`);
      setDeleteTarget(null);
      await loadProjects();
    } catch (requestError) {
      setError(requestError.message);
      notify(requestError.message, "error");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <section className="projects-page">
      <div className="date-line"><span className="date-rule" /> YOUR DESIGN SPACE</div>
      <div className="projects-page-heading"><div><h1>Projects</h1><p className="page-intro">A home for the questions, explorations, and work in progress.</p></div><Button type="button" onClick={() => { setFormError(""); setModalOpen(true); }}><Plus size={16} /> New project</Button></div>
      {error && <div className="inline-error" role="alert"><CircleAlert size={16} />{error}<button className="text-button" type="button" onClick={loadProjects}>Try again</button></div>}
      {loading ? <div className="project-card-grid" aria-label="Loading projects"><Skeleton className="project-skeleton" /><Skeleton className="project-skeleton" /></div> : projects.length ? <div className="project-card-grid">{projects.map((project, index) => <Card className="project-list-card" key={project.id}>
        <div className={`project-art project-art-${index % 3}`}><span>{project.title.slice(0, 1).toUpperCase()}</span><span className="project-art-label">{project.is_sample ? "DEMO CONTENT" : "DESIGN PROJECT"}</span></div>
        <div className="project-list-content"><div className="project-card-title"><div><h2><Link to={`/projects/${project.id}`}>{project.title}</Link></h2>{project.is_sample && <Badge tone="blue">Sample project</Badge>}</div><Badge tone={project.status === "Complete" ? "green" : "neutral"}>{project.status}</Badge></div>
          <p className="project-description">{project.description || "No product description yet. Open this project to add context and save your design work."}</p>
          <div className="project-card-footer"><span>Created {new Date(project.created_at).toLocaleDateString()}</span><div><Button variant="quiet" type="button" aria-label={`Delete ${project.title}`} onClick={() => setDeleteTarget(project)}><Trash2 size={15} /> Delete</Button><Link to={`/projects/${project.id}`} className="button button-secondary">Open project <ArrowRight size={14} /></Link></div></div>
        </div>
      </Card>)}</div> : <Card><EmptyState icon={FolderKanban} title="Start with a project" description="Give your idea a name and a little context. You can build its brief, personas, flows, and reviews here." action={<Button type="button" onClick={() => setModalOpen(true)}><Plus size={15} /> Create your first project</Button>} /></Card>}

      {modalOpen && <Modal title="Create a project" description="Start a workspace for your next product idea." onClose={() => !saving && setModalOpen(false)}><form className="modal-form" onSubmit={createProject} noValidate>
        <Field id="project-title" label="Project name" value={form.title} onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))} placeholder="For example, CampusConnect" maxLength={160} required error={formError && !form.title.trim() ? formError : ""} />
        <Field id="project-description" label="What are you designing?" as="textarea" rows={3} value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} placeholder="A sentence about the product and who it helps…" maxLength={500} />
        {formError && form.title.trim() && <div className="inline-error" role="alert">{formError}</div>}
        <div className="modal-actions"><Button variant="secondary" type="button" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" disabled={saving}>{saving ? "Creating…" : "Create project"}</Button></div>
      </form></Modal>}
      {deleteTarget && <Modal title="Delete this project?" description={`“${deleteTarget.title}” and its saved deliverables will be permanently deleted.`} onClose={() => !deleting && setDeleteTarget(null)}><div className="modal-actions"><Button variant="secondary" type="button" disabled={deleting} onClick={() => setDeleteTarget(null)}>Keep project</Button><Button variant="danger" type="button" disabled={deleting} onClick={deleteProject}>{deleting ? "Deleting…" : "Delete project"}</Button></div></Modal>}
    </section>
  );
}

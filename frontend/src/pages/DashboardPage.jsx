import { useEffect, useState } from "react";
import { Activity, ArrowRight, BookOpen, FileText, FolderKanban, Sparkles, UserRound } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Badge, Button, Card, EmptyState, Skeleton } from "../components/ui";

const tools = [
  { title: "Product brief", description: "Shape the problem and define what success means.", to: "/tools/brief", icon: FileText },
  { title: "User persona", description: "Build a grounded, assumption-aware user profile.", to: "/tools/persona", icon: UserRound },
  { title: "User flow", description: "Map a clear path through your experience.", to: "/tools/flow", icon: Activity },
  { title: "Usability review", description: "Review an experience against inclusive design basics.", to: "/tools/review", icon: Sparkles },
];

function formatDate(value) {
  return new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.getProjects(), api.getDesignOutputs(), api.getStatus()])
      .then(([projects, outputs, status]) => setData({ projects, outputs, status }))
      .catch((requestError) => setError(requestError.message));
  }, []);

  const projects = data?.projects || [];
  const outputs = data?.outputs || [];
  const activity = [
    ...projects.map((item) => ({ title: `Project created: ${item.title}`, date: item.created_at, type: "Project", to: `/projects/${item.id}` })),
    ...outputs.map((item) => ({ title: `Saved: ${item.title}`, date: item.created_at, type: "Deliverable", to: item.project_id ? `/projects/${item.project_id}` : "/projects" })),
  ].sort((a, b) => new Date(b.date) - new Date(a.date)).slice(0, 5);

  return (
    <section className="dashboard-page">
      <div className="welcome-row dashboard-welcome">
        <div><div className="date-line"><span className="date-rule" /> YOUR DESIGN WORKSPACE</div><h1>Good design starts <span>with a question.</span></h1><p className="page-intro">A calm place to explore the details that make products work better for people.</p></div>
        <Link to="/projects" className="button button-primary"><FolderKanban size={15} /> Open projects</Link>
      </div>

      {error && <div className="inline-error" role="alert">{error}</div>}

      <div className="dashboard-metrics" aria-label="Workspace summary">
        <Card className="metric-card"><span className="metric-icon metric-indigo"><FolderKanban size={17} /></span><span className="metric-label">Projects</span>{data ? <strong>{projects.length}</strong> : <Skeleton className="metric-skeleton" />}<small>In your workspace</small></Card>
        <Card className="metric-card"><span className="metric-icon metric-green"><Activity size={17} /></span><span className="metric-label">Recent activity</span>{data ? <strong>{activity.length}</strong> : <Skeleton className="metric-skeleton" />}<small>Updates to pick up</small></Card>
        <Card className="metric-card"><span className="metric-icon metric-amber"><FileText size={17} /></span><span className="metric-label">Saved deliverables</span>{data ? <strong>{outputs.length}</strong> : <Skeleton className="metric-skeleton" />}<small>Ideas you can return to</small></Card>
        <Card className="metric-card"><span className="metric-icon metric-blue"><BookOpen size={17} /></span><span className="metric-label">Knowledge base</span>{data ? <strong>{data.status.knowledge_documents}</strong> : <Skeleton className="metric-skeleton" />}<small>{data?.status.knowledge_ready ? "Search is ready" : "Not configured yet"}</small></Card>
      </div>

      <div className="dashboard-columns">
        <section className="dashboard-section">
          <div className="section-heading"><div><span className="section-kicker">MAKE SOMETHING</span><h2>Design tools</h2></div></div>
          <div className="tool-launch-grid">{tools.map(({ title, description, to, icon: Icon }) => <Link className="tool-launch-card" to={to} key={to}><span className="tool-launch-icon"><Icon size={17} /></span><span className="tool-launch-copy"><strong>{title}</strong><small>{description}</small></span><ArrowRight size={15} className="tool-launch-arrow" /></Link>)}</div>
          <div className="dashboard-section projects-preview-section">
            <div className="section-heading"><div><span className="section-kicker">YOUR WORK</span><h2>Recent projects</h2></div><Link className="text-button" to="/projects">View all <ArrowRight size={14} /></Link></div>
            {!data ? <div className="loading-list"><Skeleton /><Skeleton /></div> : projects.length ? <div className="recent-project-list">{projects.slice(0, 3).map((project) => <Link className="recent-project-row" to={`/projects/${project.id}`} key={project.id}><span className="recent-project-mark">{project.title.slice(0, 1).toUpperCase()}</span><span className="recent-project-copy"><strong>{project.title}{project.is_sample && <span className="sample-inline"> SAMPLE</span>}</strong><small>{project.description || "No product description yet."}</small></span><Badge tone={project.status === "Complete" ? "green" : "neutral"}>{project.status}</Badge></Link>)}</div> : <Card><EmptyState icon={FolderKanban} title="Your first project starts here" description="Create a project to bring your product brief, flows, and research together." action={<Link className="text-button" to="/projects">Create a project <ArrowRight size={14} /></Link>} /></Card>}
          </div>
        </section>

        <aside className="dashboard-section activity-section">
          <div className="section-heading"><div><span className="section-kicker">A QUICK RECAP</span><h2>Recent activity</h2></div></div>
          {!data ? <div className="loading-list"><Skeleton /><Skeleton /><Skeleton /></div> : activity.length ? <div className="activity-list">{activity.map((item, index) => <Link className="activity-row" to={item.to} key={`${item.type}-${item.date}-${index}`}><span className="activity-marker" /><span><strong>{item.title}</strong><small>{item.type} · {formatDate(item.date)}</small></span></Link>)}</div> : <Card><EmptyState icon={Activity} title="Nothing new just yet" description="Create a project or save a deliverable and your recent work will show up here." /></Card>}
          <Card className="knowledge-status-card"><div className="knowledge-status-head"><span className="metric-icon metric-blue"><BookOpen size={17} /></span><Badge tone={data?.status.knowledge_ready ? "green" : "amber"}>{data?.status.knowledge_ready ? "Ready" : "Setup needed"}</Badge></div><h3>Your design knowledge</h3><p>{data ? `${data.status.knowledge_documents} knowledge documents available.` : "Checking knowledge base status…"}</p><Link className="text-button" to="/knowledge">Open assistant <ArrowRight size={14} /></Link></Card>
        </aside>
      </div>
    </section>
  );
}

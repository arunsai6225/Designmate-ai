import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Accessibility, BookOpen, Compass, FileText, FolderKanban, GitBranch,
  LayoutDashboard, Settings2, Sparkles, UserRound,
} from "lucide-react";
import { ToastProvider } from "./ToastProvider";

const navigation = [
  {
    label: "Workspace",
    items: [
      { label: "Dashboard", to: "/", icon: LayoutDashboard, end: true },
      { label: "Projects", to: "/projects", icon: FolderKanban },
    ],
  },
  {
    label: "Design tools",
    items: [
      { label: "Product brief", to: "/tools/brief", icon: FileText },
      { label: "User persona", to: "/tools/persona", icon: UserRound },
      { label: "User flow", to: "/tools/flow", icon: GitBranch },
      { label: "Usability review", to: "/tools/review", icon: Accessibility },
      { label: "Knowledge assistant", to: "/knowledge", icon: BookOpen },
      { label: "Settings", to: "/settings", icon: Settings2 },
    ],
  },
];

const titles = {
  "/": "Dashboard",
  "/projects": "Projects",
  "/tools/brief": "Product Brief Generator",
  "/tools/persona": "User Persona Generator",
  "/tools/flow": "User Flow Generator",
  "/tools/review": "Usability & Accessibility Review",
  "/knowledge": "Knowledge Assistant",
  "/settings": "Settings",
};

function WorkspaceShell() {
  const location = useLocation();
  const title = titles[location.pathname] || (location.pathname.startsWith("/projects/") ? "Project workspace" : "Design workspace");

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink to="/" className="brand" aria-label="DesignMate AI home">
          <span className="brand-mark"><Compass size={19} strokeWidth={1.8} /></span>
          <span>designmate<span className="brand-ai">.ai</span></span>
        </NavLink>

        <div className="workspace-switcher" aria-label="Current workspace: Studio North">
          <div className="workspace-avatar">S</div>
          <div className="workspace-copy"><span className="eyebrow">Workspace</span><strong>Studio North</strong></div>
          <span className="workspace-label">Personal</span>
        </div>

        <nav className="primary-nav" aria-label="Main navigation">
          {navigation.map((group) => (
            <div className="nav-group" key={group.label}>
              <span className="nav-caption">{group.label}</span>
              {group.items.map(({ label, to, icon: Icon, end }) => (
                <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
                  <Icon size={16} strokeWidth={1.8} /><span>{label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="tip-card"><span className="tip-label">A little inspiration</span><p>Good design makes the complex feel simple.</p><span className="tip-author">— Erika Hall</span></div>
          <div className="profile-button"><span className="profile-avatar">AM</span><span className="profile-copy"><strong>Alex Morgan</strong><small>Product designer</small></span><span className="profile-status">●</span></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Studio North</span><span className="crumb-divider">/</span><strong>{title}</strong></div>
          <div className="topbar-actions"><span className="save-indicator"><span className="status-dot" /> Private workspace</span><span className="topbar-avatar" role="img" aria-label="Alex Morgan">AM</span></div>
        </header>
        <div className="page-content"><Outlet /></div>
      </main>
    </div>
  );
}

export default function AppLayout() {
  return <ToastProvider><WorkspaceShell /></ToastProvider>;
}

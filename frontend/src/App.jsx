import { Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./components/AppLayout";
import DashboardPage from "./pages/DashboardPage";
import ProjectsPage from "./pages/ProjectsPage";
import NotFoundPage from "./pages/NotFoundPage";
import ProjectWorkspacePage from "./pages/ProjectWorkspacePage";
import ToolPage from "./pages/ToolPage";
import KnowledgePage from "./pages/KnowledgePage";
import SettingsPage from "./pages/SettingsPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="assistant" element={<Navigate to="/" replace />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/:projectId" element={<ProjectWorkspacePage />} />
        <Route path="tools/brief" element={<ToolPage kind="brief" />} />
        <Route path="tools/persona" element={<ToolPage kind="persona" />} />
        <Route path="tools/flow" element={<ToolPage kind="flow" />} />
        <Route path="tools/review" element={<ToolPage kind="review" />} />
        <Route path="knowledge" element={<KnowledgePage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}

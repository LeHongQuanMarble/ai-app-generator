import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { DashboardLayout } from "./components/layout/DashboardLayout";
import { ChatPage } from "./components/chat/ChatPage";
import { PipelineView } from "./components/pipeline/PipelineView";
import { SprintsView } from "./components/sprints/SprintsView";
import { ArchitectureView } from "./components/architecture/ArchitectureView";
import { CodeView } from "./components/code/CodeView";
import { DocsView } from "./components/docs/DocsView";

const router = createBrowserRouter([
  {
    path: "/",
    element: <DashboardLayout />,
    children: [
      { index: true, element: <ChatPage /> },
      { path: "pipeline", element: <PipelineView /> },
      { path: "sprints", element: <SprintsView /> },
      { path: "architecture", element: <ArchitectureView /> },
      { path: "code", element: <CodeView /> },
      { path: "docs", element: <DocsView /> },
    ],
  },
]);

function App() {
  return <RouterProvider router={router} />;
}

export default App;

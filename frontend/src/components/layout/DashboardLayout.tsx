import { Outlet } from "react-router-dom";
import { useWebSocket } from "../../hooks/useWebSocket";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";

export function DashboardLayout() {
  // Connect the singleton WebSocket (one connection for the entire app)
  useWebSocket();

  return (
    <div className="h-screen flex bg-gray-50">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header />
        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

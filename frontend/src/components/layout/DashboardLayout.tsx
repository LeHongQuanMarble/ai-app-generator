import { Outlet } from "react-router-dom";
import { useChat } from "../../hooks/useChat";
import { useProjectStore } from "../../store/useProjectStore";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { useEffect } from "react";

export function DashboardLayout() {
  // Keep WebSocket alive across all routes
  const { connected } = useChat();
  const setConnected = useProjectStore((s) => s.setConnected);

  useEffect(() => {
    setConnected(connected);
  }, [connected, setConnected]);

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

import {
  MessageSquare,
  GitBranch,
  LayoutList,
  Building2,
  Code,
  FileText,
  Wifi,
  WifiOff,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { useProjectStore } from "../../store/useProjectStore";

const navItems = [
  { to: "/", icon: MessageSquare, label: "Chat" },
  { to: "/pipeline", icon: GitBranch, label: "Pipeline" },
  { to: "/sprints", icon: LayoutList, label: "Sprints" },
  { to: "/architecture", icon: Building2, label: "Architecture" },
  { to: "/code", icon: Code, label: "Code" },
  { to: "/docs", icon: FileText, label: "Docs" },
];

export function Sidebar() {
  const connected = useProjectStore((s) => s.connected);

  return (
    <aside className="w-16 hover:w-48 transition-all duration-200 bg-gray-900 flex flex-col group overflow-hidden">
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-4 border-b border-gray-800">
        <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center flex-shrink-0">
          <GitBranch size={16} className="text-white" />
        </div>
        <span className="text-white text-sm font-bold whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
          App Generator
        </span>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-3 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 mx-2 rounded-lg transition-colors ${
                isActive
                  ? "bg-blue-600 text-white"
                  : "text-gray-400 hover:text-white hover:bg-gray-800"
              }`
            }
          >
            <Icon size={18} className="flex-shrink-0" />
            <span className="text-sm whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
              {label}
            </span>
          </NavLink>
        ))}
      </nav>

      {/* Connection status */}
      <div className="px-4 py-3 border-t border-gray-800">
        <div className="flex items-center gap-2">
          {connected ? (
            <>
              <Wifi size={14} className="text-green-400 flex-shrink-0" />
              <span className="text-xs text-green-400 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
                Connected
              </span>
            </>
          ) : (
            <>
              <WifiOff size={14} className="text-red-400 flex-shrink-0" />
              <span className="text-xs text-red-400 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity">
                Disconnected
              </span>
            </>
          )}
        </div>
      </div>
    </aside>
  );
}

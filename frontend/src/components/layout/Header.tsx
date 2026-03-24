import { API_BASE } from "../../config";
import { useState } from "react";
import { Loader2, Download, Settings, Github } from "lucide-react";
import { useProjectStore } from "../../store/useProjectStore";
import { SettingsPanel } from "../settings/SettingsPanel";

export function Header() {
  const isGenerating = useProjectStore((s) => s.isGenerating);
  const sessionId = useProjectStore((s) => s.sessionId);
  const filesCount = useProjectStore((s) => s.filesCount);
  const architecture = useProjectStore((s) => s.architecture);
  const githubUrl = useProjectStore((s) => s.githubUrl);
  const [settingsOpen, setSettingsOpen] = useState(false);

  return (
    <>
      <header className="h-12 flex items-center justify-between px-6 bg-white border-b border-gray-200 flex-shrink-0">
        <div className="flex items-center gap-4">
          <h1 className="text-sm font-semibold text-gray-800">
            {architecture?.app_name
              ? architecture.app_name.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
              : "Multi-Agent App Generator"}
          </h1>
          {isGenerating && (
            <div className="flex items-center gap-2 px-3 py-1 bg-blue-50 rounded-full">
              <Loader2 size={12} className="animate-spin text-blue-600" />
              <span className="text-xs text-blue-600 font-medium">Generating...</span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-3">
          {sessionId && (
            <>
              <span className="text-xs text-gray-400">
                Session: <code className="text-gray-600">{sessionId}</code>
              </span>
              {filesCount > 0 && (
                <span className="text-xs text-gray-400">
                  {filesCount} files
                </span>
              )}
              {githubUrl && (
                <a
                  href={githubUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1.5 px-2.5 py-1 bg-gray-900 hover:bg-gray-800 rounded text-xs text-white font-medium transition-colors"
                >
                  <Github size={12} />
                  GitHub
                </a>
              )}
              {filesCount > 0 && (
                <a
                  href={`${API_BASE}/api/sessions/${sessionId}/download`}
                  className="flex items-center gap-1 px-2.5 py-1 bg-gray-100 hover:bg-gray-200 rounded text-xs text-gray-700 transition-colors"
                >
                  <Download size={12} />
                  ZIP
                </a>
              )}
            </>
          )}
          <button
            onClick={() => setSettingsOpen(true)}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            title="LLM Settings"
          >
            <Settings size={16} className="text-gray-500" />
          </button>
        </div>
      </header>

      <SettingsPanel open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </>
  );
}

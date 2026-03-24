import { Layers, FileCode, Plug } from "lucide-react";
import { Module } from "../../types";

export function ModuleList({ modules }: { modules: Module[] }) {
  if (!modules || modules.length === 0) return null;

  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 bg-gray-50 border-b border-gray-200">
        <Layers size={14} className="text-blue-500" />
        <h3 className="text-sm font-semibold text-gray-700">
          Modules ({modules.length})
        </h3>
      </div>
      <div className="divide-y divide-gray-100">
        {modules.map((mod) => (
          <div key={mod.name} className="p-4">
            <h4 className="text-sm font-semibold text-blue-700 mb-1">{mod.name}</h4>
            <p className="text-xs text-gray-500 mb-2">{mod.description}</p>

            {/* Files */}
            <div className="space-y-1 mb-2">
              {mod.files.map((file) => (
                <div key={file} className="flex items-center gap-1.5 text-xs">
                  <FileCode size={10} className="text-gray-400" />
                  <span className="font-mono text-gray-600">{file}</span>
                </div>
              ))}
            </div>

            {/* Endpoints */}
            {mod.endpoints && mod.endpoints.length > 0 && (
              <div className="mt-2 pt-2 border-t border-gray-100">
                <div className="flex items-center gap-1 mb-1.5">
                  <Plug size={10} className="text-gray-400" />
                  <span className="text-[10px] font-medium text-gray-500 uppercase">Endpoints</span>
                </div>
                <div className="space-y-1">
                  {mod.endpoints.map((ep, i) => (
                    <div key={i} className="flex items-center gap-2 text-xs">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${
                          ep.method === "GET"
                            ? "bg-green-100 text-green-700"
                            : ep.method === "POST"
                            ? "bg-blue-100 text-blue-700"
                            : ep.method === "PUT"
                            ? "bg-amber-100 text-amber-700"
                            : ep.method === "DELETE"
                            ? "bg-red-100 text-red-700"
                            : "bg-gray-100 text-gray-700"
                        }`}
                      >
                        {ep.method}
                      </span>
                      <span className="font-mono text-gray-600">{ep.path}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

import { FileText } from "lucide-react";
import { useEffect, useState } from "react";
import { useProjectStore } from "../../store/useProjectStore";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { API_BASE } from "../../config";

export function DocsView() {
  const sessionId = useProjectStore((s) => s.sessionId);
  const [docFiles, setDocFiles] = useState<string[]>([]);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [content, setContent] = useState<string>("");

  // Fetch list of doc files
  useEffect(() => {
    if (!sessionId) return;
    fetch(`${API_BASE}/api/sessions/${sessionId}/files`)
      .then((r) => r.json())
      .then((files: string[]) => {
        const mdFiles = files.filter(
          (f) => f.endsWith(".md") || f.includes("docs/")
        );
        setDocFiles(mdFiles);
        if (mdFiles.length > 0) {
          // Prefer README.md
          const readme = mdFiles.find((f) => f.toLowerCase().includes("readme"));
          setSelectedFile(readme || mdFiles[0]);
        }
      })
      .catch(() => setDocFiles([]));
  }, [sessionId]);

  // Fetch selected file content
  useEffect(() => {
    if (!sessionId || !selectedFile) return;
    fetch(`${API_BASE}/api/sessions/${sessionId}/files/${selectedFile}`)
      .then((r) => r.json())
      .then((data) => setContent(data.content || ""))
      .catch(() => setContent("Failed to load file"));
  }, [sessionId, selectedFile]);

  if (!sessionId) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 gap-3">
        <FileText size={40} strokeWidth={1} />
        <p className="text-sm">No documentation generated yet</p>
        <p className="text-xs">Documentation is generated at the end of the pipeline</p>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      {/* Tab bar */}
      {docFiles.length > 0 && (
        <div className="flex items-center gap-1 px-4 py-2 border-b border-gray-200 bg-white overflow-x-auto">
          {docFiles.map((file) => (
            <button
              key={file}
              onClick={() => setSelectedFile(file)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                selectedFile === file
                  ? "bg-blue-100 text-blue-700"
                  : "text-gray-500 hover:bg-gray-100 hover:text-gray-700"
              }`}
            >
              {file.split("/").pop()}
            </button>
          ))}
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {content ? (
          <div className="max-w-4xl mx-auto prose prose-sm prose-gray">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
          </div>
        ) : (
          <div className="flex items-center justify-center h-32 text-xs text-gray-400">
            {docFiles.length === 0 ? "No documentation files found" : "Select a file to view"}
          </div>
        )}
      </div>
    </div>
  );
}

import { API_BASE } from "../../config";
import { useEffect, useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneLight } from "react-syntax-highlighter/dist/esm/styles/prism";

interface Props {
  sessionId: string;
  filePath: string;
}

const langMap: Record<string, string> = {
  py: "python",
  ts: "typescript",
  tsx: "tsx",
  js: "javascript",
  jsx: "jsx",
  json: "json",
  css: "css",
  html: "html",
  md: "markdown",
  txt: "text",
  yml: "yaml",
  yaml: "yaml",
};

function getLanguage(path: string): string {
  const ext = path.split(".").pop() || "";
  return langMap[ext] || "text";
}

export function FileViewer({ sessionId, filePath }: Props) {
  const [content, setContent] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${API_BASE}/api/sessions/${sessionId}/files/${filePath}`)
      .then((r) => r.json())
      .then((data) => {
        setContent(data.content || "");
        setLoading(false);
      })
      .catch(() => {
        setContent("Failed to load file");
        setLoading(false);
      });
  }, [sessionId, filePath]);

  if (loading) {
    return (
      <div className="p-4 text-sm text-gray-400">Loading...</div>
    );
  }

  return (
    <div className="overflow-auto h-full text-sm">
      <SyntaxHighlighter
        language={getLanguage(filePath)}
        style={oneLight}
        customStyle={{ margin: 0, borderRadius: 0, minHeight: "100%" }}
        showLineNumbers
      >
        {content}
      </SyntaxHighlighter>
    </div>
  );
}

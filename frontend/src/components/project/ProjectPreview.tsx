import { API_BASE } from "../../config";
import { ChevronRight, File, Folder } from "lucide-react";
import { useEffect, useState } from "react";
import { DownloadButton } from "./DownloadButton";
import { FileViewer } from "./FileViewer";

interface Props {
  sessionId: string;
}

interface TreeNode {
  name: string;
  path: string;
  isDir: boolean;
  children: TreeNode[];
}

function buildTree(files: string[]): TreeNode[] {
  const root: TreeNode[] = [];

  for (const file of files) {
    const parts = file.split("/");
    let current = root;

    for (let i = 0; i < parts.length; i++) {
      const name = parts[i];
      const path = parts.slice(0, i + 1).join("/");
      const isDir = i < parts.length - 1;

      let existing = current.find((n) => n.name === name);
      if (!existing) {
        existing = { name, path, isDir, children: [] };
        current.push(existing);
      }
      current = existing.children;
    }
  }

  return root;
}

function TreeItem({
  node,
  selectedFile,
  onSelect,
  depth = 0,
}: {
  node: TreeNode;
  selectedFile: string | null;
  onSelect: (path: string) => void;
  depth?: number;
}) {
  const [expanded, setExpanded] = useState(depth < 2);

  return (
    <div>
      <button
        onClick={() => {
          if (node.isDir) {
            setExpanded(!expanded);
          } else {
            onSelect(node.path);
          }
        }}
        className={`w-full flex items-center gap-1.5 px-2 py-1 text-xs hover:bg-gray-100 rounded ${
          selectedFile === node.path ? "bg-blue-50 text-blue-700" : "text-gray-700"
        }`}
        style={{ paddingLeft: `${depth * 16 + 8}px` }}
      >
        {node.isDir ? (
          <>
            <ChevronRight
              size={12}
              className={`transition-transform ${expanded ? "rotate-90" : ""}`}
            />
            <Folder size={14} className="text-yellow-500" />
          </>
        ) : (
          <>
            <span className="w-3" />
            <File size={14} className="text-gray-400" />
          </>
        )}
        <span className="truncate">{node.name}</span>
      </button>
      {node.isDir && expanded && (
        <div>
          {node.children.map((child) => (
            <TreeItem
              key={child.path}
              node={child}
              selectedFile={selectedFile}
              onSelect={onSelect}
              depth={depth + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function ProjectPreview({ sessionId }: Props) {
  const [files, setFiles] = useState<string[]>([]);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/sessions/${sessionId}/files`)
      .then((r) => r.json())
      .then((data) => {
        setFiles(data);
        if (data.length > 0) setSelectedFile(data[0]);
      })
      .catch(() => setFiles([]));
  }, [sessionId]);

  const tree = buildTree(files);

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 bg-white">
        <h3 className="text-sm font-semibold text-gray-700">
          Generated Project ({files.length} files)
        </h3>
        <DownloadButton sessionId={sessionId} />
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* File tree */}
        <div className="w-56 border-r border-gray-200 overflow-y-auto bg-gray-50 py-2">
          {tree.map((node) => (
            <TreeItem
              key={node.path}
              node={node}
              selectedFile={selectedFile}
              onSelect={setSelectedFile}
            />
          ))}
        </div>

        {/* File content */}
        <div className="flex-1 overflow-hidden">
          {selectedFile ? (
            <div className="h-full flex flex-col">
              <div className="px-4 py-2 bg-gray-50 border-b border-gray-200">
                <span className="text-xs font-mono text-gray-500">
                  {selectedFile}
                </span>
              </div>
              <div className="flex-1 overflow-auto">
                <FileViewer sessionId={sessionId} filePath={selectedFile} />
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-sm text-gray-400">
              Select a file to view
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

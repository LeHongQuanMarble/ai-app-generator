import { Code } from "lucide-react";
import { useProjectStore } from "../../store/useProjectStore";
import { ProjectPreview } from "../project/ProjectPreview";

export function CodeView() {
  const sessionId = useProjectStore((s) => s.sessionId);

  if (!sessionId) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 gap-3">
        <Code size={40} strokeWidth={1} />
        <p className="text-sm">No code generated yet</p>
        <p className="text-xs">Start a generation to explore the code</p>
      </div>
    );
  }

  return (
    <div className="h-full">
      <ProjectPreview sessionId={sessionId} />
    </div>
  );
}

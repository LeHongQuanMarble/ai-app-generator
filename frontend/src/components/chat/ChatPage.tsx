import { useProjectStore } from "../../store/useProjectStore";
import { ChatContainer } from "./ChatContainer";
import { ProjectPreview } from "../project/ProjectPreview";

export function ChatPage() {
  const sessionId = useProjectStore((s) => s.sessionId);

  return (
    <div className="h-full flex">
      {/* Chat panel */}
      <div
        className={`${
          sessionId ? "w-1/2 border-r border-gray-200" : "w-full"
        } flex flex-col bg-white transition-all`}
      >
        <ChatContainer />
      </div>

      {/* Project preview (shows after generation) */}
      {sessionId && (
        <div className="w-1/2 flex flex-col bg-white">
          <ProjectPreview sessionId={sessionId} />
        </div>
      )}
    </div>
  );
}

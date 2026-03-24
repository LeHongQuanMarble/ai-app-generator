import { LayoutList } from "lucide-react";
import { useProjectStore } from "../../store/useProjectStore";
import { SprintCard } from "./SprintCard";

export function SprintsView() {
  const sprints = useProjectStore((s) => s.sprints);
  const currentSprintIndex = useProjectStore((s) => s.currentSprintIndex);
  const isGenerating = useProjectStore((s) => s.isGenerating);

  if (!sprints || sprints.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 gap-3">
        <LayoutList size={40} strokeWidth={1} />
        <p className="text-sm">No sprints planned yet</p>
        <p className="text-xs">Start a generation to see sprint planning</p>
      </div>
    );
  }

  // Categorize sprints
  const done = sprints.filter((_, i) => i < currentSprintIndex || (!isGenerating && i === currentSprintIndex));
  const inProgress = isGenerating ? sprints.filter((_, i) => i === currentSprintIndex) : [];
  const upcoming = sprints.filter((_, i) =>
    isGenerating ? i > currentSprintIndex : i > currentSprintIndex
  );

  return (
    <div className="h-full flex flex-col">
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <h2 className="text-lg font-semibold text-gray-800">Sprints</h2>
        <p className="text-sm text-gray-500 mt-0.5">
          {sprints.length} sprint{sprints.length > 1 ? "s" : ""} planned
        </p>
      </div>

      <div className="flex-1 overflow-auto p-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-5xl">
          {/* Done column */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-2 h-2 rounded-full bg-green-500" />
              <h3 className="text-sm font-semibold text-gray-700">
                Done ({done.length})
              </h3>
            </div>
            <div className="space-y-3">
              {done.map((sprint) => (
                <SprintCard key={sprint.id} sprint={sprint} status="done" />
              ))}
            </div>
          </div>

          {/* In progress column */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-2 h-2 rounded-full bg-blue-500 animate-pulse" />
              <h3 className="text-sm font-semibold text-gray-700">
                In Progress ({inProgress.length})
              </h3>
            </div>
            <div className="space-y-3">
              {inProgress.map((sprint) => (
                <SprintCard key={sprint.id} sprint={sprint} status="active" />
              ))}
            </div>
          </div>

          {/* Upcoming column */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-2 h-2 rounded-full bg-gray-300" />
              <h3 className="text-sm font-semibold text-gray-700">
                Upcoming ({upcoming.length})
              </h3>
            </div>
            <div className="space-y-3">
              {upcoming.map((sprint) => (
                <SprintCard key={sprint.id} sprint={sprint} status="waiting" />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

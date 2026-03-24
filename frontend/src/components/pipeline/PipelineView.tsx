import { useProjectStore } from "../../store/useProjectStore";
import { TeamAgentCard } from "./TeamAgentCard";
import { PipelineLog } from "./PipelineLog";

export function PipelineView() {
  const isGenerating = useProjectStore((s) => s.isGenerating);
  const team = useProjectStore((s) => s.team);
  const hasStarted = team.some((a) => a.status !== "waiting");

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <h2 className="text-lg font-semibold text-gray-800">Pipeline</h2>
        <p className="text-sm text-gray-500 mt-0.5">
          {isGenerating
            ? "Your team is working on the application..."
            : hasStarted
            ? "Generation complete"
            : "Start a generation from the Chat to see your team in action"}
        </p>
      </div>

      <div className="flex-1 flex overflow-hidden">
        {/* Team grid */}
        <div className="flex-1 overflow-auto p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 max-w-7xl">
            {team.map((agent) => (
              <TeamAgentCard key={agent.id} agent={agent} />
            ))}
          </div>
        </div>

        {/* Live log sidebar */}
        <div className="w-96 border-l border-gray-200 bg-white overflow-hidden flex flex-col">
          <PipelineLog />
        </div>
      </div>
    </div>
  );
}

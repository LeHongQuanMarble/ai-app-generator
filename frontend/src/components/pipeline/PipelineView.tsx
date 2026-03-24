import { useProjectStore } from "../../store/useProjectStore";
import { TeamAgentCard } from "./TeamAgentCard";
import { PipelineLog } from "./PipelineLog";
import { ArrowDown, ArrowRight, IterationCw } from "lucide-react";
import { PipelineNodeStatus } from "../../types";

function ConnectorArrow({ direction = "right", label }: { direction?: "right" | "down"; label?: string }) {
  if (direction === "down") {
    return (
      <div className="flex flex-col items-center py-1">
        <div className="w-px h-4 bg-gray-300" />
        <ArrowDown size={14} className="text-gray-400 -my-0.5" />
        {label && <span className="text-[9px] text-gray-400 mt-0.5">{label}</span>}
      </div>
    );
  }
  return (
    <div className="flex items-center px-1 self-center">
      <div className="h-px w-4 bg-gray-300" />
      <ArrowRight size={14} className="text-gray-400 -mx-0.5" />
    </div>
  );
}

function SprintLoopBracket({ status }: { status: PipelineNodeStatus }) {
  const color = status === "active" ? "border-blue-300 text-blue-500" :
                status === "done" ? "border-green-300 text-green-500" :
                "border-gray-200 text-gray-400";
  return (
    <div className={`relative border-2 border-dashed ${color} rounded-2xl p-4 pt-8`}>
      <div className={`absolute -top-3 left-4 px-3 py-0.5 rounded-full text-[10px] font-semibold bg-white border-2 border-dashed ${color} flex items-center gap-1`}>
        <IterationCw size={10} />
        Sprint Loop
      </div>
    </div>
  );
}

export function PipelineView() {
  const isGenerating = useProjectStore((s) => s.isGenerating);
  const team = useProjectStore((s) => s.team);
  const hasStarted = team.some((a) => a.status !== "waiting");

  // Find agents by id
  const agent = (id: string) => team.find((a) => a.id === id)!;

  // Determine sprint loop status
  const sprintAgents = ["backend", "frontend", "qa"];
  const sprintStatus: PipelineNodeStatus = sprintAgents.some((id) => agent(id).status === "active")
    ? "active"
    : sprintAgents.every((id) => agent(id).status === "done")
    ? "done"
    : "waiting";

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
        {/* Pipeline flow */}
        <div className="flex-1 overflow-auto p-6">
          <div className="min-w-[700px] max-w-5xl mx-auto">

            {/* Row 1: Architect */}
            <div className="flex justify-center">
              <div className="w-72">
                <TeamAgentCard agent={agent("architect")} />
              </div>
            </div>

            <ConnectorArrow direction="down" />

            {/* Row 2: Sprint Loop — Backend → Frontend → QA */}
            <div className={`relative border-2 border-dashed rounded-2xl p-4 pt-8 ${
              sprintStatus === "active" ? "border-blue-300" :
              sprintStatus === "done" ? "border-green-300" :
              "border-gray-200"
            }`}>
              <div className={`absolute -top-3 left-4 px-3 py-0.5 rounded-full text-[10px] font-semibold bg-white border-2 border-dashed flex items-center gap-1.5 ${
                sprintStatus === "active" ? "border-blue-300 text-blue-600" :
                sprintStatus === "done" ? "border-green-300 text-green-600" :
                "border-gray-200 text-gray-400"
              }`}>
                <IterationCw size={10} />
                Sprint Loop
              </div>

              <div className="flex items-stretch justify-center gap-0">
                <div className="w-56 flex-shrink-0">
                  <TeamAgentCard agent={agent("backend")} compact />
                </div>
                <ConnectorArrow />
                <div className="w-56 flex-shrink-0">
                  <TeamAgentCard agent={agent("frontend")} compact />
                </div>
                <ConnectorArrow />
                <div className="w-56 flex-shrink-0">
                  <TeamAgentCard agent={agent("qa")} compact />
                </div>
              </div>

              {/* Fix loop indicator */}
              {agent("qa").subSteps.find((s) => s.id === "fix_code")?.status === "active" && (
                <div className="flex justify-end mt-2 mr-4">
                  <div className="flex items-center gap-1 text-[9px] text-amber-600 bg-amber-50 border border-amber-200 rounded-full px-2 py-0.5">
                    <IterationCw size={9} className="animate-spin" />
                    Fix loop active
                  </div>
                </div>
              )}
            </div>

            <ConnectorArrow direction="down" />

            {/* Row 3: Test Engineer */}
            <div className="flex justify-center">
              <div className="w-72">
                <TeamAgentCard agent={agent("tester")} />
              </div>
            </div>

            <ConnectorArrow direction="down" />

            {/* Row 4: DevOps + Doc Writer side by side */}
            <div className="flex justify-center gap-0 items-stretch">
              <div className="w-56">
                <TeamAgentCard agent={agent("devops")} compact />
              </div>
              <ConnectorArrow />
              <div className="w-56">
                <TeamAgentCard agent={agent("docwriter")} compact />
              </div>
            </div>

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

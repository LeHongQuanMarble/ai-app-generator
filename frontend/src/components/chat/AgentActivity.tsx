import { Cpu, Loader2 } from "lucide-react";
import { AgentEvent } from "../../types";

interface Props {
  events: AgentEvent[];
  isGenerating: boolean;
}

const phaseColors: Record<string, string> = {
  Plan: "text-cyan-600 bg-cyan-50",
  Act: "text-yellow-600 bg-yellow-50",
  Reason: "text-green-600 bg-green-50",
};

export function AgentActivity({ events, isGenerating }: Props) {
  if (events.length === 0 && !isGenerating) return null;

  // Show only the last 8 events
  const recentEvents = events.slice(-8);

  return (
    <div className="mx-4 mb-3 rounded-lg border border-gray-200 bg-gray-50 overflow-hidden">
      <div className="flex items-center gap-2 px-3 py-2 bg-gray-100 border-b border-gray-200">
        {isGenerating ? (
          <Loader2 size={14} className="animate-spin text-blue-600" />
        ) : (
          <Cpu size={14} className="text-gray-500" />
        )}
        <span className="text-xs font-medium text-gray-600">
          {isGenerating ? "Agents working..." : "Agent activity"}
        </span>
        <span className="text-xs text-gray-400 ml-auto">
          {events.length} event{events.length !== 1 ? "s" : ""}
        </span>
      </div>
      <div className="max-h-48 overflow-y-auto">
        {recentEvents.map((event, i) => (
          <div
            key={i}
            className="flex items-start gap-2 px-3 py-1.5 text-xs border-b border-gray-100 last:border-0"
          >
            <span
              className={`px-1.5 py-0.5 rounded font-mono font-medium ${
                phaseColors[event.phase] || "text-gray-600 bg-gray-100"
              }`}
            >
              {event.phase}
            </span>
            <span className="font-medium text-gray-700 whitespace-nowrap">
              {event.agent}
            </span>
            <span className="text-gray-500 truncate">{event.message}</span>
            <span className="text-gray-400 ml-auto whitespace-nowrap">
              {event.elapsed_seconds.toFixed(1)}s
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

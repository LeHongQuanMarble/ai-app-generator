import { useEffect, useRef } from "react";
import { useProjectStore } from "../../store/useProjectStore";

const phaseColors: Record<string, string> = {
  Plan: "text-cyan-600 bg-cyan-50 border-cyan-200",
  Act: "text-amber-600 bg-amber-50 border-amber-200",
  Reason: "text-green-600 bg-green-50 border-green-200",
};

export function PipelineLog() {
  const agentEvents = useProjectStore((s) => s.agentEvents);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [agentEvents.length]);

  return (
    <div className="flex flex-col h-full">
      <div className="px-4 py-3 border-b border-gray-200">
        <h3 className="text-sm font-semibold text-gray-700">Live Log</h3>
        <p className="text-xs text-gray-400">{agentEvents.length} events</p>
      </div>
      <div className="flex-1 overflow-y-auto">
        {agentEvents.length === 0 ? (
          <div className="flex items-center justify-center h-32 text-xs text-gray-400">
            No events yet
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {agentEvents.map((evt, i) => (
              <div key={i} className="px-4 py-2 hover:bg-gray-50">
                <div className="flex items-center gap-2 mb-0.5">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold border ${
                      phaseColors[evt.phase] || "text-gray-600 bg-gray-50 border-gray-200"
                    }`}
                  >
                    {evt.phase}
                  </span>
                  <span className="text-xs font-medium text-gray-700">{evt.agent}</span>
                  <span className="text-[10px] text-gray-400 ml-auto">
                    {evt.elapsed_seconds.toFixed(1)}s
                  </span>
                </div>
                <p className="text-xs text-gray-500 leading-relaxed">{evt.message}</p>
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>
    </div>
  );
}

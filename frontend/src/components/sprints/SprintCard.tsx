import { CheckCircle, Loader2, Clock, Target, Layers, FileCode } from "lucide-react";
import { Sprint } from "../../types";

const statusConfig = {
  done: {
    border: "border-green-200 bg-green-50/50",
    badge: "bg-green-100 text-green-700",
    icon: CheckCircle,
    label: "Completed",
  },
  active: {
    border: "border-blue-200 bg-blue-50/50 ring-2 ring-blue-100",
    badge: "bg-blue-100 text-blue-700",
    icon: Loader2,
    label: "In Progress",
  },
  waiting: {
    border: "border-gray-200 bg-gray-50/50",
    badge: "bg-gray-100 text-gray-500",
    icon: Clock,
    label: "Upcoming",
  },
};

interface Props {
  sprint: Sprint;
  status: "done" | "active" | "waiting";
}

export function SprintCard({ sprint, status }: Props) {
  const config = statusConfig[status];
  const StatusIcon = config.icon;

  return (
    <div className={`rounded-lg border p-4 transition-all ${config.border}`}>
      {/* Header */}
      <div className="flex items-start justify-between mb-2">
        <h4 className="text-sm font-semibold text-gray-800">{sprint.name}</h4>
        <span className={`flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium ${config.badge}`}>
          <StatusIcon size={10} className={status === "active" ? "animate-spin" : ""} />
          {config.label}
        </span>
      </div>

      {/* Goal */}
      <div className="flex items-start gap-2 mb-3">
        <Target size={12} className="text-gray-400 mt-0.5 flex-shrink-0" />
        <p className="text-xs text-gray-600 leading-relaxed">{sprint.goal}</p>
      </div>

      {/* Modules */}
      {sprint.module_names && sprint.module_names.length > 0 && (
        <div className="mb-2">
          <div className="flex items-center gap-1.5 mb-1.5">
            <Layers size={11} className="text-gray-400" />
            <span className="text-[10px] font-medium text-gray-500 uppercase">Modules</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {sprint.module_names.map((m) => (
              <span key={m} className="px-2 py-0.5 bg-white border border-gray-200 rounded text-[10px] text-gray-600">
                {m}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Pages */}
      {sprint.page_names && sprint.page_names.length > 0 && (
        <div>
          <div className="flex items-center gap-1.5 mb-1.5">
            <FileCode size={11} className="text-gray-400" />
            <span className="text-[10px] font-medium text-gray-500 uppercase">Pages</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {sprint.page_names.map((p) => (
              <span key={p} className="px-2 py-0.5 bg-white border border-gray-200 rounded text-[10px] text-gray-600">
                {p}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

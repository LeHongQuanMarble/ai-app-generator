import {
  Building2,
  FolderOpen,
  Server,
  Monitor,
  ShieldCheck,
  TestTubes,
  GitBranch,
  FileText,
  Loader2,
  CheckCircle,
  Clock,
  XCircle,
  LucideIcon,
} from "lucide-react";
import { TeamAgent, SubStep } from "../../store/useProjectStore";
import { PipelineNodeStatus } from "../../types";

const iconMap: Record<string, LucideIcon> = {
  building: Building2,
  folder: FolderOpen,
  server: Server,
  monitor: Monitor,
  "shield-check": ShieldCheck,
  "test-tubes": TestTubes,
  "git-branch": GitBranch,
  "file-text": FileText,
};

const statusConfig: Record<PipelineNodeStatus, {
  border: string;
  bg: string;
  iconBg: string;
  text: string;
}> = {
  waiting: {
    border: "border-gray-200",
    bg: "bg-white",
    iconBg: "bg-gray-100 text-gray-400",
    text: "text-gray-400",
  },
  active: {
    border: "border-blue-300 ring-2 ring-blue-100",
    bg: "bg-blue-50/30",
    iconBg: "bg-blue-100 text-blue-600",
    text: "text-blue-700",
  },
  done: {
    border: "border-green-200",
    bg: "bg-green-50/30",
    iconBg: "bg-green-100 text-green-600",
    text: "text-green-700",
  },
  error: {
    border: "border-red-200",
    bg: "bg-red-50/30",
    iconBg: "bg-red-100 text-red-600",
    text: "text-red-700",
  },
  skipped: {
    border: "border-gray-200",
    bg: "bg-gray-50",
    iconBg: "bg-gray-100 text-gray-300",
    text: "text-gray-300",
  },
};

function StatusIndicator({ status }: { status: PipelineNodeStatus }) {
  switch (status) {
    case "active":
      return (
        <div className="flex items-center gap-1.5">
          <Loader2 size={12} className="animate-spin text-blue-500" />
          <span className="text-[10px] font-medium text-blue-600">Working...</span>
        </div>
      );
    case "done":
      return (
        <div className="flex items-center gap-1.5">
          <CheckCircle size={12} className="text-green-500" />
          <span className="text-[10px] font-medium text-green-600">Done</span>
        </div>
      );
    case "error":
      return (
        <div className="flex items-center gap-1.5">
          <XCircle size={12} className="text-red-500" />
          <span className="text-[10px] font-medium text-red-600">Error</span>
        </div>
      );
    default:
      return (
        <div className="flex items-center gap-1.5">
          <Clock size={12} className="text-gray-300" />
          <span className="text-[10px] font-medium text-gray-400">Waiting</span>
        </div>
      );
  }
}

function SubStepItem({ step }: { step: SubStep }) {
  const isActive = step.status === "active";
  const isDone = step.status === "done";

  return (
    <div className={`flex items-center gap-2 py-1 ${isActive ? "text-blue-700" : isDone ? "text-green-600" : "text-gray-400"}`}>
      {isActive ? (
        <Loader2 size={10} className="animate-spin flex-shrink-0" />
      ) : isDone ? (
        <CheckCircle size={10} className="flex-shrink-0" />
      ) : (
        <div className="w-2.5 h-2.5 rounded-full border border-current flex-shrink-0" />
      )}
      <span className={`text-[11px] ${isActive ? "font-semibold" : isDone ? "font-medium" : "font-normal"}`}>
        {step.label}
      </span>
    </div>
  );
}

export function TeamAgentCard({ agent, compact }: { agent: TeamAgent; compact?: boolean }) {
  const Icon = iconMap[agent.icon] || Building2;
  const config = statusConfig[agent.status];

  return (
    <div className={`rounded-xl border ${config.border} ${config.bg} ${compact ? "p-3" : "p-4"} transition-all duration-300 h-full`}>
      {/* Header */}
      <div className={`flex items-start justify-between ${compact ? "mb-2" : "mb-3"}`}>
        <div className="flex items-center gap-2.5">
          <div className={`${compact ? "w-8 h-8" : "w-10 h-10"} rounded-lg flex items-center justify-center ${config.iconBg} transition-colors`}>
            <Icon size={compact ? 16 : 20} />
          </div>
          <div>
            <h3 className={`${compact ? "text-xs" : "text-sm"} font-semibold ${config.text} transition-colors`}>
              {agent.name}
            </h3>
          </div>
        </div>
        {agent.elapsedSeconds > 0 && agent.status !== "waiting" && (
          <span className="text-[10px] text-gray-400 font-mono">
            {agent.elapsedSeconds.toFixed(0)}s
          </span>
        )}
      </div>

      {/* Status */}
      <div className={`flex items-center ${compact ? "mb-2" : "mb-3"}`}>
        <StatusIndicator status={agent.status} />
      </div>

      {/* Current action message */}
      {agent.currentAction && agent.status === "active" && (
        <div className={`${compact ? "mb-2" : "mb-3"} px-2 py-1 bg-blue-50 border border-blue-100 rounded-lg`}>
          <p className={`${compact ? "text-[10px]" : "text-[11px]"} text-blue-700 leading-relaxed line-clamp-2`}>
            {agent.currentAction}
          </p>
        </div>
      )}

      {/* Sub-steps */}
      <div className="border-t border-gray-100 pt-2 space-y-0.5">
        {agent.subSteps.map((step) => (
          <SubStepItem key={step.id} step={step} />
        ))}
      </div>
    </div>
  );
}

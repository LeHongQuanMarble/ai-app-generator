import { Building2 } from "lucide-react";
import { useProjectStore } from "../../store/useProjectStore";
import { EntityList } from "./EntityList";
import { ModuleList } from "./ModuleList";
import { PageList } from "./PageList";
import { TechStackBadges } from "./TechStackBadges";
import { BacklogPanel } from "./BacklogPanel";

export function ArchitectureView() {
  const architecture = useProjectStore((s) => s.architecture);
  const productBacklog = useProjectStore((s) => s.productBacklog);

  if (!architecture) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 gap-3">
        <Building2 size={40} strokeWidth={1} />
        <p className="text-sm">No architecture designed yet</p>
        <p className="text-xs">Start a generation to see the architecture breakdown</p>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <div className="px-6 py-4 border-b border-gray-200 bg-white">
        <h2 className="text-lg font-semibold text-gray-800">
          {architecture.app_name || "Architecture"}
        </h2>
        <p className="text-sm text-gray-500 mt-0.5">{architecture.description}</p>
      </div>

      <div className="flex-1 overflow-auto p-6">
        <div className="max-w-6xl space-y-6">
          {/* Tech stack */}
          <TechStackBadges techStack={architecture.tech_stack} />

          {/* Main grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Entities */}
            <EntityList entities={architecture.entities} />

            {/* Modules */}
            <ModuleList modules={architecture.modules} />
          </div>

          {/* Pages */}
          <PageList pages={architecture.pages} />

          {/* Backlog */}
          {productBacklog && <BacklogPanel backlog={productBacklog} />}
        </div>
      </div>
    </div>
  );
}

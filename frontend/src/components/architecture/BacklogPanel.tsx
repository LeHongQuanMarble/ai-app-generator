import { BookOpen, Target, User } from "lucide-react";
import { ProductBacklog } from "../../types";

export function BacklogPanel({ backlog }: { backlog: ProductBacklog }) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 bg-gray-50 border-b border-gray-200">
        <BookOpen size={14} className="text-orange-500" />
        <h3 className="text-sm font-semibold text-gray-700">Product Backlog</h3>
      </div>

      <div className="p-4">
        {/* Summary */}
        {backlog.summary && (
          <p className="text-sm text-gray-600 mb-4">{backlog.summary}</p>
        )}

        {/* Epics */}
        {backlog.epics && backlog.epics.length > 0 && (
          <div className="mb-4">
            <h4 className="text-xs font-semibold text-gray-500 uppercase mb-2 flex items-center gap-1.5">
              <Target size={11} />
              Epics
            </h4>
            <div className="space-y-2">
              {backlog.epics.map((epic, i) => (
                <div key={i} className="flex items-start gap-3 px-3 py-2 bg-orange-50 rounded-lg border border-orange-100">
                  <div className="flex-1">
                    <span className="text-xs font-semibold text-orange-800">{epic.name}</span>
                    <p className="text-xs text-orange-600 mt-0.5">{epic.goal}</p>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${
                    epic.priority === "high" ? "bg-red-100 text-red-700" :
                    epic.priority === "medium" ? "bg-amber-100 text-amber-700" :
                    "bg-gray-100 text-gray-600"
                  }`}>
                    {epic.priority}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* User Stories */}
        {backlog.user_stories && backlog.user_stories.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 uppercase mb-2 flex items-center gap-1.5">
              <User size={11} />
              User Stories ({backlog.user_stories.length})
            </h4>
            <div className="space-y-2">
              {backlog.user_stories.map((story) => (
                <div key={story.id} className="px-3 py-2 bg-gray-50 rounded-lg border border-gray-100">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-mono font-bold text-gray-400">{story.id}</span>
                    <span className="text-xs font-medium text-gray-700">{story.title}</span>
                    <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-medium ml-auto ${
                      story.priority === "high" ? "bg-red-100 text-red-700" :
                      story.priority === "medium" ? "bg-amber-100 text-amber-700" :
                      "bg-gray-100 text-gray-600"
                    }`}>
                      {story.priority}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500">
                    As a <span className="font-medium">{story.as_a}</span>, I want{" "}
                    <span className="font-medium">{story.i_want}</span>, so that{" "}
                    <span className="font-medium">{story.so_that}</span>
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

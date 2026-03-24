import { Monitor, ArrowRight, Plug } from "lucide-react";
import { Page } from "../../types";

export function PageList({ pages }: { pages: Page[] }) {
  if (!pages || pages.length === 0) return null;

  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 bg-gray-50 border-b border-gray-200">
        <Monitor size={14} className="text-emerald-500" />
        <h3 className="text-sm font-semibold text-gray-700">
          Pages ({pages.length})
        </h3>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 divide-y md:divide-y-0 divide-gray-100">
        {pages.map((page) => {
          // Handle both string and object pages
          const pageObj = typeof page === "string" ? { name: page, route: "", description: "" } : page;

          return (
            <div key={pageObj.name} className="p-4 border-r border-gray-100 last:border-r-0">
              <h4 className="text-sm font-semibold text-emerald-700 mb-1">{pageObj.name}</h4>
              {pageObj.route && (
                <div className="flex items-center gap-1 text-xs text-gray-400 mb-1">
                  <ArrowRight size={10} />
                  <span className="font-mono">{pageObj.route}</span>
                </div>
              )}
              {pageObj.description && (
                <p className="text-xs text-gray-500 mb-2">{pageObj.description}</p>
              )}
              {pageObj.api_calls && pageObj.api_calls.length > 0 && (
                <div className="mt-2 space-y-0.5">
                  {pageObj.api_calls.map((call, i) => (
                    <div key={i} className="flex items-center gap-1 text-[10px] text-gray-400">
                      <Plug size={8} />
                      <span className="font-mono">{call}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

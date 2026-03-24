import { Database, Key, Link } from "lucide-react";
import { Entity } from "../../types";

export function EntityList({ entities }: { entities: Entity[] }) {
  if (!entities || entities.length === 0) return null;

  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 bg-gray-50 border-b border-gray-200">
        <Database size={14} className="text-purple-500" />
        <h3 className="text-sm font-semibold text-gray-700">
          Entities ({entities.length})
        </h3>
      </div>
      <div className="divide-y divide-gray-100">
        {entities.map((entity) => (
          <div key={entity.name} className="p-4">
            <h4 className="text-sm font-semibold text-purple-700 mb-2">{entity.name}</h4>

            {/* Fields */}
            <div className="space-y-1 mb-2">
              {entity.fields.map((field) => (
                <div key={field.name} className="flex items-center gap-2 text-xs">
                  {field.primary_key ? (
                    <Key size={10} className="text-amber-500" />
                  ) : (
                    <span className="w-2.5" />
                  )}
                  <span className="font-mono font-medium text-gray-700">{field.name}</span>
                  <span className="text-gray-400">{field.type}</span>
                  {field.nullable === false && (
                    <span className="text-red-400 text-[10px]">required</span>
                  )}
                  {field.default && (
                    <span className="text-gray-400 text-[10px]">= {field.default}</span>
                  )}
                </div>
              ))}
            </div>

            {/* Relationships */}
            {entity.relationships && entity.relationships.length > 0 && (
              <div className="mt-2 pt-2 border-t border-gray-100">
                {entity.relationships.map((rel, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-gray-500">
                    <Link size={10} className="text-blue-400" />
                    <span>
                      {rel.type} &rarr; <span className="font-medium text-gray-700">{rel.target}</span>
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

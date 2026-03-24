import { Cpu } from "lucide-react";

const techColors: Record<string, string> = {
  python: "bg-blue-100 text-blue-800 border-blue-200",
  fastapi: "bg-emerald-100 text-emerald-800 border-emerald-200",
  sqlite: "bg-sky-100 text-sky-800 border-sky-200",
  sqlalchemy: "bg-red-100 text-red-800 border-red-200",
  react: "bg-cyan-100 text-cyan-800 border-cyan-200",
  tailwindcss: "bg-teal-100 text-teal-800 border-teal-200",
  vite: "bg-purple-100 text-purple-800 border-purple-200",
  typescript: "bg-blue-100 text-blue-800 border-blue-200",
};

export function TechStackBadges({ techStack }: { techStack: Record<string, string> }) {
  if (!techStack) return null;

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <div className="flex items-center gap-2 mb-3">
        <Cpu size={14} className="text-gray-500" />
        <h3 className="text-sm font-semibold text-gray-700">Tech Stack</h3>
      </div>
      <div className="flex flex-wrap gap-2">
        {Object.entries(techStack).map(([key, value]) => {
          const colorClass = techColors[value] || "bg-gray-100 text-gray-700 border-gray-200";
          return (
            <span
              key={key}
              className={`px-3 py-1 rounded-full text-xs font-medium border ${colorClass}`}
            >
              {key}: {value}
            </span>
          );
        })}
      </div>
    </div>
  );
}

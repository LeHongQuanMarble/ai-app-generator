import { useEffect, useState } from "react";
import { Settings, X, Thermometer, Cpu, Sparkles } from "lucide-react";

import { API_BASE } from "../../config";

interface ModelInfo {
  id: string;
  name: string;
  category: string;
  pricing: string;
}

interface LLMConfig {
  code_model: string;
  main_model: string;
  temperature: number;
}

export function SettingsPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [config, setConfig] = useState<LLMConfig | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  // Fetch config on open
  useEffect(() => {
    if (!open) return;
    fetch(`${API_BASE}/api/config`)
      .then((r) => r.json())
      .then((data) => {
        setConfig(data.config);
        setModels(data.available_models);
      })
      .catch(() => {});
  }, [open]);

  const saveConfig = async () => {
    if (!config) return;
    setSaving(true);
    setSaved(false);
    try {
      const res = await fetch(`${API_BASE}/api/config`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      const data = await res.json();
      setConfig(data.config);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch {
      // silently fail
    }
    setSaving(false);
  };

  if (!open) return null;

  const categoryColors: Record<string, string> = {
    code: "bg-blue-100 text-blue-700",
    reasoning: "bg-purple-100 text-purple-700",
    general: "bg-gray-100 text-gray-600",
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-lg mx-4 overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <div className="flex items-center gap-2">
            <Settings size={18} className="text-gray-600" />
            <h2 className="text-base font-semibold text-gray-800">LLM Settings</h2>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-lg transition-colors">
            <X size={18} className="text-gray-500" />
          </button>
        </div>

        {config ? (
          <div className="p-6 space-y-6">
            {/* Code Model */}
            <div>
              <label className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-2">
                <Cpu size={14} className="text-blue-500" />
                Code Model
                <span className="text-xs text-gray-400 font-normal">
                  (Backend Dev, Frontend Dev, Architect)
                </span>
              </label>
              <select
                value={config.code_model}
                onChange={(e) => setConfig({ ...config, code_model: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} — {m.pricing}/M tokens
                  </option>
                ))}
              </select>
              <ModelBadge model={models.find((m) => m.id === config.code_model)} colors={categoryColors} />
            </div>

            {/* Main Model */}
            <div>
              <label className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-2">
                <Sparkles size={14} className="text-amber-500" />
                Main Model
                <span className="text-xs text-gray-400 font-normal">
                  (Sprint Planner, Reviewer, Test Agent, Doc Agent)
                </span>
              </label>
              <select
                value={config.main_model}
                onChange={(e) => setConfig({ ...config, main_model: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-200 focus:border-blue-400 outline-none"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} — {m.pricing}/M tokens
                  </option>
                ))}
              </select>
              <ModelBadge model={models.find((m) => m.id === config.main_model)} colors={categoryColors} />
            </div>

            {/* Temperature */}
            <div>
              <label className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-2">
                <Thermometer size={14} className="text-red-500" />
                Temperature
                <span className="text-xs text-gray-400 font-normal">
                  (0 = deterministic, 1 = creative)
                </span>
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={config.temperature}
                  onChange={(e) => setConfig({ ...config, temperature: parseFloat(e.target.value) })}
                  className="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                />
                <span className="text-sm font-mono font-semibold text-gray-700 w-10 text-right">
                  {config.temperature.toFixed(2)}
                </span>
              </div>
              <div className="flex justify-between text-[10px] text-gray-400 mt-1 px-0.5">
                <span>Precise</span>
                <span>Balanced</span>
                <span>Creative</span>
              </div>
            </div>

            {/* Save */}
            <div className="flex items-center justify-end gap-3 pt-2">
              {saved && (
                <span className="text-xs text-green-600 font-medium">Saved!</span>
              )}
              <button
                onClick={onClose}
                className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={saveConfig}
                disabled={saving}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors disabled:opacity-50"
              >
                {saving ? "Saving..." : "Save"}
              </button>
            </div>
          </div>
        ) : (
          <div className="p-6 flex items-center justify-center h-40 text-sm text-gray-400">
            Loading configuration...
          </div>
        )}
      </div>
    </div>
  );
}

function ModelBadge({
  model,
  colors,
}: {
  model: ModelInfo | undefined;
  colors: Record<string, string>;
}) {
  if (!model) return null;
  return (
    <div className="flex items-center gap-2 mt-1.5">
      <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${colors[model.category] || colors.general}`}>
        {model.category}
      </span>
      <span className="text-[10px] text-gray-400">{model.pricing}/M tokens</span>
    </div>
  );
}

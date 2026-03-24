import { API_BASE } from "../../config";
import { Download } from "lucide-react";

interface Props {
  sessionId: string;
}

export function DownloadButton({ sessionId }: Props) {
  const handleDownload = () => {
    window.open(`${API_BASE}/api/sessions/${sessionId}/download`, "_blank");
  };

  return (
    <button
      onClick={handleDownload}
      className="flex items-center gap-2 px-3 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 transition-colors"
    >
      <Download size={16} />
      Download ZIP
    </button>
  );
}

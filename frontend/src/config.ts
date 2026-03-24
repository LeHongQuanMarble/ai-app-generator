// In dev: Vite dev server proxies to localhost:8000
// In prod (Docker): nginx proxies /api and /ws to backend container
const isDev = import.meta.env.DEV;

export const API_BASE = isDev ? "http://localhost:8000" : "";
export const WS_URL = isDev
  ? "ws://localhost:8000/ws/chat"
  : `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws/chat`;

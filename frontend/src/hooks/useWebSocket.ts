import { useEffect } from "react";
import { useProjectStore } from "../store/useProjectStore";

/**
 * Hook that ensures the singleton WebSocket (managed by the store) is connected.
 * Call this once at the top-level layout — it does NOT create a new connection per component.
 */
export function useWebSocket() {
  const connect = useProjectStore((s) => s.wsConnect);
  const disconnect = useProjectStore((s) => s.wsDisconnect);

  useEffect(() => {
    connect();
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);
}

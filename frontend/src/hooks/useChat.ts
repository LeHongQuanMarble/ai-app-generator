import { useCallback } from "react";
import { createMessage, useProjectStore } from "../store/useProjectStore";

export function useChat() {
  const wsSend = useProjectStore((s) => s.wsSend);
  const connected = useProjectStore((s) => s.connected);
  const addMessage = useProjectStore((s) => s.addMessage);
  const clearAgentEvents = useProjectStore((s) => s.clearAgentEvents);
  const initPipeline = useProjectStore((s) => s.initPipeline);
  const setIsGenerating = useProjectStore((s) => s.setIsGenerating);

  const sendMessage = useCallback(
    (content: string) => {
      addMessage(createMessage("user", content));
      clearAgentEvents();
      initPipeline();
      setIsGenerating(true);
      wsSend(content);
    },
    [wsSend, addMessage, clearAgentEvents, initPipeline, setIsGenerating]
  );

  return { sendMessage, connected };
}

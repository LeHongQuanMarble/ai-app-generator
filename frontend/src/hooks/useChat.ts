import { useCallback } from "react";
import { AgentEvent, WSMessage } from "../types";
import { createMessage, useProjectStore } from "../store/useProjectStore";
import { useWebSocket } from "./useWebSocket";

export function useChat() {
  const addMessage = useProjectStore((s) => s.addMessage);
  const addAgentEvent = useProjectStore((s) => s.addAgentEvent);
  const clearAgentEvents = useProjectStore((s) => s.clearAgentEvents);
  const setSessionId = useProjectStore((s) => s.setSessionId);
  const setIsGenerating = useProjectStore((s) => s.setIsGenerating);
  const initPipeline = useProjectStore((s) => s.initPipeline);
  const fetchSessionState = useProjectStore((s) => s.fetchSessionState);

  const handleWsMessage = useCallback(
    (msg: WSMessage) => {
      switch (msg.type) {
        case "chat_message":
          addMessage(createMessage(msg.role as "assistant", msg.content));
          break;
        case "agent_event":
          addAgentEvent(msg as AgentEvent);
          break;
        case "generation_complete":
          setIsGenerating(false);
          setSessionId(msg.session_id);
          fetchSessionState(msg.session_id);
          break;
        case "error":
          setIsGenerating(false);
          addMessage(createMessage("assistant", `Error: ${msg.message}`));
          break;
      }
    },
    [addMessage, addAgentEvent, setSessionId, setIsGenerating, fetchSessionState]
  );

  const { sendMessage: wsSend, connected } = useWebSocket(handleWsMessage);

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

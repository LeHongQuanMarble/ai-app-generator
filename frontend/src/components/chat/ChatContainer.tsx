import { useProjectStore } from "../../store/useProjectStore";
import { useChat } from "../../hooks/useChat";
import { AgentActivity } from "./AgentActivity";
import { ChatInput } from "./ChatInput";
import { MessageList } from "./MessageList";

export function ChatContainer() {
  const messages = useProjectStore((s) => s.messages);
  const agentEvents = useProjectStore((s) => s.agentEvents);
  const isGenerating = useProjectStore((s) => s.isGenerating);
  const { sendMessage } = useChat();

  return (
    <div className="flex flex-col h-full">
      <MessageList messages={messages} />
      <AgentActivity events={agentEvents} isGenerating={isGenerating} />
      <ChatInput onSend={sendMessage} disabled={isGenerating} />
    </div>
  );
}

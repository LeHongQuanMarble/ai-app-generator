import { useEffect, useRef } from "react";
import { Message } from "../../types";
import { MessageBubble } from "./MessageBubble";

interface Props {
  messages: Message[];
}

export function MessageList({ messages }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center max-w-md">
          <h2 className="text-xl font-semibold text-gray-700 mb-2">
            App Generator
          </h2>
          <p className="text-gray-500 text-sm">
            Describe the web application you want to build. Our AI agents will
            analyze your requirements, design the architecture, and generate the
            complete code.
          </p>
          <div className="mt-6 grid gap-2 text-left">
            {[
              "A task management app with user authentication and project boards",
              "An e-commerce store with product catalog and shopping cart",
              "A blog platform with comments and categories",
            ].map((example, i) => (
              <div
                key={i}
                className="text-xs text-gray-400 bg-gray-50 rounded-lg px-3 py-2 border border-gray-100"
              >
                "{example}"
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}

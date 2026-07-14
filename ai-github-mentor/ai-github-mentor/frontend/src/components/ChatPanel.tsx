import { useEffect, useRef, useState } from "react";
import { Send, Loader2, FileCode2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { chatApi } from "../api/client";
import type { ChatMessage, RepoStatus } from "../types";

const SUGGESTED_PROMPTS = [
  "What does this project do?",
  "Explain the folder structure.",
  "How do I run this project?",
  "Suggest improvements.",
];

export default function ChatPanel({
  repoId,
  repoStatus,
}: {
  repoId: string;
  repoStatus: RepoStatus;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatApi
      .history(repoId)
      .then(setMessages)
      .finally(() => setLoadingHistory(false));
  }, [repoId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || sending) return;
    setError(null);
    const optimisticUser: ChatMessage = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: text.trim(),
      source_files: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setInput("");
    setSending(true);
    try {
      const reply = await chatApi.ask(repoId, text.trim());
      setMessages((prev) => [...prev, reply]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Something went wrong asking the AI.");
    } finally {
      setSending(false);
    }
  };

  const isReady = repoStatus === "ready";

  return (
    <div className="card flex flex-col h-[560px]">
      <div className="px-4 py-3 border-b border-base-border">
        <h3 className="font-display text-sm font-semibold text-ink">Repository Mentor</h3>
        <p className="text-ink-faint text-xs mt-0.5">Ask anything — answers cite real files.</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {loadingHistory ? (
          <div className="flex justify-center pt-10">
            <Loader2 className="animate-spin text-ink-faint" size={18} />
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center gap-4">
            <p className="text-ink-muted text-sm">
              {isReady
                ? "Start a conversation about this repository."
                : "The repository is still processing — chat unlocks once it's ready."}
            </p>
            {isReady && (
              <div className="flex flex-wrap gap-2 justify-center">
                {SUGGESTED_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => sendMessage(p)}
                    className="text-xs font-mono border border-base-border rounded-full px-3 py-1.5 text-ink-muted hover:border-signal/50 hover:text-ink transition-colors"
                  >
                    {p}
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
          messages.map((m) => <Bubble key={m.id} message={m} />)
        )}
        {sending && (
          <div className="flex items-center gap-2 text-ink-faint text-xs font-mono">
            <Loader2 size={13} className="animate-spin" />
            thinking through the repo…
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {error && <p className="text-diff-remove text-xs font-mono px-4 pb-1">{error}</p>}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="p-3 border-t border-base-border flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={isReady ? "Ask about this repository…" : "Waiting for repository to finish processing…"}
          className="input-field text-sm"
          disabled={!isReady || sending}
        />
        <button
          type="submit"
          disabled={!isReady || sending || !input.trim()}
          className="btn-primary flex items-center justify-center px-3"
          aria-label="Send message"
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}

function Bubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? "bg-signal text-base font-medium"
            : "bg-base-raised border border-base-border text-ink"
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className="prose-chat">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        )}
        {!isUser && message.source_files && message.source_files.length > 0 && (
          <div className="mt-3 pt-3 border-t border-base-border flex flex-wrap gap-1.5">
            {message.source_files.map((f) => (
              <span
                key={f}
                className="inline-flex items-center gap-1 text-[11px] font-mono text-signal/90 bg-signal/10 rounded px-1.5 py-0.5"
              >
                <FileCode2 size={11} />
                {f}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

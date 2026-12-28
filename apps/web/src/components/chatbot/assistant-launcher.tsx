"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, RotateCcw, Send, X } from "lucide-react";

type ChatMessage = { id: number; role: "user" | "assistant"; text: string };

const INITIAL_MESSAGE: ChatMessage = {
  id: 0,
  role: "assistant",
  text: "Hi! I am your THEERVU guide. Pick a quick topic or type a question about your consumer issue, account, or next steps.",
};

const QUICK_TOPICS = [
  { key: "process", label: "How does it work?" },
  { key: "refund", label: "Refund delayed" },
  { key: "delivery", label: "Order not delivered" },
  { key: "account", label: "Account & password" },
];

function getReply(input: string, key?: string): string {
  const text = (key ?? input).toLowerCase();

  if (text.includes("refund") || text.includes("return") || text.includes("cancel") || text.includes("பணம்")) {
    return "For a refund or return delay, gather your order ID, payment receipt, cancellation confirmation, and seller chat screenshots. Start a case in your workspace to organise them into a clear summary and follow-up plan.";
  }
  if (text.includes("deliver") || text.includes("shipping") || text.includes("order") || text.includes("டெலிவரி")) {
    return "For a missing or delayed delivery, note the promised delivery date, tracking number, and any support emails. THEERVU helps arrange these dates and facts before you prepare a complaint.";
  }
  if (text.includes("warranty") || text.includes("defect") || text.includes("repair") || text.includes("damage") || text.includes("broken")) {
    return "For a defective product or warranty issue, keep the invoice, warranty card, clear photos/videos of the fault, and service-center job sheets. Document what outcome you want (repair, replacement, or refund).";
  }
  if (text.includes("forgot") || text.includes("reset") || text.includes("password") || text.includes("login") || text.includes("register") || text.includes("account")) {
    return "You can browse the public site without an account. Create an account to save cases, sign in to manage them, change your password in the workspace, or use Forgot password on the login page to reset access.";
  }
  if (text.includes("admin") || text.includes("staff")) {
    return "Staff access is restricted to authorised administrators configured on the server via environment secrets. Public registration does not grant admin access.";
  }
  if (text.includes("privacy") || text.includes("safe") || text.includes("secure") || text.includes("data")) {
    return "Your cases are linked to your private account. Passwords are stored hashed, sessions use HttpOnly signed cookies, and THEERVU never submits a complaint automatically without your decision.";
  }
  if (text.includes("process") || text.includes("work") || text.includes("how") || text.includes("start") || text.includes("help") || text.includes("theervu")) {
    return "THEERVU works in 3 simple steps: (1) Describe what happened in plain language, (2) Organise your dates, facts, and evidence, and (3) Review your summary and prepare your next step. Click 'Start with my problem' to begin.";
  }
  if (text.includes("tamil") || text.includes("language") || text.includes("தமிழ்")) {
    return "THEERVU is designed around Tamil and English accessibility so everyday people can understand problem resolution in clear, simple language.";
  }
  return "I can help explain how THEERVU works, refunds, deliveries, warranty claims, privacy, and account/password help. Try a quick topic below or ask using a few keywords.";
}

export function AssistantLauncher() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([INITIAL_MESSAGE]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const nextId = useRef(1);
  const bodyRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (bodyRef.current) {
      bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
    }
  }, [messages, isTyping, open]);

  useEffect(() => {
    const openHandler = () => setOpen(true);
    window.addEventListener("theervu:open-assistant", openHandler);
    return () => window.removeEventListener("theervu:open-assistant", openHandler);
  }, []);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
    return () => {
      if (timerRef.current) window.clearTimeout(timerRef.current);
    };
  }, [open]);

  function sendText(rawText: string, topicKey?: string) {
    const cleaned = rawText.trim();
    if (!cleaned || isTyping) return;

    setMessages((prev) => [
      ...prev,
      { id: nextId.current++, role: "user", text: cleaned },
    ]);
    setInput("");
    setIsTyping(true);

    timerRef.current = window.setTimeout(() => {
      setMessages((prev) => [
        ...prev,
        { id: nextId.current++, role: "assistant", text: getReply(cleaned, topicKey) },
      ]);
      setIsTyping(false);
    }, 320);
  }

  function handleReset() {
    if (timerRef.current) window.clearTimeout(timerRef.current);
    setIsTyping(false);
    setInput("");
    setMessages([INITIAL_MESSAGE]);
  }

  return (
    <>
      {open && (
        <section
          className="chat-panel"
          role="dialog"
          aria-modal="false"
          aria-label="THEERVU assistant"
        >
          <header className="chat-head">
            <div className="chat-head-info">
              <span className="chat-avatar" aria-hidden="true">
                <Bot size={17} />
              </span>
              <div>
                <strong>THEERVU Assistant</strong>
                <span className="chat-status">
                  <span className="chat-dot" aria-hidden="true" />
                  Tamil &amp; English help
                </span>
              </div>
            </div>
            <div className="chat-head-actions">
              <button
                type="button"
                onClick={handleReset}
                aria-label="Reset conversation"
                title="Reset conversation"
              >
                <RotateCcw size={15} />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close assistant"
                title="Close"
              >
                <X size={17} />
              </button>
            </div>
          </header>

          <div
            className="chat-body"
            ref={bodyRef}
            aria-live="polite"
            aria-relevant="additions text"
          >
            {messages.map((message) => (
              <div key={message.id} className={`chat-message ${message.role}`}>
                {message.text}
              </div>
            ))}

            {isTyping && (
              <div className="chat-typing" role="status" aria-label="Replying">
                <span />
                <span />
                <span />
              </div>
            )}

            <div className="chat-options" aria-label="Quick topics">
              {QUICK_TOPICS.map((topic) => (
                <button
                  key={topic.key}
                  type="button"
                  disabled={isTyping}
                  onClick={() => sendText(topic.label, topic.key)}
                >
                  {topic.label}
                </button>
              ))}
            </div>
          </div>

          <form
            className="chat-input-row"
            onSubmit={(event) => {
              event.preventDefault();
              sendText(input);
            }}
          >
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ask a question..."
              aria-label="Ask THEERVU assistant"
              maxLength={240}
            />
            <button
              type="submit"
              disabled={!input.trim() || isTyping}
              aria-label="Send message"
            >
              <Send size={15} />
            </button>
          </form>

          <div className="chat-disclaimer">
            Product guidance only — not live AI or legal advice.
          </div>
        </section>
      )}

      <button
        className="chat-launcher"
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-label={open ? "Close THEERVU assistant" : "Open THEERVU assistant"}
        aria-expanded={open}
      >
        {open ? <X size={22} /> : <Bot size={23} />}
      </button>
    </>
  );
}

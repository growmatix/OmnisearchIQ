import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import { MessageCircle, X, Send, Sparkles } from "lucide-react";
import { AI_CANNED } from "../mock/mock";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const getSessionId = () => {
  let id = localStorage.getItem("growmatix_chat_session");
  if (!id) {
    id = "sess-" + Math.random().toString(36).slice(2) + Date.now().toString(36);
    localStorage.setItem("growmatix_chat_session", id);
  }
  return id;
};

const ChatWidget = () => {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([
    { role: "bot", text: "Hi, I'm Matix — Growmatix's AI assistant. How can I help you grow today?" },
  ]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const idxRef = useRef(0);
  const sessionRef = useRef(getSessionId());
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, typing]);

  const send = async (preset) => {
    const text = (preset ?? input).trim();
    if (!text || typing) return;
    setMessages((m) => [...m, { role: "user", text }]);
    setInput("");
    setTyping(true);
    try {
      const { data } = await axios.post(`${API}/chat`, {
        session_id: sessionRef.current,
        message: text,
      });
      setTyping(false);
      setMessages((m) => [...m, { role: "bot", text: data.reply }]);
    } catch (err) {
      // graceful fallback to canned reply if API fails
      const reply = AI_CANNED[idxRef.current % AI_CANNED.length];
      idxRef.current += 1;
      setTyping(false);
      setMessages((m) => [...m, { role: "bot", text: reply }]);
    }
  };

  const quicks = ["What do you do?", "Tell me about AEO/GEO", "Pricing?"];

  return (
    <>
      {/* Launcher */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="fixed bottom-6 right-6 z-[60] flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-[#00D5F4] to-[#8256F5] text-[#081225] shadow-lg pulse-ring transition-transform hover:scale-105"
        aria-label="Open AI assistant"
      >
        {open ? <X className="h-6 w-6" /> : <MessageCircle className="h-6 w-6" />}
      </button>

      {/* Panel */}
      {open && (
        <div className="fixed bottom-24 right-6 z-[60] w-[92vw] max-w-sm rounded-2xl glass overflow-hidden shadow-2xl animate-in fade-in slide-in-from-bottom-4">
          <div className="flex items-center gap-3 p-4 bg-gradient-to-r from-[#0e2033] to-[#13233F] border-b border-white/10">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-[#00D5F4] to-[#8256F5] text-[#081225]">
              <Sparkles className="h-5 w-5" />
            </span>
            <div>
              <p className="font-semibold text-white text-sm leading-tight">Matix AI</p>
              <p className="text-[#00D5F4] text-xs flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[#00D5F4] inline-block" /> Online now
              </p>
            </div>
          </div>

          <div className="h-80 overflow-y-auto p-4 space-y-3 bg-[#0B1730]/60">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[80%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                    m.role === "user"
                      ? "bg-gradient-to-br from-[#00D5F4] to-[#1554E8] text-[#081225] rounded-br-sm"
                      : "bg-white/8 text-slate-100 rounded-bl-sm"
                  }`}
                >
                  {m.text}
                </div>
              </div>
            ))}
            {typing && (
              <div className="flex justify-start">
                <div className="bg-white/8 rounded-2xl rounded-bl-sm px-4 py-3 flex gap-1">
                  <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "0ms" }} />
                  <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "150ms" }} />
                  <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "300ms" }} />
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <div className="px-3 pt-2 flex flex-wrap gap-2 bg-[#0B1730]/60">
            {quicks.map((q) => (
              <button
                key={q}
                onClick={() => send(q)}
                className="text-xs px-3 py-1.5 rounded-full border border-white/12 text-slate-300 hover:border-[#00D5F4]/50 hover:text-white transition-colors"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="p-3 flex items-center gap-2 bg-[#0B1730]/60 border-t border-white/10">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder="Ask about AI workflows..."
              className="flex-1 bg-white/5 border border-white/10 rounded-full px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50"
            />
            <button
              onClick={() => send()}
              className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-[#00D5F4] to-[#8256F5] text-[#081225] hover:scale-105 transition-transform"
              aria-label="Send"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </>
  );
};

export default ChatWidget;

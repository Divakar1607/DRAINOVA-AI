import React, { useState } from "react";
import { Bot, Send } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";

const QUICK_PROMPTS = [
  "Which drainage location has the highest risk?",
  "How many drains are critical?",
  "Which locations need maintenance?",
  "Summarize recent incidents.",
];

export default function AssistantPage() {
  const [messages, setMessages] = useState([
    { role: "assistant", text: "Hello! I am the DRAINOVA AI Intelligence Assistant. Ask me about live drainage risk, incidents, or maintenance.", source: "SYSTEM" },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const ask = async (q) => {
    const question = (q || input).trim();
    if (!question || busy) return;
    setMessages((prev) => [...prev, { role: "user", text: question }]);
    if (!q) setInput("");
    setBusy(true);
    try {
      const res = await enterpriseApi.queryAssistant(question);
      setMessages((prev) => [...prev, { role: "assistant", text: res.answer, source: res.source }]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", text: `Error: ${err.message}. Please retry.`, source: "ERROR" }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Bot className="w-6 h-6 text-emerald-400" /> DRAINOVA AI Intelligence Assistant
        </h1>
        <p className="text-xs text-emerald-300/80">Queries real application database records via backend API.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((p) => (
          <button key={p} onClick={() => ask(p)} className="px-3 py-1.5 rounded-xl bg-emerald-950/70 border border-emerald-500/25 text-xs text-emerald-200 hover:bg-emerald-800/60">
            {p}
          </button>
        ))}
      </div>

      <div className="glass-card p-5 h-96 overflow-y-auto space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[80%] px-4 py-2.5 rounded-2xl text-xs leading-relaxed ${
              m.role === "user" ? "bg-emerald-700 text-white" : "bg-charcoal-950/80 border border-emerald-500/20 text-emerald-100"
            }`}>
              {m.text}
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={(e) => { e.preventDefault(); ask(); }} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask DrainGuard AI..."
          className="flex-1 bg-charcoal-900 border border-emerald-500/25 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-400"
        />
        <button type="submit" className="px-5 rounded-xl emerald-gradient text-white flex items-center gap-2 text-sm font-semibold">
          <Send className="w-4 h-4" /> Ask
        </button>
      </form>
    </div>
  );
}

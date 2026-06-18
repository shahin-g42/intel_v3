"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";

// ──────────────────────────────────────────────
// Types
// ──────────────────────────────────────────────

interface ChatBlock {
  id: string;
  type: "text" | "text_delta" | "source" | "suggestion" | "research" | "thinking" | "done";
  data: any;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  query?: string;
  blocks: ChatBlock[];
  assembledText: string;
  latencyMs?: number;
  firstTokenMs?: number;
  layer?: number;
  timestamp: Date;
}

// ──────────────────────────────────────────────
// SSE Parser
// ──────────────────────────────────────────────

function parseSSEEvent(raw: string): { event: string; data: any } | null {
  const lines = raw.split("\n");
  let eventType = "message";
  let dataStr = "";
  for (const line of lines) {
    if (line.startsWith("event: ")) eventType = line.slice(7);
    else if (line.startsWith("data: ")) dataStr += line.slice(6);
  }
  if (!dataStr) return null;
  try {
    return { event: eventType, data: JSON.parse(dataStr) };
  } catch {
    return null;
  }
}

// ──────────────────────────────────────────────
// Block Components
// ──────────────────────────────────────────────

function TextBlock({ content }: { content: string }) {
  return (
    <div className="prose prose-sm max-w-none">
      <div dangerouslySetInnerHTML={{ __html: markdownToHtml(content) }} />
    </div>
  );
}

function SourceBlock({ data }: { data: any }) {
  // Handle both nested (data.data) and flat (data) formats
  const sources = Array.isArray(data) ? data : (data?.data ? [data.data] : [data]);
  return (
    <div className="mt-3 space-y-2">
      {sources.map((src: any, i: number) => (
        <div key={i} className="flex items-start gap-2 p-2 bg-blue-50 rounded-lg border border-blue-100">
          <span className={`text-xs font-bold px-1.5 py-0.5 rounded ${
            src.tier === 'T1' ? 'bg-green-100 text-green-700' :
            src.tier === 'T2' ? 'bg-blue-100 text-blue-700' :
            src.tier === 'T5' ? 'bg-gray-100 text-gray-500' :
            'bg-yellow-100 text-yellow-700'
          }`}>
            {src.tier || 'SRC'}
          </span>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{src.title || src.source_name || 'Source'}</p>
            {src.url && (
              <a href={src.url} target="_blank" rel="noopener" className="text-xs text-blue-500 hover:underline truncate block">
                {src.domain || src.url}
              </a>
            )}
            {src.snippet && (
              <p className="text-xs text-gray-500 mt-1 line-clamp-2">{src.snippet}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

function SuggestionBlock({ data }: { data: any }) {
  const suggestions = data?.suggestions || [];
  if (!suggestions.length) return null;
  return (
    <div className="mt-3 flex flex-wrap gap-2">
      {suggestions.map((s: string, i: number) => (
        <span key={i} className="text-xs px-3 py-1.5 bg-gray-100 rounded-full text-gray-700 cursor-pointer hover:bg-gray-200 transition">
          {s}
        </span>
      ))}
    </div>
  );
}

function ResearchBlock({ data }: { data: any }) {
  const steps = data?.steps || [];
  const mode = data?.mode || "standard";
  return (
    <details className="mt-3 p-3 bg-amber-50 rounded-lg border border-amber-100">
      <summary className="text-sm font-medium text-amber-800 cursor-pointer">
        Research Steps ({mode} mode)
      </summary>
      <ol className="mt-2 space-y-1">
        {steps.map((step: string, i: number) => (
          <li key={i} className="text-xs text-amber-700 flex items-center gap-2">
            <span className="w-5 h-5 rounded-full bg-amber-200 text-amber-800 flex items-center justify-center text-[10px] font-bold">{i + 1}</span>
            {step}
          </li>
        ))}
      </ol>
    </details>
  );
}

function MetricsBar({ latencyMs, firstTokenMs, layer }: { latencyMs?: number; firstTokenMs?: number; layer?: number }) {
  if (!latencyMs) return null;
  return (
    <div className="mt-2 flex gap-3 text-[10px] text-gray-400">
      <span>Layer {layer ?? 2}</span>
      {firstTokenMs && <span>First token: {firstTokenMs}ms</span>}
      <span>Total: {latencyMs}ms</span>
    </div>
  );
}

// ──────────────────────────────────────────────
// Markdown helper
// ──────────────────────────────────────────────

function markdownToHtml(md: string): string {
  return md
    .replace(/### (.*)/g, "<h3>$1</h3>")
    .replace(/## (.*)/g, "<h2>$1</h2>")
    .replace(/# (.*)/g, "<h1>$1</h1>")
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    // Handle [[Source N]] and [Source N] citation formats
    .replace(/\[\[Source (\d+)\]\]/g, '<sup class="text-blue-600 font-semibold cursor-pointer hover:text-blue-800">[$1]</sup>')
    .replace(/\[Source (\d+)\]/g, '<sup class="text-blue-600 font-semibold cursor-pointer hover:text-blue-800">[$1]</sup>')
    .replace(/\[Source: (.*?)\]/g, '<span class="text-blue-600 text-xs">[Source: $1]</span>')
    .replace(/\n- /g, "\n<li>")
    .replace(/\n/g, "<br/>");
}

// ──────────────────────────────────────────────
// Chat Page
// ──────────────────────────────────────────────

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [thinkingStep, setThinkingStep] = useState("");
  const [selectedMode, setSelectedMode] = useState("standard");
  const chatEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const scrollToBottom = useCallback(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingText, scrollToBottom]);

  const sendMessage = async () => {
    const query = input.trim();
    if (!query || isLoading) return;

    setInput("");
    setIsLoading(true);
    setStreamingText("");

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      query,
      blocks: [],
      assembledText: query,
      timestamp: new Date(),
    };

    const assistantMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      blocks: [],
      assembledText: "",
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);

    try {
      abortRef.current = new AbortController();
      const response = await fetch(`${API_BASE}/api/v3/jarvis/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, mode: selectedMode }),
        signal: abortRef.current.signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullText = "";
      const blocks: ChatBlock[] = [];

      if (!reader) throw new Error("No response body");

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const part of parts) {
          const parsed = parseSSEEvent(part);
          if (!parsed) continue;

          const { event, data } = parsed;

          if (event === "text_delta" && data?.content) {
            fullText += data.content;
            setStreamingText(fullText);
            setThinkingStep("");
          } else if (event === "text" && data?.content) {
            fullText = data.content;
            setStreamingText(fullText);
            setThinkingStep("");
          } else if (event === "thinking") {
            setThinkingStep(data?.step || data?.status || "");
          } else if (event === "block") {
            const blockType = data?.type;
            const blockData = data?.data || data;
            blocks.push({ id: crypto.randomUUID(), type: blockType, data: blockData });

            if (blockType === "text" && blockData?.content) {
              fullText = blockData.content;
              setStreamingText(fullText);
              setThinkingStep("");
            } else if (blockType === "source") {
              // Sources arrive before text — keep thinking step visible
            }
          } else if (event === "done") {
            assistantMsg.latencyMs = data?.latency_ms;
            assistantMsg.firstTokenMs = data?.first_token_ms;
            assistantMsg.layer = data?.layer;
          }
        }
      }

      assistantMsg.assembledText = fullText;
      assistantMsg.blocks = blocks;
      setMessages((prev) =>
        prev.map((m) => (m.id === assistantMsg.id ? { ...assistantMsg } : m))
      );
      setStreamingText("");
      setThinkingStep("");
    } catch (err: any) {
      if (err.name !== "AbortError") {
        assistantMsg.assembledText = `⚠️ Error: ${err.message}. Make sure the backend is running on ${API_BASE}`;
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantMsg.id ? { ...assistantMsg } : m))
        );
      }
    } finally {
      setIsLoading(false);
      abortRef.current = null;
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="flex flex-col h-screen bg-white">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-3 border-b bg-gray-50">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold text-sm">
            J
          </div>
          <div>
            <h1 className="text-lg font-semibold">Jarvis</h1>
            <p className="text-xs text-gray-500">Intel V3 Super Intelligence</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={selectedMode}
            onChange={(e) => setSelectedMode(e.target.value)}
            className="text-xs border rounded-lg px-2 py-1 bg-white text-gray-700"
          >
            <option value="flash">Flash (&lt;50ms)</option>
            <option value="standard">Standard (2-4s)</option>
            <option value="pro">Pro (8-15s)</option>
            <option value="ultra">Ultra (10-25s)</option>
          </select>
          <span className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded-full">
            SSE Streaming
          </span>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        <div className="max-w-3xl mx-auto space-y-6">
          {messages.length === 0 && (
            <div className="text-center mt-20">
              <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-blue-100 flex items-center justify-center">
                <span className="text-3xl">🧠</span>
              </div>
              <h2 className="text-xl font-semibold text-gray-800">Ask Jarvis Anything</h2>
              <p className="text-gray-500 mt-2 max-w-md mx-auto">
                Evidence-grounded intelligence with 4-layer speed architecture.
                Powered by SSE streaming, dual-graph GraphRAG, and self-evolving reasoning.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {[
                  "Latest nuclear energy trends",
                  "Compare fusion reactor designs",
                  "Geopolitical risk analysis",
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => setInput(q)}
                    className="text-xs px-3 py-2 bg-gray-100 rounded-lg text-gray-700 hover:bg-gray-200 transition"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] ${msg.role === "user" ? "bg-blue-600 text-white rounded-2xl rounded-br-sm px-4 py-3" : ""}`}>
                {msg.role === "user" ? (
                  <p className="text-sm">{msg.query}</p>
                ) : (
                  <div>
                    {/* Source blocks first (citations for the text below) */}
                    {msg.blocks.filter((b) => b.type === "source").length > 0 && (
                      <div className="mb-3">
                        <p className="text-xs text-gray-500 font-medium mb-1">Sources ({msg.blocks.filter((b) => b.type === "source").length})</p>
                        {msg.blocks.filter((b) => b.type === "source").map((b) => (
                          <SourceBlock key={b.id} data={b} />
                        ))}
                      </div>
                    )}
                    {msg.assembledText && <TextBlock content={msg.assembledText} />}
                    {msg.blocks.filter((b) => b.type === "suggestion").map((b) => (
                      <SuggestionBlock key={b.id} data={b.data} />
                    ))}
                    {msg.blocks.filter((b) => b.type === "research").map((b) => (
                      <ResearchBlock key={b.id} data={b.data} />
                    ))}
                    <MetricsBar latencyMs={msg.latencyMs} firstTokenMs={msg.firstTokenMs} layer={msg.layer} />
                  </div>
                )}
              </div>
            </div>
          ))}

          {/* Streaming indicator */}
          {isLoading && streamingText && (
            <div className="flex justify-start">
              <div className="max-w-[85%]">
                <TextBlock content={streamingText} />
                <span className="inline-block w-2 h-4 bg-blue-600 animate-pulse ml-1" />
              </div>
            </div>
          )}
          {isLoading && !streamingText && (
            <div className="flex justify-start">
              <div className="flex items-center gap-2 text-gray-400 text-sm">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
                </div>
                {thinkingStep || "Jarvis is thinking..."}
              </div>
            </div>
          )}

          <div ref={chatEndRef} />
        </div>
      </div>

      {/* Input */}
      <div className="border-t bg-gray-50 px-6 py-4">
        <div className="max-w-3xl mx-auto flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask Jarvis about any topic..."
            className="flex-1 px-4 py-3 border rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
            disabled={isLoading}
          />
          <button
            onClick={sendMessage}
            disabled={isLoading || !input.trim()}
            className="px-6 py-3 bg-blue-600 text-white rounded-xl font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
          >
            {isLoading ? "..." : "Send"}
          </button>
        </div>
        <div className="max-w-3xl mx-auto mt-2 flex items-center justify-between">
          <div className="flex gap-3 text-xs text-gray-400">
            <a href="/evidence" className="hover:text-blue-500">Evidence Packs</a>
            <a href="/history" className="hover:text-blue-500">History</a>
          </div>
          <span className="text-xs text-gray-400">
            Layer 0-3 speed architecture • SSE Streaming
          </span>
        </div>
      </div>
    </div>
  );
}

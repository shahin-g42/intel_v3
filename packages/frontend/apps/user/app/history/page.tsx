"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

interface SessionRecord {
  session_id: string;
  query?: string;
  response_preview?: string;
  execution_mode?: string;
  layer?: number;
  latency_ms?: number;
  first_token_ms?: number;
  created_at?: string;
  message_count?: number;
}

export default function HistoryPage() {
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedSession, setSelectedSession] = useState<SessionRecord | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      // Query AgentOS sessions endpoint
      const res = await fetch(`${API_BASE}/agents/jarvis-v3/sessions?limit=50`);
      if (res.ok) {
        const data = await res.json();
        const items = data?.sessions || data?.data || data || [];
        setSessions(Array.isArray(items) ? items : []);
      } else {
        // Fallback: try the Jarvis query endpoint for recent history
        const fallback = await fetch(`${API_BASE}/api/v3/jarvis/query`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: "__history__", mode: "flash" }),
        });
        if (fallback.ok) {
          const data = await fallback.json();
          setSessions(data?.sessions || []);
        }
      }
    } catch (err: any) {
      setError(`Failed to load history: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/chat" className="text-blue-600 hover:underline text-sm">← Chat</Link>
            <h1 className="text-xl font-semibold">Conversation History</h1>
          </div>
          <span className="text-xs text-gray-500">{sessions.length} sessions</span>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-6">
        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-center py-20 text-gray-400">Loading conversation history...</div>
        ) : sessions.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-4xl mb-4">💬</div>
            <h2 className="text-lg font-medium text-gray-700">No Conversation History</h2>
            <p className="text-gray-500 mt-2">
              Your Jarvis conversations will appear here once you start chatting.
            </p>
            <Link href="/chat" className="inline-block mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700">
              Start a Conversation
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Session list */}
            <div className="lg:col-span-1 space-y-2">
              {sessions.map((session, i) => (
                <button
                  key={session.session_id || i}
                  onClick={() => setSelectedSession(session)}
                  className={`w-full text-left p-4 rounded-lg border transition ${
                    selectedSession?.session_id === session.session_id
                      ? "border-blue-500 bg-blue-50"
                      : "border-gray-200 bg-white hover:border-gray-300"
                  }`}
                >
                  <p className="text-sm font-medium truncate">
                    {session.query || `Session ${session.session_id?.slice(0, 8)}`}
                  </p>
                  <div className="mt-1 flex items-center gap-2 text-xs text-gray-500">
                    {session.layer != null && <span>Layer {session.layer}</span>}
                    {session.execution_mode && (
                      <span className="px-1.5 py-0.5 bg-gray-100 rounded">{session.execution_mode}</span>
                    )}
                    {session.latency_ms && <span>{session.latency_ms}ms</span>}
                  </div>
                  {session.created_at && (
                    <p className="text-[10px] text-gray-400 mt-1">
                      {new Date(session.created_at).toLocaleString()}
                    </p>
                  )}
                </button>
              ))}
            </div>

            {/* Session detail */}
            <div className="lg:col-span-2">
              {selectedSession ? (
                <div className="bg-white rounded-lg border p-6">
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold">Session Details</h2>
                    <span className="text-xs text-gray-500">{selectedSession.session_id}</span>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                    <div className="p-3 bg-gray-50 rounded-lg">
                      <p className="text-xs text-gray-500">Mode</p>
                      <p className="text-sm font-medium">{selectedSession.execution_mode || "standard"}</p>
                    </div>
                    <div className="p-3 bg-gray-50 rounded-lg">
                      <p className="text-xs text-gray-500">Layer</p>
                      <p className="text-sm font-medium">{selectedSession.layer ?? "—"}</p>
                    </div>
                    <div className="p-3 bg-gray-50 rounded-lg">
                      <p className="text-xs text-gray-500">Latency</p>
                      <p className="text-sm font-medium">{selectedSession.latency_ms ? `${selectedSession.latency_ms}ms` : "—"}</p>
                    </div>
                    <div className="p-3 bg-gray-50 rounded-lg">
                      <p className="text-xs text-gray-500">First Token</p>
                      <p className="text-sm font-medium">{selectedSession.first_token_ms ? `${selectedSession.first_token_ms}ms` : "—"}</p>
                    </div>
                  </div>

                  {selectedSession.query && (
                    <div className="mb-4">
                      <h3 className="text-sm font-medium text-gray-700 mb-2">Query</h3>
                      <p className="text-sm text-gray-600 p-3 bg-blue-50 rounded-lg">{selectedSession.query}</p>
                    </div>
                  )}

                  {selectedSession.response_preview && (
                    <div>
                      <h3 className="text-sm font-medium text-gray-700 mb-2">Response Preview</h3>
                      <div className="text-sm text-gray-600 p-3 bg-gray-50 rounded-lg max-h-64 overflow-y-auto">
                        {selectedSession.response_preview}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="bg-white rounded-lg border p-6 flex items-center justify-center text-gray-400 min-h-[300px]">
                  Select a session to view details
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

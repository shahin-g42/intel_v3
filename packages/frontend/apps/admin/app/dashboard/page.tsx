"use client";

import React, { useState, useEffect } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function DashboardPage() {
  const [health, setHealth] = useState<Record<string, string>>({});
  const [stats, setStats] = useState({ topics: 0, workers: 6, services: 0 });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [topicsRes, pipelineRes] = await Promise.allSettled([
          fetch(`${API_BASE}/api/v3/topics/`),
          fetch(`${API_BASE}/api/v3/pipeline/status`),
        ]);
        if (topicsRes.status === "fulfilled" && topicsRes.value.ok) {
          const d = await topicsRes.value.json();
          setStats((s) => ({ ...s, topics: d?.length || d?.total || 0 }));
        }
        if (pipelineRes.status === "fulfilled" && pipelineRes.value.ok) {
          const d = await pipelineRes.value.json();
          setStats((s) => ({ ...s, services: d?.services_running || 17 }));
        }
      } catch {}
      setLoading(false);
    })();
  }, []);

  const cards = [
    { label: "Topics", value: stats.topics, icon: "📚", href: "/topics", color: "blue" },
    { label: "Worker Pools", value: stats.workers, icon: "⚙️", href: "/workers", color: "green" },
    { label: "Services", value: stats.services || 17, icon: "🖥️", href: "/pipeline", color: "purple" },
    { label: "Graph Entities", value: "—", icon: "🕸️", href: "/graph", color: "orange" },
  ];

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Dashboard</h1>
      <p className="text-gray-500 text-sm mb-8">System overview and health</p>

      {/* Status cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {cards.map((c) => (
          <a key={c.label} href={c.href} className="bg-white rounded-lg border p-5 hover:shadow-md transition">
            <div className="flex items-center justify-between">
              <span className="text-2xl">{c.icon}</span>
              <span className="text-2xl font-bold">{loading ? "..." : c.value}</span>
            </div>
            <p className="text-sm text-gray-600 mt-2">{c.label}</p>
          </a>
        ))}
      </div>

      {/* Quick links */}
      <div className="bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: "View Pipeline", href: "/pipeline" },
            { label: "Check Workers", href: "/workers" },
            { label: "Governance Audit", href: "/governance" },
            { label: "Self-Evolution", href: "/self-evolution" },
          ].map((a) => (
            <a key={a.label} href={a.href} className="p-3 bg-gray-50 rounded-lg text-sm text-center hover:bg-blue-50 hover:text-blue-700 transition">
              {a.label}
            </a>
          ))}
        </div>
      </div>

      {/* Architecture info */}
      <div className="mt-6 bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Architecture</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div className="p-3 bg-blue-50 rounded-lg">
            <p className="font-medium text-blue-800">Protocol Trilogy</p>
            <p className="text-blue-600 text-xs mt-1">MCP + A2A + AG-UI via AgentOS</p>
          </div>
          <div className="p-3 bg-green-50 rounded-lg">
            <p className="font-medium text-green-800">4-Layer Speed</p>
            <p className="text-green-600 text-xs mt-1">HotInsight → Fast Fallback → GraphRAG → Deep</p>
          </div>
          <div className="p-3 bg-purple-50 rounded-lg">
            <p className="font-medium text-purple-800">Self-Evolving</p>
            <p className="text-purple-600 text-xs mt-1">ReasoningBank + Evolution Cycles + Skills</p>
          </div>
        </div>
      </div>
    </div>
  );
}

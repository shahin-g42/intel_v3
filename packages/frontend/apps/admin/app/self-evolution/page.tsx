"use client";

import { useState } from "react";

/* ── Tab type ── */
type Tab = "reasoning" | "cycles" | "skills";

/* ── Mock data ── */
const REASONING_ENTRIES = [
  { id: "rb-001", pattern: "Temporal Correlation", domain: "geopolitics", usage: 142, confidence: 0.89, status: "active" },
  { id: "rb-002", pattern: "Causal Chain Analysis", domain: "economics", usage: 98, confidence: 0.82, status: "active" },
  { id: "rb-003", pattern: "Signal Decomposition", domain: "military", usage: 67, confidence: 0.76, status: "review" },
  { id: "rb-004", pattern: "Narrative Extraction", domain: "social-media", usage: 213, confidence: 0.91, status: "active" },
  { id: "rb-005", pattern: "Anomaly Detection Chain", domain: "cyber", usage: 34, confidence: 0.68, status: "deprecated" },
];

const EVOLUTION_CYCLES = [
  { id: "EC-12", started: "2025-01-15T08:00:00Z", status: "running", mutations: 7, promoted: 3, rolled: 4, fitness: "+12%" },
  { id: "EC-11", started: "2025-01-14T08:00:00Z", status: "complete", mutations: 5, promoted: 2, rolled: 3, fitness: "+8%" },
  { id: "EC-10", started: "2025-01-13T08:00:00Z", status: "complete", mutations: 9, promoted: 4, rolled: 5, fitness: "+15%" },
  { id: "EC-09", started: "2025-01-12T08:00:00Z", status: "complete", mutations: 3, promoted: 1, rolled: 2, fitness: "+3%" },
];

const SKILL_REGISTRY = [
  { name: "deep-research", version: "2.3.1", calls: 1_240, latency: "2.1s", status: "stable" },
  { name: "flash-brief", version: "1.8.0", calls: 8_432, latency: "0.3s", status: "stable" },
  { name: "evidence-pack", version: "3.0.0-rc1", calls: 456, latency: "1.8s", status: "canary" },
  { name: "forecast-engine", version: "1.2.4", calls: 89, latency: "4.2s", status: "stable" },
  { name: "simulation-runner", version: "0.9.0", calls: 23, latency: "12s", status: "experimental" },
];

/* ── Status badge ── */
function Badge({ label, color }: { label: string; color: string }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${color}`}>
      {label}
    </span>
  );
}

const statusColor: Record<string, string> = {
  active: "bg-green-100 text-green-800",
  review: "bg-yellow-100 text-yellow-800",
  deprecated: "bg-red-100 text-red-800",
  running: "bg-blue-100 text-blue-800",
  complete: "bg-gray-100 text-gray-700",
  stable: "bg-green-100 text-green-800",
  canary: "bg-yellow-100 text-yellow-800",
  experimental: "bg-purple-100 text-purple-800",
};

/* ── Page ── */
export default function SelfEvolutionPage() {
  const [tab, setTab] = useState<Tab>("reasoning");

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Self-Evolution Engine</h1>
        <p className="text-sm text-gray-500 mt-1">
          ReasoningBank explorer, evolution cycles, and skill registry
        </p>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        {[
          { label: "Reasoning Patterns", value: "5", sub: "3 active" },
          { label: "Evolution Cycles", value: "12", sub: "1 running" },
          { label: "Skills Registered", value: "5", sub: "1 canary" },
          { label: "Avg Fitness Gain", value: "+9.5%", sub: "last 4 cycles" },
        ].map((s) => (
          <div key={s.label} className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-gray-500">{s.label}</p>
            <p className="mt-1 text-2xl font-semibold text-gray-900">{s.value}</p>
            <p className="mt-1 text-xs text-gray-400">{s.sub}</p>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-6">
          {(["reasoning", "cycles", "skills"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`whitespace-nowrap border-b-2 pb-2 text-sm font-medium capitalize ${
                tab === t
                  ? "border-blue-500 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
            >
              {t === "reasoning" ? "ReasoningBank" : t === "cycles" ? "Evolution Cycles" : "Skill Registry"}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab content */}
      {tab === "reasoning" && (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                {["ID", "Pattern", "Domain", "Usage", "Confidence", "Status"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium uppercase text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {REASONING_ENTRIES.map((e) => (
                <tr key={e.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-mono text-gray-600">{e.id}</td>
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">{e.pattern}</td>
                  <td className="px-4 py-3 text-sm text-gray-600 capitalize">{e.domain}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{e.usage}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{(e.confidence * 100).toFixed(0)}%</td>
                  <td className="px-4 py-3">
                    <Badge label={e.status} color={statusColor[e.status] ?? "bg-gray-100 text-gray-700"} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "cycles" && (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                {["Cycle", "Started", "Status", "Mutations", "Promoted", "Rolled Back", "Fitness"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium uppercase text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {EVOLUTION_CYCLES.map((c) => (
                <tr key={c.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-mono font-medium text-gray-900">{c.id}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{new Date(c.started).toLocaleString()}</td>
                  <td className="px-4 py-3">
                    <Badge label={c.status} color={statusColor[c.status] ?? "bg-gray-100 text-gray-700"} />
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-600">{c.mutations}</td>
                  <td className="px-4 py-3 text-sm text-green-600">{c.promoted}</td>
                  <td className="px-4 py-3 text-sm text-red-600">{c.rolled}</td>
                  <td className="px-4 py-3 text-sm font-medium text-green-700">{c.fitness}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "skills" && (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                {["Skill", "Version", "Calls (30d)", "Avg Latency", "Status"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium uppercase text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {SKILL_REGISTRY.map((s) => (
                <tr key={s.name} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">{s.name}</td>
                  <td className="px-4 py-3 text-sm font-mono text-gray-600">{s.version}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{s.calls.toLocaleString()}</td>
                  <td className="px-4 py-3 text-sm text-gray-600">{s.latency}</td>
                  <td className="px-4 py-3">
                    <Badge label={s.status} color={statusColor[s.status] ?? "bg-gray-100 text-gray-700"} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

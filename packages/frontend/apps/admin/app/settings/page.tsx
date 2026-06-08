"use client";

import { useState } from "react";

/* ── Tab type ── */
type Tab = "rbac" | "tenant" | "api";

/* ── Mock data ── */
const ROLES = [
  { name: "admin", users: 3, permissions: ["*"], description: "Full system access" },
  { name: "analyst", users: 12, permissions: ["topics:read", "pipeline:read", "graph:read", "forecasts:read"], description: "Read-only access to intelligence data" },
  { name: "operator", users: 5, permissions: ["topics:*", "pipeline:read", "workers:read"], description: "Manage topics and monitor pipeline" },
  { name: "viewer", users: 28, permissions: ["dashboard:read", "topics:read"], description: "Dashboard and topic viewing only" },
];

const TENANT_CONFIG = {
  name: "Intel V3 — Command Center",
  orgId: "org_intel_v3",
  plan: "Enterprise",
  maxTopics: 500,
  maxAgents: 50,
  maxWorkers: 24,
  retentionDays: 365,
  sseTimeout: 300,
  rateLimitRpm: 1000,
  featureFlags: {
    agentos: true,
    mcp_server: true,
    a2a_native: false,
    self_evolution: true,
    oasis_simulations: true,
    coral_enhancements: true,
  },
};

const API_KEYS = [
  { id: "key-001", name: "Production Backend", prefix: "iv3_prod_...a8f2", created: "2025-01-01", lastUsed: "2 min ago", status: "active" },
  { id: "key-002", name: "Staging Backend", prefix: "iv3_stg_...b3c1", created: "2025-01-10", lastUsed: "1 hour ago", status: "active" },
  { id: "key-003", name: "CI/CD Pipeline", prefix: "iv3_ci_...d7e4", created: "2024-12-15", lastUsed: "3 days ago", status: "active" },
  { id: "key-004", name: "Legacy Integration", prefix: "iv3_leg_...f1a9", created: "2024-11-01", lastUsed: "45 days ago", status: "deprecated" },
];

/* ── Badge ── */
function Badge({ label, color }: { label: string; color: string }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${color}`}>
      {label}
    </span>
  );
}

/* ── Page ── */
export default function SettingsPage() {
  const [tab, setTab] = useState<Tab>("rbac");

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-sm text-gray-500 mt-1">
          RBAC roles, tenant configuration, and API key management
        </p>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-6">
          {(["rbac", "tenant", "api"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`whitespace-nowrap border-b-2 pb-2 text-sm font-medium capitalize ${
                tab === t
                  ? "border-blue-500 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
            >
              {t === "rbac" ? "RBAC Roles" : t === "tenant" ? "Tenant Config" : "API Keys"}
            </button>
          ))}
        </nav>
      </div>

      {/* RBAC Tab */}
      {tab === "rbac" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
              + Add Role
            </button>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {ROLES.map((r) => (
              <div key={r.name} className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-gray-900 capitalize">{r.name}</h3>
                  <Badge label={`${r.users} users`} color="bg-blue-100 text-blue-800" />
                </div>
                <p className="mt-1 text-sm text-gray-500">{r.description}</p>
                <div className="mt-3 flex flex-wrap gap-1">
                  {r.permissions.map((p) => (
                    <span key={p} className="inline-block rounded bg-gray-100 px-2 py-0.5 text-xs font-mono text-gray-600">
                      {p}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tenant Config Tab */}
      {tab === "tenant" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* General */}
          <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">General</h3>
            <dl className="space-y-3">
              {[
                ["Organization", TENANT_CONFIG.name],
                ["Org ID", TENANT_CONFIG.orgId],
                ["Plan", TENANT_CONFIG.plan],
                ["Data Retention", `${TENANT_CONFIG.retentionDays} days`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <dt className="text-sm text-gray-500">{k}</dt>
                  <dd className="text-sm font-medium text-gray-900">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Limits */}
          <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">Limits</h3>
            <dl className="space-y-3">
              {[
                ["Max Topics", TENANT_CONFIG.maxTopics],
                ["Max Agents", TENANT_CONFIG.maxAgents],
                ["Max Workers", TENANT_CONFIG.maxWorkers],
                ["SSE Timeout", `${TENANT_CONFIG.sseTimeout}s`],
                ["Rate Limit", `${TENANT_CONFIG.rateLimitRpm} RPM`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <dt className="text-sm text-gray-500">{k}</dt>
                  <dd className="text-sm font-medium text-gray-900">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Feature Flags */}
          <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm lg:col-span-2">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">Feature Flags</h3>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
              {Object.entries(TENANT_CONFIG.featureFlags).map(([flag, enabled]) => (
                <div key={flag} className="flex items-center justify-between rounded-lg border border-gray-100 px-3 py-2">
                  <span className="text-sm font-mono text-gray-700">{flag}</span>
                  <Badge
                    label={enabled ? "ON" : "OFF"}
                    color={enabled ? "bg-green-100 text-green-800" : "bg-gray-100 text-gray-500"}
                  />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* API Keys Tab */}
      {tab === "api" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
              + Generate Key
            </button>
          </div>
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  {["Name", "Key Prefix", "Created", "Last Used", "Status", ""].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-medium uppercase text-gray-500">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {API_KEYS.map((k) => (
                  <tr key={k.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">{k.name}</td>
                    <td className="px-4 py-3 text-sm font-mono text-gray-600">{k.prefix}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{k.created}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{k.lastUsed}</td>
                    <td className="px-4 py-3">
                      <Badge
                        label={k.status}
                        color={k.status === "active" ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <button className="text-xs text-red-600 hover:text-red-800">Revoke</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

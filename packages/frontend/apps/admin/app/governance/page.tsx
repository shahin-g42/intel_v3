"use client";
import React from "react";
export default function GovernancePage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Governance</h1>
      <p className="text-gray-500 text-sm mb-8">PrincipalContext RBAC, hash-chained audit, approvals, decision rooms</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Audit Trail (Hash-Chained)</h2>
          <p className="text-xs text-gray-500 mb-4">Tamper-proof audit events with SHA256 chaining</p>
          <div className="space-y-2">
            {["topic.created","pipeline.started","evidence.assembled","graph.written","quality.gate.passed"].map((ev, i) => (
              <div key={i} className="flex items-center gap-3 p-2 bg-gray-50 rounded text-xs">
                <span className="w-2 h-2 rounded-full bg-green-400 shrink-0" />
                <span className="font-mono">{ev}</span>
                <span className="text-gray-400 ml-auto">hash: {Math.random().toString(36).slice(2, 10)}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Decision Rooms</h2>
          <p className="text-xs text-gray-500 mb-4">Structured deliberation with risk register</p>
          <div className="p-4 bg-gray-50 rounded-lg">
            <p className="text-sm font-medium">Should we prioritize fusion research?</p>
            <div className="mt-2 flex gap-2"><span className="text-xs px-2 py-0.5 bg-blue-100 rounded">3 options</span><span className="text-xs px-2 py-0.5 bg-yellow-100 rounded">1 dissent</span><span className="text-xs px-2 py-0.5 bg-red-100 rounded">2 risks</span></div>
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Approval Workflows</h2>
          <div className="space-y-2 text-sm">
            {[{risk:"low",action:"auto-approve",color:"green"},{risk:"medium",action:"auto-approve",color:"yellow"},{risk:"high",action:"admin required",color:"orange"},{risk:"critical",action:"admin + audit",color:"red"}].map((a, i) => (
              <div key={i} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                <span className={`px-2 py-0.5 rounded text-xs bg-${a.color}-100 text-${a.color}-700`}>{a.risk}</span>
                <span className="text-xs text-gray-600">{a.action}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Tenant Isolation</h2>
          <p className="text-xs text-gray-500 mb-4">Data isolation per tenant via PrincipalContext</p>
          <div className="space-y-2 text-sm">
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>tenant_id</span><span className="font-mono text-xs">org-001</span></div>
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>domain_scopes</span><span className="font-mono text-xs">nuclear, energy</span></div>
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>data_scopes</span><span className="font-mono text-xs">read, write</span></div>
          </div>
        </div>
      </div>
    </div>
  );
}

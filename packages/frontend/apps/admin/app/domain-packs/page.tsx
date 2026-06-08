"use client";
import React from "react";
export default function DomainPacksPage() {
  const fields = ["ontology","graph_schema","agent_roster","model_policy","tool_policy","retrieval_policy","forecast_rubrics","simulation_tasks","approval_policy","evaluation_suite"];
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Domain Packs</h1>
      <p className="text-gray-500 text-sm mb-8">YAML manifests that configure the intelligence platform per domain</p>
      <div className="bg-white rounded-lg border p-6 mb-6">
        <h2 className="text-lg font-semibold mb-4">Compilation Flow</h2>
        <div className="flex items-center gap-2">
          {["YAML Manifest","Validate","Compile","Deploy"].map((s, i) => (
            <React.Fragment key={s}>
              <div className="flex-1 p-3 bg-purple-50 rounded-lg text-center"><p className="text-xs font-medium text-purple-800">{s}</p></div>
              {i < 3 && <span className="text-gray-300">→</span>}
            </React.Fragment>
          ))}
        </div>
      </div>
      <div className="bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Manifest Fields</h2>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
          {fields.map(f => (
            <div key={f} className="p-2 bg-gray-50 rounded text-xs text-center text-gray-700">{f.replace(/_/g, " ")}</div>
          ))}
        </div>
      </div>
    </div>
  );
}

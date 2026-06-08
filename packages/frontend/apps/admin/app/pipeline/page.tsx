"use client";
import React from "react";
const STAGES = ["principal_context","request_router","agno_plan","canonical_graph_traversal","evidence_pack","specialist_agents","durable_orchestration","evaluated_graph_write","hot_projection","rich_response","quality_gate"];
export default function PipelinePage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Knowledge Pipeline</h1>
      <p className="text-gray-500 text-sm mb-8">11-stage deep intelligence pipeline (Kafka-driven)</p>
      <div className="bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Pipeline Stages</h2>
        <div className="space-y-2">
          {STAGES.map((stage, i) => (
            <div key={stage} className="flex items-center gap-3">
              <span className="w-8 h-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-xs font-bold shrink-0">{i + 1}</span>
              <div className="flex-1 p-3 bg-gray-50 rounded-lg">
                <p className="text-sm font-medium">{stage.replace(/_/g, " ")}</p>
                <p className="text-xs text-gray-500">{getStageDesc(stage)}</p>
              </div>
              <span className="text-xs text-gray-400">Kafka</span>
            </div>
          ))}
        </div>
      </div>
      <div className="mt-6 bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Dual-Graph Write Strategy</h2>
        <div className="grid grid-cols-2 gap-4">
          <div className="p-4 bg-green-50 rounded-lg"><p className="font-medium text-green-800">HugeGraph (Canonical)</p><p className="text-xs text-green-600 mt-1">Full KG — durable, versioned, Gremlin-queryable</p></div>
          <div className="p-4 bg-orange-50 rounded-lg"><p className="font-medium text-orange-800">FalkorDB (Hot)</p><p className="text-xs text-orange-600 mt-1">HotInsight subset — Cypher, in-memory, TTL-based</p></div>
        </div>
      </div>
    </div>
  );
}
function getStageDesc(s: string): string {
  const m: Record<string,string> = { principal_context:"Validate identity + scopes", request_router:"Classify intent, risk, complexity", agno_plan:"Select agent profile + tools", canonical_graph_traversal:"HugeGraph entity lookup", evidence_pack:"Build EvidencePack with claims + citations", specialist_agents:"Forecast/decision/graph delegation", durable_orchestration:"Record orchestration decision", evaluated_graph_write:"Write to HugeGraph canonical", hot_projection:"Project HotInsight to FalkorDB", rich_response:"Assemble Vane-style blocks", quality_gate:"Score citations + coverage" };
  return m[s] || "";
}

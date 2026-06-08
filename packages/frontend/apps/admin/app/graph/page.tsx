"use client";
import React from "react";
export default function GraphPage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Graph Explorer</h1>
      <p className="text-gray-500 text-sm mb-8">Dual-graph knowledge visualization (HugeGraph + FalkorDB)</p>
      <div className="grid grid-cols-2 gap-6 mb-6">
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-2">HugeGraph (Canonical)</h2>
          <p className="text-xs text-gray-500 mb-4">Gremlin queryable, durable knowledge graph</p>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-gray-600">Schema</span><span>graph-fabric-v2</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Query Language</span><span>Gremlin</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Port</span><span>8080</span></div>
          </div>
          <div className="mt-4 p-3 bg-gray-900 rounded text-green-400 text-xs font-mono">g.V().hasLabel("topic").limit(10)</div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-2">FalkorDB (Hot)</h2>
          <p className="text-xs text-gray-500 mb-4">Cypher queryable, in-memory speed (496x faster)</p>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-gray-600">Protocol</span><span>Redis (6379)</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Query Language</span><span>Cypher</span></div>
            <div className="flex justify-between"><span className="text-gray-600">TTL</span><span>3600s</span></div>
          </div>
          <div className="mt-4 p-3 bg-gray-900 rounded text-green-400 text-xs font-mono">MATCH (h:HotInsight) RETURN h LIMIT 10</div>
        </div>
      </div>
      <div className="bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">Graph Search</h2>
        <div className="flex gap-3">
          <input type="text" placeholder="Search entities, relationships..." className="flex-1 px-4 py-2 border rounded-lg text-sm" />
          <select className="px-3 py-2 border rounded-lg text-sm"><option>HugeGraph</option><option>FalkorDB</option></select>
          <button className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm">Search</button>
        </div>
      </div>
    </div>
  );
}

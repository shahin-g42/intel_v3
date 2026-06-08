"use client";
import React from "react";
export default function SimulationsPage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Simulations</h1>
      <p className="text-gray-500 text-sm mb-8">OASIS social simulation + MiroFish prediction markets</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">OASIS Simulation</h2>
          <p className="text-xs text-gray-500 mb-4">LLM-powered agent social simulation on Twitter + Reddit</p>
          <div className="space-y-2 text-sm">
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>Platform</span><span>Twitter + Reddit dual</span></div>
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>Agent Source</span><span>HugeGraph entities</span></div>
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>Semaphore</span><span>128 concurrent</span></div>
            <div className="p-2 bg-gray-50 rounded flex justify-between"><span>Actions</span><span>19 (6 Twitter + 13 Reddit)</span></div>
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Agent Interview</h2>
          <p className="text-xs text-gray-500 mb-4">Query simulation agents about beliefs and decisions</p>
          <div className="p-4 bg-amber-50 rounded-lg text-sm">
            <p className="text-amber-800 font-medium mb-1">Interview Agent</p>
            <p className="text-amber-600 text-xs">Ask simulated agents about their reasoning, decisions, and beliefs. Results feed back into the knowledge graph as ProjectionEvents.</p>
          </div>
        </div>
      </div>
    </div>
  );
}

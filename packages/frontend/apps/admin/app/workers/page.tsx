"use client";
import React from "react";
const POOLS = [
  { name: "worker-pipeline", queues: ["tm-priority","es-research","ke-debate","vs-vector","gb-graph","vf-verify","po-coordinate"], replicas: 2, color: "blue" },
  { name: "worker-intelligence", queues: ["gi-global","ni-io","ee-compute","fe-scenario"], replicas: 2, color: "green" },
  { name: "worker-interface", queues: ["jarvis-priority","jarvis-research","rr-plan","rr-generate"], replicas: 3, color: "purple" },
  { name: "worker-evolution", queues: ["ev-evaluate","ev-evolve","rb-extract","rb-consolidate"], replicas: 1, color: "orange" },
  { name: "worker-governance", queues: ["gv-audit","gv-approval","gv-decision"], replicas: 1, color: "red" },
  { name: "worker-simulation", queues: ["se-simulation","se-judge","si-prediction-market"], replicas: 1, color: "teal" },
];
export default function WorkersPage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Worker Pools</h1>
      <p className="text-gray-500 text-sm mb-8">6 Celery worker pools (86% reduction vs 42 individual workers)</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {POOLS.map((pool) => (
          <div key={pool.name} className="bg-white rounded-lg border p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-sm">{pool.name}</h3>
              <span className="text-xs px-2 py-0.5 bg-green-100 text-green-700 rounded-full">{pool.replicas} replicas</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {pool.queues.map((q) => (
                <span key={q} className="text-xs px-2 py-1 bg-gray-100 rounded text-gray-700">{q}</span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

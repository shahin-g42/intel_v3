"use client";
import React from "react";
export default function EvolutionPage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Evolution Engine</h1>
      <p className="text-gray-500 text-sm mb-8">Gap detection, signal tracking, hypothesis generation, narrative synthesis</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Autonomous Research Loop</h2>
          <p className="text-xs text-gray-500 mb-4">CORAL-inspired multi-agent evolution (arXiv:2604.01658)</p>
          <div className="space-y-2">
            {["TopicEvaluationService (17-stage)","ContradictionReviewService","WorkflowService (deep research)","AgenticBrain.tick()"].map((s, i) => (
              <div key={i} className="p-2 bg-gray-50 rounded text-xs flex items-center gap-2">
                <span className="w-5 h-5 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-[10px] font-bold">{i+1}</span>{s}
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">CORAL Enhancements</h2>
          <div className="space-y-2 text-sm">
            {[
              {label:"Long-running co-evolving agents", desc:"Autonomous exploration via shared persistent memory"},
              {label:"Asynchronous execution", desc:"Independent agents, heartbeat-based health"},
              {label:"Isolated workspaces", desc:"DeerFlow sandbox per research agent"},
              {label:"Evaluator separation", desc:"Separate evaluator agents assess quality"},
              {label:"Knowledge reuse", desc:"Shared ReasoningBank across agents"},
            ].map((item, i) => (
              <div key={i} className="p-2 bg-green-50 rounded">
                <p className="text-xs font-medium text-green-800">{item.label}</p>
                <p className="text-[10px] text-green-600">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

"use client";
import React from "react";
export default function IntelligencePage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Global Intelligence</h1>
      <p className="text-gray-500 text-sm mb-8">Cross-topic insights, experience bank, memory distillation</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Cross-Topic Insights</h2>
          <p className="text-xs text-gray-500 mb-4">Patterns and connections discovered across multiple topics</p>
          <div className="text-center py-8 text-gray-400 text-sm">No cross-topic insights yet. Run autonomous research to generate.</div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Proactive Briefings</h2>
          <p className="text-xs text-gray-500 mb-4">Unsolicited intelligence briefings (v2 pattern)</p>
          <div className="text-center py-8 text-gray-400 text-sm">Proactive briefer runs on autonomous research cycle.</div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">News Intelligence</h2>
          <p className="text-xs text-gray-500 mb-4">RSS, Vane, YouTube, social polling with auto-ingest</p>
          <div className="space-y-2 text-sm">
            {["RSS Feeds","Vane Web Search","YouTube Transcripts","Social Polling"].map(s => (
              <div key={s} className="p-2 bg-gray-50 rounded flex justify-between"><span>{s}</span><span className="text-green-600 text-xs">active</span></div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-lg border p-6">
          <h2 className="text-lg font-semibold mb-3">Evolution Engine</h2>
          <p className="text-xs text-gray-500 mb-4">Gap detection, signal tracking, hypothesis, narrative synthesis</p>
          <div className="space-y-2 text-sm">
            {["Gap Detection","Signal Tracking","Hypothesis Generation","Narrative Synthesis"].map(s => (
              <div key={s} className="p-2 bg-gray-50 rounded flex justify-between"><span>{s}</span><span className="text-blue-600 text-xs">monitoring</span></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

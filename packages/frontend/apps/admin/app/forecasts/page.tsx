"use client";
import React from "react";
export default function ForecastsPage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-2">Forecasts</h1>
      <p className="text-gray-500 text-sm mb-8">MiroFish-style prediction with Brier scoring and calibration</p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-white rounded-lg border p-5"><p className="text-xs text-gray-500">Active Forecasts</p><p className="text-2xl font-bold mt-1">0</p></div>
        <div className="bg-white rounded-lg border p-5"><p className="text-xs text-gray-500">Avg Brier Score</p><p className="text-2xl font-bold mt-1">—</p><p className="text-xs text-green-600">Lower is better (0 = perfect)</p></div>
        <div className="bg-white rounded-lg border p-5"><p className="text-xs text-gray-500">Calibration</p><p className="text-2xl font-bold mt-1">—</p></div>
      </div>
      <div className="bg-white rounded-lg border p-6">
        <h2 className="text-lg font-semibold mb-4">5-Stage Prediction Pipeline</h2>
        <div className="flex items-center gap-2">
          {["Graph Building","Simulation Setup","Execution","Report Generation","Deep Interaction"].map((s, i) => (
            <React.Fragment key={s}>
              <div className="flex-1 p-3 bg-blue-50 rounded-lg text-center"><p className="text-xs font-medium text-blue-800">{s}</p></div>
              {i < 4 && <span className="text-gray-300">→</span>}
            </React.Fragment>
          ))}
        </div>
      </div>
    </div>
  );
}

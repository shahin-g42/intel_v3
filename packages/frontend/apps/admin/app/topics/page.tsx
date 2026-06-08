"use client";
import React, { useState, useEffect } from "react";
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export default function TopicsPage() {
  const [topics, setTopics] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    fetch(`${API}/api/v3/topics/`).then(r => r.ok ? r.json() : []).then(d => { setTopics(Array.isArray(d) ? d : d?.topics || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);
  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div><h1 className="text-2xl font-bold">Topics</h1><p className="text-gray-500 text-sm">Manage knowledge topics and maturity</p></div>
      </div>
      {loading ? <p className="text-gray-400">Loading...</p> : topics.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-lg border"><p className="text-gray-400">No topics found. Seed topics via scripts/seed_topics.py</p></div>
      ) : (
        <div className="bg-white rounded-lg border overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50"><tr>{["Name","Domain","Status","Quality","Created"].map(h => <th key={h} className="text-left p-3 font-medium text-gray-600">{h}</th>)}</tr></thead>
            <tbody>{topics.map((t: any, i: number) => (
              <tr key={i} className="border-t hover:bg-gray-50">
                <td className="p-3 font-medium">{t.name || t.topic_id}</td>
                <td className="p-3 text-gray-600">{t.domain || "—"}</td>
                <td className="p-3"><span className={`px-2 py-0.5 rounded-full text-xs ${t.status === "mature" ? "bg-green-100 text-green-700" : t.status === "exploring" ? "bg-blue-100 text-blue-700" : "bg-gray-100 text-gray-600"}`}>{t.status || "new"}</span></td>
                <td className="p-3">{t.quality_score != null ? `${(t.quality_score * 100).toFixed(0)}%` : "—"}</td>
                <td className="p-3 text-gray-500 text-xs">{t.created_at ? new Date(t.created_at).toLocaleDateString() : "—"}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}

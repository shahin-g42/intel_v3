"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

interface SourceRecord {
  url?: string;
  title?: string;
  source_name?: string;
  authority?: string;
  tier?: string;
  content?: string;
}

interface EvidencePack {
  _id?: string;
  pack_id?: string;
  topic_id: string;
  topic_name?: string;
  sources: SourceRecord[];
  quality_score?: number;
  provenance_claims?: string[];
  summary_content?: string;
  assembled_at?: string;
}

// Demo data for when backend has no packs yet
const DEMO_PACKS: EvidencePack[] = [
  {
    pack_id: "ep-001",
    topic_id: "nuclear-fusion",
    topic_name: "Nuclear Fusion Developments",
    sources: [
      { title: "ITER Progress Report 2025", tier: "T1", source_name: "ITER Organization", url: "https://www.iter.org" },
      { title: "NIF Record-Breaking Fusion Shot", tier: "T1", source_name: "Lawrence Livermore", url: "https://www.llnl.gov" },
      { title: "Commonwealth Fusion SPARC Update", tier: "T3", source_name: "IEEE Spectrum", url: "https://spectrum.ieee.org" },
    ],
    quality_score: 0.87,
    provenance_claims: ["All sources verified institutional", "Cross-referenced with IAEA database"],
    summary_content: "Nuclear fusion saw major milestones in 2025, with ITER reaching first plasma preparations and NIF achieving net energy gain repeatability.",
    assembled_at: "2025-06-07T12:00:00Z",
  },
  {
    pack_id: "ep-002",
    topic_id: "geopolitics-south-china-sea",
    topic_name: "South China Sea Geopolitics",
    sources: [
      { title: "CSIS Maritime Transparency Index", tier: "T1", source_name: "CSIS", url: "https://www.csis.org" },
      { title: "IISS Military Balance Assessment", tier: "T1", source_name: "IISS" },
      { title: "Reuters Fleet Movement Report", tier: "T2", source_name: "Reuters" },
      { title: "OSINT Satellite Analysis", tier: "T4", source_name: "Planet Labs" },
    ],
    quality_score: 0.74,
    provenance_claims: ["Multi-tier source diversity confirmed", "Institutional sources weighted 70%+"],
    summary_content: "Ongoing tensions in the South China Sea with increased naval movements and new artificial island installations detected via satellite imagery.",
    assembled_at: "2025-06-06T08:30:00Z",
  },
];

export default function EvidencePage() {
  const [packs, setPacks] = useState<EvidencePack[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPack, setSelectedPack] = useState<EvidencePack | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [usingDemo, setUsingDemo] = useState(false);

  useEffect(() => {
    fetchPacks();
  }, []);

  const fetchPacks = async () => {
    try {
      // Try the knowledge endpoint first
      const res = await fetch(`${API_BASE}/knowledge/content?limit=20`);
      if (res.ok) {
        const data = await res.json();
        const items = data?.data || data?.content || data?.evidence_packs || [];
        if (Array.isArray(items) && items.length > 0) {
          setPacks(items);
          return;
        }
      }
      // Fallback to demo data
      setPacks(DEMO_PACKS);
      setUsingDemo(true);
    } catch {
      // Fallback to demo data on network error
      setPacks(DEMO_PACKS);
      setUsingDemo(true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/chat" className="text-blue-600 hover:underline text-sm">&larr; Chat</Link>
            <h1 className="text-xl font-semibold">Evidence Packs</h1>
          </div>
          <div className="flex items-center gap-3">
            {usingDemo && <span className="text-xs px-2 py-1 bg-amber-100 text-amber-700 rounded-full">Demo Data</span>}
            <span className="text-xs text-gray-500">{packs.length} packs</span>
          </div>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-6">
        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-center py-20 text-gray-400">Loading evidence packs...</div>
        ) : packs.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-4xl mb-4">📦</div>
            <h2 className="text-lg font-medium text-gray-700">No Evidence Packs Yet</h2>
            <p className="text-gray-500 mt-2">
              Evidence packs are created when topics go through the knowledge pipeline.
            </p>
            <Link href="/chat" className="inline-block mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700">
              Ask Jarvis to Research a Topic
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Pack list */}
            <div className="space-y-3">
              {packs.map((pack, i) => (
                <button
                  key={pack.pack_id || i}
                  onClick={() => setSelectedPack(pack)}
                  className={`w-full text-left p-4 rounded-lg border transition ${
                    selectedPack === pack ? "border-blue-500 bg-blue-50" : "border-gray-200 bg-white hover:border-gray-300"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h3 className="font-medium text-sm">{pack.topic_name || pack.topic_id}</h3>
                    {pack.quality_score != null && (
                      <span className={`text-xs px-2 py-0.5 rounded-full ${
                        pack.quality_score >= 0.8 ? "bg-green-100 text-green-700" :
                        pack.quality_score >= 0.6 ? "bg-yellow-100 text-yellow-700" :
                        "bg-red-100 text-red-700"
                      }`}>
                        {(pack.quality_score * 100).toFixed(0)}%
                      </span>
                    )}
                  </div>
                  <div className="mt-1 flex items-center gap-3 text-xs text-gray-500">
                    <span>{pack.sources?.length || 0} sources</span>
                    <span>{pack.provenance_claims?.length || 0} claims</span>
                    {pack.assembled_at && <span>{new Date(pack.assembled_at).toLocaleDateString()}</span>}
                  </div>
                </button>
              ))}
            </div>

            {/* Pack detail */}
            {selectedPack ? (
              <div className="bg-white rounded-lg border p-6">
                <h2 className="text-lg font-semibold mb-4">{selectedPack.topic_name || selectedPack.topic_id}</h2>

                {selectedPack.summary_content && (
                  <div className="mb-4">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Summary</h3>
                    <p className="text-sm text-gray-600">{selectedPack.summary_content}</p>
                  </div>
                )}

                <div className="mb-4">
                  <h3 className="text-sm font-medium text-gray-700 mb-2">Sources ({selectedPack.sources?.length || 0})</h3>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {(selectedPack.sources || []).map((src, i) => (
                      <div key={i} className="p-3 bg-gray-50 rounded-lg">
                        <div className="flex items-start gap-2">
                          <span className="text-xs font-bold px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded shrink-0">
                            {src.tier || src.authority || "SRC"}
                          </span>
                          <div className="min-w-0">
                            <p className="text-sm font-medium truncate">{src.title || src.source_name || "Untitled"}</p>
                            {src.url && (
                              <a href={src.url} target="_blank" rel="noopener" className="text-xs text-blue-500 hover:underline truncate block">
                                {src.url}
                              </a>
                            )}
                            {src.content && (
                              <p className="text-xs text-gray-500 mt-1 line-clamp-2">{src.content}</p>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {selectedPack.provenance_claims && selectedPack.provenance_claims.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Provenance Claims</h3>
                    <ul className="space-y-1">
                      {selectedPack.provenance_claims.map((claim, i) => (
                        <li key={i} className="text-xs text-gray-600 flex items-start gap-2">
                          <span className="text-green-500 mt-0.5">&#10003;</span>
                          {claim}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-white rounded-lg border p-6 flex items-center justify-center text-gray-400">
                Select an evidence pack to view details
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

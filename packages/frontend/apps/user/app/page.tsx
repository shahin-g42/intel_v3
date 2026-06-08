import React from "react";
import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-center">
        <h1 className="text-4xl font-bold mb-4">Intel V3 — Jarvis</h1>
        <p className="text-gray-600 mb-8">Super Intelligence Platform</p>
        <Link href="/chat" className="btn btn-primary px-6 py-3 bg-blue-600 text-white rounded-lg">
          Start Chat with Jarvis
        </Link>
      </div>
    </div>
  );
}

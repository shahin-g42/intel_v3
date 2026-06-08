import React from "react";
import Link from "next/link";

export const metadata = {
  title: "Intel V3 — Admin",
  description: "Intel V3 Super Intelligence — Admin Dashboard",
};

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: "📊" },
  { href: "/topics", label: "Topics", icon: "📚" },
  { href: "/pipeline", label: "Pipeline", icon: "🔄" },
  { href: "/workers", label: "Workers", icon: "⚙️" },
  { href: "/graph", label: "Graph Explorer", icon: "🕸️" },
  { href: "/governance", label: "Governance", icon: "🛡️" },
  { href: "/forecasts", label: "Forecasts", icon: "📈" },
  { href: "/domain-packs", label: "Domain Packs", icon: "📦" },
  { href: "/simulations", label: "Simulations", icon: "🧪" },
  { href: "/intelligence", label: "Intelligence", icon: "🧠" },
  { href: "/evolution", label: "Evolution", icon: "🔬" },
  { href: "/self-evolution", label: "Self-Evolution", icon: "♻️" },
  { href: "/settings", label: "Settings", icon: "⚡" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex h-screen">
          {/* Sidebar */}
          <aside className="w-56 bg-gray-900 text-white flex flex-col shrink-0">
            <div className="p-4 border-b border-gray-800">
              <h1 className="text-lg font-bold">Intel V3</h1>
              <p className="text-xs text-gray-400">Admin Dashboard</p>
            </div>
            <nav className="flex-1 overflow-y-auto py-2">
              {NAV_ITEMS.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="flex items-center gap-3 px-4 py-2.5 text-sm text-gray-300 hover:bg-gray-800 hover:text-white transition"
                >
                  <span className="text-base">{item.icon}</span>
                  {item.label}
                </Link>
              ))}
            </nav>
            <div className="p-4 border-t border-gray-800">
              <a href="http://localhost:3401/chat" target="_blank" className="text-xs text-blue-400 hover:underline">
                Open Jarvis Chat →
              </a>
            </div>
          </aside>
          {/* Main content */}
          <main className="flex-1 overflow-y-auto bg-gray-50">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}

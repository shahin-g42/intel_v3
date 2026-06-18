import React from "react";
import "./globals.css";

export const metadata = {
  title: "Intel V3 — Jarvis",
  description: "Intel V3 Super Intelligence — Jarvis AI Assistant",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

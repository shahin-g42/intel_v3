import React from "react";

/* ── Badge ── */
export interface BadgeProps {
  label: string;
  variant?: "success" | "warning" | "danger" | "info" | "neutral" | "purple";
}

const variantClasses: Record<string, string> = {
  success: "bg-green-100 text-green-800",
  warning: "bg-yellow-100 text-yellow-800",
  danger: "bg-red-100 text-red-800",
  info: "bg-blue-100 text-blue-800",
  neutral: "bg-gray-100 text-gray-700",
  purple: "bg-purple-100 text-purple-800",
};

export function Badge({ label, variant = "neutral" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${variantClasses[variant] ?? variantClasses.neutral}`}
    >
      {label}
    </span>
  );
}

import React from "react";

interface TableProps {
  columns: string[];
  data: Record<string, any>[];
  className?: string;
}

export function Table({ columns, data, className }: TableProps) {
  return (
    <table className={`table ${className || ""}`}>
      <thead>
        <tr>{columns.map(col => <th key={col}>{col}</th>)}</tr>
      </thead>
      <tbody>
        {data.map((row, i) => (
          <tr key={i}>{columns.map(col => <td key={col}>{String(row[col] ?? "")}</td>)}</tr>
        ))}
      </tbody>
    </table>
  );
}

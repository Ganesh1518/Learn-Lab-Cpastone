import type { ReactNode } from "react";

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 py-16 text-center text-slate-500">
      <h2 className="mb-1 text-base font-semibold text-slate-700">{title}</h2>
      {children}
    </div>
  );
}

import type { HTMLAttributes, ReactNode } from "react";

export function Card({ className = "", ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={`rounded-2xl border border-slate-200/90 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.04)] ${className}`}
      {...props}
    />
  );
}

export function CardHeader({
  title,
  description,
  action,
  divider = false,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  divider?: boolean;
}) {
  return (
    <div className={`flex items-start justify-between gap-4 px-6 py-5 ${divider ? "border-b border-slate-100" : ""}`}>
      <div>
        <h2 className="font-heading text-base font-bold text-slate-900">{title}</h2>
        {description && <p className="mt-1 text-xs text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  );
}

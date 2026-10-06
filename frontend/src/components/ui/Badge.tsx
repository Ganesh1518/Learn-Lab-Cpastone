import type { HTMLAttributes } from "react";

type Tone = "slate" | "green" | "amber" | "blue" | "red";

const toneClasses: Record<Tone, string> = {
  slate: "bg-slate-200 text-slate-700",
  green: "bg-green-100 text-green-700",
  amber: "bg-amber-100 text-amber-800",
  blue: "bg-blue-100 text-blue-700",
  red: "bg-red-100 text-red-700",
};

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
}

export function Badge({ tone = "slate", className = "", ...props }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${toneClasses[tone]} ${className}`}
      {...props}
    />
  );
}

const courseStateTone: Record<string, Tone> = {
  DRAFT: "slate",
  PUBLISHED: "green",
  UNPUBLISHED: "amber",
  ARCHIVED: "slate",
};

export function CourseStateBadge({ state }: { state: string }) {
  return <Badge tone={courseStateTone[state] ?? "slate"}>{state}</Badge>;
}

const bandTone: Record<string, Tone> = {
  "0-25": "red",
  "25-50": "amber",
  "50-75": "blue",
  "75-100": "green",
};

export function ProgressBandBadge({ band }: { band: string }) {
  return <Badge tone={bandTone[band] ?? "slate"}>{band}</Badge>;
}

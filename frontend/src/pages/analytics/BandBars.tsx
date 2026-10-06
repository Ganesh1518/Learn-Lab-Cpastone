const BAND_ORDER = ["0-25", "25-50", "50-75", "75-100"];
const BAND_COLOR: Record<string, string> = {
  "0-25": "bg-red-500",
  "25-50": "bg-amber-500",
  "50-75": "bg-blue-500",
  "75-100": "bg-green-500",
};

export function BandBars({ counts }: { counts: Record<string, number> }) {
  const total = Object.values(counts).reduce((sum, n) => sum + n, 0) || 1;
  return (
    <div className="flex flex-col gap-2.5">
      {BAND_ORDER.map((band) => {
        const count = counts[band] ?? 0;
        return (
          <div key={band} className="grid grid-cols-[110px_1fr_40px] items-center gap-2.5 text-sm">
            <span>{band}%</span>
            <div className="h-4 overflow-hidden rounded-md border border-slate-200 bg-slate-50">
              <div className={`h-full ${BAND_COLOR[band]}`} style={{ width: `${(count / total) * 100}%` }} />
            </div>
            <span>{count}</span>
          </div>
        );
      })}
    </div>
  );
}

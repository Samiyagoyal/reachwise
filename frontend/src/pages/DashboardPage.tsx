import { useEffect, useState } from "react";
import { api, Dashboard } from "../api";

export function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setErr(e.message));
  }, []);

  if (err) return <p className="text-red-600">{err}</p>;
  if (!data) return <p className="text-gray-500">Loading…</p>;

  const maxSeg = Math.max(...data.segments.map((s) => s.count), 1);

  return (
    <div className="rounded-2xl border border-border bg-card p-6 shadow-sm">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Metric
          label="Total contacts"
          value={data.total_contacts}
          sub={data.contacts_added_this_week ? `+${data.contacts_added_this_week} this week` : undefined}
          subClass="text-emerald-600"
        />
        <Metric
          label="Outreach drafted"
          value={data.drafts_ready}
          sub="ready to send"
          subClass="text-emerald-600"
        />
        <Metric
          label="Replies received"
          value={data.replies_received}
          sub={data.replies_this_week ? `+${data.replies_this_week} this week` : undefined}
          subClass="text-emerald-600"
        />
        <Metric
          label="Follow-ups due"
          value={data.follow_ups_due}
          sub={data.follow_ups_due ? "overdue" : undefined}
          subClass="text-amber-700"
        />
      </div>
      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.segments.map((s) => (
          <div key={s.key} className="rounded-xl border border-border p-4">
            <div className="flex justify-between text-sm font-medium">
              <span>{s.label}</span>
              <span className="text-gray-500">{s.count}</span>
            </div>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-gray-100">
              <div
                className="h-full rounded-full transition-all"
                style={{
                  width: `${(s.count / maxSeg) * 100}%`,
                  backgroundColor: s.color,
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Metric({
  label,
  value,
  sub,
  subClass,
}: {
  label: string;
  value: number;
  sub?: string;
  subClass?: string;
}) {
  return (
    <div className="rounded-xl border border-border p-4">
      <p className="text-xs text-gray-500">{label}</p>
      <p className="mt-1 text-3xl font-bold">{value}</p>
      {sub && <p className={`mt-1 text-xs ${subClass}`}>{sub}</p>}
    </div>
  );
}

import { useEffect, useRef, useState } from "react";
import { Upload, FileSpreadsheet } from "lucide-react";
import { api } from "../api";

export function ImportPage() {
  const [enrich, setEnrich] = useState(true);
  const [maxEnrich, setMaxEnrich] = useState(100);
  const [pushNotion, setPushNotion] = useState(false);
  const [connections, setConnections] = useState<File | null>(null);
  const [invitations, setInvitations] = useState<File | null>(null);
  const [job, setJob] = useState<{ status: string; error?: string }>({ status: "idle" });
  const [drag, setDrag] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    api.importStatus().then(setJob);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  function startPoll() {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      const s = await api.importStatus();
      setJob(s);
      if (s.status === "completed" || s.status === "failed") {
        if (pollRef.current) clearInterval(pollRef.current);
      }
    }, 2000);
  }

  async function runImport() {
    if (!connections) return;
    const form = new FormData();
    form.append("connections", connections);
    if (invitations) form.append("invitations", invitations);
    form.append("enrich", String(enrich));
    form.append("max_enrich", String(maxEnrich));
    form.append("push_notion", String(pushNotion));
    setJob({ status: "pending" });
    await api.importCsv(form);
    startPoll();
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDrag(false);
    const files = e.dataTransfer.files;
    for (const f of files) {
      if (f.name.toLowerCase().includes("connection")) setConnections(f);
      if (f.name.toLowerCase().includes("invitation")) setInvitations(f);
    }
  }

  const running = job.status === "running" || job.status === "pending";

  return (
    <div className="rounded-2xl border border-border bg-card shadow-sm">
      <div className="border-b border-border bg-[#F5F0E8] px-5 py-4">
        <h1 className="flex items-center gap-2 font-semibold">
          <Upload size={18} /> Import contacts
        </h1>
      </div>
      <div className="p-6">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={onDrop}
          className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-12 transition ${
            drag ? "border-blue-400 bg-blue-50/30" : "border-gray-300"
          }`}
        >
          <FileSpreadsheet className="text-gray-400" size={40} />
          <p className="mt-3 font-semibold">Drop your LinkedIn CSV here</p>
          <p className="text-sm text-gray-500">
            Connections.csv or Invitations.csv · max 10 MB
          </p>
          <input
            type="file"
            accept=".csv"
            multiple
            className="mt-4 text-sm"
            onChange={(e) => {
              const files = e.target.files;
              if (!files) return;
              for (const f of files) {
                if (f.name.toLowerCase().includes("connection")) setConnections(f);
                if (f.name.toLowerCase().includes("invitation")) setInvitations(f);
              }
            }}
          />
          {(connections || invitations) && (
            <p className="mt-2 text-xs text-gray-600">
              {connections?.name}
              {invitations ? ` + ${invitations.name}` : ""}
            </p>
          )}
        </div>
        <div className="mt-6 flex flex-wrap items-center gap-6">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={enrich}
              onChange={(e) => setEnrich(e.target.checked)}
            />
            Enrich profiles (visits public pages — slower)
          </label>
          <label className="flex items-center gap-2 text-sm">
            Max to enrich
            <input
              type="number"
              value={maxEnrich}
              onChange={(e) => setMaxEnrich(Number(e.target.value))}
              className="w-20 rounded-lg border border-border px-2 py-1"
            />
          </label>
        </div>
        <div className="mt-6 flex gap-3">
          <button
            onClick={runImport}
            disabled={!connections || running}
            className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-border py-3 font-medium hover:bg-gray-50 disabled:opacity-50"
          >
            <Upload size={16} />
            {running ? "Importing…" : "Run import & segment"}
          </button>
          <label className="flex items-center gap-2 rounded-xl border border-border px-4 py-3 text-sm">
            <input
              type="checkbox"
              checked={pushNotion}
              onChange={(e) => setPushNotion(e.target.checked)}
            />
            Auto-push to Notion
          </label>
        </div>
        {job.status === "completed" && (
          <p className="mt-4 text-sm text-emerald-700">Import completed.</p>
        )}
        {job.status === "failed" && (
          <p className="mt-4 text-sm text-red-600">{job.error || "Import failed"}</p>
        )}
      </div>
    </div>
  );
}

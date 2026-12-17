import { useEffect, useState } from "react";
import { Sparkles, Plus, StickyNote, Trash2, X } from "lucide-react";
import { api, Contact, segmentPillClass } from "../api";
import { Avatar } from "../components/Avatar";
import { StatusDot } from "../components/StatusDot";
import { ContactDetail } from "../components/ContactDetail";
import { useToast } from "../components/Toasts";

export function QueuePage() {
  const toast = useToast();
  const [items, setItems] = useState<Contact[]>([]);
  const [inQueue, setInQueue] = useState(0);
  const [detail, setDetail] = useState<Contact | null>(null);
  const [buildPrompt, setBuildPrompt] = useState("");
  const [building, setBuilding] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [showAdd, setShowAdd] = useState(false);
  const [noteContact, setNoteContact] = useState<Contact | null>(null);

  function load() {
    api.queue().then((q) => setItems(q.items ?? []));
    api.queueSummary().then((s) => setInQueue(s.in_queue));
  }

  useEffect(() => {
    load();
  }, []);

  async function handleBuild() {
    const prompt = buildPrompt.trim();
    if (!prompt) {
      toast.push("Enter a prompt describing who to add", "info");
      return;
    }
    setBuilding(true);
    try {
      const r = await api.queueBuild(prompt);
      load();
      if (r.added === 0) {
        toast.push("No matching contacts found — try a different prompt", "info");
      } else if (r.added <= 5) {
        for (const c of r.contacts) {
          toast.push(`Added to queue: ${c.name}`);
        }
      } else {
        toast.push(`Added ${r.added} contacts to queue`);
      }
    } catch (e) {
      toast.push(e instanceof Error ? e.message : "Build failed", "info");
    } finally {
      setBuilding(false);
    }
  }

  async function handleClear() {
    if (!items.length && inQueue === 0) {
      toast.push("Queue is already empty", "info");
      return;
    }
    if (!window.confirm("Remove all contacts from the outreach queue?")) return;
    setClearing(true);
    try {
      const r = await api.queueClear();
      setItems([]);
      setInQueue(0);
      toast.push(
        r.cleared
          ? `Cleared ${r.cleared} contact${r.cleared === 1 ? "" : "s"} from queue`
          : "Queue cleared"
      );
      load();
    } catch (e) {
      toast.push(e instanceof Error ? e.message : "Clear failed", "info");
    } finally {
      setClearing(false);
    }
  }

  return (
    <>
      <div className="space-y-4">
        <div className="rounded-2xl border border-border bg-card p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-gray-700">Build queue</h2>
          <p className="mt-1 text-sm text-gray-500">
            Describe who to add in plain language (e.g. &quot;3 Columbia PMs at
            fintech companies&quot;). Does not auto-generate drafts.
          </p>
          <textarea
            value={buildPrompt}
            onChange={(e) => setBuildPrompt(e.target.value)}
            rows={3}
            placeholder="e.g. Add 5 recruiters I haven't contacted yet"
            className="mt-3 w-full rounded-xl border border-border px-4 py-3 text-sm"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              onClick={handleBuild}
              disabled={building}
              className="rounded-xl bg-[#1a1a1a] px-4 py-2 text-sm font-medium text-white hover:bg-black disabled:opacity-50"
            >
              {building ? "Adding…" : "Add from prompt"}
            </button>
            <button
              onClick={() => setShowAdd(true)}
              className="flex items-center gap-1 rounded-xl border border-border px-4 py-2 text-sm font-medium hover:bg-gray-50"
            >
              <Plus size={14} /> Add contact
            </button>
            <button
              onClick={handleClear}
              disabled={clearing}
              className="rounded-xl border border-red-200 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
            >
              {clearing ? "Clearing…" : "Clear queue"}
            </button>
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-card shadow-sm">
          <div className="flex flex-wrap items-center gap-3 border-b border-border p-4">
            <h1 className="font-semibold">Outreach queue</h1>
            <span className="text-sm text-gray-500">
              {inQueue} in queue · only people you add here
            </span>
          </div>
          <p className="border-b border-border px-4 pb-3 text-xs text-gray-500">
            Your full network lives on the{" "}
            <a href="/contacts" className="font-medium text-blue-700 hover:underline">
              Contacts
            </a>{" "}
            tab. This list is your active outreach batch only.
          </p>
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F5F0E8] text-xs text-gray-600">
              <tr>
                <th className="p-3">Name</th>
                <th className="p-3">Role</th>
                <th className="p-3">Segments</th>
                <th className="p-3">Status</th>
                <th className="p-3" />
              </tr>
            </thead>
            <tbody>
              {items.map((c, i) => {
                const initials = c.name
                  .split(" ")
                  .map((p) => p[0])
                  .join("")
                  .slice(0, 2);
                const isDraft = c.status === "draft_ready";
                const isFollowUp = c.status === "follow_up_due";
                let actionLabel = "Generate";
                if (isFollowUp) actionLabel = "Follow-up";
                else if (isDraft) actionLabel = "Review";

                return (
                  <tr
                    key={c.id}
                    className="border-t border-border hover:bg-gray-50/50"
                  >
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        <Avatar initials={initials} seed={i} />
                        <div className="min-w-0">
                          <span className="font-medium">{c.name}</span>
                          {c.queue_note && (
                            <p className="truncate text-xs text-gray-500 max-w-xs">
                              {c.queue_note}
                            </p>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="p-3 text-gray-600">{c.role}</td>
                    <td className="p-3">
                      <div className="flex flex-wrap gap-1">
                        {c.segment_labels?.map((s) => (
                          <span
                            key={s}
                            className={`rounded-full px-2 py-0.5 text-xs ${segmentPillClass(s)}`}
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="p-3">
                      <StatusDot status={c.status} />
                    </td>
                    <td className="p-3">
                      <div className="flex flex-wrap justify-end gap-1">
                        <button
                          onClick={async () => {
                            if (
                              c.status === "not_started" ||
                              c.status === "follow_up_due"
                            ) {
                              await api.generateOutreach(c.id);
                            }
                            load();
                            const fresh = await api.contact(c.id);
                            setDetail(fresh);
                          }}
                          className="flex items-center gap-1 rounded-lg border border-border px-2 py-1 text-xs hover:bg-gray-50"
                        >
                          <Sparkles size={12} />
                          {actionLabel} ↗
                        </button>
                        <button
                          onClick={() => setNoteContact(c)}
                          className="flex items-center gap-1 rounded-lg border border-border px-2 py-1 text-xs hover:bg-gray-50"
                        >
                          <StickyNote size={12} /> Note
                        </button>
                        <button
                          onClick={() => setDetail(c)}
                          className="rounded-lg border border-border px-2 py-1 text-xs hover:bg-gray-50"
                        >
                          View ↗
                        </button>
                        <button
                          onClick={async () => {
                            await api.queueRemove(c.id);
                            load();
                            toast.push(`Removed ${c.name} from queue`);
                          }}
                          className="rounded-lg border border-border px-2 py-1 text-xs text-red-600 hover:bg-red-50"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!items.length && (
            <p className="p-8 text-center text-gray-500">
              Queue is empty. Use a prompt above or add contacts manually.
            </p>
          )}
        </div>
      </div>

      {showAdd && (
        <QueueAddModal
          onClose={() => setShowAdd(false)}
          onAdded={(name) => {
            setShowAdd(false);
            load();
            toast.push(`Added to queue: ${name}`);
          }}
        />
      )}
      {noteContact && (
        <QueueNoteModal
          contact={noteContact}
          onClose={() => setNoteContact(null)}
          onSaved={(updated) => {
            setNoteContact(null);
            setItems((prev) =>
              prev.map((c) => (c.id === updated.id ? updated : c))
            );
            if (detail?.id === updated.id) setDetail(updated);
            toast.push(`Note saved for ${updated.name}`);
          }}
        />
      )}
      {detail && (
        <ContactDetail
          contact={detail}
          onClose={() => setDetail(null)}
          onUpdate={() => {
            load();
            api.contact(detail.id).then(setDetail);
          }}
        />
      )}
    </>
  );
}

function QueueAddModal({
  onClose,
  onAdded,
}: {
  onClose: () => void;
  onAdded: (name: string) => void;
}) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Contact[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => {
      setLoading(true);
      api
        .contacts({ q })
        .then((r) =>
          setResults(r.contacts.filter((c) => !c.in_queue).slice(0, 20))
        )
        .finally(() => setLoading(false));
    }, 300);
    return () => clearTimeout(t);
  }, [q]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
      <div className="w-full max-w-lg rounded-2xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <h2 className="font-semibold">Add to queue</h2>
          <button onClick={onClose} className="rounded-lg p-1 hover:bg-gray-100">
            <X size={18} />
          </button>
        </div>
        <div className="p-5">
          <input
            autoFocus
            placeholder="Search by name, company, role…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            className="w-full rounded-xl border border-border px-4 py-2 text-sm"
          />
          <div className="mt-3 max-h-80 overflow-auto rounded-xl border border-border">
            <table className="w-full text-left text-sm">
              <thead className="sticky top-0 bg-[#F5F0E8] text-xs text-gray-600">
                <tr>
                  <th className="p-3">Name</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Segments</th>
                  <th className="p-3">Status</th>
                  <th className="p-3" />
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr>
                    <td colSpan={5} className="p-4 text-center text-gray-500">
                      Searching…
                    </td>
                  </tr>
                )}
                {!loading &&
                  results.map((c, i) => {
                    const initials = c.name
                      .split(" ")
                      .map((p) => p[0])
                      .join("")
                      .slice(0, 2);
                    return (
                      <tr
                        key={c.id}
                        className="border-t border-border hover:bg-gray-50/50"
                      >
                        <td className="p-3">
                          <div className="flex items-center gap-2">
                            <Avatar initials={initials} seed={i} />
                            <span className="font-medium">{c.name}</span>
                          </div>
                        </td>
                        <td className="p-3 text-gray-600">{c.role}</td>
                        <td className="p-3">
                          <div className="flex flex-wrap gap-1">
                            {c.segment_labels?.map((s) => (
                              <span
                                key={s}
                                className={`rounded-full px-2 py-0.5 text-xs ${segmentPillClass(s)}`}
                              >
                                {s}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="p-3">
                          <StatusDot status={c.status} />
                        </td>
                        <td className="p-3">
                          <button
                            onClick={async () => {
                              await api.queueAdd(c.id);
                              onAdded(c.name);
                            }}
                            className="rounded-lg border border-border px-3 py-1 text-xs hover:bg-gray-50"
                          >
                            Add
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                {!loading && !results.length && q && (
                  <tr>
                    <td colSpan={5} className="p-4 text-center text-gray-500">
                      No contacts found
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function QueueNoteModal({
  contact,
  onClose,
  onSaved,
}: {
  contact: Contact;
  onClose: () => void;
  onSaved: (c: Contact) => void;
}) {
  const [note, setNote] = useState(contact.queue_note || "");
  const [saving, setSaving] = useState(false);

  async function save() {
    setSaving(true);
    try {
      const updated = await api.queueNote(contact.id, note);
      onSaved(updated);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <h2 className="font-semibold">Queue note — {contact.name}</h2>
          <button onClick={onClose} className="rounded-lg p-1 hover:bg-gray-100">
            <X size={18} />
          </button>
        </div>
        <div className="p-5">
          <p className="text-sm text-gray-500">
            Used when you Generate outreach (hook / relevance).
          </p>
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            rows={4}
            className="mt-3 w-full rounded-xl border border-border px-3 py-2 text-sm"
            placeholder="e.g. Ask about their PM transition from consulting…"
          />
          <div className="mt-4 flex justify-end gap-2">
            <button
              onClick={onClose}
              className="rounded-xl border border-border px-4 py-2 text-sm hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              onClick={save}
              disabled={saving}
              className="rounded-xl bg-[#1a1a1a] px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              {saving ? "Saving…" : "Save"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

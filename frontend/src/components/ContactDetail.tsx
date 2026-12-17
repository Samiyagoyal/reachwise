import { useEffect, useState } from "react";
import { X, Sparkles, ExternalLink, Check, Bell } from "lucide-react";
import { api, Contact } from "../api";
import { Avatar } from "./Avatar";
import { StatusDot } from "./StatusDot";
import { segmentPillClass } from "../api";

export function ContactDetail({
  contact: contactProp,
  onClose,
  onUpdate,
}: {
  contact: Contact;
  onClose: () => void;
  onUpdate: () => void;
}) {
  const [contact, setContact] = useState(contactProp);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notionUrl, setNotionUrl] = useState(contactProp.notion_page_url);

  useEffect(() => {
    setContact(contactProp);
    setNotionUrl(contactProp.notion_page_url);
  }, [contactProp]);

  const initials = contact.name
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  async function generate() {
    setLoading(true);
    setError("");
    try {
      const updated = await api.generateOutreach(contact.id);
      setContact(updated);
      setNotionUrl(updated.notion_page_url);
      onUpdate();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  async function regenerate() {
    setLoading(true);
    setError("");
    try {
      const updated = await api.regenerateOutreach(contact.id);
      setContact(updated);
      setNotionUrl(updated.notion_page_url);
      onUpdate();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  async function markSent() {
    setLoading(true);
    setError("");
    try {
      const updated = await api.markSent(contact.id);
      setContact(updated);
      onUpdate();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  async function markFollowUp() {
    setLoading(true);
    setError("");
    try {
      const updated = await api.markFollowUp(contact.id);
      setContact(updated);
      onUpdate();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to mark follow up");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
      <div className="max-h-[90vh] w-full max-w-4xl overflow-auto rounded-2xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border bg-[#F5F0E8] px-6 py-4">
          <div className="flex items-center gap-3">
            <Avatar initials={initials} seed={contact.id.length} />
            <h2 className="text-lg font-semibold">{contact.name}</h2>
          </div>
          <p className="text-sm text-gray-500">{contact.role}</p>
          <button onClick={onClose} className="rounded-lg p-1 hover:bg-gray-200">
            <X size={20} />
          </button>
        </div>
        <div className="grid gap-0 md:grid-cols-2">
          <div className="border-r border-border p-6">
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-gray-700">
              Profile
            </h3>
            <dl className="space-y-3 text-sm">
              <Row label="Company" value={contact.company} />
              <Row label="School" value={formatEdu(contact.education)} />
              <Row label="Location" value={contact.location} />
              <div>
                <dt className="text-gray-500">Segments</dt>
                <dd className="mt-1 flex flex-wrap gap-1">
                  {contact.segment_labels.map((s) => (
                    <span
                      key={s}
                      className={`rounded-full px-2 py-0.5 text-xs ${segmentPillClass(s)}`}
                    >
                      {s}
                    </span>
                  ))}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500">Status</dt>
                <dd className="mt-1">
                  <StatusDot status={contact.status} />
                </dd>
              </div>
            </dl>
            <div className="mt-6 flex gap-2">
              {contact.profile_url && (
                <a
                  href={contact.profile_url}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-xl border border-border px-4 py-2 text-sm hover:bg-gray-50"
                >
                  LinkedIn ↗
                </a>
              )}
            </div>
          </div>
          <div className="p-6">
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-gray-700">
              <Sparkles size={16} /> Suggested outreach
            </h3>
            <div className="rounded-xl bg-[#F5F0E8] p-6 text-sm text-gray-700">
              {notionUrl ? (
                <p>
                  Your draft is a row in the <strong>Outreach Messages</strong> table
                  (under LinkedIn Network). Use the button below to open it in the
                  table view—not a separate page.
                </p>
              ) : (
                <p className="text-gray-500">
                  No draft yet. Generate outreach to add a row in Outreach
                  Messages with your personalized message.
                </p>
              )}
            </div>
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
            <div className="mt-4 flex flex-wrap gap-2">
              {!notionUrl ? (
                <button
                  onClick={generate}
                  disabled={loading}
                  className="flex items-center gap-2 rounded-xl border border-border bg-white px-4 py-2 text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
                >
                  <Sparkles size={14} /> Generate
                </button>
              ) : (
                <>
                  <button
                    onClick={regenerate}
                    disabled={loading}
                    className="flex items-center gap-2 rounded-xl border border-border bg-white px-4 py-2 text-sm hover:bg-gray-50 disabled:opacity-50"
                  >
                    <Sparkles size={14} /> Regenerate
                  </button>
                  <a
                    href={notionUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-2 rounded-xl border border-border bg-white px-4 py-2 text-sm font-medium hover:bg-gray-50"
                  >
                    <ExternalLink size={14} /> Open draft in table
                  </a>
                  <button
                    onClick={markSent}
                    disabled={loading}
                    className="flex items-center gap-2 rounded-xl border border-border bg-white px-4 py-2 text-sm hover:bg-gray-50 disabled:opacity-50"
                  >
                    <Check size={14} /> Mark sent
                  </button>
                  <button
                    onClick={markFollowUp}
                    disabled={loading}
                    className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-sm text-amber-900 hover:bg-amber-100 disabled:opacity-50"
                  >
                    <Bell size={14} /> Follow up
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  if (!value) return null;
  return (
    <div className="border-b border-border pb-2">
      <dt className="text-gray-500">{label}</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  );
}

function formatEdu(edu: string | string[]): string {
  if (Array.isArray(edu)) return edu.join(", ");
  return String(edu || "");
}

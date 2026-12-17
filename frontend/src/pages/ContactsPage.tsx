import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import { api, Contact, segmentPillClass } from "../api";
import { Avatar } from "../components/Avatar";
import { StatusDot } from "../components/StatusDot";
import { ContactDetail } from "../components/ContactDetail";

const FILTERS = [
  { key: "pm_apm", label: "PM / APM" },
  { key: "columbia_alumni", label: "Columbia" },
  { key: "university_recruiter", label: "Recruiter" },
];

export function ContactsPage() {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [segment, setSegment] = useState<string | null>(null);
  const [detail, setDetail] = useState<Contact | null>(null);

  const load = useCallback(() => {
    api
      .contacts({ q: q || undefined, segment: segment || undefined })
      .then((r) => {
        setContacts(r.contacts);
        setTotal(r.total);
      });
  }, [q, segment]);

  useEffect(() => {
    const t = setTimeout(load, 200);
    return () => clearTimeout(t);
  }, [load]);

  return (
    <>
      <div className="rounded-2xl border border-border bg-card shadow-sm">
        <div className="flex flex-wrap items-center gap-3 border-b border-border p-4">
          <h1 className="flex items-center gap-2 font-semibold">
            Contacts
          </h1>
          <span className="text-sm text-gray-500">
            {total} total · full network
          </span>
          <div className="flex flex-1 justify-end gap-2">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 text-gray-400" size={16} />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Filter by name, company…"
                className="rounded-xl border border-border py-2 pl-9 pr-3 text-sm w-64"
              />
            </div>
            {FILTERS.map((f) => (
              <button
                key={f.key}
                onClick={() => setSegment(segment === f.key ? null : f.key)}
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  segment === f.key
                    ? "bg-blue-100 text-blue-800"
                    : "bg-gray-100 text-gray-600"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-[#F5F0E8] text-xs text-gray-600">
            <tr>
              <th className="p-3">Name</th>
              <th className="p-3">Role</th>
              <th className="p-3">Segments</th>
              <th className="p-3">Status</th>
              <th className="p-3">Queue</th>
              <th className="p-3" />
            </tr>
          </thead>
          <tbody>
            {contacts.map((c, i) => {
              const initials = c.name
                .split(" ")
                .map((p) => p[0])
                .join("")
                .slice(0, 2);
              return (
                <tr key={c.id} className="border-t border-border hover:bg-gray-50/50">
                  <td className="p-3">
                    <div className="flex items-center gap-2">
                      <Avatar initials={initials} seed={i} />
                      <span className="font-medium">{c.name}</span>
                    </div>
                  </td>
                  <td className="p-3 text-gray-600">{c.role}</td>
                  <td className="p-3">
                    <div className="flex flex-wrap gap-1">
                      {c.segment_labels.map((s) => (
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
                    {c.in_queue ? (
                      <span className="rounded-full bg-violet-100 px-2 py-0.5 text-xs text-violet-800">
                        In queue
                      </span>
                    ) : (
                      <span className="text-xs text-gray-400">—</span>
                    )}
                  </td>
                  <td className="p-3">
                    <button
                      onClick={() => setDetail(c)}
                      className="rounded-lg border border-border px-3 py-1 text-xs hover:bg-gray-50"
                    >
                      View ↗
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!contacts.length && (
          <p className="p-8 text-center text-gray-500">
            No contacts yet. Import a LinkedIn CSV to get started.
          </p>
        )}
      </div>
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

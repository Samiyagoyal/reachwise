const API = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...(options?.headers || {}),
    },
    credentials: "include",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

export interface Contact {
  id: string;
  name: string;
  role: string;
  job_title: string;
  company: string;
  email: string;
  profile_url: string;
  headline: string;
  about: string;
  education: string | string[];
  location: string;
  segments: string[];
  segment_labels: string[];
  status: string;
  notion_page_id?: string;
  notion_page_url?: string;
  sent_at?: string;
  replied_at?: string;
  in_queue?: boolean;
  queue_note?: string;
  primary_action?: string;
}

export interface Dashboard {
  total_contacts: number;
  contacts_added_this_week: number;
  drafts_ready: number;
  replies_received: number;
  replies_this_week: number;
  follow_ups_due: number;
  in_queue?: number;
  last_synced_at?: string;
  segments: { key: string; label: string; count: number; color: string }[];
}

export const api = {
  dashboard: () => request<Dashboard>("/dashboard"),
  contacts: (params?: { q?: string; segment?: string; status?: string }) => {
    const sp = new URLSearchParams();
    if (params?.q) sp.set("q", params.q);
    if (params?.segment) sp.set("segment", params.segment);
    if (params?.status) sp.set("status", params.status);
    const q = sp.toString();
    return request<{ contacts: Contact[]; total: number }>(
      `/contacts${q ? `?${q}` : ""}`
    );
  },
  contact: (id: string) => request<Contact>(`/contacts/${id}`),
  generateOutreach: (id: string) =>
    request<Contact>(`/contacts/${id}/outreach/generate`, { method: "POST" }),
  regenerateOutreach: (id: string) =>
    request<Contact>(`/contacts/${id}/outreach/regenerate`, { method: "POST" }),
  markSent: (id: string) =>
    request<Contact>(`/contacts/${id}/outreach/mark-sent`, {
      method: "POST",
    }),
  markFollowUp: (id: string) =>
    request<Contact>(`/contacts/${id}/outreach/mark-follow-up`, {
      method: "POST",
    }),
  markReplied: (id: string) =>
    request<Contact>(`/contacts/${id}/outreach/mark-replied`, {
      method: "POST",
    }),
  batchGenerate: (contact_ids: string[]) =>
    request("/contacts/batch/generate-outreach", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contact_ids }),
    }),
  batchPushNotion: (contact_ids: string[]) =>
    request<{ pushed: number }>("/contacts/batch/push-notion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contact_ids }),
    }),
  queue: () => request<{ items: Contact[]; total: number }>("/queue"),
  queueSummary: () => request<{ in_queue: number }>("/queue/summary"),
  queueClear: () =>
    request<{ cleared: number }>("/queue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "clear" }),
    }),
  queueBuild: (prompt: string) =>
    request<{ added: number; contacts: Contact[]; prompt: string }>("/queue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "build", prompt }),
    }),
  queueAdd: (contact_id: string, note?: string) =>
    request<Contact>("/queue/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contact_id, note }),
    }),
  queueRemove: (id: string) =>
    request(`/queue/${id}`, { method: "DELETE" }),
  queueNote: (id: string, note: string) =>
    request<Contact>(`/queue/${id}/note`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note }),
    }),
  importStatus: () =>
    request<{
      status: string;
      processed?: number;
      total?: number;
      error?: string;
    }>("/import/status"),
  importCsv: (form: FormData) =>
    request("/import", { method: "POST", body: form }),
  settings: () => request<{ notion_configured: boolean; follow_up_days: number }>("/settings"),
};

export function statusLabel(status: string): string {
  const map: Record<string, string> = {
    not_started: "Not started",
    draft_ready: "Draft ready",
    sent: "Sent",
    replied: "Replied",
    follow_up_due: "Follow up",
  };
  return map[status] || status;
}

export function statusColor(status: string): string {
  const map: Record<string, string> = {
    not_started: "bg-gray-300",
    draft_ready: "bg-blue-500",
    sent: "bg-emerald-400",
    replied: "bg-emerald-600",
    follow_up_due: "bg-amber-500",
  };
  return map[status] || "bg-gray-300";
}

export function segmentPillClass(seg: string): string {
  const map: Record<string, string> = {
    PM: "bg-blue-100 text-blue-800",
    Columbia: "bg-purple-100 text-purple-800",
    Recruiter: "bg-teal-100 text-teal-800",
    Eng: "bg-orange-100 text-orange-800",
  };
  return map[seg] || "bg-gray-100 text-gray-700";
}

import { NavLink } from "react-router-dom";
import { LayoutDashboard, Users, ListChecks, Upload } from "lucide-react";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/contacts", label: "Contacts", icon: Users },
  { to: "/queue", label: "Outreach queue", icon: ListChecks },
  { to: "/import", label: "Import", icon: Upload },
];

export function AppShell({
  children,
  lastSynced,
}: {
  children: React.ReactNode;
  lastSynced?: string;
}) {
  const syncedText = lastSynced
    ? `Last synced ${formatRelative(lastSynced)}`
    : "Not synced yet";

  return (
    <div className="min-h-screen bg-cream">
      <header className="mx-auto max-w-6xl px-4 pt-6">
        <div className="flex items-center justify-between rounded-2xl border border-border bg-card px-5 py-3 shadow-sm">
          <div className="flex items-center gap-2 font-semibold text-lg">
            <span className="text-xl">✦</span>
            ReachWise
          </div>
          <nav className="flex gap-1">
            {nav.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-gray-600 hover:bg-gray-50"
                  }`
                }
              >
                <Icon size={16} />
                {label}
              </NavLink>
            ))}
          </nav>
          <span className="text-xs text-gray-500">{syncedText}</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
    </div>
  );
}

function formatRelative(iso: string): string {
  const d = new Date(iso);
  const diff = Date.now() - d.getTime();
  const h = Math.floor(diff / 3600000);
  if (h < 1) return "just now";
  if (h < 24) return `${h}h ago`;
  const days = Math.floor(h / 24);
  return `${days}d ago`;
}

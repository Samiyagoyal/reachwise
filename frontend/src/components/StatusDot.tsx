import { statusColor, statusLabel } from "../api";

export function StatusDot({ status }: { status: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-sm text-gray-600">
      <span className={`h-2 w-2 rounded-full ${statusColor(status)}`} />
      {statusLabel(status)}
    </span>
  );
}

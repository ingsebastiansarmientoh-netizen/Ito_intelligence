import type { AuditEntry } from "@/lib/api";
import { Card, EmptyState } from "./ui";
import { OUTCOME, label } from "@/lib/labels";

export function AuditTable({ entries }: { entries: AuditEntry[] }) {
  if (entries.length === 0) return <EmptyState title="Sin eventos registrados" />;
  return (
    <Card className="overflow-x-auto p-0">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-line text-ink-2">
          <tr>
            <th className="px-4 py-2 font-medium">Fecha</th>
            <th className="px-4 py-2 font-medium">Acción</th>
            <th className="px-4 py-2 font-medium">Resultado</th>
            <th className="px-4 py-2 font-medium">Recurso</th>
            <th className="px-4 py-2 font-medium">Actor</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id} className="border-b border-line last:border-0">
              <td className="px-4 py-2 whitespace-nowrap">
                {new Date(e.occurred_at).toLocaleString("es-CL", { timeZone: "America/Santiago" })}
              </td>
              <td className="px-4 py-2 font-mono">{e.action}</td>
              <td className={`px-4 py-2 ${e.outcome === "success" ? "text-success" : "text-danger"}`}>{label(OUTCOME, e.outcome)}</td>
              <td className="px-4 py-2">{e.resource_type ? `${e.resource_type}:${e.resource_id?.slice(0, 8)}` : "—"}</td>
              <td className="px-4 py-2 font-mono text-xs">{e.actor_user_id?.slice(0, 8) ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

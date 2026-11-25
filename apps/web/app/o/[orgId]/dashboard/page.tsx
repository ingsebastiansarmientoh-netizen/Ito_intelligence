"use client";

import { useParams } from "next/navigation";
import { Alert, Card, Loading, StateBadge } from "@/components/ui";
import type { Dashboard } from "@/lib/api";
import { useApi } from "@/lib/use-api";

const STATUS_LABEL: Record<string, string> = {
  planning: "Planificación",
  active: "En ejecución",
  suspended: "Suspendido",
  closing: "En cierre",
  closed: "Cerrado",
};

export default function DashboardPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const [state] = useApi<Dashboard>(`/orgs/${orgId}/dashboard`);
  if (state.status === "loading") return <Loading />;
  if (state.status === "error") return <Alert>{state.message}</Alert>;
  const d = state.data;
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <p className="text-sm text-ink-2">{d.organization_name} · {d.role_name}</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <div className="text-sm text-ink-2">Proyectos visibles</div>
          <div className="mt-1 text-3xl font-semibold" data-testid="projects-total">{d.projects_total}</div>
        </Card>
        {Object.entries(d.projects_by_status).map(([s, n]) => (
          <Card key={s}>
            <div className="text-sm text-ink-2">{STATUS_LABEL[s] ?? s}</div>
            <div className="mt-1 text-3xl font-semibold">{n}</div>
          </Card>
        ))}
      </div>
      <section aria-labelledby="ind">
        <h2 id="ind" className="mb-3 text-lg font-semibold">Indicadores de gestión</h2>
        <p className="mb-3 text-sm text-ink-2">
          Los indicadores sin fuente de datos se muestran con su estado real. No se presentan valores de ejemplo.
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {d.indicators.map((i) => (
            <Card key={i.key}>
              <div className="flex items-start justify-between gap-2">
                <div className="font-medium">{i.label}</div>
                <StateBadge state={i.state} />
              </div>
              <div className="mt-2 text-2xl font-semibold">{i.value ?? "—"}</div>
              {i.note && <div className="mt-1 text-xs text-ink-2">{i.note}</div>}
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}

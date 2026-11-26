"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AuditTable } from "@/components/audit-table";
import { Alert, Button, Card, Field, Loading } from "@/components/ui";
import { api, type AuditEntry, type OrgSummary } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { ORG_STATUS, label } from "@/lib/labels";

export default function PlatformPage() {
  const [orgs, reload] = useApi<OrgSummary[]>("/platform/organizations");
  const [audit, reloadAudit] = useApi<AuditEntry[]>("/platform/audit-logs?limit=50");
  const [error, setError] = useState<string | null>(null);
  const [invite, setInvite] = useState<string | null>(null);

  if (orgs.status === "error" && orgs.code === 403) {
    return (
      <main className="p-6"><Alert>Acceso restringido a administradores de la plataforma.</Alert></main>
    );
  }

  async function onCreate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setError(null);
    try {
      const r = await api<{ admin_invitation_token: string }>("/platform/organizations", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(f.entries())),
      });
      setInvite(`${window.location.origin}/accept-invite#token=${r.admin_invitation_token}`);
      reload();
      reloadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    }
  }

  async function toggle(o: OrgSummary) {
    setError(null);
    try {
      await api(`/platform/organizations/${o.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: o.status === "active" ? "suspended" : "active" }),
      });
      reload();
      reloadAudit();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    }
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-4 md:p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Consola SaaS</h1>
          <p className="text-sm text-ink-2">Métricas agregadas. Esta consola no da acceso al contenido de los clientes.</p>
        </div>
        <Link href="/app" className="text-sm underline">Volver</Link>
      </div>
      <Card>
        <h2 className="mb-3 font-semibold">Nueva organización</h2>
        <form onSubmit={onCreate} className="grid gap-4 md:grid-cols-4" aria-label="Crear organización">
          <Field id="name" name="name" label="Nombre" required />
          <Field id="slug" name="slug" label="Identificador" pattern="[a-z0-9]+(-[a-z0-9]+)*" required />
          <Field id="admin_email" name="admin_email" type="email" label="Correo administrador" required />
          <Field id="admin_full_name" name="admin_full_name" label="Nombre administrador" required />
          <div className="md:col-span-4"><Button type="submit">Crear e invitar</Button></div>
        </form>
        {invite && <div className="mt-4"><Alert kind="info">Invitación del administrador: <code className="break-all">{invite}</code></Alert></div>}
      </Card>
      {error && <Alert>{error}</Alert>}
      {orgs.status === "loading" && <Loading />}
      {orgs.status === "ready" && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-ink-2">
              <tr>
                <th className="px-4 py-2 font-medium">Organización</th>
                <th className="px-4 py-2 font-medium">Estado</th>
                <th className="px-4 py-2 font-medium">Miembros activos</th>
                <th className="px-4 py-2 font-medium">Proyectos</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody>
              {orgs.data.map((o) => (
                <tr key={o.id} className="border-b border-line last:border-0">
                  <td className="px-4 py-2">{o.name} <span className="text-ink-2">({o.slug})</span></td>
                  <td className="px-4 py-2">{label(ORG_STATUS, o.status)}</td>
                  <td className="px-4 py-2">{o.member_count}</td>
                  <td className="px-4 py-2">{o.project_count}</td>
                  <td className="px-4 py-2 text-right">
                    <Button variant="ghost" onClick={() => void toggle(o)}>{o.status === "active" ? "Suspender" : "Reactivar"}</Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      <section>
        <h2 className="mb-3 font-semibold">Eventos de plataforma</h2>
        {audit.status === "ready" && <AuditTable entries={audit.data} />}
      </section>
    </main>
  );
}

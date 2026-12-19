"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Alert, Button, Card, EmptyState, Field, Loading } from "@/components/ui";
import { api, type Project } from "@/lib/api";
import { useSession } from "@/lib/session";
import { useApi } from "@/lib/use-api";
import { PROJECT_STATUS, label } from "@/lib/labels";

export default function ProjectsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { state: session } = useSession();
  const [state, reload] = useApi<Project[]>(`/orgs/${orgId}/projects`);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const canCreate =
    session.status === "ready" &&
    session.me.memberships.find((m) => m.organization_id === orgId)?.permissions.includes("project:create");

  async function onCreate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const opt = (k: string) => (f.get(k) ? String(f.get(k)) : null);
    setError(null);
    try {
      await api(`/orgs/${orgId}/projects`, {
        method: "POST",
        body: JSON.stringify({
          code: f.get("code"),
          name: f.get("name"),
          client_name: opt("client_name"),
          location: opt("location"),
          start_date: opt("start_date"),
          end_date: opt("end_date"),
        }),
      });
      setShowForm(false);
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al crear el proyecto");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Proyectos</h1>
        {canCreate && !showForm && <Button onClick={() => setShowForm(true)}>Nuevo proyecto</Button>}
      </div>
      {showForm && (
        <Card>
          <form onSubmit={onCreate} className="grid gap-4 md:grid-cols-2" aria-label="Crear proyecto">
            <Field id="code" name="code" label="Código" required maxLength={40} />
            <Field id="name" name="name" label="Nombre" required maxLength={200} />
            <Field id="client_name" name="client_name" label="Mandante" maxLength={200} />
            <Field id="location" name="location" label="Ubicación" maxLength={200} />
            <Field id="start_date" name="start_date" type="date" label="Inicio" />
            <Field id="end_date" name="end_date" type="date" label="Término" />
            {error && <div className="md:col-span-2"><Alert>{error}</Alert></div>}
            <div className="flex gap-2 md:col-span-2">
              <Button type="submit">Crear</Button>
              <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>Cancelar</Button>
            </div>
          </form>
        </Card>
      )}
      {state.status === "loading" && <Loading />}
      {state.status === "error" && <Alert>{state.message}</Alert>}
      {state.status === "ready" && state.data.length === 0 && (
        <EmptyState title="Sin proyectos" hint={canCreate ? "Cree el primer proyecto de la organización." : "Aún no tiene proyectos asignados."} />
      )}
      {state.status === "ready" && state.data.length > 0 && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-ink-2">
              <tr>
                <th className="px-4 py-2 font-medium">Código</th>
                <th className="px-4 py-2 font-medium">Nombre</th>
                <th className="px-4 py-2 font-medium">Estado</th>
                <th className="px-4 py-2 font-medium">Inicio</th>
                <th className="px-4 py-2 font-medium">Término</th>
              </tr>
            </thead>
            <tbody>
              {state.data.map((p) => (
                <tr key={p.id} className="border-b border-line last:border-0">
                  <td className="px-4 py-2 font-mono">{p.code}</td>
                  <td className="px-4 py-2">
                    <Link href={`/o/${orgId}/projects/${p.id}`} className="font-medium text-ink underline underline-offset-2">
                      {p.name}
                    </Link>
                  </td>
                  <td className="px-4 py-2">{label(PROJECT_STATUS, p.status)}</td>
                  <td className="px-4 py-2">{p.start_date ?? "—"}</td>
                  <td className="px-4 py-2">{p.end_date ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

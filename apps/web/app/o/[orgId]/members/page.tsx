"use client";

import { useParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Alert, Button, Card, Field, Loading } from "@/components/ui";
import { api, type Member } from "@/lib/api";
import { useSession } from "@/lib/session";
import { useApi } from "@/lib/use-api";
import { MEMBER_STATUS, label } from "@/lib/labels";

const ROLES = [
  ["org_admin", "Administrador de organización"],
  ["manager", "Jefatura / Gerencia"],
  ["ito", "Inspector técnico de obras"],
  ["site_admin", "Administrador de obra / terreno"],
  ["contractor", "Contratista / proveedor"],
  ["auditor", "Auditor (solo lectura)"],
] as const;

export default function MembersPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { state: session } = useSession();
  const [state, reload] = useApi<Member[]>(`/orgs/${orgId}/members`);
  const [error, setError] = useState<string | null>(null);
  const [invite, setInvite] = useState<string | null>(null);
  const canManage =
    session.status === "ready" &&
    session.me.memberships.find((m) => m.organization_id === orgId)?.permissions.includes("member:manage");

  async function onInvite(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setError(null);
    try {
      const r = await api<{ invitation_token: string }>(`/orgs/${orgId}/members`, {
        method: "POST",
        body: JSON.stringify({ email: f.get("email"), full_name: f.get("full_name"), role_key: f.get("role_key") }),
      });
      setInvite(`${window.location.origin}/accept-invite#token=${r.invitation_token}`);
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    }
  }

  async function setStatus(m: Member, status: "active" | "suspended") {
    setError(null);
    try {
      await api(`/orgs/${orgId}/members/${m.membership_id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Usuarios</h1>
      {canManage && (
        <Card>
          <form onSubmit={onInvite} className="grid gap-4 md:grid-cols-4" aria-label="Invitar usuario">
            <Field id="email" name="email" type="email" label="Correo" required />
            <Field id="full_name" name="full_name" label="Nombre" required />
            <label className="block text-sm" htmlFor="role_key">
              <span className="mb-1 block font-medium">Rol</span>
              <select id="role_key" name="role_key" className="w-full rounded-md border border-line bg-surface px-3 py-2">
                {ROLES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
              </select>
            </label>
            <div className="flex items-end"><Button type="submit">Invitar</Button></div>
          </form>
          {invite && (
            <div className="mt-4">
              <Alert kind="info">
                Enlace de invitación (válido 72 h, un solo uso). Mientras no exista envío de correo,
                entréguelo por un canal seguro: <code className="break-all">{invite}</code>
              </Alert>
            </div>
          )}
        </Card>
      )}
      {error && <Alert>{error}</Alert>}
      {state.status === "loading" && <Loading />}
      {state.status === "error" && <Alert>{state.message}</Alert>}
      {state.status === "ready" && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-ink-2">
              <tr>
                <th className="px-4 py-2 font-medium">Nombre</th>
                <th className="px-4 py-2 font-medium">Correo</th>
                <th className="px-4 py-2 font-medium">Rol</th>
                <th className="px-4 py-2 font-medium">Estado</th>
                {canManage && <th className="px-4 py-2" />}
              </tr>
            </thead>
            <tbody>
              {state.data.map((m) => (
                <tr key={m.membership_id} className="border-b border-line last:border-0">
                  <td className="px-4 py-2">{m.full_name}</td>
                  <td className="px-4 py-2">{m.email}</td>
                  <td className="px-4 py-2">{m.role_name}</td>
                  <td className="px-4 py-2">{label(MEMBER_STATUS, m.status)}</td>
                  {canManage && (
                    <td className="px-4 py-2 text-right">
                      {m.status === "active" && <Button variant="ghost" onClick={() => void setStatus(m, "suspended")}>Suspender</Button>}
                      {m.status === "suspended" && <Button variant="ghost" onClick={() => void setStatus(m, "active")}>Reactivar</Button>}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

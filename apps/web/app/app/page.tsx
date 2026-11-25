"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Alert, Card, EmptyState, Loading } from "@/components/ui";
import { SessionProvider, logout, useSession } from "@/lib/session";

function Picker() {
  const { state } = useSession();
  const router = useRouter();
  const single =
    state.status === "ready" && state.me.memberships.length === 1 && !state.me.is_platform_admin
      ? state.me.memberships[0]
      : undefined;

  useEffect(() => {
    if (single) router.replace(`/o/${single.organization_id}/dashboard`);
  }, [single, router]);

  if (state.status === "loading" || single) return <Loading />;
  if (state.status === "error") return <Alert>{state.message}</Alert>;
  const { me } = state;
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Hola, {me.full_name}</h1>
      <p className="text-sm text-ink-2">Seleccione la organización con la que trabajará.</p>
      {me.memberships.length === 0 && !me.is_platform_admin && (
        <EmptyState title="No pertenece a ninguna organización activa" hint="Solicite una invitación a su administrador." />
      )}
      <ul className="space-y-2">
        {me.memberships.map((m) => (
          <li key={m.organization_id}>
            <Link href={`/o/${m.organization_id}/dashboard`}>
              <Card className="hover:border-brand-2">
                <div className="font-medium">{m.organization_name}</div>
                <div className="text-sm text-ink-2">{m.role_name}</div>
              </Card>
            </Link>
          </li>
        ))}
        {me.is_platform_admin && (
          <li>
            <Link href="/platform">
              <Card className="border-brand hover:border-brand-2">
                <div className="font-medium">Consola SaaS</div>
                <div className="text-sm text-ink-2">Administración de la plataforma</div>
              </Card>
            </Link>
          </li>
        )}
      </ul>
      <button className="text-sm text-ink-2 underline" onClick={() => void logout()}>Cerrar sesión</button>
    </div>
  );
}

export default function AppHome() {
  return (
    <SessionProvider>
      <main className="mx-auto max-w-lg p-6">
        <Picker />
      </main>
    </SessionProvider>
  );
}

"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { Alert, Button, Card, Field } from "@/components/ui";
import { api } from "@/lib/api";

export default function AcceptInvitePage() {
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const token = new URLSearchParams(window.location.hash.slice(1)).get("token") ?? form.get("token");
    if (form.get("password") !== form.get("confirm")) {
      setError("Las contraseñas no coinciden");
      return;
    }
    try {
      await api("/auth/accept-invite", {
        method: "POST",
        body: JSON.stringify({ token, password: form.get("password") }),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No fue posible aceptar la invitación");
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <h1 className="mb-4 text-xl font-semibold text-ink">Aceptar invitación</h1>
        {done ? (
          <Alert kind="info">
            Invitación aceptada. <Link className="underline" href="/login">Iniciar sesión</Link>
          </Alert>
        ) : (
          <form onSubmit={onSubmit} className="space-y-4">
            <Field id="token" name="token" label="Código de invitación" autoComplete="off" />
            <Field id="password" name="password" type="password" label="Contraseña (mín. 12)" minLength={12} autoComplete="new-password" required />
            <Field id="confirm" name="confirm" type="password" label="Repetir contraseña" minLength={12} autoComplete="new-password" required />
            {error && <Alert>{error}</Alert>}
            <Button type="submit" className="w-full">Aceptar</Button>
          </form>
        )}
      </Card>
    </main>
  );
}

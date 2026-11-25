"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { Alert, Loading } from "@/components/ui";
import { SessionProvider, logout, useSession } from "@/lib/session";

const NAV = [
  { href: "dashboard", label: "Dashboard", perm: "dashboard:read" },
  { href: "projects", label: "Proyectos", perm: "project:read" },
  { href: "members", label: "Usuarios", perm: "member:read" },
  { href: "audit", label: "Auditoría", perm: "audit:read" },
];

function Shell({ children }: { children: ReactNode }) {
  const { state } = useSession();
  const { orgId } = useParams<{ orgId: string }>();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(true);

  if (state.status === "loading") return <div className="p-6"><Loading /></div>;
  if (state.status === "error") return <div className="p-6"><Alert>{state.message}</Alert></div>;
  const membership = state.me.memberships.find((m) => m.organization_id === orgId);
  if (!membership) {
    return <div className="p-6"><Alert>Organización no encontrada o sin acceso.</Alert></div>;
  }
  const perms = new Set(membership.permissions);

  return (
    <div className="flex min-h-screen">
      <aside
        className={`${open ? "w-60" : "w-16"} shrink-0 bg-brand text-white transition-all`}
        aria-label="Navegación principal"
      >
        <button
          className="w-full px-4 py-4 text-left text-sm font-semibold"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
        >
          {open ? "ITO Intelligence" : "ITO"}
        </button>
        <nav className="flex flex-col gap-1 px-2">
          {NAV.filter((n) => perms.has(n.perm)).map((n) => {
            const active = pathname.endsWith(`/${n.href}`);
            return (
              <Link
                key={n.href}
                href={`/o/${orgId}/${n.href}`}
                className={`rounded-md px-3 py-2 text-sm ${active ? "bg-brand-2" : "hover:bg-white/10"}`}
                aria-current={active ? "page" : undefined}
              >
                {open ? (
                  n.label
                ) : (
                  <>
                    <span aria-hidden="true">{n.label.slice(0, 2)}</span>
                    <span className="sr-only">{n.label}</span>
                  </>
                )}
              </Link>
            );
          })}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center gap-3 border-b border-line bg-surface px-4 py-3">
          <label className="sr-only" htmlFor="org-select">Organización</label>
          <select
            id="org-select"
            className="rounded-md border border-line bg-surface px-2 py-1 text-sm"
            value={orgId}
            onChange={(e) => router.push(`/o/${e.target.value}/dashboard`)}
          >
            {state.me.memberships.map((m) => (
              <option key={m.organization_id} value={m.organization_id}>{m.organization_name}</option>
            ))}
          </select>
          <span className="text-xs text-ink-2">{membership.role_name}</span>
          <div className="ml-auto flex items-center gap-3 text-sm">
            {state.me.is_platform_admin && <Link className="underline" href="/platform">Consola SaaS</Link>}
            <span className="text-ink-2">{state.me.email}</span>
            <button className="underline" onClick={() => void logout()}>Salir</button>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}

export default function OrgLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <Shell>{children}</Shell>
    </SessionProvider>
  );
}

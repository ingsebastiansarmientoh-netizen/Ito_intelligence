"use client";

import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ApiError, type Me } from "./api";

type SessionState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; me: Me };

const SessionContext = createContext<{ state: SessionState; reload: () => void } | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<SessionState>({ status: "loading" });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api<Me>("/auth/me")
      .then((me) => !cancelled && setState({ status: "ready", me }))
      .catch((e: unknown) => {
        if (cancelled) return;
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
        else setState({ status: "error", message: e instanceof Error ? e.message : "Error" });
      });
    return () => {
      cancelled = true;
    };
  }, [router, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return <SessionContext.Provider value={{ state, reload }}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error("useSession fuera de SessionProvider");
  return ctx;
}

export async function logout(): Promise<void> {
  try {
    await api("/auth/logout", { method: "POST" });
  } finally {
    // Recarga completa intencional: descarta todo el estado de cliente de la sesión cerrada.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.href = "/login";
  }
}

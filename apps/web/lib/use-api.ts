"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

export type Load<T> =
  | { status: "loading" }
  | { status: "error"; message: string; code: number }
  | { status: "ready"; data: T };

export function useApi<T>(path: string): [Load<T>, () => void] {
  const [state, setState] = useState<Load<T>>({ status: "loading" });
  const [nonce, setNonce] = useState(0);
  useEffect(() => {
    let cancelled = false;
    api<T>(path)
      .then((data) => !cancelled && setState({ status: "ready", data }))
      .catch((e: unknown) => {
        if (cancelled) return;
        const code = typeof e === "object" && e && "status" in e ? Number(e.status) : 0;
        setState({ status: "error", message: e instanceof Error ? e.message : "Error", code });
      });
    return () => {
      cancelled = true;
    };
  }, [path, nonce]);
  return [state, useCallback(() => setNonce((n) => n + 1), [])];
}

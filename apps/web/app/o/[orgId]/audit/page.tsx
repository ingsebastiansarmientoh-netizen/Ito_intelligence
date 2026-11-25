"use client";

import { useParams } from "next/navigation";
import { AuditTable } from "@/components/audit-table";
import { Alert, Loading } from "@/components/ui";
import type { AuditEntry } from "@/lib/api";
import { useApi } from "@/lib/use-api";

export default function AuditPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const [state] = useApi<AuditEntry[]>(`/orgs/${orgId}/audit-logs?limit=100`);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Auditoría</h1>
      {state.status === "loading" && <Loading />}
      {state.status === "error" && <Alert>{state.message}</Alert>}
      {state.status === "ready" && <AuditTable entries={state.data} />}
    </div>
  );
}

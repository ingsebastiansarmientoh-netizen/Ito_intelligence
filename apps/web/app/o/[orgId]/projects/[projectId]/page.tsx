"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useRef, useState, type ChangeEvent } from "react";
import { Alert, Card, EmptyState, Loading } from "@/components/ui";
import { api, type Project, type ProjectDocument } from "@/lib/api";
import { DOCUMENT_STATUS, PROJECT_STATUS, SCAN_RESULT, label } from "@/lib/labels";
import { useSession } from "@/lib/session";
import { useApi } from "@/lib/use-api";

const ACCEPT = ".pdf,.png,.jpg,.jpeg,.docx,.xlsx,.xlsm,.csv,.txt,.xml";

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toLocaleString("es-CL", { maximumFractionDigits: 1 })} KB`;
  return `${(bytes / 1024 / 1024).toLocaleString("es-CL", { maximumFractionDigits: 1 })} MB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString("es-CL", { timeZone: "America/Santiago" });
}

export default function ProjectDetailPage() {
  const { orgId, projectId } = useParams<{ orgId: string; projectId: string }>();
  const { state: session } = useSession();
  const [project] = useApi<Project>(`/orgs/${orgId}/projects/${projectId}`);
  const perms =
    session.status === "ready"
      ? new Set(session.me.memberships.find((m) => m.organization_id === orgId)?.permissions ?? [])
      : new Set<string>();
  const canRead = perms.has("document:read");
  const canUpload = perms.has("document:upload");

  return (
    <div className="space-y-4">
      <Link href={`/o/${orgId}/projects`} className="text-sm text-ink-2 underline underline-offset-2">
        ← Proyectos
      </Link>
      {project.status === "loading" && <Loading />}
      {project.status === "error" && <Alert>{project.message}</Alert>}
      {project.status === "ready" && (
        <>
          <div>
            <h1 className="text-2xl font-semibold">{project.data.name}</h1>
            <p className="text-sm text-ink-2">
              <span className="font-mono">{project.data.code}</span> · {label(PROJECT_STATUS, project.data.status)}
              {project.data.client_name ? ` · Mandante: ${project.data.client_name}` : ""}
            </p>
          </div>
          {canRead ? (
            <Documents orgId={orgId} projectId={projectId} canUpload={canUpload} />
          ) : (
            <Alert kind="info">Su rol no tiene acceso a los documentos de este proyecto.</Alert>
          )}
        </>
      )}
    </div>
  );
}

function Documents({ orgId, projectId, canUpload }: { orgId: string; projectId: string; canUpload: boolean }) {
  const base = `/orgs/${orgId}/projects/${projectId}/documents`;
  const [docs, reload] = useApi<ProjectDocument[]>(base);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ kind: "error" | "info"; text: string } | null>(null);
  const input = useRef<HTMLInputElement>(null);

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setMessage(null);
    try {
      const doc = await api<ProjectDocument>(`${base}?filename=${encodeURIComponent(file.name)}`, {
        method: "POST",
        body: file,
        headers: { "Content-Type": "application/octet-stream" },
      });
      setMessage({
        kind: "info",
        text:
          doc.status === "available"
            ? `«${doc.original_filename}» cargado.`
            : `«${doc.original_filename}» cargado y en cuarentena hasta su revisión antivirus.`,
      });
      reload();
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof Error ? err.message : "No fue posible cargar el archivo" });
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Documentos</h2>
        {canUpload && (
          <label
            className={`inline-flex cursor-pointer items-center rounded-md bg-brand-2 px-4 py-2 text-sm font-medium text-white hover:brightness-110 ${uploading ? "pointer-events-none opacity-50" : ""}`}
          >
            {uploading ? "Cargando…" : "Cargar documento"}
            <input
              ref={input}
              type="file"
              accept={ACCEPT}
              className="sr-only"
              onChange={onFile}
              disabled={uploading}
              aria-label="Cargar documento"
            />
          </label>
        )}
      </div>
      {canUpload && (
        <p className="text-xs text-ink-2">
          Formatos aceptados: PDF, PNG, JPG, DOCX, XLSX, XLSM sin macros, CSV, TXT y XML. El tipo se verifica por el
          contenido del archivo; un archivo idéntico no se carga dos veces en el mismo proyecto.
        </p>
      )}
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      {docs.status === "loading" && <Loading />}
      {docs.status === "error" && <Alert>{docs.message}</Alert>}
      {docs.status === "ready" && docs.data.length === 0 && (
        <EmptyState title="Sin documentos" hint={canUpload ? "Cargue el primer documento del proyecto." : undefined} />
      )}
      {docs.status === "ready" && docs.data.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-ink-2">
              <tr>
                <th className="px-3 py-2 font-medium">Archivo</th>
                <th className="px-3 py-2 font-medium">Tamaño</th>
                <th className="px-3 py-2 font-medium">Estado</th>
                <th className="px-3 py-2 font-medium">Cargado por</th>
                <th className="px-3 py-2 font-medium">Fecha</th>
                <th className="px-3 py-2 font-medium">SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {docs.data.map((d) => (
                <tr key={d.id} className="border-b border-line last:border-0">
                  <td className="px-3 py-2">
                    {d.status === "available" ? (
                      <a
                        href={`/api/v1${base}/${d.id}/content`}
                        className="font-medium text-ink underline underline-offset-2"
                      >
                        {d.original_filename}
                      </a>
                    ) : (
                      d.original_filename
                    )}
                  </td>
                  <td className="px-3 py-2 whitespace-nowrap">{formatSize(d.size_bytes)}</td>
                  <td className="px-3 py-2">
                    <span className="block">{label(DOCUMENT_STATUS, d.status)}</span>
                    <span className="block text-xs text-ink-2">{label(SCAN_RESULT, d.scan_result)}</span>
                  </td>
                  <td className="px-3 py-2">{d.uploaded_by_name ?? "Sin información"}</td>
                  <td className="px-3 py-2 whitespace-nowrap">{formatDate(d.created_at)}</td>
                  <td className="px-3 py-2 font-mono text-xs" title={d.sha256}>
                    {d.sha256.slice(0, 12)}…
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

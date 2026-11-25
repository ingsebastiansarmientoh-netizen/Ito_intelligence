import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={`rounded-[var(--radius)] border border-line bg-surface p-5 shadow-[var(--shadow-1)] ${className}`}
    >
      {children}
    </div>
  );
}

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost" }) {
  const styles =
    variant === "primary"
      ? "bg-brand-2 text-white hover:brightness-110 disabled:opacity-50"
      : "border border-line text-ink hover:bg-bg";
  return (
    <button
      className={`inline-flex items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition ${styles} ${className}`}
      {...props}
    />
  );
}

export function Field({
  label,
  id,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string; id: string }) {
  return (
    <label htmlFor={id} className="block text-sm">
      <span className="mb-1 block font-medium text-ink">{label}</span>
      <input
        id={id}
        className="w-full rounded-md border border-line bg-surface px-3 py-2 text-ink placeholder:text-ink-2"
        {...props}
      />
    </label>
  );
}

export function Alert({ kind = "error", children }: { kind?: "error" | "info"; children: ReactNode }) {
  const tone =
    kind === "error" ? "border-danger text-danger" : "border-brand-2 text-ink";
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-md border-l-4 bg-surface px-4 py-3 text-sm ${tone}`}>
      {children}
    </div>
  );
}

export function Loading({ label = "Cargando…" }: { label?: string }) {
  return (
    <p role="status" className="animate-pulse text-sm text-ink-2">
      {label}
    </p>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="rounded-[var(--radius)] border border-dashed border-line p-8 text-center">
      <p className="font-medium text-ink">{title}</p>
      {hint && <p className="mt-1 text-sm text-ink-2">{hint}</p>}
    </div>
  );
}

const STATE_LABEL: Record<string, { text: string; tone: string }> = {
  ok: { text: "Actualizado", tone: "text-success" },
  no_data: { text: "Sin información", tone: "text-ink-2" },
  pending_sync: { text: "Pendiente de sincronización", tone: "text-warning" },
  stale_source: { text: "Fuente desactualizada", tone: "text-warning" },
  not_evaluable: { text: "No evaluable", tone: "text-ink-2" },
  requires_setup: { text: "Requiere configuración", tone: "text-warning" },
  not_implemented: { text: "Módulo no disponible aún", tone: "text-ink-2" },
};

export function StateBadge({ state }: { state: string }) {
  const s = STATE_LABEL[state] ?? { text: state, tone: "text-ink-2" };
  return <span className={`text-xs font-medium ${s.tone}`}>{s.text}</span>;
}

// Cliente HTTP mínimo. El backend es la autoridad: el frontend solo refleja permisos para UX.

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  return document.cookie
    .split("; ")
    .find((c) => c.startsWith(`${name}=`))
    ?.slice(name.length + 1);
}

async function ensureCsrf(): Promise<string> {
  let token = readCookie("ito_csrf");
  if (!token) {
    await fetch("/api/v1/auth/csrf", { credentials: "same-origin" });
    token = readCookie("ito_csrf");
  }
  if (!token) throw new ApiError(0, "No fue posible iniciar una sesión segura");
  return token;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (!["GET", "HEAD"].includes(method)) headers.set("X-ITO-CSRF", await ensureCsrf());

  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, { ...init, method, headers, credentials: "same-origin" });
  } catch {
    throw new ApiError(0, "No hay conexión con el servidor");
  }
  if (!res.ok) {
    let detail = `Error ${res.status}`;
    try {
      const body: unknown = await res.json();
      if (body && typeof body === "object" && "detail" in body) {
        const d = (body as { detail: unknown }).detail;
        detail = typeof d === "string" ? d : "Datos inválidos. Revise el formulario.";
      }
    } catch {
      /* respuesta sin cuerpo JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

// ---- Tipos de la API (contrato espejo de los esquemas Pydantic) ----
export type Membership = {
  organization_id: string;
  organization_name: string;
  organization_slug: string;
  role_key: string;
  role_name: string;
  permissions: string[];
};
export type Me = {
  id: string;
  email: string;
  full_name: string;
  is_platform_admin: boolean;
  memberships: Membership[];
};
export type Project = {
  id: string;
  code: string;
  name: string;
  description: string | null;
  client_name: string | null;
  location: string | null;
  status: string;
  start_date: string | null;
  end_date: string | null;
  created_at: string;
};
export type Indicator = {
  key: string;
  label: string;
  state: string;
  value: number | null;
  note: string | null;
};
export type Dashboard = {
  organization_name: string;
  role_name: string;
  projects_total: number;
  projects_by_status: Record<string, number>;
  indicators: Indicator[];
};
export type Member = {
  membership_id: string;
  user_id: string;
  email: string;
  full_name: string;
  role_key: string;
  role_name: string;
  status: string;
};
export type AuditEntry = {
  id: number;
  occurred_at: string;
  actor_user_id: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  outcome: string;
  details: Record<string, unknown>;
};
export type OrgSummary = {
  id: string;
  name: string;
  slug: string;
  status: string;
  created_at: string;
  member_count: number;
  project_count: number;
};
export type ProjectDocument = {
  id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  sha256: string;
  status: string;
  scan_result: string;
  uploaded_by: string | null;
  uploaded_by_name: string | null;
  created_at: string;
};

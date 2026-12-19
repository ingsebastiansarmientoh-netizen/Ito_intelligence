// Etiquetas en español para valores que la API entrega como códigos.
export const PROJECT_STATUS: Record<string, string> = {
  planning: "Planificación",
  active: "En ejecución",
  suspended: "Suspendido",
  closing: "En cierre",
  closed: "Cerrado",
};
export const MEMBER_STATUS: Record<string, string> = {
  invited: "Invitado",
  active: "Activo",
  suspended: "Suspendido",
};
export const ORG_STATUS: Record<string, string> = { active: "Activa", suspended: "Suspendida" };
export const OUTCOME: Record<string, string> = {
  success: "Exitoso",
  denied: "Denegado",
  failure: "Fallido",
};
export const label = (map: Record<string, string>, v: string) => map[v] ?? v;
export const DOCUMENT_STATUS: Record<string, string> = {
  quarantined: "En cuarentena",
  available: "Disponible",
  rejected: "Rechazado",
};
export const SCAN_RESULT: Record<string, string> = {
  pending: "Escaneo pendiente",
  not_scanned: "Sin escaneo antivirus",
  clean: "Escaneado sin amenazas",
  infected: "Amenaza detectada",
};

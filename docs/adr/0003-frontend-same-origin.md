# ADR-0003 Frontend Next.js en el mismo origen que la API
**Contexto.** Sesión por cookie HttpOnly; evitar CORS y exponer URL interna.
**Decisión.** Next.js (App Router, TS estricto, Tailwind 4) con rewrites `/api/*` → API. Componentes cliente consumen la API; el backend es la única autoridad de autorización.
**Consecuencias.** El servidor Next actúa como proxy (latencia mínima añadida). En producción, alternativamente el WAF/CDN enruta `/api` directo a la API manteniendo el mismo origen. shadcn/ui y TanStack se incorporarán cuando se necesiten (Fase 3).

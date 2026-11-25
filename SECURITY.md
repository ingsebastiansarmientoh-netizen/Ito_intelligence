# Política de seguridad

Proyecto en etapa de prototipo: **no se debe cargar información real de clientes** hasta
completar los ítems P0 de seguridad del backlog (OIDC+MFA, rate limiting, despliegue con
secretos administrados y backups probados).

## Reportar vulnerabilidades
No abrir issues públicos. Contactar al responsable del repositorio por un canal privado
(GitHub Security Advisories del repositorio). Incluir pasos de reproducción e impacto.

## Controles vigentes
Ver [docs/security/THREAT_MODEL.md](docs/security/THREAT_MODEL.md). No se declaran
certificaciones (ISO 27001, SOC 2, etc.): no existen.

## Reglas
Sin secretos en Git (CI ejecuta gitleaks). `.env` está ignorado; usar `.env.example`.
Las vulnerabilidades de aislamiento entre organizaciones son bloqueantes.

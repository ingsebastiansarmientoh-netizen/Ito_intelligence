# ADR-0005 Proveedor cloud: Azure (provisional)
**Contexto.** Clientes objetivo en Chile con Microsoft 365; residencia de datos potencialmente relevante.
**Decisión propuesta.** Azure Chile Central: Container Apps (web, api, workers), PostgreSQL Flexible Server (HA zonal + PITR), Blob Storage, Key Vault, Front Door + WAF, Application Insights, Entra External ID. Terraform.
**Condiciones antes de aceptar.** Verificar disponibilidad de cada servicio en Chile Central; costo con calculadora oficial para escenarios de ARCHITECTURE §8; comparar con AWS Chile cuando esté en GA. No se despliega nada sin autorización explícita (genera costos).

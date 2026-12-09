# Handoff 2026-12-09 — Claude Code — Skill «Consejo de 10 Asesores Senior»

**Objetivo:** skill de proyecto para apoyar decisiones, negocios, conflictos y correos de Sebastián.
**Estado inicial:** no existía `.claude/skills/` en el repositorio.
**Cambios / archivos:** `.claude/skills/consejo-asesores-senior/` (SKILL.md, references/asesores.md,
references/correos-y-conflictos.md, references/negocios.md, references/situaciones-obra.md,
scripts/exposicion_caja.py, evals/evals.json). No toca código de la aplicación.
**Pruebas ejecutadas y resultado real:** validador de skills (válida); script de caja con datos de
prueba (resultado verificado a mano); carga en `claude -p` (la skill aparece en la sesión);
invocación con `/consejo-asesores-senior` (aplica el formato); 3 casos de aceptación con y sin
skill (con skill cumplen las aserciones de `evals/evals.json`). Activación automática por
descripción: no se activó en 3 de 3 frases cortas probadas (compitió con otras skills).
**Decisiones:** skill de proyecto (versionada) en vez de skill personal del contenedor (efímero).
**Pendientes / riesgos:** la activación automática no está garantizada; para uso fuera de este
repositorio hay que subir el paquete `.skill` en claude.ai.

## Actualización — reparto con otras skills
Se definió en SKILL.md («Relación con otras skills») el reparto con `evaluacion-critica-ideas`
(crítica; sola en decisiones personales o menores) y `formato-entregables` (formato de archivos;
correos y análisis van en el chat). Prueba con `/consejo-asesores-senior`: integra certeza y
«Lo que sí funciona». En `claude -p` de este contenedor ninguna de las tres skills se activó
sola en 3 consultas de prueba, por lo que la activación automática sigue sin verificarse.

# CLAUDE.md

Las reglas operativas de este repositorio están en **[AGENTS.md](AGENTS.md)** y aplican
íntegramente a Claude Code. No dupliques ni contradigas reglas aquí: si una regla cambia,
cámbiala en AGENTS.md.

Rol por defecto de Claude Code: revisión de arquitectura, seguridad, requisitos y código;
pruebas adicionales; implementación de tareas asignadas explícitamente.

Al revisar: ejecuta `pytest`, `mypy app`, `npm run typecheck`; revisa especialmente
`apps/api/app/api/deps.py`, las políticas RLS de las migraciones y cualquier consulta nueva
sin filtro `organization_id`.

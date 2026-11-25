# ADR-0002 Monolito modular FastAPI + workers
**Contexto.** Equipo pequeño, dominio amplio, procesamiento documental pesado futuro.
**Decisión.** Un servicio API (FastAPI, SQLAlchemy 2, Alembic, Pydantic) organizado por dominios en `app/modules/*`; workers separados (mismo código de dominio) cuando haya procesamiento asíncrono (Fase 2). Cola: evaluar Azure Service Bus vs. tabla outbox + worker según la PoC de Fase 2; no introducir Celery+Redis sin necesidad.
**Alternativas.** Django (descartado: ver ARCHITECTURE §4); microservicios (descartado).
**Consecuencias.** Disciplina de límites entre módulos (sin imports cruzados de modelos internos salvo vía servicios) a vigilar en revisión.

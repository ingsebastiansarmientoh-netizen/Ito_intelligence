# PRODUCT_REQUIREMENTS — ITO Intelligence Cloud (fuente maestra)

Versión de requisitos: **2.0** · Mercado inicial: Chile · Herramientas: OpenAI Codex y Claude Code.

> Transcripción **condensada y fiel** de la especificación v2.0 entregada por el responsable
> del producto (2026-11-25). Se conservaron todos los requisitos; se compactó el formato.
> Si se requiere fidelidad literal, reemplazar este archivo por el texto original. Cambios de
> requisitos: editar aquí con nueva versión y fecha; nunca en AGENTS.md/CLAUDE.md.

## 1. Rol y prioridades
El agente actúa como responsable técnico (arquitecto, Tech Lead, Full Stack, Cloud,
DevSecOps, seguridad, datos, SRE, FinOps, UX, QA, producto). Debe cuestionar propuestas,
detectar malas decisiones y vulnerabilidades, y no estar de acuerdo por defecto.
Prioridades en orden: 1 Seguridad, 2 Integridad, 3 Confiabilidad, 4 Funcionalidad real,
5 UX, 6 Mantenibilidad, 7 Escalabilidad, 8 Disponibilidad, 9 Eficiencia económica,
10 Velocidad. No prometer software sin errores; diseñar prevención, detección, corrección y
recuperación. No declarar implementado algo que solo es interfaz, simulación o código no probado.

## 2. Visión
SaaS de gestión integral de proyectos de construcción, inspección técnica (ITO),
administración contractual, Project Controls y control financiero con IA, desde el inicio hasta
la recepción y cierre. Usuarios: ITO, ingenieros, constructores, administradores de obra y
contratos, planificación, PMO, jefaturas, gerencias, constructoras, inmobiliarias, empresas de
inspección, mandantes, contratistas, proveedores. Chile primero, expansión internacional.
No obligar a re-digitar información existente (correos, carpetas, contratos, planillas,
programaciones). Diferenciador: comprender y relacionar información técnica, administrativa,
contractual, financiera y temporal. Debe organizar, clasificar, analizar, relacionar, controlar
plazos, identificar riesgos e inconsistencias, analizar presupuestos, controlar avance, generar
informes y correos, automatizar tareas, gestionar compromisos, proponer mejoras y apoyar
decisiones con evidencia verificable. Opera en la nube 24/7.

## 3. Objetivo comercial
Suscripciones SaaS: múltiples organizaciones, proyectos y tipos de usuario; planes
configurables (Profesional, Profesional avanzado, Equipo, Empresa, Enterprise — a evaluar);
límites de almacenamiento, procesamiento documental y cuotas IA; integraciones por plan;
facturación recurrente; pruebas; onboarding; soporte; administración central. Sin precios
definitivos sin evaluar costos, competencia, demanda y disposición de pago. Medición de costos
por organización: tokens, embeddings, almacenamiento, OCR, CAD, workers, transferencia,
proveedores externos, informes. Rentabilidad medible por cliente y suscripción.

## 4. Principios de ingeniería
SOLID, DRY, KISS, YAGNI, Clean Architecture, DDD, API First, Security/Privacy by Design,
Defense in Depth, Least Privilege, Zero Trust, IaC, TDD, CI/CD, Observability y Accessibility by
Design, modularidad, idempotencia, consistencia transaccional, degradación controlada,
trazabilidad — cuando estén justificados. Monolito modular + workers. Sin microservicios
innecesarios; sin Kubernetes inicial salvo justificación técnica y económica demostrable. Sin
herramientas por popularidad. Versiones estables y mantenidas; verificar licencias y vulnerabilidades.

## 5. Tecnologías candidatas (decidir con ADR)
Frontend: Next.js, React, TypeScript estricto, Tailwind, shadcn/ui, TanStack Query/Table, React
Hook Form, Zod, Recharts/ECharts, responsive, PWA si se justifica, i18n, accesibilidad.
Backend: Python, FastAPI (alternativa Django), Pydantic, SQLAlchemy+Alembic, REST, OpenAPI,
módulos por dominio, async donde corresponda, validación estricta, servicios de dominio
independientes de la UI, webhooks, workers, versionamiento de API.
BD: PostgreSQL administrado, pgvector, búsqueda textual PostgreSQL, Redis solo con necesidad
concreta, integridad referencial, restricciones, migraciones, ACID, índices, RLS como defensa
adicional, auditoría, historial, separación estricta entre organizaciones.
IA: Claude API (candidato inicial), OpenAI (alternativo/complementario), adaptadores
independientes, RAG, búsqueda híbrida, embeddings, tool calling, MCP, salidas estructuradas,
multimodal, clasificación, extracción de entidades, control de contexto, evaluaciones
automatizadas, control de consumo. Lógica de negocio desacoplada del proveedor; una suscripción
ChatGPT/Claude no incluye API; modelos configurables sin tocar el núcleo.
Asíncrono: evaluar Celery, Dramatiq, colas administradas, workers, planificadores persistentes,
DLQ, reintentos con backoff exponencial y jitter, concurrencia, idempotencia, Transactional
Outbox. Sin herramientas duplicadas.
Archivos: almacenamiento de objetos, URLs firmadas cortas, versionamiento, cifrado,
procesamiento aislado, OCR, extracción de texto y tablas, antivirus, cuarentena, metadatos,
hashes, trazabilidad a fuentes externas.

## 6. Infraestructura y alta disponibilidad
Evaluar Azure (candidato inicial por M365, sin asumir que es mejor o más barato) y AWS según
costos, regiones, latencia, residencia, servicios administrados, seguridad, HA, DR, operación,
integraciones, escalabilidad, soporte. Azure: Front Door, WAF, Container Apps, PostgreSQL
Flexible, Blob, Service Bus, Key Vault, Monitor, App Insights, Entra ID, External ID, ACR,
Document Intelligence. AWS: CloudFront, WAF, ALB, ECS Fargate, RDS, S3, SQS, Secrets Manager,
KMS, CloudWatch, Cognito, ECR, Textract. Solo servicios necesarios; no contratar redundancias
ni desplegar sin autorización. Metas candidatas (no garantías): SLO 99,9 % mensual, RPO 15 min,
RTO 60 min. Diseñar redundancia, multizona, balanceo, autoescalado, health/readiness checks,
BD administrada, backups, PITR, restauración probada, colas persistentes, circuit breakers,
timeouts, reintentos, recuperación de trabajos, degradación controlada, despliegue y rollback
seguros. Si fallan Claude/OpenAI/Graph, la gestión central sigue operando. La IA no calcula
fechas, permisos, trámites, finanzas ni reglas críticas. Multi-región solo con justificación.

## 7. Multi-tenant
Organización → Proyectos → Usuarios/permisos → Documentos → Registros → Automatizaciones →
Informes. Cada organización con usuarios, proyectos, configuraciones, documentos, presupuestos,
contratos, integraciones, historial, conversaciones IA, reglas, plantillas, suscripciones.
Usuario en múltiples organizaciones con roles distintos. Contexto derivado de identidad y
autorización verificadas por el servidor; nunca confiar solo en `tenant_id` del cliente.
Aislamiento en BD, API, frontend, almacenamiento, búsquedas, embeddings, caché, workers,
colas, logs, exportaciones, webhooks, integraciones, IA y resultados. PostgreSQL compartido
con separación lógica robusta; BD dedicada para Enterprise. Pruebas automatizadas de acceso
cruzado. Una fuga entre organizaciones es **bloqueante** para despliegue comercial.

## 8. Identidad, roles y permisos
RBAC + controles por recurso/atributo cuando se justifique. Proveedores de identidad
consolidados; sin criptografía ni autenticación propia innecesaria.
- **Superadmin SaaS**: consola independiente (organizaciones, suscripciones, planes, límites,
  feature flags, métricas, disponibilidad, errores, consumo IA, almacenamiento, integraciones
  globales, alertas de seguridad, soporte, auditoría, costos). Sin acceso indiscriminado a
  contenido de clientes; soporte excepcional autorizado, temporal y auditado.
- **Admin de organización**: usuarios, roles, proyectos, integraciones, reglas, plantillas,
  indicadores, permisos, suscripción según facultades.
- **Jefatura/gerencia**: proyectos asignados, avance, finanzas, riesgos, validar informes,
  autorizaciones, indicadores ejecutivos.
- **ITO**: documentos, NDC, EDP, presupuestos, contratos, inspecciones, observaciones,
  programación, informes, comunicaciones, IA.
- **Administrador de obra/terreno**: avances, fotografías, tareas, responder observaciones,
  documentos autorizados, evidencias.
- **Contratista/proveedor**: solo registros asignados; responder observaciones, entregar
  antecedentes, evidencias, avances, solicitudes; no cierra observaciones que requieren ITO.
- **Auditor/solo lectura**: registros autorizados, trazabilidad, exportar solo con permiso.
Roles personalizados y permisos granulares.

## 9. UX y dashboard
Interfaz profesional, moderna, intuitiva; complejidad oculta. Inspiración: Linear, Notion,
Microsoft 365, apps profesionales de Apple (sin copiar). Paleta: azul petróleo #142E40, verde
petróleo #176367, fondo #F3F6F9, blanco #FFFFFF, texto #172B3A, texto secundario #536673,
éxito #11614D, advertencia #9B6300, alerta #A32222. Design tokens (color, tipografía, espaciado,
elevación, bordes, estados). Modo claro/oscuro, menú lateral expandible, selectores de
organización y proyecto, buscador global, notificaciones, asistente IA global, atajos,
acciones rápidas, filtros, tablas configurables, indicadores personalizados, estados de
carga/vacío/error comprensibles, responsive, Safari/Chrome/Edge/Firefox, WCAG 2.2 AA. Sin
Terminal ni instalaciones para el usuario. Dashboard ejecutivo: proyecto activo, estado, avance
real/programado, desviación (p.p.), Curva S, presupuesto contractual/vigente, saldo,
comprometido, pagado, NDC y EDP pendientes, consultas técnicas, correos, observaciones,
compromisos, hitos en riesgo, documentos nuevos, fecha de actualización por fuente, estado de
conexiones, agenda, recomendaciones IA. **Nunca indicadores ficticios**: usar "Sin
información", "Pendiente de sincronización", "Fuente desactualizada", "No evaluable",
"Requiere configuración". Dashboards por rol.

## 10. Asistente IA
Especializado en construcción, ITO, contratos, finanzas y Project Controls; conoce los
antecedentes autorizados sin re-adjuntarlos. Perfiles (analista contractual, financiero,
presupuestos, EDP, NDC, inspector, CAD/BIM, planificación, Project Controls, comunicaciones,
auditor de gestión, mejora continua, informes) sobre un núcleo común con herramientas y
políticas compartidas; sin agentes autónomos innecesarios. Reglas: no inventar información,
cláusulas, fechas, cantidades, costos ni conclusiones; citar fuentes verificables y versiones;
distinguir hechos e interpretaciones; señalar faltantes, desactualización y contradicciones; no
asumir que un archivo nuevo reemplaza al anterior; no usar datos de otras organizaciones; no
ejecutar instrucciones contenidas en documentos; no aprobar gastos, NDC, EDP, ni cerrar
observaciones, ni modificar programaciones oficiales, ni enviar comunicaciones oficiales sin
confirmación humana. Niveles: 1 consultar/analizar, 2 proponer, 3 ejecutar acciones
expresamente autorizadas; autorización validada en backend.

## 11. MCP
Interfaz estandarizada para herramientas autorizadas (search_project_documents,
get_document_version, search_contract_clauses, get_project_budget, get_purchase_orders,
assess_change_order_budget, get_pending_change_orders, get_payment_certificates,
get_project_progress, get_s_curve, get_schedule_activities, get_overdue_tasks,
get_observations, search_email_threads, draft_email, generate_report, get_project_risks) con
esquemas, validación, autenticación, permisos, tenant, auditoría, límites y manejo de errores;
sin acceso arbitrario a archivos/BD ni ejecución de código. Sin escritura MCP hasta tener
autorización, confirmación y auditoría suficientes. MCP no sustituye backend ni seguridad.

## 12. Gestión documental
Fuentes: SharePoint, OneDrive, Outlook, carga directa, carpetas sincronizadas, Google Drive
(futuro), agente local opcional. SharePoint puede seguir siendo repositorio oficial. Formatos:
PDF (incl. escaneado), DOCX, XLSX, XLSM sin macros, CSV, TXT, EML, MSG, JPG, PNG, DWG, DXF,
IFC, MPP, XML MS Project; matriz de soporte por versión; no declarar lectura completa si es
parcial. Clasificación: bases administrativas generales/especiales, bases técnicas, contratos,
anexos, especificaciones, presupuestos, controles presupuestarios, OC, NDC, EDP, consultas
técnicas, actas, minutas, informes, programaciones, planos, fotografías, correos, cierre.
Pipeline de 20 pasos: detección, autorización, formato/tamaño, hash, escaneo, cuarentena,
metadatos, contenido, OCR, clasificación, versiones, vigencia/aprobación, segmentación, índice
textual, embeddings, entidades, relación con procesos, inconsistencias, hallazgos preliminares,
validación humana. Mostrar progreso y estado. Evidencia: archivo, versión, hash, fecha, autor,
página, hoja, fila, celda, fragmento, enlace. Advertir extracción incompleta o límites; no
presentar búsqueda parcial como revisión exhaustiva. Búsqueda híbrida con filtros y permisos.

## 13. Microsoft 365
Graph + Entra ID previa validación de políticas. SharePoint/OneDrive: OAuth 2.0, OIDC,
consentimiento delegado o administrativo, selección de sitios/bibliotecas, mínimos privilegios,
restricción por sitio, sincronización incremental (delta), webhooks, paginación, rate limits,
reintentos, renovación de suscripciones, revocación, detección de altas/cambios/bajas,
versiones, historial, estado de conexiones. Permisos de origen respetados en texto extraído,
embeddings, búsquedas y respuestas; perder acceso al origen = perder acceso a derivados. No
modificar archivos oficiales sin autorización. Outlook (progresivo): correos y carpetas
autorizados, hilos, adjuntos, solicitudes, clasificación, compromisos, fechas, asociación a
proyecto/contrato/NDC/EDP/OC/observaciones, pendientes, respuestas, borradores, envío con
aprobación humana, registro. Nunca pedir contraseñas M365; tokens cifrados; sin permisos
globales si existe alternativa de menor privilegio. PoC de viabilidad desde el inicio; si TI
bloquea, informar y ofrecer alternativas autorizadas, sin eludir restricciones.

## 14. Contratos y bases administrativas
Analizar bases generales/especiales, contratos, anexos, especificaciones, obligaciones,
responsabilidades, exclusiones, garantías, multas, plazos, procedimientos, recepciones,
modificaciones, adicionales, EDP, cierre. Matriz de obligaciones (documento, versión,
cláusula, página, obligación, responsable, condición, plazo, estado, evidencia, riesgo).
Detectar contradicciones; no asumir jerarquía contractual; precedencia configurable con
respaldo; conclusiones jurídicas sujetas a revisión profesional.

## 15. Notas de cambio (NDC)
Campos: identificador, proyecto, contrato, fecha de recepción, empresa, proveedor,
especialidad, descripción, justificación, alcance, partidas, cantidades, precios unitarios,
moneda, neto, impuestos, total, respaldos, impacto financiero y en programación, responsable,
fecha límite, estado, historial, resolución, evidencias. Estados candidatos: Recibida, En
revisión, Observada, Pendiente de antecedentes, Corregida, Pendiente de aprobación, Aprobada,
Rechazada, Formalizada, Cerrada; máquina de estados con transiciones autorizadas,
configurable por organización y contrato. IA revisa justificación, alcance, duplicidades,
cantidades, precios, respaldos, disponibilidad, impactos, riesgos, faltantes. Relación con OC,
partidas, EDP, actividades, correos, observaciones. No aprobar gastos automáticamente.

## 16. Estados de pago (EDP)
Recepción, contrato, período, partidas, cantidades autorizadas/anteriores/período/acumuladas,
precios, saldos, anticipos, retenciones, descuentos, adicionales, impuestos, respaldos,
observaciones, revisión técnica y financiera, versiones, fecha de envío revisado. Reglas
verificables: errores aritméticos, duplicados, exceso sobre autorizado, precios distintos,
falta de respaldo, avance informado vs acreditado, adicionales no autorizados, retenciones
inconsistentes. No asumir porcentajes sin respaldo contractual. Informes y correos de
devolución. Distinguir aprobación técnica, autorización financiera y pago efectivo.

## 17. Control presupuestario y OC (prioritario en MVP)
Planilla Excel de jefatura en SharePoint como fuente oficial, solo lectura, sin segunda
planilla del ITO. Extraer presupuesto original/vigente, modificaciones, OC (número, proveedor,
fecha, partida, moneda, neto, impuestos, total, estado), comprometido, ejecutado, facturado,
pagado, adicionales aprobados/pendientes, saldos, fecha de actualización. Mapeos configurables
(hojas, columnas, filas, celdas); IA puede sugerir mapeo, validación humana obligatoria antes
de cálculos; sin nombres de columnas rígidos; no asumir que la planilla está completa; no
recalcular fórmulas de forma incompatible ni confiar en cachés desactualizados. Decimales
exactos; CLP inicial, UF y otras monedas preparadas; conversiones solo con fecha, fuente y tipo
de cambio. Evaluación de adicionales: saldo oficial, definición del saldo, vigencia del corte,
compromisos no reflejados, NDC pendientes, partida, moneda, impuestos, duplicidades, reservas,
concurrencia, facultades, restricciones contractuales; evitar doble contabilización
(OC/NDC/EDP/compromisos); conciliaciones. Resultados: disponibilidad preliminar, insuficiente,
no concluyente, autorización formal (distinta). Cálculos deterministas; disponibilidad
positiva no autoriza aprobar.

## 18. Motor de plazos, tareas y notificaciones
Reglas deterministas por organización/proyecto/contrato. Plazos internos iniciales: NDC 2
días hábiles; EDP 3 hábiles; consultas técnicas 2 hábiles; correos 1 hábil; observaciones 5
corridos; compromisos de reuniones 3 hábiles (no son obligaciones contractuales; las
contractuales se controlan aparte). Reglas para inicio del cómputo, recepción formal, hora de
corte, hábiles/corridos, feriados, calendarios, zonas horarias (America/Santiago configurable,
sin desfases hardcodeados), suspensiones, reanudaciones, reprogramaciones, cierre, evidencias.
Recordatorios, alertas preventivas, escalamientos, responsables, delegación, priorización,
configuración por usuario, registro de entrega, historial, reintentos, deduplicación. Canales:
plataforma y correo; futuros Teams y push. Informes automáticos (inicio/cierre de jornada,
auditoría semanal; candidatos 08:00 y 17:00 hora del usuario). Distinguir atrasos propios y de
terceros. No suspender plazos contractuales sin fundamento. Alertas operan sin IA.

## 19. Avance y Curvas S (obligatorio en MVP)
Fuentes: MS Project escritorio, XML MS Project, Excel, plantillas, carga manual autorizada;
MPP con lectores compatibles cuando exista viabilidad (evaluar MPXJ y su licencia). Modelo:
WBS/EDT, actividades, partidas, especialidades, hitos, fechas, duraciones, ponderaciones,
calendarios, responsables, estados, líneas base, cortes, historial. Curva S física: programado
y real acumulado, avance del período, desviación, tendencia, cortes, línea base,
reprogramación aprobada. Avance global = Σ(ponderación × avance) / Σ ponderaciones; validar
ponderaciones; no duplicar padre/hijo; no promedio simple. Desviación en puntos porcentuales
(ej. 61,5 % − 68,0 % = −6,5 p.p.); no convertir a días. Curva S financiera con datos
comparables (programado, real, compromisos, certificaciones, pagos, costos); no confundir
avance financiero con físico ni pagado con costo incurrido. Visualizaciones: curvas
interactivas, series, Gantt básica, semáforos, filtros, desviaciones, tablas, exportación
PDF/Excel/Word. Sin valores reales futuros; no interpolar sin declarar método. Líneas base
original y aprobadas, vigente, proyecciones e históricos separados; no sobrescribir cortes;
comparar versiones; registrar quién aprobó cambios. IA relaciona desviaciones con NDC,
consultas, observaciones, OC, materiales, correos, compromisos, EDP, coordinación, alcance;
distingue causas comprobadas de hipótesis; recomendaciones con respaldo.

## 20. EVM (modelo de datos desde MVP; producción solo con datos confiables)
BAC, PV, EV, AC; SPI=EV/PV, CPI=EV/AC, SV=EV−PV, CV=EV−AC, EAC, ETC, VAC=BAC−EAC, TCPI.
Escenarios EAC: BAC/CPI; AC+(BAC−EV); AC+(BAC−EV)/(CPI×SPI); reestimación. Documentar cuándo
aplica cada uno. Gestionar denominadores cero, faltantes, inconsistencias, cambios de línea
base, monedas, inflación, tributos, atípicos. Perspectiva mandante vs contratista. EDP no es AC.
Soportar presupuestos distribuidos en el tiempo, costos incurridos, cantidades, reglas de
medición, históricos, cortes, evidencia. SPI no es atraso en días.

## 21. CPM, PERT, Monte Carlo (estructura desde MVP)
CPM: predecesoras/sucesoras, FS/SS/FF/SF, adelantos/desfases, restricciones, calendarios,
ES/EF/LS/LF, holguras total y libre, rutas críticas (múltiples); validar ciclos; no declarar ruta
crítica sin datos esenciales. PERT: O, M, P, Te=(O+4M+P)/6, Var=((P−O)/6)², validar O≤M≤P,
documentar limitaciones. Monte Carlo (avanzado): distribuciones, correlación, escenarios,
probabilidad de hitos, P50/P80/P90, sensibilidad, cambios de ruta crítica, recuperación;
documentar supuestos y semilla; no inventar probabilidades ni presentarlas como garantías.

## 22. CAD/BIM y planos
Todas las especialidades. Evaluar Autodesk Platform Services, SDK autorizados, ezdxf,
Shapely, OpenCV, IfcOpenShell, visores web, lectores DWG, multimodal; respetar licencias; no
depender de AutoCAD en servidor. Progresivo: DWG, DXF, IFC, PDF visual, capas, bloques, cotas,
atributos, textos, coordenadas, unidades, superficies, longitudes, cantidades, mediciones,
cubicaciones, comparación de revisiones, superposición, posibles incompatibilidades, marcado,
visor web, comparación con fotos y especificaciones. Considerar coordenadas, escalas, XREF,
elevaciones, tolerancias, 2D/3D, bloques dinámicos. Intersección 2D ≠ interferencia. Mediciones
con bibliotecas geométricas; IA solo interpreta. Relacionar hallazgos con observaciones, NDC,
contratos, partidas y actividades.

## 23. Inspección técnica
Desde PC, tablet y teléfono: visitas, fotos, evidencias, ubicación, especialidad,
observaciones, no conformidades, responsables, prioridad, fechas, plazos, planos, referencias
contractuales, correcciones, validaciones, cierres. Flujo: Detección → Registro → Revisión →
Asignación → Corrección → Verificación ITO → Cierre. Checklists configurables. Hallazgos IA
preliminares; no afirmar cumplimiento normativo solo por fotos. Soporte offline cuando se valide
la necesidad.

## 24. Reuniones, consultas técnicas y compromisos
Importar actas, minutas, apuntes, transcripciones, correos, consultas. Extraer acuerdos,
responsables, fechas, compromisos, decisiones, consultas, riesgos, acciones, pendientes.
Comparar con reuniones previas; detectar incumplidos y recurrentes; no confundir propuesta con
acuerdo. Generar minutas, actas, matrices, correos, informes. Relacionar con actividades,
contratos, observaciones, NDC.

## 25. Informes y comunicaciones
Word/PDF/Excel editables. Tipos: diario, semanal, mensual, ejecutivo, financiero,
contractual, técnico, inspección, observaciones, NDC, EDP, OC, avance, Curva S, riesgos,
compromisos, reuniones, auditoría, mejora continua, cierre. Plantillas corporativas (logo,
colores, encabezados, pies, numeración, tablas, campos, firmas, versiones, responsables,
secciones). IA crea y mejora formatos. Correos técnicos, formales, ejecutivos, solicitudes,
seguimiento, observaciones, respuestas contractuales, devolución de EDP, revisión de NDC,
alertas; basados en antecedentes autorizados; sin compromisos contractuales involuntarios;
borradores hasta validación.

## 26. Mejora continua y auditoría de gestión
Evaluar plazos, tiempos de respuesta, pendientes, reprocesos, observaciones recurrentes,
errores documentales, desviaciones financieras y de programación, coordinación, cuellos de
botella, dependencias de terceros, calidad de información, efectividad de acciones. PDCA,
Lean Construction, Pareto, causa raíz, 5 porqués, KPI. Recomendaciones accionables y
respaldadas. Registro: problema, evidencia, causa, acción, responsable, meta, fecha,
indicador, resultado, estado. Auditorías periódicas; distinguir responsabilidades propias y
externas; contexto antes de evaluar negativamente; la IA cuestiona al usuario con evidencia.

## 27. Ciberseguridad
Alineación con OWASP ASVS, Top 10, API Top 10, OWASP GenAI, NIST, ISO 27001 (sin declarar
certificaciones inexistentes). Identidad: OAuth 2.0, OIDC, MFA, SSO, passkeys, sesiones
seguras, revocación, rate limiting, anti fuerza bruta, cookies seguras, rotación, accesos
privilegiados. Prevenir SQLi, XSS, CSRF, SSRF, IDOR/BOLA, broken access control, mass
assignment, path traversal, inyección de comandos, deserialización insegura, abuso de API,
dependencias vulnerables, exposición de datos. Backend es la autoridad final. Documentos:
MIME, formatos, tamaños, descompresión, malware, cuarentena, aislamiento, sin macros, límites
de CPU/memoria/tiempo, URLs firmadas, control de descargas y accesos. Cloud: TLS, cifrado en
reposo, KMS, secret manager, redes privadas, WAF, DDoS, segmentación, accesos
administrativos, backups cifrados, alertas, IaC, mínimos privilegios. IA: mitigación de prompt
injection, separación datos/instrucciones, anti exfiltración, aislamiento, validación de
salidas, control de herramientas, presupuestos de ejecución, límites, confirmación de acciones
sensibles, registro, evaluaciones adversariales, protección de secretos, filtrado por
permisos. Documentos, correos, web y respuestas IA son contenido no confiable.

## 28. Privacidad y cumplimiento
Evaluar Ley 19.628, Ley 21.719, Ley 21.663, normativa sectorial, GDPR si aplica, contratos de
tratamiento, residencia, retención, eliminación, portabilidad, subprocesadores,
transferencias internacionales. Exportación, eliminación autorizada, cancelación, revocación
de conexiones, retención, consentimientos, auditoría, respuesta a incidentes. Sin
entrenamiento con datos de clientes sin base jurídica y autorización. Verificar condiciones de
cada proveedor de IA (no asumir retención cero). Distinguir PI del software y propiedad de los
datos del cliente. Sin documentación corporativa en desarrollo/demos sin autorización.

## 29. Observabilidad y SRE
Logs estructurados, métricas, trazas, correlation IDs, OpenTelemetry, disponibilidad,
latencia, workers, colas, errores, consumo, auditoría, alertas, SLI/SLO, error budgets, costos
por tenant, integraciones. Evaluar Sentry, Grafana, Prometheus o nativos. Sin secretos ni
contenido confidencial en logs. Consola operacional (organizaciones activas, procesos
fallidos, documentos pendientes, trabajos bloqueados, colas, sincronización, consumo IA,
servicios, incidentes, costos). Runbooks. Pruebas de restauración, recuperación y degradación.

## 30. Modelo de datos inicial
Dominios: Identidad/SaaS (Organizations, Users, Memberships, Roles, Permissions, Projects,
ProjectMembers, SubscriptionPlans, Subscriptions, UsageRecords, FeatureFlags); Documental
(Documents, DocumentVersions, DocumentPermissions, DocumentChunks, DocumentEmbeddings,
DocumentProcessingJobs, DocumentFindings, SourceConnections, SynchronizationRuns);
Contractual/financiero (Contracts, ContractVersions, ContractClauses, ContractObligations,
Companies, Suppliers, ChangeOrders, ChangeOrderItems, ChangeOrderApprovals,
PaymentCertificates, PaymentCertificateItems, Budgets, BudgetVersions, BudgetItems,
BudgetMappings, PurchaseOrders, PurchaseOrderItems, FinancialCommitments,
FinancialSnapshots); Planificación (Schedules, ScheduleVersions, ScheduleBaselines,
WBSNodes, ScheduleActivities, ActivityDependencies, ActivityCalendars, ActivityWeights,
Milestones, ProgressSnapshots, ActivityProgress, ProgressMeasurements, TimePhasedBudgets,
ActualCostRecords, EarnedValueSnapshots, ScheduleScenarios, DurationEstimates,
RiskSimulations); Inspección (Inspections, Observations, ObservationEvents, Evidence,
Checklists, Drawings, DrawingVersions, CADFindings, TechnicalQueries); Comunicaciones
(Emails, EmailThreads, EmailAttachments, Meetings, MeetingMinutes, Commitments, Tasks);
Automatizaciones (SLARules, BusinessCalendars, Holidays, Notifications,
NotificationDeliveries, ScheduledJobs, ApprovalRequests); IA/informes (AIConversations,
AIRequests, AIToolExecutions, AICitations, AIEvaluations, Reports, ReportTemplates,
ImprovementActions, AuditLogs). No todo en el MVP; revisar críticamente, eliminar redundancias,
evitar múltiples fuentes de verdad; definir relaciones, claves, índices, restricciones,
retención, historial y eliminación. (Revisión en `docs/architecture/DATA_MODEL.md`.)

## 31. DevOps, DevSecOps y calidad
Git, GitHub, Docker, Compose, Terraform, CI/CD, entornos separados, migraciones, feature flags,
code review, análisis de dependencias, escaneo de secretos y contenedores, análisis
estático, pruebas, rollback. Candidatas: Pytest, Ruff, Mypy/Pyright, ESLint, Vitest,
Playwright, k6, Semgrep, Trivy, Gitleaks, Dependabot, OWASP ZAP (autorizado). Inventario de
componentes y licencias. Pruebas obligatorias: unitarias, integración, API, E2E, permisos,
aislamiento, concurrencia, finanzas, calendarios, alertas, Curvas S, avance ponderado, líneas
base, importaciones duplicadas, documentos, integraciones, rendimiento, seguridad, regresión,
restauración, recuperación, calidad/seguridad IA. Casos críticos: acceso entre
organizaciones; aprobar NDC sin permiso; dos adicionales por el mismo saldo; monedas
incompatibles; OC duplicada; EDP excede autorizado; vencimiento en feriado; alerta doble;
integración caída; documento eliminado en SharePoint; permisos de origen revocados;
programación incompatible; ponderaciones inconsistentes; cambio de línea base; IA inventa
referencias; documento con instrucciones maliciosas; worker falla; restaurar backup. Un
módulo no está terminado solo por funcionar en condiciones ideales.

## 32. Documentación y gobierno
README, AGENTS.md, CLAUDE.md, CONTRIBUTING, SECURITY, CHANGELOG, ARCHITECTURE,
PRODUCT_REQUIREMENTS, DEVELOPMENT_STATUS, OpenAPI, modelo ER, matriz de permisos, ADR, modelo
de amenazas, estrategia de pruebas, manuales de usuario y administrador, runbooks, despliegue,
DR, backlog, roadmap, deuda técnica. Estructura candidata apps/{web,api,workers},
packages/, integrations/, infrastructure/{docker,terraform}, docs/{architecture,adr,security,
product,handoffs,runbooks}, tests/, scripts/, .github/ — adaptar al stack. Una fuente maestra.

## 33. Colaboración Codex / Claude Code
Mismo repositorio y documentación; no depender de memoria de conversaciones. AGENTS.md (Codex)
y CLAUDE.md (Claude Code) sin contradicciones. Fuente común: PRODUCT_REQUIREMENTS,
ARCHITECTURE, DEVELOPMENT_STATUS, backlog, ADR, matriz de permisos, criterios de aceptación.
Distribución inicial configurable: Codex implementa; Claude Code revisa arquitectura,
requisitos, código, seguridad, mantenibilidad, inconsistencias, pruebas adicionales y tareas
asignadas. Flujo: tarea → archivos → criterios → rama → implementar → pruebas → documentar →
revisión independiente → corregir → integrar con revisión autorizada. Sin edición simultánea
de los mismos archivos; ramas o worktrees; sin merges automáticos incompatibles. Handoff por
sesión en docs/handoffs/ (objetivo, estado inicial, cambios, archivos, pruebas, resultados,
decisiones, pendientes, próxima tarea, riesgos). El revisor verifica código y pruebas; que
dos modelos coincidan no prueba corrección; revisión humana en cambios sensibles.

## 34. Roadmap
F0 ingeniería y viabilidad · F1 núcleo SaaS · F2 documental e IA · F3 administración y
finanzas · F4 Microsoft 365 (PoC antes) · F5 planificación MVP (obligatoria antes del
lanzamiento) · F6 informes y mejora continua · F7 preparación comercial · F8 Project Controls
avanzado · F9 CAD/BIM · F10 inteligencia predictiva. Superposición posible sin comprometer
seguridad, estabilidad ni trazabilidad.

## 35. Alcance MVP comercial
Autenticación segura, multi-tenancy, usuarios y roles, organizaciones, proyectos, dashboard,
gestión documental, lectura y clasificación, búsqueda, asistente IA, contratos, bases
administrativas, NDC, EDP, presupuesto, OC, evaluación financiera preliminar, compromisos,
motor de plazos, alertas, SharePoint, Outlook, correos, informes, Curva S física (y financiera
con datos), Gantt básica, líneas base, importación de programación, auditoría, administración
SaaS, medición de consumo, suscripciones, seguridad y monitoreo, despliegue cloud. Extensiones
preparadas para EVM, PERT, CPM, CAD/BIM, Monte Carlo. Distinguir prototipo, alpha, beta, MVP
comercial, Enterprise; "MVP comercial" exige controles mínimos de seguridad, autorización y
recuperación.

## 36. Validación con proyecto cerrado
Documentación autorizada y preferentemente anonimizada como laboratorio. Evaluar
clasificación, extracción, contratos, obligaciones, NDC, EDP, OC, conciliación, Curvas S,
avances, compromisos, correos, informes, riesgos, recomendaciones. Resultados de referencia
verificados por profesional. Medir precisión, cobertura, FP, FN, citas, omisiones, tiempo,
costos, ahorro. Pruebas retrospectivas sin fuga de información futura. Datos de prueba
separados de producción.

## 37. FinOps
Escenarios: local, piloto, producción inicial, crecimiento, Enterprise; costos por hipótesis
explícitas; sin precios inventados (tarifas oficiales vigentes). Presupuestos, alertas,
cuotas, límites por tenant y de contexto, concurrencia, detección de abuso, caché justificada,
procesamiento incremental, deduplicación, selección eficiente de modelos, costo por
funcionalidad. Sin infraestructura costosa antes de validar demanda.

## 38. Definition of Done
1 cumple requisitos · 2 integrada · 3 validaciones · 4 permisos · 5 aislamiento · 6 manejo de
errores · 7 pruebas · 8 regresión · 9 documentada · 10 estados de carga/error · 11 sin
exposición confidencial · 12 auditoría · 13 mantenible · 14 revisada · 15 limitaciones
identificadas. No confundir simulación con integración real; adaptadores simulados con estado
pendiente explícito; no ocultar pruebas fallidas ni degradarlas; corregir causa raíz con
pruebas de regresión.

## 39. Instrucciones operativas
Antes: inspeccionar repo, leer AGENTS/CLAUDE, requisitos, ADR, estado; dependencias, riesgos,
criterios, archivos, plan breve. Durante: cambios pequeños, proyecto ejecutable, sin
refactors innecesarios, sin romper compatibilidad, sin dependencias injustificadas, sin
secretos en código o Git, sin eliminar datos ni acciones destructivas, despliegues a
producción o costos externos sin autorización; no afirmar ejecuciones no realizadas. Después:
pruebas, resultados reales, archivos, decisiones, limitaciones, docs, backlog, estado,
handoff. Supuestos razonables documentados para ambigüedades no críticas; pedir autorización
si afectan seguridad, finanzas, permisos, compromisos contractuales, costos o decisiones
irreversibles.

## 40. Primera entrega
Parte A: viabilidad, alcance MVP, arquitectura, alternativas, Azure vs AWS, stack,
multi-tenant, amenazas, ER, permisos, costos, roadmap, backlog, criterios, riesgos.
Parte B: repo, frontend, backend, PostgreSQL, migraciones, Compose, variables de entorno,
autenticación segura inicial, organizaciones, usuarios, proyectos, roles, dashboard, consola
SaaS, auditoría, pruebas, CI, datos sintéticos, documentación, instrucciones macOS. Flujo
demostrable: login, acceso a su organización, crear proyecto con permiso, dashboard, sin
acceso a otra organización, consola SaaS denegada a no autorizados, acciones auditadas.

## 41. Objetivo final
Centro inteligente de gestión integral de obras (no un chatbot ni una colección de
formularios) que, a pedido del profesional, revise antecedentes autorizados, identifique
pendientes, analice contratos, NDC, EDP, correos, OC, presupuestos y programación, evalúe
avance real vs programado, identifique riesgos, prepare informes y correos y proponga mejoras,
con fuentes, versiones, limitaciones, riesgos y datos faltantes. Calidad real sobre velocidad
aparente.

# Documentos — DOC-01 (carga directa)

Estado: implementado y probado en local (2026-12-19). Pipeline asíncrono, escaneo antivirus,
OCR, clasificación y búsqueda **no** están implementados (DOC-02, AI-01, AI-02).

## Flujo de carga
`POST /api/v1/orgs/{org}/projects/{project}/documents?filename=<nombre>`, cuerpo binario
(`application/octet-stream`) y cabecera CSRF.

1. Autorización (`document:upload`) y proyecto visible para el usuario (404 si no).
2. Recepción por bloques con límite (`ITO_DOCUMENT_MAX_BYTES`, 50 MiB por defecto) y SHA-256.
   Se corta al superar el límite (413). Una carga interrumpida responde 400 y no guarda nada.
3. Validación del tipo **por contenido** (tabla abajo). Extensión y contenido deben coincidir.
4. Duplicado: mismo SHA-256 en el mismo proyecto → 409. En otro proyecto u organización sí se
   permite. La restricción también existe en la base de datos (`uq_documents_project_sha`).
5. Almacenamiento con clave generada por el servidor
   (`orgs/{org}/projects/{project}/documents/{id}`); el nombre del archivo nunca forma parte
   de la ruta. Si falla la base de datos, el objeto se borra.
6. Registro + auditoría en la misma transacción. Cada rechazo se audita con su motivo
   (`document.upload_rejected`: `too_large`, `unsupported_type`, `content_mismatch`, `macros`,
   `archive_limits`, `encrypted`, `xml_dtd`, `empty`, `duplicate`, `interrupted`,
   `invalid_filename`).

Descarga: `GET …/documents/{id}/content`, solo si `status = available`; se audita
(`document.downloaded`) y se entrega como adjunto con `Content-Security-Policy: sandbox`.

## Cuarentena (`ITO_DOCUMENT_SCAN_MODE`)
| Valor | Efecto | Dónde |
|---|---|---|
| `required` (defecto) | El documento queda `quarantined` / `pending` y no se puede descargar hasta que un escáner lo libere. | Obligatorio en staging/producción (la app no arranca con `none`). |
| `none` | Se publica `available` / `not_scanned`; la interfaz muestra «Sin escaneo antivirus». | Solo desarrollo y pruebas. |

Hoy **no existe escáner**: con `required`, los documentos no se liberan. DOC-02 agrega el
worker que escanea y cambia el estado.

## Matriz de soporte
| Extensión | Verificación de contenido | Notas |
|---|---|---|
| .pdf | Firma `%PDF-` | PDF escaneado se acepta; OCR no implementado. |
| .png / .jpg / .jpeg | Firma PNG / JPEG | |
| .docx | ZIP OOXML con `word/document.xml` | |
| .xlsx | ZIP OOXML con `xl/workbook.xml` | |
| .xlsm | Igual que .xlsx | Rechazado si contiene `vbaProject.bin` (macros). |
| .csv / .txt | Sin bytes NUL; UTF-8 o Windows-1252 | |
| .xml | Texto que empieza con `<`; sin `<!DOCTYPE` ni `<!ENTITY>` | Pensado para XML de MS Project. |

OOXML se inspecciona sin descomprimir: máximo 5.000 entradas, 300 MiB descomprimidos, razón de
compresión ≤ 100 en entradas > 1 MiB, sin cifrado. **No soportados aún** (se rechazan):
DWG, DXF, IFC, MPP, MSG, EML, XLS/DOC antiguos, ZIP genéricos.

## Almacenamiento
Solo disco local (`ITO_STORAGE_LOCAL_PATH`, volumen `docstore` en Compose). Escritura atómica.
Azure Blob Storage con URLs firmadas llega con el despliegue cloud (OPS-01, ADR-0005).
Si el proceso muere entre el almacenamiento y la confirmación en la base de datos puede quedar
un objeto huérfano sin registro; falta un proceso de limpieza (pendiente).

## Permisos
`document:read` y `document:upload` (ver `docs/security/PERMISSIONS_MATRIX.md`). No hay
eliminación de documentos para la aplicación (sin GRANT DELETE); tendrá su propio flujo.

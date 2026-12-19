"""Validación de archivos subidos. El contenido es NO confiable (PRD §27, THREAT_MODEL §4).

Reglas:
- Lista blanca de extensiones. El tipo se determina por el contenido (firma de bytes), nunca
  por la cabecera Content-Type ni solo por la extensión: extensión y contenido deben coincidir.
- Office (OOXML) se inspecciona como ZIP sin descomprimir: se rechazan macros VBA, archivos
  con demasiadas entradas o con tamaño descomprimido o razón de compresión anómalos (zip bomb).
- XML se rechaza si declara DOCTYPE o ENTITY (XXE / expansión de entidades en parsers futuros).
- Texto (CSV/TXT/XML) no puede contener bytes NUL y debe decodificar como UTF-8 o Windows-1252.

Matriz de soporte: docs/architecture/DOCUMENTS.md. Lo que no está en la lista se rechaza.
"""

import re
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

OOXML_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
OOXML_SHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
XLSM = "application/vnd.ms-excel.sheet.macroEnabled.12"

ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".docx": OOXML_WORD,
    ".xlsx": OOXML_SHEET,
    ".xlsm": XLSM,  # solo sin macros (PRD §12: "XLSM sin macros")
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".xml": "application/xml",  # p. ej. XML de MS Project
}

ZIP_MAX_ENTRIES = 5_000
ZIP_MAX_UNCOMPRESSED = 300 * 1024 * 1024
ZIP_MAX_RATIO = 100  # descomprimido / comprimido por entrada
ZIP_RATIO_MIN_SIZE = 1024 * 1024  # la razón solo se evalúa en entradas grandes
MAX_FILENAME = 255


class RejectedFile(Exception):
    """Archivo rechazado. `code` es estable (auditoría, UI); `message` es para el usuario."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class FileName:
    display: str  # nombre original saneado, solo para mostrar
    extension: str  # en minúsculas, con punto


_CONTROL_OR_SEPARATOR = re.compile(r"[\x00-\x1f\x7f]")


def sanitize_filename(raw: str) -> FileName:
    """Deja solo el último componente del nombre, sin caracteres de control. El nombre nunca
    se usa para construir rutas de almacenamiento; se guarda únicamente para mostrarlo."""
    name = unicodedata.normalize("NFC", raw).replace("\\", "/").rsplit("/", 1)[-1]
    name = _CONTROL_OR_SEPARATOR.sub("", name)
    name = "".join(ch for ch in name if unicodedata.category(ch) not in ("Cc", "Cf", "Zl", "Zp"))
    name = name.strip().lstrip(".").rstrip(". ")
    ext = Path(name).suffix.lower()
    if not name or not ext or name.lower() == ext:
        raise RejectedFile("invalid_filename", "El archivo debe tener nombre y extensión")
    if ext not in ALLOWED_EXTENSIONS:
        raise RejectedFile("unsupported_type", f"Tipo de archivo no permitido: {ext}")
    if len(name) > MAX_FILENAME:
        stem = name[: MAX_FILENAME - len(ext)]
        name = stem + ext
    return FileName(display=name, extension=ext)


def _mismatch(ext: str) -> RejectedFile:
    return RejectedFile(
        "content_mismatch", f"El contenido del archivo no corresponde a un {ext} válido"
    )


def _check_ooxml(path: Path, ext: str) -> None:
    if not zipfile.is_zipfile(path):
        raise _mismatch(ext)
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, OSError):
        raise _mismatch(ext) from None
    if len(infos) > ZIP_MAX_ENTRIES:
        raise RejectedFile("archive_limits", "El archivo contiene demasiadas partes internas")
    total = 0
    names = set()
    for info in infos:
        total += info.file_size
        names.add(info.filename)
        if info.flag_bits & 0x1:
            raise RejectedFile("encrypted", "No se aceptan archivos cifrados o con contraseña")
        if info.file_size > ZIP_RATIO_MIN_SIZE and info.file_size > ZIP_MAX_RATIO * max(
            info.compress_size, 1
        ):
            raise RejectedFile("archive_limits", "El archivo tiene una compresión anómala")
    if total > ZIP_MAX_UNCOMPRESSED:
        raise RejectedFile("archive_limits", "El archivo descomprimido excede el límite")
    if any(n.lower().endswith("vbaproject.bin") for n in names):
        raise RejectedFile("macros", "No se aceptan archivos con macros")
    if "[Content_Types].xml" not in names:
        raise _mismatch(ext)
    required = "word/document.xml" if ext == ".docx" else "xl/workbook.xml"
    if required not in names:
        raise _mismatch(ext)


def _check_text(path: Path, ext: str) -> None:
    data = path.read_bytes()  # acotado por el límite de tamaño de carga
    if b"\x00" in data:
        raise _mismatch(ext)
    try:
        data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            data.decode("cp1252")
        except UnicodeDecodeError:
            raise _mismatch(ext) from None
    if ext == ".xml":
        if not data.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
            raise _mismatch(ext)
        upper = data.upper()
        if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
            raise RejectedFile("xml_dtd", "No se aceptan XML con DOCTYPE o entidades")


_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def detect_content_type(path: Path, ext: str) -> str:
    """Verifica que el contenido de `path` corresponda a `ext`. Devuelve el tipo MIME canónico
    o lanza RejectedFile."""
    if ext not in ALLOWED_EXTENSIONS:
        raise RejectedFile("unsupported_type", f"Tipo de archivo no permitido: {ext}")
    if ext in _SIGNATURES:
        with path.open("rb") as fh:
            head = fh.read(16)
        if not any(head.startswith(sig) for sig in _SIGNATURES[ext]):
            raise _mismatch(ext)
    elif ext in (".docx", ".xlsx", ".xlsm"):
        _check_ooxml(path, ext)
    else:
        _check_text(path, ext)
    return ALLOWED_EXTENSIONS[ext]

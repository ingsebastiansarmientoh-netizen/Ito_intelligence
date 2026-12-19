"""Almacenamiento de objetos para documentos.

La interfaz es mínima para poder reemplazar el backend local por Azure Blob Storage (ADR-0005)
sin cambiar el router. Las claves las genera el servidor (nunca derivan del nombre del archivo)
y se validan contra una expresión estricta para impedir path traversal.
"""

import os
import re
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO, Protocol

from app.core.config import get_settings

_KEY = re.compile(r"^[a-z0-9][a-z0-9/-]{0,299}$")


class ObjectStorage(Protocol):
    def put(self, key: str, source: Path) -> None: ...
    def open(self, key: str) -> BinaryIO: ...
    def delete(self, key: str) -> None: ...


class LocalStorage:
    """Disco local. Escritura atómica: archivo temporal en el mismo directorio + os.replace."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def _path(self, key: str) -> Path:
        if not _KEY.match(key) or "//" in key or key.endswith("/"):
            raise ValueError("Clave de almacenamiento inválida")
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Clave de almacenamiento fuera de la raíz")
        return path

    def put(self, key: str, source: Path) -> None:
        dest = self._path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as out, source.open("rb") as src:
                shutil.copyfileobj(src, out, length=1024 * 1024)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, dest)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


@lru_cache
def get_storage() -> ObjectStorage:
    settings = get_settings()
    # Único backend disponible hoy; el Literal de configuración impide valores desconocidos.
    return LocalStorage(settings.storage_local_path)

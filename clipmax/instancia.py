"""Una sola copia de ClipMax grabando a la vez.

Dos ventanas abiertas a la vez (por ejemplo, abrir ClipMax otra vez sin cerrar la primera) arrancan
dos grabadores por streamer sobre la misma base de datos: partes duplicadas, partes que nunca se
cierran y clips sin video. Se toma un candado sobre data/clipmax.lock que el sistema suelta solo
si el proceso muere (cierre de la ventana, corte de luz).
"""

from __future__ import annotations

import os
from pathlib import Path

_handle = None


def acquire(folder: Path) -> str | None:
    """Toma el candado. Devuelve None si se pudo, o un mensaje si ya hay otro ClipMax abierto."""
    global _handle
    path = folder / "clipmax.lock"
    fh = open(path, "a+")
    try:
        if os.name == "nt":
            import msvcrt

            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        try:
            fh.seek(0)
            other = fh.read().strip()
        except OSError:                   # en Windows el byte bloqueado no se puede leer
            other = ""
        fh.close()
        return (f"ClipMax ya está abierto en otra ventana{f' (proceso {other})' if other else ''}. "
                "Usa esa ventana o ciérrala antes de abrir otra: dos copias graban dos veces y dañan las partes.")
    fh.seek(0)
    fh.truncate()
    fh.write(str(os.getpid()))
    fh.flush()
    _handle = fh
    return None


def release() -> None:
    global _handle
    if _handle:
        try:
            _handle.close()
        finally:
            _handle = None

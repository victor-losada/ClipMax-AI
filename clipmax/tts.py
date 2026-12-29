"""Narración con voz, 100 % local y gratis (opcional).

- "tarjetas": sin voz; la narración se muestra como texto en pantalla.
- "voz":      la voz del narrador (clipmax/narrator.py: voces neuronales de Microsoft, o Piper sin
              internet), la misma del resumen de TikTok. Recomendada.
- "sapi":     voces de Windows (Configuración > Hora e idioma > Voz; instala una voz en español,
              p. ej. "Microsoft Sabina" o "Helena"). Si no hay ninguna en español se usa "voz":
              nunca se narra con una voz en inglés.
- "piper":    igual que "voz" (nombre anterior).
Si la voz falla por cualquier motivo, se vuelve a "tarjetas" sin romper el render.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from . import tools
from .config import resolve_path

log = logging.getLogger(__name__)


def _clean(text: str) -> str:
    # Quita emojis y símbolos que las voces leen raro.
    text = re.sub(r"[^\w\s.,;:¡!¿?\-'\"()%$#áéíóúüñÁÉÍÓÚÜÑ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def synthesize(cfg: dict, text: str, out_wav: Path) -> bool:
    engine = cfg["edicion"]["narracion"]
    text = _clean(text)
    if engine == "tarjetas" or not text:
        return False
    try:
        if engine == "sapi":
            return _sapi(cfg, text, out_wav)
        if engine in ("voz", "piper"):
            return _narrator(cfg, text, out_wav)
    except Exception as exc:  # noqa: BLE001
        log.warning("TTS (%s) falló, uso solo texto: %s", engine, exc)
    return False


def _sapi(cfg: dict, text: str, out_wav: Path) -> bool:
    import pyttsx3  # solo Windows (requirements lo instala allí)

    try:  # SAPI es COM: cada hilo (el pipeline corre en uno aparte) debe inicializarlo.
        import comtypes

        comtypes.CoInitialize()
    except Exception:  # noqa: BLE001
        pass
    engine = pyttsx3.init()
    wanted = (cfg["edicion"].get("voz_sapi") or "").lower()
    voices = engine.getProperty("voices")
    chosen = None
    for v in voices:
        name = f"{v.name} {v.id}".lower()
        if wanted and wanted in name:
            chosen = v
            break
        if not wanted and any(k in name for k in ("spanish", "español", "es-", "sabina", "helena", "laura", "pablo")):
            chosen = chosen or v
    if not chosen:
        global _warned_sapi
        if not _warned_sapi:
            log.warning("No hay voces de Windows en español; las narraciones usan la voz del narrador")
            _warned_sapi = True
        return _narrator(cfg, text, out_wav)
    engine.setProperty("voice", chosen.id)
    engine.setProperty("rate", 185)
    engine.save_to_file(text, str(out_wav))
    engine.runAndWait()
    return out_wav.exists() and out_wav.stat().st_size > 1000


_warned_sapi = False


def _narrator(cfg: dict, text: str, out_wav: Path) -> bool:
    from . import narrator

    if narrator.available(cfg):
        return narrator.narrate(cfg, text, out_wav).dur > 0.3
    return _piper_exe(cfg, text, out_wav)


def _piper_exe(cfg: dict, text: str, out_wav: Path) -> bool:
    """Piper como programa aparte (instalaciones viejas con bin/piper/piper.exe)."""
    exe = resolve_path(cfg["edicion"]["piper_exe"])
    voice = resolve_path(cfg["edicion"]["piper_voz"])
    if not exe.exists() or not voice.exists():
        log.warning("Piper no configurado (%s / %s)", exe, voice)
        return False
    tools.run([str(exe), "--model", str(voice), "--output_file", str(out_wav)],
              timeout=120, input_bytes=text.encode("utf-8"))
    return out_wav.exists() and out_wav.stat().st_size > 1000

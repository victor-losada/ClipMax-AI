"""Diagnóstico de "No hay video para el candidato": por qué no se encuentra el video de cada candidato.

Para cada streamer lista sus partes grabadas (hora de inicio y fin por reloj, cuánto dura el archivo,
si el archivo existe) y los huecos entre partes. Para cada candidato sin video explica el motivo:
- no hay ninguna grabación de ese streamer;
- a esa hora no se estaba grabando (hueco entre partes);
- a esa hora sí se grababa, pero el archivo dura menos que el tiempo de reloj y no llega a ese minuto
  (faltan datos en el archivo o su reloj interno se reinició: se mide cuánto video tiene de verdad);
- falta el archivo en disco.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from . import prompts, tools
from .config import streamer_name
from .db import Database
from .recorder import _media_path, locate_range
from .timeutil import fmt_clock, fmt_duration


def _real_seconds(path: str, size: int, sample_s: float = 60.0) -> float | None:
    """Cuánto video hay de verdad según el tamaño: bytes del archivo / bytes por segundo del primer minuto.
    No depende de las marcas de tiempo internas (que pueden reiniciarse a mitad del archivo)."""
    try:
        out = subprocess.run([tools.ffprobe() or "ffprobe", "-v", "error", "-read_intervals", f"%+{sample_s:.0f}",
                              "-show_entries", "packet=size,pts_time", "-of", "json", path],
                             capture_output=True, timeout=120, check=True).stdout
        pkts = json.loads(out or b"{}").get("packets") or []
        times = [float(p["pts_time"]) for p in pkts if p.get("pts_time") not in (None, "N/A")]
        span = (max(times) - min(times)) if len(times) > 1 else 0.0
        nbytes = sum(int(p.get("size") or 0) for p in pkts)
        if span < 5 or not nbytes:
            return None
        return size / (nbytes / span)
    except Exception:  # noqa: BLE001 - es solo una estimación
        return None


def _media_seconds(p: dict) -> float | None:
    if p.get("duration"):
        return float(p["duration"])
    path, _base = _media_path(p)
    if Path(path).exists():
        try:
            return tools.probe_duration(path)
        except Exception:  # noqa: BLE001
            return None
    return None


def _why(cfg: dict, parts: list[dict], t0: float, t1: float) -> str:
    off = float(cfg["grabacion"]["desfase_chat_s"])
    t0, t1 = t0 + off, t1 + off
    if not parts:
        return "no hay ninguna grabación de este streamer en la sesión"
    by_clock = [(min(p.get("ended_at") or time.time(), t1) - max(p["started_at"], t0), p) for p in parts]
    by_clock.sort(key=lambda x: (x[0], x[1].get("duration") or 0))   # empate: la parte que de verdad tiene video
    overlap, best = by_clock[-1]
    if overlap <= 0:
        before = [p for p in parts if (p.get("ended_at") or 0) <= t0]
        after = [p for p in parts if p["started_at"] >= t1]
        msg = "a esa hora no se estaba grabando"
        if before:
            msg += f"; la parte anterior terminó a las {fmt_clock(max(p.get('ended_at') or 0 for p in before), cfg)}"
        if after:
            msg += f"; la siguiente empezó a las {fmt_clock(min(p['started_at'] for p in after), cfg)}"
        return msg
    path, _base = _media_path(best)
    if not Path(path).exists():
        return f"a esa hora se grababa (parte {best['part_index']}), pero falta el archivo: {path}"
    media = _media_seconds(best)
    wall = (best.get("ended_at") or time.time()) - best["started_at"]
    if media is not None and best["started_at"] + media < t0 + 1:
        fix = (" — el reloj interno del video se reinició: «python arrancar.py reparar-grabaciones» lo corrige"
               if media < wall - 60 else "")
        return (f"a esa hora se grababa (parte {best['part_index']}, de {fmt_clock(best['started_at'], cfg)} a "
                f"{fmt_clock(best.get('ended_at') or time.time(), cfg)}), pero su archivo dura {fmt_duration(media)} "
                f"y el reloj marca {fmt_duration(wall)}: el archivo no llega a ese minuto{fix}")
    return "hay video (ya se encuentra)"


def report(cfg: dict, db: Database, fecha: str) -> str:
    s = db.get_session_by_date(fecha)
    if not s:
        return f"No hay sesión {fecha}"
    parts_all = db.list_parts(s["id"])
    by_slug: dict[str, list[dict]] = {}
    for p in parts_all:
        by_slug.setdefault(p["slug"], []).append(p)
    lines = [f"Video de los candidatos · sesión {fecha}", ""]
    for slug, parts in sorted(by_slug.items()):
        parts.sort(key=lambda p: p["started_at"])
        lines.append(f"{streamer_name(cfg, slug)} ({slug}): {len(parts)} parte(s)")
        prev_end = None
        for p in parts:
            end = p.get("ended_at") or time.time()
            if prev_end is not None and p["started_at"] - prev_end > 5:
                lines.append(f"  · hueco sin grabar de {fmt_clock(prev_end, cfg)} a {fmt_clock(p['started_at'], cfg)} "
                             f"({fmt_duration(p['started_at'] - prev_end)})")
            prev_end = end
            wall = end - p["started_at"]
            path, _base = _media_path(p)
            exists = Path(path).exists()
            media = _media_seconds(p)
            size = int(p.get("bytes") or 0)
            line = (f"  parte {p['part_index']}: {fmt_clock(p['started_at'], cfg)} → {fmt_clock(end, cfg)} "
                    f"({fmt_duration(wall)} de reloj) · archivo {fmt_duration(media) if media else '?'}"
                    f" · {size / 1e9:.2f} GB · {Path(path).name}{'' if exists else ' (NO EXISTE)'}")
            lines.append(line)
            if media and wall > 60 and abs(media - wall) > max(30.0, 0.03 * wall):
                real = _real_seconds(p["path"], size) if Path(p["path"]).exists() and size else None
                lines.append(f"    ⚠ el archivo dura {fmt_duration(media)} pero se grabó durante {fmt_duration(wall)}"
                             + (f"; por su tamaño tiene unos {fmt_duration(real)} de video" if real else ""))
        lines.append("")
    # Candidatos: los que vio Claude (candidatos.json) y los momentos detectados ahora.
    seen: set[tuple[str, int]] = set()
    cands = []
    for c in prompts.load_candidates(cfg, fecha) + db.moments(s["id"]):
        k = (c["slug"], int(c["start_ts"]))
        if k not in seen:
            seen.add(k)
            cands.append(c)
    missing = []
    for c in cands:
        if locate_range(db, s["id"], c["slug"], c["start_ts"], c["end_ts"], float(cfg["grabacion"]["desfase_chat_s"])):
            continue
        missing.append(c)
    lines.append(f"Candidatos sin video: {len(missing)} de {len(cands)}")
    for c in missing:
        tag = f"#{c['id']} " if "moment_id" in c else ""
        lines.append(f"  {tag}{c['slug']} {fmt_clock(c['start_ts'], cfg)}–{fmt_clock(c['end_ts'], cfg)}: "
                     + _why(cfg, by_slug.get(c["slug"], []), c["start_ts"], c["end_ts"]))
    return "\n".join(lines)

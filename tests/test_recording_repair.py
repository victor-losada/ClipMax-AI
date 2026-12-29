"""Grabaciones con el reloj interno roto (Kick reinicia las marcas de tiempo) y partes huérfanas."""

import os
import subprocess
import time
from pathlib import Path

import pytest

from clipmax import recorder
from clipmax.recorder import finalize_recordings, locate_range
from clipmax.tools import probe_duration

from .conftest import has_ffmpeg


def _ts(path: Path, dur: int, offset: float, freq: int) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=30:duration={dur}",
                    "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={dur}", "-c:v", "libx264",
                    "-preset", "ultrafast", "-g", "60", "-c:a", "aac", "-output_ts_offset", str(offset),
                    "-f", "mpegts", str(path)], check=True)


def _jumped_ts(tmp_path: Path) -> Path:
    """40 s con el reloj en 5000 s y, pegados, 25 s con el reloj reiniciado en 3 s (como un reinicio de Kick)."""
    a, b, out = tmp_path / "a.ts", tmp_path / "b.ts", tmp_path / "westcol_parte004.ts"
    _ts(a, 40, 5000, 440)
    _ts(b, 25, 3, 660)
    out.write_bytes(a.read_bytes() + b.read_bytes())
    a.unlink()
    b.unlink()
    return out


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_time_jump_is_found_and_the_part_is_split_at_real_times(cfg, db, tmp_path):
    src = _jumped_ts(tmp_path)
    size_a = 4_569_340                                         # lo que mide el tramo de 40 s
    cuts = recorder.find_time_jumps(src)
    assert len(cuts) == 1 and abs(cuts[0] - size_a) < 200_000 and cuts[0] % 188 == 0
    s = db.get_or_create_session("2026-09-26")
    t0 = time.time() - 3600
    p = db.add_part(s["id"], "westcol", str(src), t0)
    db.close_part(p["id"], t0 + 75, src.stat().st_size)      # 40 s + 10 s de reconexión + 25 s
    part = db.query_one("SELECT * FROM recordings WHERE id=?", (p["id"],))
    pieces = recorder.split_part(db, part, cuts)
    assert [round(q["duration"]) for q in pieces] == [40, 25]
    assert pieces[0]["started_at"] == pytest.approx(t0) and pieces[1]["started_at"] == pytest.approx(t0 + 50)
    assert all(abs(probe_duration(q["path"]) - q["duration"]) < 1 for q in pieces)


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_finalize_repairs_a_broken_part_so_clips_are_found(cfg, db, tmp_path):
    cfg["grabacion"]["carpeta_datos"] = str(tmp_path / "data")
    s = db.get_or_create_session("2026-09-26")
    t0 = time.time() - 3600
    good = tmp_path / "westcol_parte003.ts"
    _ts(good, 30, 1.4, 330)
    p3 = db.add_part(s["id"], "westcol", str(good), t0)
    db.close_part(p3["id"], t0 + 30, good.stat().st_size)
    broken = _jumped_ts(tmp_path)
    p4 = db.add_part(s["id"], "westcol", str(broken), t0 + 40)
    db.close_part(p4["id"], t0 + 40 + 75, broken.stat().st_size)
    assert probe_duration(broken) > 3600                         # el reloj roto: "dura" horas
    finalize_recordings(cfg, db, s)
    parts = sorted(db.list_parts(s["id"], "westcol"), key=lambda q: q["started_at"])
    assert [round(q["duration"]) for q in parts] == [30, 40, 25]
    # Un momento en el segundo tramo (después del salto) ahora sí tiene video, y en el lugar correcto.
    loc = locate_range(db, s["id"], "westcol", t0 + 40 + 50 + 5, t0 + 40 + 50 + 15)
    assert loc and Path(loc[0]).exists() and loc[1] == pytest.approx(5, abs=0.5)
    assert probe_duration(loc[0]) == pytest.approx(25, abs=1)


def test_orphan_parts_are_closed_at_their_last_write(db, tmp_path):
    s = db.get_or_create_session("2026-09-26")
    f = tmp_path / "samulx_parte002.ts"
    f.write_bytes(b"x" * 1000)
    t0 = time.time() - 7200
    os.utime(f, (t0 + 36, t0 + 36))                           # ffmpeg dejó de escribir 36 s después
    db.add_part(s["id"], "samulx", str(f), t0)
    db.add_part(s["id"], "samulx", str(tmp_path / "no_existe.ts"), t0 + 100)
    assert recorder.close_orphan_parts(db) == 2
    a, b = db.list_parts(s["id"], "samulx")
    assert a["ended_at"] == pytest.approx(t0 + 36, abs=1) and a["bytes"] == 1000
    assert b["ended_at"] == pytest.approx(t0 + 100)
    assert recorder.close_orphan_parts(db) == 0


def test_second_instance_is_refused(tmp_path):
    import sys

    from clipmax import instancia

    assert instancia.acquire(tmp_path) is None
    code = ("import sys; sys.path.insert(0, %r); from clipmax import instancia; "
            "m = instancia.acquire(__import__('pathlib').Path(%r)); print(m or 'OK')") % (
        str(Path(__file__).resolve().parent.parent), str(tmp_path))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout
    assert "ya está abierto" in out and str(os.getpid()) in out
    instancia.release()
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout
    assert out.strip() == "OK"


def test_live_timeline_check(monkeypatch, tmp_path):
    rec = recorder.StreamRecorder.__new__(recorder.StreamRecorder)
    rec.slug = "westcol"
    monkeypatch.setattr(recorder.tools, "probe_duration", lambda p: 100.0)
    now = time.time()
    assert not rec._timeline_jumped(tmp_path / "x.ts", now - 110)       # 10 s de diferencia: normal
    assert rec._timeline_jumped(tmp_path / "x.ts", now - 3600)          # el archivo "dura" 100 s tras 1 h


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_repair_an_already_processed_day(cfg, db, tmp_path):
    s = db.get_or_create_session("2026-09-26")
    t0 = time.time() - 7200
    broken = _jumped_ts(tmp_path)
    old_mp4 = tmp_path / "2026-09-26_westcol_desde_parte003.mp4"
    old_mp4.write_bytes(b"mp4 con la linea de tiempo rota")
    p = db.add_part(s["id"], "westcol", str(broken), t0)
    db.close_part(p["id"], t0 + 75, broken.stat().st_size)
    db.update_part(p["id"], final_path=str(old_mp4), offset_in_final=3135.0, duration=164.0)
    orphan = db.add_part(s["id"], "westcol", str(tmp_path / "westcol_parte002.ts"), t0 - 3000)
    notes = recorder.repair_session(cfg, db, s)
    assert len(notes) == 1 and "1 salto(s)" in notes[0] and "2 tramos" in notes[0]
    parts = {q["id"]: q for q in db.list_parts(s["id"], "westcol")}
    assert parts[orphan["id"]]["ended_at"] is not None                      # la huérfana quedó cerrada
    fixed = sorted((q for q in parts.values() if q["id"] != orphan["id"]), key=lambda q: q["started_at"])
    assert [round(q["duration"]) for q in fixed] == [40, 25]
    assert all(q["final_path"].endswith(".mp4") and Path(q["final_path"]).exists() and q["offset_in_final"] == 0
               for q in fixed)
    loc = locate_range(db, s["id"], "westcol", t0 + 55, t0 + 65)
    assert loc and loc[0] == fixed[1]["final_path"] and loc[1] == pytest.approx(5, abs=0.5)

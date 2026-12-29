"""Diagnóstico de sincronía: mide el desfase audio/video que agrega la edición."""

import subprocess

import pytest

from clipmax import diagnostic

from .conftest import has_ffmpeg


def _source(tmp_path):
    """60 fps con destellos y pitidos a intervalos irregulares (lo periódico sería ambiguo)."""
    src = tmp_path / "grabacion.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=60:duration=70,drawbox=x=40:y=30:w=120:h=90"
                    ":color=white:t=fill:enable='lt(mod(t*1.3+sin(t*0.7),1),0.2)'",
                    "-f", "lavfi", "-i", "aevalsrc='if(lt(mod(t*1.7+sin(t*1.1),1),0.15),0.7*sin(2*PI*440*t),0)'"
                    ":s=48000:d=70",
                    "-c:v", "libx264", "-preset", "ultrafast", "-g", "120", "-c:a", "aac", str(src)], check=True)
    return src


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_measures_render_offset(cfg, tmp_path):
    src = _source(tmp_path)
    ok = diagnostic.measure_render(cfg, str(src), 20.37)
    assert abs(ok["desfase_s"]) <= 0.05 and ok["confianza_audio"] > 0.5
    cfg["edicion"]["desfase_audio_s"] = 0.5       # la voz 0.5 s tarde
    late = diagnostic.measure_render(cfg, str(src), 20.37)
    assert late["desfase_s"] == pytest.approx(-0.5, abs=0.05)


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_report_suggests_setting(cfg, db, tmp_path):
    src = _source(tmp_path)
    s = db.get_or_create_session("2026-09-24")
    p = db.add_part(s["id"], "westcol", str(tmp_path / "x.ts"), 1000.0)
    db.update_part(p["id"], final_path=str(src), offset_in_final=0.0)
    text = diagnostic.run(cfg, db, "2026-09-24")
    assert "conserva la sincronía" in text and "60.00 fps" in text
    cfg["edicion"]["desfase_audio_s"] = -0.3      # la voz 0.3 s antes
    text = diagnostic.run(cfg, db, "2026-09-24")
    import re
    m = re.search(r"voz ([\d.]+)s antes .*«Desfase del audio» = (-?[\d.]+)", text)
    assert m, text
    # La medición del video tiene resolución de 1 fotograma (1/30 s).
    assert float(m.group(1)) == pytest.approx(0.3, abs=0.04) and abs(float(m.group(2))) <= 0.04


@pytest.mark.skipif(not has_ffmpeg(), reason="ffmpeg no instalado")
def test_video_report_explains_each_missing_candidate(cfg, db, tmp_path):
    import subprocess
    import time

    from clipmax import videodiag

    s = db.get_or_create_session("2026-09-26")
    t0 = time.time() - 3600
    src = tmp_path / "westcol_parte001.ts"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=30:duration=90", "-c:v", "libx264", "-preset", "ultrafast",
                    "-f", "mpegts", str(src)], check=True)
    # Parte 1: 180 s de reloj, pero el archivo solo tiene 90 s de video.
    p1 = db.add_part(s["id"], "westcol", str(src), t0)
    db.close_part(p1["id"], t0 + 180, src.stat().st_size)
    db.update_part(p1["id"], duration=90.0)
    # Parte 2 empieza después de un hueco de 2 minutos; su archivo ya no está.
    p2 = db.add_part(s["id"], "westcol", str(tmp_path / "borrado.ts"), t0 + 300)
    db.close_part(p2["id"], t0 + 600, 1000)
    db.replace_moments(s["id"], [
        {"slug": "westcol", "start_ts": t0 + 20, "end_ts": t0 + 60, "score": 5, "rank": 1, "componentes": {}},
        {"slug": "westcol", "start_ts": t0 + 120, "end_ts": t0 + 170, "score": 4, "rank": 2, "componentes": {}},
        {"slug": "westcol", "start_ts": t0 + 200, "end_ts": t0 + 280, "score": 3, "rank": 3, "componentes": {}},
        {"slug": "westcol", "start_ts": t0 + 400, "end_ts": t0 + 450, "score": 2, "rank": 4, "componentes": {}},
        {"slug": "samulx", "start_ts": t0 + 20, "end_ts": t0 + 60, "score": 1, "rank": 5, "componentes": {}}])
    text = videodiag.report(cfg, db, "2026-09-26")
    assert "Candidatos sin video: 4 de 5" in text
    assert "el archivo dura 1:30 pero se grabó durante 3:00" in text and "por su tamaño tiene unos 1:3" in text
    assert "hueco sin grabar" in text
    lines = text.splitlines()
    assert any("samulx" in ln and "no hay ninguna grabación" in ln for ln in lines)
    assert any("westcol" in ln and "no llega a ese minuto" in ln for ln in lines)      # 120-170 s
    assert any("westcol" in ln and "no se estaba grabando" in ln for ln in lines)      # 200-280 s
    assert any("westcol" in ln and "falta el archivo" in ln for ln in lines)           # 400-450 s

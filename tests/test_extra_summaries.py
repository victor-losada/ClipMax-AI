"""Resúmenes extra temporales (p. ej. un streamer fuera del evento, en un IRL) y enfoque del resumen."""

import pytest

from clipmax import brain, prompts
from clipmax.config import ConfigError, extra_summaries, summary_of, validate

EXTRA = {"nombre": "Westcol IRL", "streamers": ["Westcol"], "enfoque": "humor", "hasta": "2026-10-04",
         "notas": "Westcol en Brasil; hoy stream con el CEO de Nu."}


def test_extras_are_normalized_and_expire(cfg):
    cfg["resumenes_extra"] = [EXTRA, {"nombre": "Apagado", "streamers": "gearofnos", "activo": False}]
    cfg = validate(cfg)
    assert cfg["resumenes_extra"][0]["id"] == "westcol_irl"
    assert [r["id"] for r in extra_summaries(cfg, "2026-09-29")] == ["westcol_irl"]
    assert extra_summaries(cfg, "2026-10-04") and not extra_summaries(cfg, "2026-10-05")   # "hasta" inclusive
    assert summary_of(cfg, "2026-09-29", "westcol") == "westcol_irl"
    assert summary_of(cfg, "2026-09-29", "gearofnos") == "principal"                       # el extra está apagado
    assert summary_of(cfg, "2026-10-06", "westcol") == "principal"                         # vencido: todo normal
    with pytest.raises(ConfigError):
        validate({**cfg, "resumenes_extra": [{**EXTRA, "hasta": "4 de octubre"}]})
    with pytest.raises(ConfigError):
        validate({**cfg, "evento": {**cfg["evento"], "enfoque": "chisme"}})


def test_prompt_has_focus_and_extras_only_when_active(cfg):
    plain = prompts.master_prompt(cfg, "2026-09-29")
    assert "{{" not in plain and "Resúmenes extra" not in plain and "Enfoque de hoy" not in plain
    cfg["evento"]["enfoque"] = "mixto"
    cfg["resumenes_extra"] = [EXTRA]
    cfg = validate(cfg)
    text = prompts.master_prompt(cfg, "2026-09-29")
    assert "{{" not in text and "## Enfoque de hoy: mixto" in text and "machistas o polémicos" in text
    assert "**Westcol IRL** (`id`: `westcol_irl`)" in text and "CEO de Nu" in text and "resumenes_extra" in text
    assert "Resúmenes extra" not in prompts.master_prompt(cfg, "2026-10-10")               # ya venció
    grok = prompts.grok_prompt(cfg, "2026-09-29")
    assert "Fuera del torneo: Westcol (Westcol IRL)" in grok and "{{" not in grok


def _cands():
    return [{"id": 1, "slug": "westcol", "resumen": "westcol_irl", "start_ts": 0.0, "end_ts": 100.0, "duracion": 100.0},
            {"id": 2, "slug": "gearofnos", "resumen": "principal", "start_ts": 0.0, "end_ts": 100.0, "duracion": 100.0}]


def _event(cid):
    return {"candidato_id": cid, "inicio": 10, "fin": 40, "momento_clave": 30, "narracion": "Luego pasó algo raro.",
            "tipo_evento": "otro", "cita_inicio": 25, "cita_fin": 40, "prioridad": 3}


def test_validation_keeps_each_summary_with_its_candidates(cfg):
    cfg["resumenes_extra"] = [EXTRA]
    cfg = validate(cfg)
    raw = {"titulo_video": "T",
           "guion": [{"tipo": "clip", "candidato_id": 1, "inicio": 0, "fin": 60},
                     {"tipo": "clip", "candidato_id": 2, "inicio": 0, "fin": 60}],
           "resumen_tiktok": [_event(1), _event(2)], "caption_resumen_tiktok": "DedSafio",
           "resumenes_extra": [{"id": "westcol_irl", "resumen_tiktok": [_event(1), _event(2)],
                                "tiktok_contadores": [{"id": "polemicas", "etiqueta": "POLÉMICAS", "icono": "rayo"}],
                                "tiktok_intro": "Westcol en Brasil: 2 polémicas.", "caption_resumen_tiktok": "IRL"}]}
    d, warnings = brain.validate_decision(cfg, raw, _cands())
    assert [g["candidato_id"] for g in d["guion"]] == [2]                     # el IRL no va en YouTube
    assert [e["candidato_id"] for e in d["resumen_tiktok"]] == [2]
    ex, = d["resumenes_extra"]
    assert (ex["id"], ex["nombre"], ex["caption_resumen_tiktok"]) == ("westcol_irl", "Westcol IRL", "IRL")
    assert [e["candidato_id"] for e in ex["resumen_tiktok"]] == [1]           # solo sus candidatos
    assert ex["tiktok_contadores"][0]["etiqueta"] == "POLÉMICAS"
    assert any("resumen extra" in w for w in warnings)
    # Si Claude no lo arma, se avisa (y el resto sigue).
    d2, w2 = brain.validate_decision(cfg, {**raw, "resumenes_extra": []}, _cands())
    assert d2["resumenes_extra"] == [] and any("no armó el resumen extra" in w for w in w2)


def test_without_extras_everything_is_one_summary(cfg):
    cands = [{**c, "resumen": "principal"} for c in _cands()]
    d, _w = brain.validate_decision(cfg, {"titulo_video": "T", "guion": [
        {"tipo": "clip", "candidato_id": 1, "inicio": 0, "fin": 60}], "resumen_tiktok": [_event(1), _event(2)]}, cands)
    assert len(d["guion"]) == 1 and len(d["resumen_tiktok"]) == 2 and d["resumenes_extra"] == []


def test_session_page_lists_every_tiktok_summary(cfg, db, tmp_path, store):
    from clipmax.config import session_dir
    from clipmax.scheduler import SessionManager
    from clipmax.web.app import create_app

    cfg = store.get()
    s = db.get_or_create_session("2026-09-29")
    folder = session_dir(cfg, "2026-09-29")
    (folder / "resumen_tiktok_2026-09-29.mp4").write_bytes(b"x")
    (folder / "resumen_tiktok_2026-09-29_westcol_irl.mp4").write_bytes(b"x")
    brain.save_decision(cfg, db, s, {"titulo_video": "T", "guion": [], "caption_resumen_tiktok": "Día 5 #DedSafio",
                                     "resumenes_extra": [{"id": "westcol_irl", "nombre": "Westcol IRL",
                                                          "caption_resumen_tiktok": "Westcol en Brasil #irl"}]}, "api")
    html = create_app(store, db, SessionManager(store, db)).test_client().get("/sesion/2026-09-29").data.decode()
    assert "Resumen para TikTok · Westcol IRL" in html and "resumen_tiktok_2026-09-29_westcol_irl.mp4" in html
    assert 'data-texto="Westcol en Brasil #irl"' in html and 'data-texto="Día 5 #DedSafio"' in html

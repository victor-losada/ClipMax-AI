# ClipMax · Clips automáticos para directos de Kick

**Detecta reacciones del chat mientras grabas y convierte los mejores momentos en clips verticales con subtítulos.**

ClipMax es una aplicación de código abierto para Windows escrita en Python. Desde un panel local puedes gestionar varios canales, revisar clips durante la transmisión y preparar un resumen al cierre.

[Demo local](#demo-local) · [Instalación](docs/INSTALACION_WINDOWS.md) · [Formatos de salida](docs/CLIPS_TIKTOK.md) · [Licencia MIT](LICENSE) · [English](#english)

## Qué puedes crear

| Formato | Cuándo | Resultado |
| --- | --- | --- |
| Clip vertical | Durante el directo | Un corte breve con subtítulos para revisar y compartir. |
| Selección de momentos | Al cierre | Clips individuales y textos sugeridos para TikTok. |
| Resumen vertical | Al cierre | Hasta cuatro minutos con narración. |
| Resumen multicanal | Al cierre | Montaje largo que alterna perspectivas de distintos canales. |

## Demo local

1. Descarga y descomprime el proyecto. Instala Python 3.12 en Windows y marca **Add Python to PATH**.
2. Ejecuta `instalar.bat` para preparar las dependencias y herramientas de video.
3. Ejecuta `demo.bat` para probar el flujo con datos sintéticos. Abre [el panel de demostración](http://127.0.0.1:5001) mientras se ejecuta.
4. Para trabajar con material propio, ejecuta `iniciar.bat` y abre [el panel principal](http://127.0.0.1:5000).

## Antes de grabar

La configuración y los guiones de ejemplo se diseñaron para el evento Desafío 4. Para adaptar ClipMax a tu evento, cambia los canales, la pareja principal, las instrucciones editoriales y el horario. La programación automática viene desactivada en esta distribución.

Usa únicamente transmisiones que tengas permiso de grabar y reutilizar. Revisa los clips antes de publicarlos. Mantén el panel en localhost y guarda tus claves en `.env`. Los servicios externos pueden recibir fragmentos de texto o transcripciones y generar cargos. Revisa la configuración antes de habilitarlos.

## English

ClipMax is an open-source Python app for Kick livestream highlights on Windows. It uses chat spikes and cross-channel mentions to identify moments, Whisper for transcription and FFmpeg for editing. Review vertical clips during a stream or generate a narrated recap afterwards. Claude-assisted editing is optional. Run `instalar.bat` and then `demo.bat` to explore the app with synthetic data.

## Configuración de referencia

ClipMax graba a los streamers del **Desafío 4** a la hora del evento, detecta sin modelos entrenados los momentos con más hype (picos de chat, menciones cruzadas y lo que se comenta en X) y deja que **Claude** decida qué es *lore*: sobre todo el **chipeo entre Westcol y Gear of Nos**. Con eso escribe el guion y los cortes, y **ffmpeg** monta un resumen diario de 10–20 minutos más un documento con los mejores momentos y captions para TikTok.

El resumen se edita en estilo **"Eufonía"**: montaje coral con las voces al frente, gancho en frío, zoom a la cara en las emociones y al texto que las provocó, captions de frases clave y rótulos pixel ([docs/ESTILO_EDICION.md](docs/ESTILO_EDICION.md)).

Mientras graba, además, arma **clips verticales para TikTok** que descargas desde el Panel. Al cierre deja un **resumen vertical para TikTok de máximo 4 minutos**, narrado en off con voces neuronales de Microsoft (gratis), con contadores, flashes y citas de los streamers ([docs/CLIPS_TIKTOK.md](docs/CLIPS_TIKTOK.md)). Si un streamer sale del evento unos días (p. ej. un IRL), un **resumen extra** temporal le arma su propio TikTok con enfoque de humor y polémica.

El procesamiento principal se ejecuta localmente (ffmpeg, yt-dlp, whisper.cpp, SQLite, Flask). La API de Claude se factura por separado, con un tope mensual (por defecto $10), o puedes usar el **modo manual**, que genera un texto para pegar en claude.ai y no gasta API.

```
15:00 ─► graba N streams (MP4 por streamer) + lee sus chats + escucha a la pareja en vivo
cierre ─► candidatos puntuados ─► whisper ─► Claude (guion + cortes) ─► ffmpeg ─► resumen + reporte + clips TikTok
```

## Documentación

- [Arquitectura y plan de implementación](docs/ARQUITECTURA.md): módulos, algoritmo de detección, costos, decisiones y riesgos.
- [Instalación paso a paso en Windows](docs/INSTALACION_WINDOWS.md)
- [Prompt maestro y flujo diario con claude.ai](docs/PROMPT_MAESTRO.md). El prompt está en [`prompts/prompt_maestro.md`](prompts/prompt_maestro.md).
- [Contexto del día desde X (Grok, pegar, cuándo)](docs/CONTEXTO_X.md)
- [Clips para TikTok: en vivo, mejores momentos y resumen vertical](docs/CLIPS_TIKTOK.md)
- Sincronía: Sesión → "Diagnóstico de sincronía" (o `python -m clipmax diagnostico`) mide si la voz y la imagen quedan alineadas en tu equipo.
- [Configuración de ejemplo comentada](config.example.yaml)

## Estructura

```
clipmax/
  config.py        configuración validada (config.yaml)
  db.py            SQLite: sesiones, partes, chat, transcripciones, señales, momentos, costos
  kick.py          API de Kick (curl_cffi pasa Cloudflare) + selección de variante HLS
  recorder.py      grabación ffmpeg -c copy a .ts por partes -> MP4 por streamer
  chat.py          chat de Kick por Pusher: actividad, hype, menciones
  mentions.py      alias con límites de palabra + coincidencia difusa
  transcriber.py   whisper.cpp en vivo (pareja) y por candidato
  xcontext.py      contexto de X: manual / API / búsqueda web de Claude
  detector.py      picos (z-score robusto), menciones, sincronía -> momentos
  prompts.py       material del día + esquema JSON de salida
  brain.py         Claude: salida estructurada, fallback, presupuesto, modo manual
  editor.py        ffmpeg: silencios, encuadres, títulos, tarjetas, concat
  liveclips.py     clips verticales para TikTok mientras se graba (Claude Haiku o reglas)
  tiktok_recap.py  resumen TikTok narrado (ficha vertical: contadores, flashes, impacto, citas)
  narrator.py      narrador en off: voces de Microsoft (edge-tts) o Piper; pausas cortas, tiempos por palabra
  style.py         director de efectos: emociones, textos que provocan reacciones, zooms y captions
  montage.py       montaje del resumen en estilo Eufonía (gancho, sting, bloques, pantalla final)
  diagnostic.py    diagnóstico de sincronía audio/video con las grabaciones reales
  cards.py tts.py  gráficos (Pillow) y voz local opcional
  report.py        resumen .md/.html con captions
  pipeline.py      post-proceso por pasos, reanudable
  scheduler.py     horario, sesión en vivo, anti-suspensión, reanudación
  web/             interfaz Flask
  demo.py          demo de punta a punta con datos sintéticos
prompts/prompt_maestro.md   prompts/estilo_eufonia.md   prompts/estilo_clasico.md
prompts/clip_vivo.md   prompts/grok_contexto_x.md
assets/fonts/      Titan One y Press Start 2P (OFL)
arrancar.py        lanzador de los .bat (verifica la carpeta clipmax y ejecuta python -m clipmax)
tests/             pruebas automatizadas (incluye grabación y render reales con ffmpeg)
```

## Pruebas

```bat
.venv\Scripts\activate
pip install pytest
python -m pytest -q
```

## Licencia

El código propio se distribuye bajo la [licencia MIT](LICENSE). Las fuentes incluidas conservan sus licencias originales [Press Start 2P](assets/fonts/OFL-pressstart2p.txt) y [Titan One](assets/fonts/OFL-titanone.txt). Las herramientas, modelos y servicios externos tienen sus propias condiciones. La licencia del código no concede derechos sobre las transmisiones de terceros.

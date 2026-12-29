# ClipMax · Clips automáticos para Kick

**Encuentra los momentos que hicieron reaccionar al chat sin revisar horas de directo.** ClipMax graba varios canales de Kick, identifica picos de mensajes y menciones entre streamers, y prepara clips verticales para TikTok y un resumen multicanal.

**[Descargar para Windows](https://github.com/victor-losada/ClipMax-AI/archive/refs/heads/master.zip)** · [Probar la demo](#demo-local) · [Ver resultados](docs/demo/README.md) · [English](#english) · [Licencia MIT](LICENSE)

[![Dos chats simulados con cuatro fragmentos candidatos marcados en naranja](docs/demo/chat.svg)](docs/demo/README.md)

En esta prueba, ClipMax detectó **cuatro fragmentos en dos canales**. El chat del canal B llegó a 67 mensajes en cinco segundos. Las franjas naranjas incluyen lo que pasó antes y después de cada pico para que puedas revisar el contexto.

## Qué obtienes

| Momento | Resultado |
| --- | --- |
| Durante el directo | Clips verticales con subtítulos dinámicos que puedes revisar y descargar mientras continúa la grabación. |
| Al terminar | Selección de clips individuales con propuestas de texto y hashtags para TikTok. |
| Para contar la historia del día | Un resumen que alterna perspectivas entre canales y una opción de resumen vertical narrado de hasta cuatro minutos. |

## Demo local

Prueba el flujo sin conectar una cuenta de Kick ni gastar créditos de Claude. Necesitas Windows y Python 3.12 con **Add Python to PATH** activado.

1. Descarga el ZIP del código fuente y extrae la carpeta completa.
2. Ejecuta `instalar.bat` para preparar el entorno y descargar las herramientas de video. Consulta la [guía de instalación](docs/INSTALACION_WINDOWS.md) si aparece un error.
3. Ejecuta `demo.bat`. Espera a que termine el montaje y se abra el [panel de demostración](http://127.0.0.1:5001). El video usa patrones de prueba y el chat es simulado.
4. En **Sesiones**, abre la sesión de prueba. Compara los **Candidatos** con el video de **Resultados**.

Para volver a abrir la demo sin procesar los videos otra vez, ejecuta estos comandos desde la carpeta del proyecto en el símbolo del sistema de Windows.

```bat
.venv\Scripts\activate.bat
python arrancar.py demo --ver --sin-generar
```

## Tu primer directo

Ejecuta `iniciar.bat` y abre el [panel principal](http://127.0.0.1:5000). La demo guarda sus archivos por separado. La configuración de ejemplo está adaptada al Desafío 4. Cambia los canales, los alias, la pareja principal, las instrucciones editoriales y el horario para tu evento. La grabación programada viene desactivada.

**Procesamiento y costos.** FFmpeg monta el video y Whisper transcribe el audio localmente. Puedes usar el modo manual para exportar el material e importar una decisión editorial. Si habilitas la API de Claude, revisa el presupuesto y qué información compartes con servicios externos. La API se factura por separado.

Usa transmisiones que tengas permiso para grabar y reutilizar. Mantén el panel en localhost y guarda tus claves en `.env`. Revisa los cortes antes de publicarlos.

## English

ClipMax is an open-source **Kick stream recorder and automatic highlight generator** for Windows. It uses chat spikes and cross-channel mentions to find candidate moments. Review vertical TikTok clips during a livestream or edit a multi-stream recap afterwards. Python, FFmpeg and Whisper handle the local workflow. Claude-assisted editing is optional.

[Download the source ZIP](https://github.com/victor-losada/ClipMax-AI/archive/refs/heads/master.zip), extract it and run `instalar.bat` followed by `demo.bat`. The demo uses synthetic footage, simulated chat and a preset edit. It requires neither a Kick login nor a paid API key.

## Participa

¿Encontraste un problema? [Abre un informe](https://github.com/victor-losada/ClipMax-AI/issues/new) con tu versión de Windows, el paso que falló y el mensaje de error. Elimina claves, mensajes privados y rutas personales antes de compartirlo. Si ClipMax te resulta útil, puedes darle una ⭐ en GitHub.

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

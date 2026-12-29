# ClipMax en acción

Dos canales simulados, seis minutos por canal y cuatro fragmentos candidatos. Esta prueba usa patrones de color, mensajes ficticios y una transcripción preparada. Los nombres y las frases forman parte del ejemplo. Las imágenes no proceden de un directo real.

## Qué detectó el programa

![Mensajes por intervalo de cinco segundos y ventanas de revisión](chat.svg)

Cada barra mide los mensajes de cinco segundos. Las franjas naranjas indican qué intervalos propuso revisar ClipMax. Alrededor del minuto dos, el canal A reacciona primero y el B poco después. Al superponer los intervalos puedes ver las dos perspectivas del mismo momento.

| Prioridad | Canal | Inicio aproximado | Fin aproximado |
| --- | --- | --- | --- |
| 1 | B | 01:05 | 02:54 |
| 2 | A | 01:08 | 02:48 |
| 3 | B | 03:18 | 04:57 |
| 4 | A | 04:03 | 05:57 |

## Cómo se ven los clips

| Encuadre de cámara | Cámara y juego |
| :---: | :---: |
| ![Recorte vertical con subtítulos dinámicos](clip.gif) | ![Recorte vertical con cámara superior y juego debajo](split.gif) |

Cada GIF muestra tres segundos sin audio. El bloque de color representa la cámara del streamer. Los archivos originales son MP4 de 1080 × 1920 píxeles.

## Archivos generados

| Salida | Duración | Resolución |
| --- | ---: | --- |
| Clip 1 | 10,9 s | 1080 × 1920 |
| Clip 2 | 42 s | 1080 × 1920 |
| Resumen multicanal | 3 min 48 s | 1280 × 720 |
| Resumen vertical | 1 min 52 s | 1080 × 1920 |

La demo también produjo un informe en HTML y Markdown. En esta ejecución el resumen vertical usó texto en pantalla porque el narrador no estaba instalado.

## Repite la prueba

Sigue la [instalación en Windows](../INSTALACION_WINDOWS.md) y ejecuta `demo.bat`. También puedes usar `python arrancar.py demo --ver` con el entorno activado. Los resultados quedan en `data_demo/sesiones/`, dentro de la carpeta de la fecha.

Esta ejecución se hizo en Linux con FFmpeg y la decisión editorial de ejemplo. Permite comprobar el montaje sin emitir en Kick ni llamar a la API de Claude. La transcripción simulada no mide la precisión de Whisper.

[Volver a ClipMax](../../README.md)

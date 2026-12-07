# REVIEW — Barranquilla · Arquitectura del tiempo (Edición V2 Antimonotonía · 90,0 s · 9:16 y 16:9)

## 1. Decisiones creativas y codiseño multi-modelo (Claude CLI + Opus 5.5 Alto)

- **Diagnóstico de la versión anterior (V1):** En V1, cerca de 75 de los 90 segundos repetían el mismo plano medio de maqueta con pedestal circular beige y la misma caja oscura flotante en una esquina. La narrativa funcionaba, pero la superficie visual resultaba uniforme.
- **Sistema V2 de 5 tratamientos gráficos alternados (`A · C · B · D · C · E · A · B · D`):** Codiseñado en dos rondas con `/Users/nestor/.local/bin/claude --model opus --effort high` ([OPUS_VISUAL_V2.md](./OPUS_VISUAL_V2.md) y [OPUS_VISUAL_V2_FINAL.md](./OPUS_VISUAL_V2_FINAL.md)), ningún par de escenas consecutivas repite superficie, geometría ni temperatura cromática:
  - **A — Afiche cinético bicolor (`#B84A32` coral + `#131C2B` tinta):** Escena 1 (`0–8 s`, odómetro sangrado `1871` y zoom por el ojo inferior del `8`) y Escena 7 (`61–71 s`, video vivo de Teatro Rex y Edificio García dentro de máscaras tipográficas gigantes `1935` a `1939` que abren a ventana heroica).
  - **B — Pliego de catálogo y lámina de alzado en papel caliza (`#F2E9D8` + `#131C2B` + `#7A2E1E`):** Escena 3 (`18–31 s`, díptico Antigua Aduana y Banco Dugand con cotas de arquitecto a 45° y pase de página que invierte la maquetación en `16:9`) y Escena 8 (`71–85 s`, lámina completa con cota temporal `1939 — s. XX — 1961` y 12 lamas verticales de quiebrasol que giran para revelar la Caja Agraria de 1961).
  - **C — Cine monumental sin pedestal (`#0B1220`):** Escena 2 (`8–18 s`, banda inferior en `9:16` / tercio izquierdo en `16:9` con Montoya y San Nicolás) y Escena 5 (`38–49 s`, tercio derecho invertido en `16:9`, plano arquitectónico dorado dibujándose sobre la piscina del Hotel El Prado y barrido con `data-motion-blur="on"` hacia el Estadio Romelio Martínez en el tiempo fuerte `t = 44,0 s`).
  - **D — Dossier cartográfico táctico (`#0F3A3C` + compás dorado):** Escena 4 (`31–38 s`, ascenso vivo por la Carrera 54 con coordenadas WGS84 reales y salida en iris desde la chincheta de El Prado) y Escena 9 (`85–90 s`, constelación encendida de las 13 paradas, tesis editorial, sello de Grupo Sentidos, URL y crédito de 1929).
  - **E — Tríptico déco en campo Oro Solar (`#E5AA3E` + `#131C2B`):** Escena 6 (`49–61 s`, tres paneles verticales troquelados en zigurat para el estallido simultáneo de 1935–1937 —Scadta, Intendencia Fluvial y Teatro Colón— junto a un disco Brunswick de 78 rpm girando a `468°/s` que rebobina de `1937` a `1935` en la transición).
- **Re-filmación 3D WebGL sin pedestal (`tools/video/capture_3d_footage.mjs`):** Se eliminaron los anillos concéntricos de plato giratorio y el borde circular del pedestal, regrabando 14 tomas con variedad radical de lente y altura: contrapicados de calle (`3,5°–8°`), picado cenital de patio (`39°–32°`) sobre la piscina de El Prado, escorzo rasante de la columnata corintia del Dugand y rasante rítmico de los quiebrasoles de concreto de la Caja Agraria.
- **Líneas argumentales descartadas:** Se descartó una cronología lineal uniforme de 13 tarjetas idénticas y se descartó mantener todo el metraje de la Escena 7 encerrado únicamente en los trazos del número (se optó por una coreografía en dos tiempos —máscara tipográfica gigante seguida de apertura a ventana arquitectónica— para garantizar que la marquesina del Rex y la esquina escalonada del García se lean con nitidez también en teléfono).

## 2. Qué se midió y qué se revisó visualmente

- **Medido automáticamente:**
  - `hyperframes lint`: `0` errores y `0` advertencias en `vertical-9x16` y `horizontal-16x9`.
  - `hyperframes check --strict`: `EXIT_CODE = 0` en ambos formatos (`0` errores de layout, `0` solapamientos, `0` violaciones de contraste —todos los pares aprobados miden entre `7,6:1` y `15,5:1` WCAG AAA—, `0` textos bajo el piso mínimo de `30 px` en `9:16` y `29 px` en `16:9`, `0` `dead_stretch`, `0` `first_frame_empty`).
  - `ffprobe` y `hyperframes audio`: duración exacta `90,000 s` (`2700` fotogramas a `30 fps`), resoluciones nativas `1080×1920` y `1920×1080`, sonoridad integrada dentro de norma (`~ -15,3 LUFS`, `0` clipping).
- **Inspeccionado visualmente:**
  - Hoja de calibración y auditoría de las 20 capturas WebGL (`v2_footage_contact_sheet.jpg`). En esa revisión se detectó que en `9:16` la proa del Romelio Martínez y el rótulo `REX` quedaban cerca del borde derecho en el segundo inicial; se corrigieron con `offX9` en `t06-romelio.mp4` y `t10-rex.mp4` y se verificaron de nuevo a `45,2 s` y `63,0 s`.
  - Hojas completas `review-beats-1/2.jpg`, `review-phone-1/2.jpg` (`360 px`), tiras de corte `review-seam-01..08.jpg` y fotogramas decodificados de ambos MP4 finales.
- **No verificado acústicamente por oído humano:** El empalme musical de *«Viva el Carnaval»* (1929) y la mezcla de efectos se midieron numéricamente (`LUFS`, picos y envolvente RMS), no por escucha directa.

## 3. Punto más exigente y posible evolución futura

- El plano más denso es la **Escena 6 (Tríptico déco, `49–61 s`)** en formato `9:16`, donde conviven tres paneles verticales en zigurat con el disco de 78 rpm y la ficha activa. Se resolvió limpiando los pies intermedios para concentrar toda la lectura en el bloque junto al disco (`>= 30 px`). Con más metraje (p. ej. una versión de 2 minutos), cada uno de los tres edificios de 1935–1937 podría abrirse momentáneamente a sangre antes de volver al tríptico.

# REVIEW — Videos de lanzamiento «Barranquilla · Arquitectura del tiempo» (9:16 y 16:9)

## 1. Decisiones creativas y opciones descartadas
- **Historia ejecutada:** **Opción C — *Trece edificios, cuatro cielos*** (tipografía cinética monumental en `Piazzolla` + `Jost` sobre bloques cromáticos sólidos de `environment.js`, alternando al pulso con tomas 3D WebGL reales de 5 edificios emblemáticos con los nuevos fondos 4K creados con Codex CLI, prueba real de la interfaz y el mapa real de Barranquilla, clímax en Hotel El Prado y cierre construido con el emblema vectorial de **Grupo Sentidos**).
- **Banda sonora integrada:** **Viva el Carnaval — Ángel María Camacho y Cano, canta Alcides Briceño (1929)**, tramo rítmico más vivo (`49,5 s → 73,7 s`, normalizado a `-15 LUFS / -1 dBTP` con fundidos suaves) mezclado con efectos sutiles de transición.
- **Historias documentadas pero no construidas** (en `STORYLINES.md`): Opción A (*Un solo pedestal, cien años de cielo*) y Opción B (*Del río al concreto*).

## 2. Hallazgos detectados y corregidos en revisión
- **P0 (Fondos 3D en web y metraje):** eliminadas por completo las palmeras procedimentales tipo flor (`pow(abs(sin(ang * 3.5 + pc)), 0.6)`) y los bloques grises del shader `SKY_FRAG` en `environment.js`; generados nuevos recursos panorámicos 4K sin costura con **Codex CLI** (`barranquilla-horizon.png` vectorial rasterizado en Chrome, `caribbean-clouds.png` FBM volumétrico y `pedestal-stone.png` travertino coralino) y re-capturados los 10 clips 3D limpios.
- **P0 (Mapa real de Barranquilla):** reemplazado el SVG esquemático con río dibujado por una base cartográfica real de Barranquilla (`barranquilla-map.webp`, `133,8 KB`, Esri/OpenStreetMap en proyección Web Mercator exacta `560×360`) y re-capturadas las placas UI en ambos formatos.
- **P0 (Rebordes laterales propios de IA y copia):** eliminados todos los `border-left` / `border-right` de acento en `.focus-note` (web) y en todas las escenas de `vertical-9x16` y `horizontal-16x9`, y reemplazada la frase de clímax por **«Un siglo de Barranquilla, edificio por edificio»** (sin referencia forzada al río).
- **P1 (`04-climax.html`):** placa de clímax ubicada en el cielo dorado superior (`top: 290px` en 9:16 y `top: 76px` en 16:9) para dejar el patio y la piscina turquesa de Hotel El Prado 100 % libres.

## 3. Qué se midió, qué se inspeccionó y qué no se escuchó
- **Medido automáticamente (`hyperframes check --json`):** ambos proyectos aprobaron con `ok: true` (**0 errores** de lint, runtime, layout, contraste, craft y audio).
- **Inspeccionado visualmente:** placas reales del mapa y los fondos 4K en web + fotogramas decodificados de ambos MP4 finales (`0.2 s`, `13.8 s`, `18.0 s`, `22.2 s`).
- **Audio (medido, no escuchado):** verificado con `ffprobe` y `hyperframes audio --json` (presencia de *Viva el Carnaval (1929)* + SFX, `0` clips saturados, niveles en rango; **medido, no escuchado**).

## 4. Toma más débil y mejora futura
- En `03-prueba.html` (`11.5–16.0 s`), la transición del enfoque 3D al mapa real usa dos placas de alta resolución con clic animado; si más adelante quieres grabarlo como video continuo del puntero moviendo el 3D en tiempo real, ese tramo puede hacerse aún más orgánico.

## 5. Advertencias conservadas a propósito
- `nested_media_start_basis_ambiguous` (avisos informativos en `scene-hook` / `scene-actos`): los `<video>` internos usan `data-start` local a su sub-composición intencionalmente para alternar con las placas tipográficas.

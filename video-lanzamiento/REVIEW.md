# REVIEW — Películas documentales de 90 s «Barranquilla · Arquitectura del tiempo» (9:16 y 16:9)

## 1. Colaboración multimodelo y decisiones creativas
- **Dirección de arte GLSL y guion editorial con Claude Opus 5.5 (`claude-opus-5-5`)**:
  - Diseñó la proyección esférica `lsCard` sin deformación (`stretch = 1.00×` exacto en cualquier elevación mediante corrección meridiana `cos(el)`, véase [OPUS_SKY_CRITIQUE.md](file:///Users/nestor/Documents/barranquilla-arquitectura-del-tiempo/video-lanzamiento/OPUS_SKY_CRITIQUE.md)) y el guion documental completo de **90,0 s** (9 escenas modulares con los **13 edificios** y los **4 actos**, véase [GUION_90S.md](file:///Users/nestor/Documents/barranquilla-arquitectura-del-tiempo/video-lanzamiento/GUION_90S.md)).
- **Activos pictóricos con transparencia real en Codex (`image_gen`)**:
  - Generados en `1536×1024` RGBA (`hasAlpha: yes`) con `image_gen` nativo de Codex y depurados contra halos blancos en bordes alfa: `caribbean-clouds.png` (cúmulos alisios en gouache), `barranquilla-horizon.png` (costa lejana del delta del Magdalena en acuarela arquitectónica), `barranquilla-palms.png` (palmas reales *Roystonea regia* y cocoteros) y `barranquilla-palms-b.png` (variante alterna barrida por los alisios con uvita de playa).
- **Cero marcos `inframe` diminutos y ritmo de 1:30 (`90,0 s`)**:
  - Eliminado por completo el marco pequeño de teléfono sobre fondo vacío: las 9 escenas ocupan el 100 % del lienzo en `9:16` (`1080×1920`) y `16:9` (`1920×1080`), incluyendo el vuelo de 13 s a sangre completa sobre el mapa real de calles (`04-mapa.html`, con polilíneas reales `MAP_ROUTE_LEGS` de Zona Portuaria a El Prado) y la consola interactiva en macro `1,8×` sobre el Edificio García vivo (`07-interfaz.html`).
- **Banda sonora de época empalmada al pulso**:
  - *«Viva el Carnaval»* (1929), danzón de Ángel María Camacho y Cano cantado por Alcides Briceño: tramo continuo `0,0–85,2 s` fundido en pulso con la cadencia final auténtica del disco Brunswick (`85,0–90,0 s`, `-14,7 LUFS`, `0` clipping).

## 2. Verificación automática y visual
- **Web (`recorrido-narrativo/`)**: `47/47` pruebas automatizadas (`node --test recorrido-narrativo/tests/*.test.mjs`) y **0 hallazgos** en `impeccable detect --json` estático y en vivo (`index.html`, `modelos.html` y `edificio-garcia.html`).
- **HyperFrames (`hyperframes check --json`)**:
  - `vertical-9x16`: `ok: true` · `runtime: 0 errores / 0 avisos` · `craft: 0 errores / 0 avisos` · `audio: 0 errores / 0 avisos`.
  - `horizontal-16x9`: `ok: true` · `runtime: 0 errores / 0 avisos` · `craft: 0 errores / 0 avisos` · `audio: 0 errores / 0 avisos`.
- **Hojas de contacto y MP4 finales**: inspeccionadas visualmente las hojas `review-beats` de ambos formatos y 6 fotogramas decodificados de cada MP4 final (`barranquilla-lanzamiento-9x16.mp4` y `barranquilla-lanzamiento-16x9.mp4`), además de `ffprobe` (`90.000000 s`, `30 fps`, H.264 + AAC 48 kHz) y `hyperframes audio --json` (**medido, no escuchado**).

## 3. Nota previa a distribución en redes
- En la web (`PRODUCT.md`) la música suena desde el reproductor embebido de YouTube; los MP4 de lanzamiento integran la grabación histórica de diciembre de 1929 de *«Viva el Carnaval»*, por lo que conviene verificar la gestión de derechos conexos/Content ID en plataformas sociales antes de pautar.

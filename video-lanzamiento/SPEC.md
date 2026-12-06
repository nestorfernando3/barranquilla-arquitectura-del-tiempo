# SPEC — Barranquilla · Arquitectura del tiempo (Edición Documental de 90 s · 1:30)

```text
GOAL:    Recorrer en 90 segundos (1:30) los cuatro actos y los trece edificios de Barranquilla entre
         1871 y 1961 —del hierro inglés ferroviario al quiebrasol modernista—, mostrando a sangre
         completa sus maquetas 3D con los nuevos cielos caribeños sin deformación, el mapa real por
         las calles de la ciudad y la interfaz viva en macro 1,8×.
OUTPUT:  HyperFrames — 2 películas nativas recompuestas (CERO recorte automático, CERO marcos inframe):
         (1) vertical-9x16:   1080 x 1920 px, 30 fps (lente descentrada vertical hacia tercio superior)
         (2) horizontal-16x9: 1920 x 1080 px, 30 fps (lente descentrada horizontal hacia dos tercios derechos)
TIME:    90.0 s x 30 fps = 2700 fotogramas en 9 escenas modulares (8 + 11.5 + 11.5 + 13 + 13.5 + 13.5 + 8 + 6 + 5 = 90.0 s).
AUDIO:   «Viva el Carnaval» (diciembre de 1929), danzón de Ángel María Camacho y Cano cantado por
         Alcides Briceño (tramo continuo 0.0–85.2 s empalmado por fundido cruzado en pulso con la
         cadencia final original de la grabación Brunswick en 85.0–90.0 s; -14.7 LUFS, 0 clipping).
LOOK:    Monografía arquitectónica cinematográfica a sangre completa + tipografía local (@font-face):
           - Display: Piazzolla (normal + itálica, pesos 450–600)
           - Ensayo / Datos / Rótulos: Jost (pesos 400–600; piso mínimo >= 30 px en 9:16 y >= 26 px en 16:9)
           - Superficies de lectura: placas editoriales oscuras de alta opacidad (>= 0.90) con borde fino
             de 1 px rgba(240,190,88,0.28), contraste WCAG >= 7:1, CERO border-left / border-right de IA.
         Zonas seguras:
           - 9:16 (1080x1920): x = 84..984 px (margen derecho >= 96 px), y = 220..1520 px (400 px libres abajo).
           - 16:9 (1920x1080): x = 110..1810 px, y = 84..996 px.
OBJECTS: 15 tomas 3D WebGL deterministas por formato (30 MP4 a 30 fps, CRF 16) capturadas con las 4 capas
         pictóricas transparentes generadas en Codex image_gen (caribbean-clouds.png, barranquilla-horizon.png,
         barranquilla-palms.png y barranquilla-palms-b.png proyectadas a escala esférica 1:1 sin estiramiento),
         mapa cartográfico real (barranquilla-map.webp + polilíneas reales MAP_ROUTE_LEGS por calles),
         consola macro 1,8× de enfoques 3D + dial de época, y emblema vectorial de Grupo Sentidos.
SHOTS (90.0 s · 13 edificios):
  01-obertura   (0.0–8.0s,   8.0s):  Alba coral de 1871 sobre Estación Montoya · «Barranquilla / Arquitectura
                                     del tiempo · 1871–1961 / Noventa años contados en fachadas.»
  02-acto-i     (8.0–19.5s,  11.5s): Acto I · El río y el riel — Estación Montoya (1871) + corte al pulso a
                                     Iglesia de San Nicolás (finales del s. XIX).
  03-acto-ii    (19.5–31.0s, 11.5s): Acto II · La puerta del Estado — Antigua Aduana (1919–1921) + cortina
                                     dorada a Banco Dugand (1920–1922).
  04-mapa       (31.0–44.0s, 13.0s): Vuelo a sangre completa (1.8×–2.35×) sobre el mapa real de calles de
                                     Barranquilla (Zona Portuaria → San Nicolás → Paseo Bolívar → Carrera 54 → El Prado).
  05-acto-iii-a (44.0–57.5s, 13.5s): Acto III · Vértigo déco (I) — Hotel El Prado (1930, palmas reales al
                                     atardecer) + cortina a Estadio Romelio Martínez (1934) + corte a Teatro Rex (1935).
  06-acto-iii-b (57.5–71.0s, 13.5s): Acto III · Vértigo déco (II) — Díptico Edificio Scadta (1935) e Intendencia
                                     Fluvial (1935) + cortina a Teatro Colón (1937) + ascenso al Edificio García (c. 1939).
  07-interfaz   (71.0–79.0s, 8.0s):  Interfaz viva en macro 1,8× sobre el Edificio García a pantalla completa:
                                     pulsos en «Torre escalonada» y «Marquesina y esquina» + dial de época («Cadetes navales», 1943).
  08-acto-iv    (79.0–85.0s, 6.0s):  Acto IV · La ciudad institucional — Díptico Palacio de Bellas Artes y Caja
                                     Agraria + expansión a cuadro completo de Caja Agraria (concurso premiado en 1961).
  09-cierre     (85.0–90.0s, 5.0s):  Grúa final sobre Caja Agraria y cielo de 1961 + tesis «Noventa años: del
                                     hierro inglés al quiebrasol de concreto.», emblema de Grupo Sentidos, CTA
                                     «Haz el recorrido · nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo»
                                     y crédito completo de «Viva el Carnaval» (1929).
BANNED:  - Marcos pequeños de teléfono o navegador flotando sobre fondo vacío (inframe diminuto).
         - Rebordes laterales de acento (border-left / border-right de estilo IA).
         - Estiramiento horizontal de nubes o palmeras en el cielo 3D.
         - Clichés promocionales o datos ajenos a recorrido-narrativo/main.js.
QA:      hyperframes check --json (ok: true, 0 errores en ambos formatos); hyperframes snapshot --review;
         ffprobe (90.000s, 1080x1920 y 1920x1080, 30 fps) + hyperframes audio + inspección visual de 6 cuadros por MP4.
```

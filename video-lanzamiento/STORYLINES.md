# Storylines — Video de lanzamiento «Barranquilla · Arquitectura del tiempo»

## Propuestas evaluadas

### Opción A — *Un solo pedestal, cien años de cielo*
- **Dispositivo y forma:** Resultado primero × Cortes por coincidencia (*match cuts*).
- **Idea:** Estación Montoya (1871) abre girando sobre el pedestal coralino; el anillo del pedestal se mantiene fijo como bisagra de *match cuts* entre edificios y horas del Caribe antes de abrir el recorrido real en pantalla.
- **Primeros 2 s:** Cuadro 0 iluminado sobre Estación Montoya en alba coral → `1871` a 0,8 s → *match cut* a Antigua Aduana (`1919`).
- **Golpes:** `gancho (match cuts) → título → prueba UI → clímax (Hotel El Prado + Caja Agraria) → tesis → cierre Grupo Sentidos`.
- **Sonido:** Pulso acústico caribeño (~110 bpm) + clics y cortes secos.

### Opción B — *Del río al concreto*
- **Dispositivo y forma:** El territorio explica la historia × Vuelo continuo sobre un solo mundo.
- **Idea:** El minimapa interactivo de Barranquilla (río Magdalena, Caño del Mercado, Paseo Bolívar, El Prado) guía la narrativa; la cámara entra dentro de cada marcador hacia el modelo 3D real.
- **Primeros 2 s:** Plano nocturno `#0d1d2b` del río Magdalena con «Barranquilla nació de un muelle» y el punto `01` abriéndose a Estación Montoya.
- **Golpes:** `río + 01 → Aduana → El Prado → Paseo Bolívar → Caja Agraria → 13 paradas → cierre Grupo Sentidos`.
- **Sonido:** Base atmosférica con percusión sobria (~100 bpm) y acentos en cada marcador.

### Opción C (SELECCIONADA) — *Trece edificios, cuatro cielos*
- **Dispositivo y forma:** Tipografía cinética que lleva el argumento × Cortes secos al ritmo.
- **Idea:** Pieza con lenguaje de cartel editorial pensada para sostenerse incluso en silencio en el *feed*: años monumentales (`1871`, `1919`, `1930`, `1935`, `1961`) y versos reales del recorrido en `Piazzolla` gigante cortan al pulso sobre bloques cromáticos extraídos de `environment.js`, intercalados con tomas 3D reales en WebGL de los edificios girando bajo sus cielos caribeños, una prueba real de la interfaz y el minimapa, el clímax de Hotel El Prado y el cierre con la marca de **Grupo Sentidos**.
- **Primeros 2 s:** `1871` monumental en crema `#fff9ee` sobre coral alba `#b84a32` + «El riel ató a Barranquilla con el mar», cortando a los `1,5 s` a la toma 3D real de la Estación Montoya.
- **Golpes:** `golpe tipográfico 1871 + Estación Montoya → ráfaga rítmica 1919/1930/1935/1961 (Actos II, III y IV, 4 cielos) → prueba en interfaz real y mapa con ruta por calles → clímax Hotel El Prado («Noventa años de Barranquilla, edificio por edificio») → cierre Grupo Sentidos, enlace y crédito musical`.
- **Formatos construidos:** `9:16` (`1080×1920`, recompuesto para zona segura móvil) y `16:9` (`1920×1080`, recompuesto para pantalla ancha editorial).
- **Sonido:** Base musical caribeña/barranquillera vía `colab-offload` (`tools/video/colab_barranquilla_music.py`, priorizando canción barranquillera del recorrido con respaldo MusicGen T4) + efectos secos de HyperFrames (`impact-bass-1/2`, `whoosh`/`whoosh-short`/`whoosh-cinematic`, `riser`, `click`, `pop`) alineados a los cortes.

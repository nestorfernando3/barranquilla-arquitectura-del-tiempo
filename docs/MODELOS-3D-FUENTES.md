# Modelos 3D — fuentes, alcance y procedencia

Este registro describe los activos que se exhiben en
`interactive-3d-temporal-map/public/models/` y `recorrido-narrativo/models/`.
Los dos directorios contienen el mismo juego byte-idéntico de trece GLB.

## Método y alcance

Los **13/13 modelos de producción** son reconstrucciones arquitectónicas
interpretativas L2 modeladas en **Blender 5.2 (`bpy` / `bmesh`)** e informadas
por fotografías de Wikimedia Commons con licencias CC BY, CC BY-SA o de dominio
público, con texturas **PBR fotogramétricas CC0** (difuso, mapa normal OpenGL y
rugosidad empaquetada ORM) provenientes de Poly Haven y mapas procedurales de
dominio público (`tools/modelgen/blender/textures/CREDITS.md`, integrados mediante
`tools/modelgen/blender/pbr_lib.py`). Cada escena declara fachada `+z`, nivel L2,
nombres semánticos, el rol de cada parte (`building` o `context`) y su evidencia
(`documented`, `inferred` o `evocative`). El validador comprueba esos metadatos
además de geometría, normales, materiales, límites, presupuesto y coincidencia
byte-idéntica de ambos destinos.

No son levantamientos arquitectónicos ni afirman precisión métrica. Las
fachadas ocultas, interiores, cubiertas no fotografiadas y detalles finos se
mantienen simplificados, inferidos o neutros. Los créditos por archivo viven en
`assets/reference-images/<slug>/credits.json`; los enlaces `sourceUrl` llevan a
la ficha de Commons donde consta la licencia.

El activo Hunyuan3D anterior de García se preserva únicamente como archivo de
proceso en `assets/model-archive/edificio-garcia-hunyuan3d.glb`. Aquella malla
histórica de 80 000 triángulos fue reemplazada y no se muestra en el atlas ni en
el recorrido; el García de producción es la escena Blender PBR L2 actual.

Los renders de estudio de alta resolución (Cycles Metal GPU, AgX, 1280×854) de
los trece edificios viven en `tools/modelgen/renders/<slug>.png` y se generan de
forma reproducible con `tools/modelgen/blender/render_studio.py`.

## Inventario validado — 2026-12-04 (13/13 Blender 5.2 + PBR CC0)

Cifras de `npm run validate:all` y auditoría `@gltf-transform/core` sobre los GLB
canónicos; KB = bytes / 1024 con una decimal. `partes` es el número de nodos de
malla semánticos (un único material PBR por nodo, 0 normales invertidas y 0
triángulos degenerados en los 13 modelos). La columna `web` es la copia que carga
el recorrido (`recorrido-narrativo/models/web/`): mallas fusionadas por rol y
material preservando `TEXCOORD_0` y todos los mapas PBR embebidos, cuantización y
compresión `EXT_meshopt_compression` (total 37.3 MB canónicos → 17.8 MB web). En
Teatro Colón hay cuatro archivos locales pero `photo-4.jpg` es una copia
byte-idéntica y acreditada de `photo-3.jpg`.

| slug | motor | fotos locales | partes | triángulos | texturas PBR | canónico | web |
|---|---|---:|---:|---:|---:|---:|---:|
| antigua-aduana | Blender 5.2 PBR | 4 | 70 | 45 828 | 21 | 3510.6 KB | 1582.1 KB |
| banco-dugand | Blender 5.2 PBR | 2 | 39 | 47 300 | 15 | 3441.1 KB | 1479.6 KB |
| bellas-artes | Blender 5.2 PBR | 2 | 70 | 42 210 | 18 | 3135.7 KB | 1466.2 KB |
| caja-agraria | Blender 5.2 PBR | 2 | 33 | 25 872 | 12 | 2218.8 KB | 1067.8 KB |
| cine-rex | Blender 5.2 PBR | 3 | 55 | 26 240 | 18 | 2324.1 KB | 1185.4 KB |
| edificio-garcia | Blender 5.2 PBR | 2 | 48 | 17 600 | 18 | 1668.8 KB | 938.9 KB |
| edificio-scadta | Blender 5.2 PBR | 2 | 36 | 24 636 | 18 | 1992.5 KB | 1076.6 KB |
| estacion-montoya | Blender 5.2 PBR | 2 | 33 | 38 458 | 18 | 3141.6 KB | 1460.4 KB |
| estadio-romelio-martinez | Blender 5.2 PBR | 4 | 35 | 33 329 | 18 | 2906.8 KB | 1487.4 KB |
| hotel-el-prado | Blender 5.2 PBR | 4 | 78 | 53 514 | 24 | 3986.9 KB | 1878.3 KB |
| iglesia-san-nicolas | Blender 5.2 PBR | 2 | 89 | 72 718 | 18 | 4504.0 KB | 1859.9 KB |
| intendencia-fluvial | Blender 5.2 PBR | 3 | 38 | 39 420 | 21 | 3587.3 KB | 1677.1 KB |
| teatro-colon | Blender 5.2 PBR | 4 (3 fuentes) | 44 | 17 318 | 21 | 1771.6 KB | 1076.0 KB |

Todos quedan ampliamente bajo el límite de 100 000 triángulos y 8 MB por activo.

## Alcance y limitaciones por edificio

### antigua-aduana

- Fuentes: cuatro vistas CC BY-SA 4.0 (`photo-1`..`photo-4`).
- Modelo (`tools/modelgen/blender/antigua-aduana.py` + `antigua-aduana.blend`):
  cuerpo neoclásico amarillo ocre de dos plantas con estuco PBR, catorce pilastras
  gigantes con basas y capiteles de roseta, doce vanos simétricos por ala con
  balconcillos torneados, rejas, lucernarios y guardapolvos metálicos acanalados
  oscuros inclinados sobre ménsulas; pórtico central tetrástilo (cuatro columnas
  colosales con tercio inferior blanco acanalado en 18 estrías más dos antas),
  inscripción en relieve `ADMINISTRACION DE LA ADUANA`, frontón denticulado y
  áticos esquineros acanalados; galería baja oriental de cinco tramos y pabellón
  esquinero ochavado coronado por tambor octogonal, cúpula ocre de ocho nervios
  blancos y linterna de óculos; andén urbano de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender con
  vanos perforados reales, pórtico tetrástilo fiel a `photo-3`/`photo-4`, cúpula
  nervada y mapas PBR (`stucco`, `stone`, `wood`, `corrugated`, `metal`, `paving`).
- Corrección: no contiene ninguna torre de reloj central no documentada.
- Limitaciones: zaga, interiores y cubierta posterior permanecen neutros/inferidos.

### banco-dugand

- Fuentes: dos vistas CC BY-SA 4.0 acreditadas (`photo-1` fachada templo
  corintio/jónico y detalle exterior `photo-4`; no se extrapola el interior).
- Modelo (`tools/modelgen/blender/banco-dugand.py` + `banco-dugand.blend`):
  escalinata de tres peldaños, ocho columnas clásicas gigantes en cuatro pares
  gemelos con basas áticas, tercio inferior acanalado (20 estrías), collarín
  foliado, fuste superior almohadillado y capiteles jónico-scamozzi con volutas;
  pórtico retranqueado con artesonado de doce casetones, portal central con
  puertas de madera PBR, dintel denticulado y escudo en frontón partido con
  volutas; entablamento horizontal con medallones, guirnaldas, dentículos,
  modillones y balaustrada de 32 balaustres con acróteras; andén de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender con mapas PBR
  de piedra caliza, estuco, madera, metal y pavimento.
- Limitaciones: interiores, medianeras ocultas y cubierta no visibles en foto
  permanecen neutros o marcados como `inferred`.

### bellas-artes

- Fuentes: dos vistas CC BY-SA 4.0 / CC BY 3.0 (`photo-1`, `photo-2`).
- Modelo (`tools/modelgen/blender/bellas-artes.py` + `bellas-artes.blend`):
  palacio neocolonial simétrico de dos plantas y once vanos (`3 + 5 + 3`) en
  estuco crema con recercos, arquivoltas y cornisas en ocre dorado; pórtico
  central sobre escalinata de cinco peldaños con cuatro pares de columnas toscanas,
  puertas de caoba con cuarterones y montantes enrejados, cartelas clásicas e
  inscripción `FACULTAD DE BELLAS ARTES`, coronado por balconada balaustrada;
  friso superior `UNIVERSIDAD del ATLANTICO`, medallones ovalados, loggias
  laterales abiertas en doble altura con arcos de medio punto y retornos laterales;
  cubierta a cuatro aguas en teja española PBR con limatesas y cumbrera; jardín y
  sendero adoquinado de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción completa en Blender con
  arquerías abiertas reales, inscripciones 3D y mapas PBR de estuco, teja, madera,
  piedra y adoquín.
- Limitaciones: año exacto y autoría siguen abiertos; zaga e interiores quedan
  simplificados como `inferred`.

### caja-agraria

- Fuentes: dos vistas de dominio público (`photo-1`, `photo-2`, Jdvillalobos 2008)
  del muro-relieve ciego y del costado nervado de hormigón.
- Modelo (`tools/modelgen/blender/caja-agraria.py` + `caja-agraria.blend`):
  fachada monumental ciega de 26 columnas escalonadas de placas biseladas de
  piedra caliza PBR en cinco profundidades de relieve con sus dos respiraderos
  técnicos altos y remate escalonado en dos peldaños; costado nervado documentado
  de hormigón PBR con nueve losas horizontales voladas, siete vanos profundos con
  costillas verticales, vidrieras retranqueadas y galería de ático; caseta técnica
  y seis mástiles de antenas en azotea; plazoleta adoquinada de contexto con
  bandas ocre diagonales, desagües frontales, bancas de hormigón y faroles dobles.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender con
  placas individuales biseladas en piedra PBR y costado nervado profundo.
- Limitaciones: reconstrucción evocativa; no hay foto libre de la fachada
  principal sobre el Paseo de Bolívar ni del acceso bancario, y los costados no
  fotografiados quedan como masa modernista neutra (`inferred`/`evocative`).

### cine-rex

- Fuentes: `photo-1` (restauración 2020) y `photo-2` (2007), CC BY-SA 4.0 /
  dominio público (`photo-3` se descarta por corresponder al Cine Rex de
  Concepción, Chile).
- Modelo (`tools/modelgen/blender/cine-rex.py` + `cine-rex.blend`): esquina
  curva art déco de Manuel Carrerá (1935) en estuco crema, coral y turquesa PBR
  con pórtico curvo retranqueado de cuatro persianas acanaladas y columna circular
  central de basa facetada coral y capitel escalonado turquesa; cuatro ventanales
  curvos superiores enmarcados por celosías 3D blancas en chevrón, tableta central
  con monograma en zigzag 3D `ReX` con bombillas y medallón solar concéntrico;
  pilonos esquineros escalonados de doble cara con celosías coral y aletas turquesa;
  brazos laterales con aleta cóncava, portal secundario escalonado, persianas y
  montantes calados; andén esquinero curvo de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender fiel
  al edificio de Barranquilla sin marquesina ni cúpula inventadas.
- Limitaciones: sala, platea, cubierta posterior y muros traseros permanecen
  neutros (`inferred`).

### edificio-garcia

- Fuentes: dos vistas de Jdvillalobos / José David Villalobos, dominio público
  (PD-self), registradas en `assets/reference-images/edificio-garcia/credits.json`.
- Modelo (`tools/modelgen/blender/edificio-garcia.py` + `edificio-garcia.blend`):
  basamento comercial oscuro de esquina curva con vitrina curva de bloques de
  vidrio PBR, persianas metálicas acanaladas PBR y acceso residencial déco; dos
  bandas corridas de balcones curvos volados con diez mamparas divisorias de
  bloques de vidrio y ventanales curvos con viseras; tres cuerpos laterales
  escalonados, cuarta y quinta planta retranqueadas con proa curva y terrazas
  ajardinadas, torre corona de seis plantas y andén esquinero curvo de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender con mapas PBR
  de estuco, hormigón, bloque de vidrio, metal acanalado y adoquines.
- Archivo de proceso: la malla Hunyuan3D anterior se conserva fuera de producción
  en `assets/model-archive/edificio-garcia-hunyuan3d.glb`.
- Limitaciones: medianeras posteriores, cubierta superior e interiores quedan
  neutros o marcados como `inferred`.

### edificio-scadta

- Fuentes: dos vistas CC BY-SA 4.0 / dominio público (`photo-1`, `photo-2`).
- Modelo (`tools/modelgen/blender/edificio-scadta.py` + `edificio-scadta.blend`):
  edificio esquinero *streamline moderne* de tres plantas en estuco crema PBR con
  chaflán central a 45° y dos balcones curvos apilados volados, flanqueado por
  proas curvas gemelas con ventanales curvos reticulados, aleros aerodinámicos
  volados con retornos redondeados y líneas blancas de velocidad; basamento
  comercial con pórtico esquinero tripartito de columnas cilíndricas, vitrinas
  curvas, tres montantes bajos en el ala izquierda y trece bahías con persianas
  acanaladas PBR; remate escalonado central con dos pilastras cilíndricas déco y
  azotea plana limpia; andén curvo de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender con proporciones
  exactas de `photo-1`/`photo-2` y sin mirador de azotea inventado.
- Limitaciones: zaga, medianeras posteriores e interiores permanecen neutros
  (`inferred`).

### estacion-montoya

- Fuentes: dos vistas CC BY 3.0 (`photo-1` costado corto con bajante en «Y» y
  esquina ochavada; `photo-2` fachada larga con rótulo, balcón corrido y hastial).
- Modelo (`tools/modelgen/blender/estacion-montoya.py` + `estacion-montoya.blend`):
  cuerpo de dos plantas en ladrillo histórico PBR con vanos perforados, esquina
  ochavada integrada bajo la cubierta a cinco aguas en lámina acanalada óxido PBR
  con alero oscuro, baranda metálica de cumbrera y hastial triangular frontal con
  balconcillo arqueado; sillares claros alternados en piedra PBR, carpinterías
  verde turquesa con celosías, marquesinas acanaladas sobre ménsulas curvas de
  hierro forjado, balcones metálicos calados, bajante central en «Y», faroles
  colgantes, franja evocativa del rótulo y plaza de ladrillo con juntas claras de
  contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender con
  encuentro exacto de limahoyas entre cubierta principal y hastial, sin torre
  octogonal inventada.
- Limitaciones: los caracteres del rótulo son bloques evocativos; las fachadas
  `-x` y `-z` sin fotografía quedan simplificadas (`inferred`).

### estadio-romelio-martinez

- Fuentes: cuatro vistas de dominio público, CC BY 3.0 y CC BY-SA 3.0 (`photo-1`..`photo-4`).
- Modelo (`tools/modelgen/blender/estadio-romelio-martinez.py` + `estadio-romelio-martinez.blend`):
  tribuna histórica art déco en estuco crema/ocre y hormigón PBR con trece gradas
  curvas en los colores de la bandera de Barranquilla, cubierta parabólica curva
  en voladizo con nervaduras transversales y doble columnata; pabellón esquinero
  escalonado de acceso con aletas verticales, balcón corrido en celosías X sobre
  ménsulas déco, logia superior abierta y parapetos zigurat con celosías caladas
  reales; muro curvo exterior con dieciséis arcos, claraboya corrida, paneles ocre,
  balaustrada continua en celosía X y reja perimetral de hierro forjado; fragmento
  de gramilla y pista de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender con quiralidad
  fiel a `photo-1`..`photo-4`, celosías caladas reales y hormigón/estuco PBR.
- Limitaciones: no reconstruye el anillo moderno completo ni modela murales
  pictóricos en relieve 3D.

### hotel-el-prado

- Fuentes: cuatro vistas CC BY-SA 4.0 / dominio público (`photo-1`..`photo-4`).
- Modelo (`tools/modelgen/blender/hotel-el-prado.py` + `hotel-el-prado.blend`):
  conjunto neocolonial en U de tres alas bajas de dos plantas en estuco crema PBR
  con loggias arqueadas abiertas reales en ambos niveles, balaustres torneados,
  carpintería en caoba PBR con montantes en abanico y escaleras de patio con
  pasamanos metálicos; torre central de una planta adicional sobre portal
  tripartito de arcos y terraza balaustrada; cubiertas a cuatro aguas en teja
  española PBR con encuentros a 45°, canes de alero, buhardillas y pórtico
  vehicular trasero (`photo-4`); patio con piscina de agua ondulada PBR, fuente
  escalonada azul y blanca, escalerillas metálicas, senderos enmarcados en
  ladrillo PBR y jardines bajos de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender con
  loggias huecas, tejados ingletados y mapa PBR procedural de agua de piscina.
- Limitaciones: interiores, ampliaciones contemporáneas, escudos heráldicos y
  toldos textiles quedan omitidos o simplificados.

### iglesia-san-nicolas

- Fuentes: dos vistas CC BY-SA 3.0 / CC BY-SA 4.0 (`photo-1` vista tres cuartos
  con costado sur; `photo-2` elevación frontal directa).
- Modelo (`tools/modelgen/blender/iglesia-san-nicolas.py` + `iglesia-san-nicolas.blend`):
  fachada oeste neogótica de cinco paños en estuco crema y salmón PBR con seis
  columnas corintias, portales apuntados perforados, puertas de madera PBR con
  cuarterones, ventanales lanceta con celosía, cinco medallones celestes con
  cartelas, crestería de doce bustos, hastial curvo con estatua de San Nicolás y
  cruz; dos torres octogonales de tres cuerpos con campana de bronce PBR, tambores
  de rosetones de doce radios, 36 pináculos góticos, linternas abiertas y
  cupulines blancos; cubierta en teja PBR, costado sur articulado de siete tramos
  y atrio de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender actualizada
  con la suite de texturas PBR CC0 (`stucco`, `stone`, `wood`, `terracotta`,
  `metal`, `paving`).
- Limitaciones: retablos, vitrales interiores y costado norte/testero posterior
  no fotografiados permanecen simétricos o neutros (`inferred`).

### intendencia-fluvial

- Fuentes: tres vistas CC BY-SA 4.0 / CC BY-SA 3.0 (`photo-1`..`photo-3`).
- Modelo (`tools/modelgen/blender/intendencia-fluvial.py` + `intendencia-fluvial.blend`):
  bloque republicano caribeño de dos plantas en estuco celeste PBR con vanos
  perforados profundos, sillares esquineros blancos alternados, pilastras
  almohadilladas, cornisa denticulada y parapeto escalonado con remate central;
  cubierta a cuatro aguas en teja española PBR visible sobre el parapeto
  (`photo-3`); pórtico frontal de cuatro pilares pareados con capiteles foliados,
  balcón superior balaustrada y faroles de muro; balcones laterales sobre ménsulas
  en voluta en S; ventanas bajas con rejas metálicas y celosías blancas caladas en
  rombo y carpinterías superiores verde botella PBR; paseo ribereño de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción integral en Blender con
  celosías caladas reales, capiteles esculpidos y sin torre-campanario inventada.
- Limitaciones: fachada trasera de cinco tramos e interiores quedan simplificados
  (`inferred`).

### teatro-colon

- Fuentes: cuatro archivos locales acreditados (tres registros distintos), CC
  BY-SA 4.0 / CC BY 3.0 (`photo-1` fachada frontal, `photo-2` vista tres cuartos
  derecha y `photo-3` vista tres cuartos izquierda).
- Modelo (`tools/modelgen/blender/teatro-colon.py` + `teatro-colon.blend`):
  fachada art déco amarilla/turquesa en estuco PBR con orientación corregida —proa
  curva de carabela inclinada a la izquierda (`-x`), ventana trapezoidal en
  pendiente, cuerpo acristalado en voladizo y tambor cilíndrico turquesa;
  marquesina curva turquesa en voladizo puro (sin columnas inventadas), plafón
  con luminarias, escalinata de cuatro peldaños, portal profundo con cinco
  apliques en abanico, muro 3D de bloques de vidrio PBR (32 × 10) en marco en L
  turquesa; cuerpo derecho de dos ventanas y costado izquierdo articulado; sala y
  zaga neutras (`inferred`) y andén de contexto.
- Revisión 2026-12-04 (Blender 5.2 PBR): reconstrucción en Blender con mapas PBR
  de estuco, bloque de vidrio, hormigón, metal y adoquines.
- Limitaciones: sala interior, zaga y cubierta posterior son neutras/inferidas.

## Reproducibilidad

```bash
cd tools/modelgen
python3 blender/fetch_textures.py   # descarga y empaqueta mapas PBR CC0 de Poly Haven
npm test
npm run build:all                   # construye los 13 modelos con Blender, valida y optimiza web
npm run validate:all
```

Renders de estudio Cycles (Metal GPU / CPU):

```bash
/Users/nestor/IA/Blender.app/Contents/MacOS/Blender -b --factory-startup \
  --python tools/modelgen/blender/render_studio.py -- \
  recorrido-narrativo/models/<slug>.glb tools/modelgen/renders/<slug>.png hero
```

Revisión visual: con un servidor estático en la raíz del repositorio, abrir
`tools/modelgen/review.html?modelo=<slug>`. Muestra cuatro vistas, las fotos de
referencia y un conteo de triángulos degenerados y normales invertidas.

Los trece scripts Blender (`tools/modelgen/blender/<slug>.py`), sus fuentes
`.blend` y las escenas JSON de respaldo son la fuente geométrica reproducible.
Todo refinamiento debe mantener la trazabilidad fotográfica y volver a
sincronizar los dos destinos mediante `build:all`; no se reemplazan GLB
individuales a mano.

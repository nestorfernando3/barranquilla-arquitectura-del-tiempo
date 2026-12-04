# Modelos 3D — fuentes, alcance y procedencia

Este registro describe los activos que se exhiben en
`interactive-3d-temporal-map/public/models/` y `recorrido-narrativo/models/`.
Los dos directorios contienen el mismo juego byte-idéntico de trece GLB.

## Método y alcance

Los 13/13 modelos de producción son reconstrucciones procedurales
interpretativas L2, informadas por fotografías de Wikimedia Commons con
licencias CC BY, CC BY-SA o de dominio público. Cada escena declara fachada
`+z`, nivel L2, nombres semánticos, el rol de cada parte (`building` o
`context`) y su evidencia (`documented`, `inferred` o `evocative`). El
validador comprueba esos metadatos además de geometría, normales, materiales,
límites, presupuesto y coincidencia de ambos destinos.

No son levantamientos arquitectónicos ni afirman precisión métrica. Las
fachadas ocultas, interiores, cubiertas no fotografiadas y detalles finos se
mantienen simplificados, inferidos o neutros. Los créditos por archivo viven en
`assets/reference-images/<slug>/credits.json`; los enlaces `sourceUrl` llevan a
la ficha de Commons donde consta la licencia.

El activo Hunyuan3D anterior de García se preserva únicamente como archivo de
proceso en `assets/model-archive/edificio-garcia-hunyuan3d.glb`. Aquella malla
histórica de 80 000 triángulos fue reemplazada y no se muestra en el atlas ni en
el recorrido; el García de producción es la escena procedural L2 actual.

## Inventario validado — 2026-11-17

Cifras de `npm run validate:all` sobre los GLB canónicos; KB = bytes / 1024 con
una decimal. `partes` es el número de nodos de malla semánticos. La columna
`web` es la copia que carga el recorrido (`recorrido-narrativo/models/web/`):
mallas fusionadas por rol y material, vértices soldados y compresión
`EXT_meshopt_compression`. En Teatro Colón hay cuatro archivos locales pero
`photo-4.jpg` es una copia byte-idéntica y acreditada de `photo-3.jpg`.

| slug | fotos locales | partes | triángulos | canónico | web |
|---|---:|---:|---:|---:|---:|
| antigua-aduana | 4 | 450 | 9 536 | 1075.6 KB | 105.1 KB |
| banco-dugand | 2 | 39 | 47 300 | 2169.3 KB | 448.6 KB |
| bellas-artes | 2 | 216 | 7 352 | 724.0 KB | 83.3 KB |
| caja-agraria | 2 | 79 | 10 776 | 880.8 KB | 101.3 KB |
| cine-rex | 3 | 1 023 | 28 228 | 2921.1 KB | 306.9 KB |
| edificio-garcia | 2 | 48 | 17 600 | 827.8 KB | 170.3 KB |
| edificio-scadta | 2 | 634 | 12 240 | 1441.7 KB | 141.0 KB |
| estacion-montoya | 2 | 508 | 6 244 | 858.0 KB | 85.0 KB |
| estadio-romelio-martinez | 4 | 202 | 5 796 | 602.6 KB | 76.3 KB |
| hotel-el-prado | 4 | 431 | 13 332 | 1346.3 KB | 148.4 KB |
| iglesia-san-nicolas | 2 | 89 | 72 718 | 2804.2 KB | 556.3 KB |
| intendencia-fluvial | 3 | 232 | 3 812 | 473.0 KB | 53.8 KB |
| teatro-colon | 4 (3 fuentes) | 44 | 17 318 | 802.1 KB | 175.7 KB |

Todos quedan bajo el límite de 100 000 triángulos y 8 MB por activo.

## Alcance y limitaciones por edificio

### antigua-aduana

- Fuentes: cuatro vistas CC BY-SA 4.0.
- Modelo: cuerpo amarillo ocre de dos plantas con recercos blancos, vanos y
  balconcillos, guardapolvos oscuros sobre las ventanas altas, pórtico central de
  seis columnas con frontón, parapeto y pabellón esquinero cupulado.
- Revisión 2026-11-17: pilastrillas y guardapolvos alineados con los ejes reales
  de las ventanas (estaban desplazados 1,2 m y algunas pilastras cruzaban vanos);
  guardapolvos oscuros e inclinados como en las cuatro fotos.
- Corrección: no contiene la torre de reloj central de la lectura anterior, no
  documentada por la fotografía.
- Limitaciones: zaga, interiores, carpinterías finas y detalles del relieve.

### banco-dugand

- Fuentes: dos vistas CC BY-SA 4.0 acreditadas (`photo-1` fachada templo
  corintio/jónico y detalle exterior `photo-4`; no se extrapola el interior).
- Modelo (generador Blender `tools/modelgen/blender/banco-dugand.py`, archivo
  fuente `banco-dugand.blend`): escalinata de tres peldaños, ocho columnas
  clásicas gigantes dispuestas en cuatro pares gemelos con basas áticas, tercio
  inferior acanalado (20 estrías), collarín foliado, fuste superior almohadillado
  y capiteles jónico-scamozzi con volutas en espiral; pórtico retranqueado con
  artesonado de doce casetones, portal central con puertas de madera, dintel
  denticulado y escudo en frontón partido con volutas, vanos altos acristalados
  y rejas inferiores; entablamento monumental horizontal con medallones, friso
  de guirnaldas, dentículos, modillones y ático con balaustrada de 32 balaustres
  y cuatro pedestales con acróteras; medianeras laterales/posteriores y azotea
  cerradas como `inferred`, más andén de contexto.
- Revisión 2026-12-04 (Blender 5.2): reconstrucción completa en Blender (`bpy` /
  `bmesh`) que corrige el pareado real de las ocho columnas, retira las alas
  laterales inventadas y la cubierta flotante previa, y detalla volutas,
  estrías, artesonado y balaustrada.
- Limitaciones: interiores, medianeras ocultas y cubierta no visibles en foto
  permanecen neutros o marcados como `inferred`.

### bellas-artes

- Fuentes: dos vistas CC BY-SA 4.0 / CC BY 3.0.
- Modelo: sede neocolonial de dos plantas con pórtico, balconada, arcos, loggias
  laterales, teja y jardín de contexto.
- Limitaciones: año y autoría siguen abiertos; laterales, fondo e interiores se
  resuelven sin detalle histórico no comprobado.

### caja-agraria

- Fuentes: dos vistas de dominio público del muro-relieve y costado nervado.
- Modelo: torre neutra, paño ciego modular, campo de placas en relieve, bandas de
  losa, remate técnico, antenas y plaza.
- Limitaciones: reconstrucción evocativa; no hay foto libre de la fachada
  principal ni del acceso y el modelo no los inventa.

### cine-rex

- Fuentes: tres vistas CC BY-SA 4.0 / dominio público.
- Modelo: dos brazos de dos niveles, esquina redondeada, bandas curvas, persianas,
  ventanales, paneles perforados, pilonos y emblema concéntrico RX.
- Corrección: conserva el carácter comercial-streamline fotografiado, no una
  fachada genérica de cine con marquesina inventada.
- Limitaciones: sala, platea, cubierta posterior e interiores.

### edificio-garcia

- Fuentes: dos vistas de Jdvillalobos / José David Villalobos, dominio público
  (PD-self), registradas en `assets/reference-images/edificio-garcia/credits.json`.
- Modelo de producción (generador Blender `tools/modelgen/blender/edificio-garcia.py`,
  archivo fuente `edificio-garcia.blend`): basamento comercial oscuro de esquina
  curva con vitrina curva de bloques de vidrio en tres tramos, persianas
  metálicas acanaladas con calados de ventilación y acceso residencial déco de
  franjas horizontales y marquesina; dos bandas corridas de balcones curvos
  volados con cielorraso crema, diez mamparas divisorias de bloques de vidrio,
  ventanales curvos corridos con viseras metálicas inclinadas; tres cuerpos
  laterales escalonados con balcones rectos volados abiertos; cuarta y quinta
  planta retranqueadas con proa curva secundaria, terrazas ajardinadas y torre
  corona de seis plantas; andén esquinero curvo de contexto.
- Revisión 2026-12-03 (Blender 5.2): reconstrucción completa en Blender (`bpy` /
  `bmesh`) sustituyendo el escalonamiento genérico azulado por la volumetría
  real documentada en `photo-1` y `photo-2` (menos nodos y peso, mayor fidelidad).
- Archivo de proceso: la malla Hunyuan3D anterior se conserva fuera de producción
  en `assets/model-archive/edificio-garcia-hunyuan3d.glb` para auditoría histórica.
- Limitaciones: medianeras posteriores, cubierta superior e interiores no son
  visibles en las dos tomas y quedan neutros o marcados como `inferred`.

### edificio-scadta

- Fuentes: dos vistas CC BY-SA 4.0 / dominio público.
- Modelo: basamento comercial, tres niveles, esquina redondeada, dos balcones
  curvos apilados, bandas blancas, retículas de ventanas y parapeto bajo.
- Limitaciones: zaga, interiores y equipos de cubierta; no se afirma un mirador
  independiente de azotea.

### estacion-montoya

- Fuentes: dos vistas CC BY 3.0. `photo-1` documenta el costado corto y la
  esquina ochavada; `photo-2`, la fachada larga con rótulo, balcón corrido y
  hastial con puerta y balconcillo.
- Modelo (generador `generators/estacion-montoya.mjs`): dos plantas de ladrillo
  con esquina ochavada integrada, sillares claros alternados, cubierta a cuatro
  aguas con alero oscuro y baranda de cumbrera, hastial frontal con mirador,
  puertas-ventana verdes, marquesinas rojas sobre ménsulas, balcones de hierro,
  rótulo y plaza de ladrillo de contexto.
- Revisión 2026-11-17: se retiró la torre octogonal con cubierta cónica, que no
  aparece en ninguna de las fotos; la faceta fotografiada es una esquina ochavada
  bajo la cubierta principal. Se restituyó el hastial frontal visible en `photo-2`.
- Limitaciones: las letras del rótulo son bloques evocativos, no texto; las
  fachadas -x y -z no tienen vista y quedan lisas, con esquinas y alero.

### estadio-romelio-martinez

- Fuentes: cuatro vistas de dominio público, CC BY 3.0 y CC BY-SA 3.0.
- Modelo: gradería histórica, estructura repetida, cubierta curva, pabellón de
  acceso déco, torre, aletas, balcón, celosías y cancha de contexto abreviada.
- Limitaciones: anillo completo y estado posterior a remodelaciones; los murales
  son información pictórica, no relieve modelado.

### hotel-el-prado

- Fuentes: cuatro vistas CC BY-SA 4.0 / dominio público.
- Modelo: tres alas bajas en U, loggias, cubiertas de teja, torre central una
  planta más alta, portal y piscina de contexto.
- Limitaciones: interiores, ampliaciones, escudos, toldos y detalle de jardín.

### iglesia-san-nicolas

- Fuentes: dos vistas CC BY-SA 3.0 / CC BY-SA 4.0 (`photo-1` vista tres cuartos
  con costado sur; `photo-2` elevación frontal directa).
- Modelo (generador Blender `tools/modelgen/blender/iglesia-san-nicolas.py`,
  archivo fuente `iglesia-san-nicolas.blend`): fachada oeste neogótica de cinco
  paños con seis columnas corintias salmón, portales apuntados con vanos
  perforados y puertas de madera con cuarterones, frontoncillos y lunetos
  laterales, ventanales lanceta con celosía, cinco medallones celestes con
  cartelas, cornisa principal con crestería de doce bustos, frontones
  secundarios, hastial central curvo con estatua de San Nicolás bajo dosel y
  cruz; dos torres octogonales de tres cuerpos con balconcillos, campana de
  bronce en la izquierda y celosía en la derecha, tambor de rosetones con
  tracería radial de doce radios, 36 pináculos góticos, linternas octogonales
  abiertas y cupulines ojivales blancos; costado sur documentado de siete
  tramos y atrio de contexto.
- Revisión 2026-12-03 (Blender 5.2): reconstrucción completa en Blender (`bpy` /
  `bmesh`) sustituyendo los cubos cuadrados previos por torres octogonales
  fieles a las dos fotos, vanos reales perforados, carpintería detallada,
  medallones, crestería de bustos y costado sur articulado.
- Limitaciones: retablos, vitrales interiores, planta y costado norte/testero
  posterior no fotografiados (resueltos de forma simétrica o neutra y marcados
  como `inferred`).

### intendencia-fluvial

- Fuentes: tres vistas CC BY-SA 4.0 / CC BY-SA 3.0.
- Modelo: bloque azul de dos plantas, cubierta de teja a cuatro aguas, esquineros
  y recercos blancos, ventanas, pórtico, dos balcones, cornisa y parapeto escalonado.
- Revisión 2026-11-17: la cubierta de teja asoma sobre el parapeto como en
  `photo-3`; antes quedaba oculta.
- Limitaciones: zaga e interiores; no contiene una torre-campanario inventada.

### teatro-colon

- Fuentes: cuatro archivos locales acreditados (tres registros distintos), CC
  BY-SA 4.0 / CC BY 3.0 (`photo-1` fachada frontal, `photo-2` vista tres cuartos
  derecha y `photo-3` vista tres cuartos izquierda).
- Modelo (generador Blender `tools/modelgen/blender/teatro-colon.py`, archivo
  fuente `teatro-colon.blend`): fachada art déco amarilla/turquesa con
  orientación corregida —proa curva de carabela inclinada a la izquierda (`-x`)
  con franjas turquesas y cornisa escalonada, esquina izquierda con ventana
  trapezoidal en pendiente, cuerpo acristalado en voladizo, alero y tambor
  cilíndrico turquesa; centro con marquesina curva turquesa en voladizo puro
  (sin columnas de apoyo), plafón blanco con luminarias, baranda metálica
  tubular, escalinata de cuatro peldaños, portal profundo con cinco apliques
  turquesas en abanico, muro modular 3D de bloques de vidrio (32 × 10) en marco
  en L turquesa y franja superior de cuatro tramos; cuerpo asimétrico derecho
  (`+x`) con dos ventanas apiladas en recercos turquesas y acceso comercial;
  costado izquierdo articulado con pilastras turquesas y calado; sala y zaga
  escalonadas neutras (`inferred`) y andén de contexto.
- Revisión 2026-12-04 (Blender 5.2): reconstrucción completa en Blender (`bpy` /
  `bmesh`) corrigiendo el espejo izquierda/derecha del modelo anterior, retirando
  las columnas inventadas bajo la marquesina y restituyendo la proa curva real,
  los cinco apliques, la ventana trapezoidal y el bloque derecho de dos ventanas.
- Limitaciones: sala interior, zaga y cubierta posterior son neutras/inferidas;
  no se inventan interiores, cúpula ni una composición posterior simétrica.

## Reproducibilidad

```bash
cd tools/modelgen
node generators/refine-collection.mjs
npm test
npm run build:all        # construye, valida, sincroniza y genera las copias web
npm run validate:all
```

Revisión visual: con un servidor estático en la raíz del repositorio, abrir
`tools/modelgen/review.html?modelo=<slug>`. Muestra cuatro vistas, las fotos de
referencia y un conteo de triángulos degenerados y normales invertidas.

Las escenas JSON (y los scripts Blender en `tools/modelgen/blender/<slug>.py`,
cuando existen) son la fuente geométrica reproducible. Un refinamiento debe
partir de ellas, mantener la trazabilidad fotográfica y volver a sincronizar los
dos destinos mediante `build:all`; no se reemplazan GLB individuales a mano.

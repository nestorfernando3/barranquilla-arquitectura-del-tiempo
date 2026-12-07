# Dirección visual v2: *Barranquilla · Arquitectura del tiempo* (90,0 s · 9:16 y 16:9)

**Antes de usar este documento.** En esta sesión no pude leer archivos del repositorio, así que no revisé `recorrido-narrativo/main.js`.

- **Datos de los edificios.** Nombre, año y dato aparecen como variables (`{E07.nombre}`, `{E07.año}`, `{E07.dato}`). Claude CLI debe reemplazarlas con el texto literal de `main.js`.
- **Reparto de edificios por acto.** Usé 3 · 3 · 4 · 3 para los cuatro actos. Lo deduje de las pistas del brief y hay que confirmarlo. Si el reparto real es otro, la partitura se mantiene y solo cambian las escenas que reciben cada edificio.
- **Años y edificios con nombre.** Los únicos años que asigno son los del brief: 1871, 1919, 1930, 1935 y 1961. Los únicos edificios que nombro son los que el brief menciona: Montoya, San Nicolás, García, El Prado y Rex.

---

## 1. Cinco tratamientos visuales que se alternan

### Paleta y contraste

Calculé el contraste con la fórmula de luminancia relativa de las WCAG.

| Par (texto / superficie) | Contraste | Uso |
|---|---|---|
| Caliza `#F2E9D8` / tinta `#131C2B` | **14,2:1** | Texto sobre papel; texto sobre bloque de tinta |
| Caliza `#F2E9D8` / noche `#0B1220` | **15,5:1** | Texto sobre bandas de cine |
| Oro claro `#F2C46B` / noche `#0B1220` | **11,5:1** | Antetítulos y odómetros sobre fondo oscuro |
| Oro claro `#F2C46B` / tinta `#131C2B` | **10,5:1** | Antetítulos sobre bloque de tinta |
| Tinta `#131C2B` / oro solar `#E5AA3E` | **8,3:1** | Texto sobre el campo dorado |
| Terracota profunda `#7A2E1E` / caliza `#F2E9D8` | **7,8:1** | Rótulos y odómetro sobre papel |
| Caliza `#F2E9D8` / verde de río `#0F3A3C` | **10,3:1** | Placas de texto sobre el mapa |
| Oro claro `#F2C46B` / verde de río `#0F3A3C` | **7,6:1** | Coordenadas sobre el mapa |

**Colores que no pueden llevar texto encima:**

- **Coral `#B84A32`.** Ni con blanco llega a 7:1 (da 5,2:1). Solo sirve como campo y para numerales decorativos.
- **Oro solar `#E5AA3E`.** Sobre caliza o sobre verde de río no alcanza el mínimo (6,0:1 sobre el verde).

### Reglas comunes a los cinco tratamientos

- `border-radius: 0` en todo.
- Ningún filete enmarca un bloque de texto por un solo lado.
- El grano analógico (opacidad 0,05) va debajo de las capas de texto, para no restarles contraste.
- Tamaños de texto:
  - **Antetítulo:** Jost 500, 32 px, versalitas, espaciado 0,16 em.
  - **Nombre del edificio:** Piazzolla 600, de 64 a 96 px.
  - **Dato:** Piazzolla 400 itálica, 36 px en 9:16 y 34 px en 16:9.
  - **Cifras:** Jost 300 con `tabular-nums`.

### Los cinco tratamientos

| | Tratamiento | Superficies | Geometría y elementos | Movimiento |
|---|---|---|---|---|
| **A** | **Afiche cinético bicolor** | Campo coral `#B84A32` a sangre y bloque de tinta `#131C2B` con texto en caliza y oro claro | Numeral Piazzolla 900 de 420 a 560 px sangrado al borde (`data-layout-ignore="true"`). En la escena 7 el video se ve dentro de los dígitos. | `expo.out`, golpes secos sobre el tiempo fuerte de la música, `number-wheel` |
| **B** | **Pliego de catálogo** | Papel caliza `#F2E9D8`, tinta `#131C2B` y rótulos en terracota profunda `#7A2E1E` | Ventana rectangular sin borde. Cotas de arquitecto en tinta de 1,5 px con remates en diagonal a 45°: **la cota mide el año**, por eso es «arquitectura del tiempo». Retícula de plano al 8 % de opacidad y odómetro en terracota. | `power2.inOut`; las láminas se deslizan como páginas de catálogo |
| **C** | **Cine monumental** | Video a sangre y una banda sólida opaca `#0B1220`: abajo en 9:16, como tercio lateral en 16:9 | Ningún gráfico encima del video, salvo en la escena 6: la retícula de la planta de la piscina se dibuja sobre el picado y se desvanece. | El movimiento lo pone la cámara 3D; el texto solo entra con máscara de línea. Barrido rápido con `data-motion-blur="on"`. |
| **D** | **Dossier cartográfico** | `barranquilla-map.webp` desaturado (`grayscale(.6) brightness(.55)`) y placas opacas en verde de río `#0F3A3C` | Anillos de compás en oro claro de 1,5 px con marcas cada 10°, trazado real de `MAP_ROUTE_LEGS`, coordenadas que se actualizan en vivo y chinchetas con pulso | Trazado lineal de la ruta con `stroke-dashoffset`; compás en `sine.inOut`; apertura en iris |
| **E** | **Tríptico déco** | Campo oro solar `#E5AA3E` y tinta `#131C2B` | Tres paneles verticales troquelados en forma de zigurat escalonado, filetes déco en tinta en las calles entre paneles y un disco de 78 rpm a 468°/s exactos, con la etiqueta en oro | `back.out(1.4)`: los paneles entran como sellos, uno por cada tiempo fuerte |

**Secuencia de tratamientos por escena: A · C · B · E · D · C · A · B · D.** Nunca se repite el mismo tratamiento en dos escenas seguidas.

---

## 2. Nuevas tomas de cámara 3D (`capture_3d_footage.mjs`)

**Regla general: el pedestal nunca entra en cuadro.**

- En tomas a menos de 7° de elevación, `setViewOffset` desplaza el encuadre entre 12 % y 18 % hacia arriba.
- En los picados se cierra el campo de visión (`fov` de 26 a 30) para que el encuadre quede dentro de la huella del edificio.
- En 16:9 con tercio lateral, `setViewOffset` desplaza en horizontal un 16 % hacia el lado libre, para que el edificio quede centrado en la parte que se ve.

Cada toma se graba con 1 s de margen y su control de calidad es el primer y el último fotograma.

| ID | Edificio (acto por confirmar) | Tipo de toma | elevación | distMul | Azimut y movimiento | fov | Duración en pantalla |
|---|---|---|---|---|---|---|---|
| E01a | Estación Montoya (I) | Macro del hierro inglés | 4° | 0,46 | Travelling lateral de 200° a 232° | 32 | 4,5 s |
| E01b | Estación Montoya (I) | Contrapicado a ras de calle | 3° | 0,52 | Fijo, con empuje de 0,52 a 0,49 | 38 | 4,5 s |
| E02 | San Nicolás (I) | Travelling vertical por las torres | De 3° a 16° | 0,52 | Grúa ascendente, azimut frontal | 34 | 7,0 s |
| E03 | Por confirmar (I) | Plano general con sol y palmas | 8° | 0,90 | Órbita de 20° a contraluz; viewOffset y +18 % | 40 | 7,0 s |
| E04 | Edificio de columnata corintia (II) | Escorzo rasante de la columnata | 5° | 0,48 | Azimut a 70° de la fachada, travelling de 6° | 30 | 13,0 s (panel) |
| E05 | Por confirmar (II) | Contrapicado frontal | 3° | 0,50 | Fijo, con empuje lento | 36 | 9,5 s (panel) |
| E06 | Por confirmar (II) | Macro de portada y cornisa | 6° | 0,45 | Grúa de 6° a 10° | 28 | 6,0 s (panel) |
| E07 | Hotel El Prado (III) | Picado cenital de la piscina | De 40° a 34° | 0,62 | Rotación de 15° mientras baja | 28 | 5,0 s |
| E08 | Edificio García (III) | Contrapicado sobre la esquina escalonada | De 3° a 7° | 0,46 | Azimut en la bisectriz de la esquina | 34 | 5,0 s |
| E09 | Teatro Rex (III) | Macro de la marquesina | 6° | 0,45 | Travelling lateral a lo largo de la marquesina | 30 | 5,5 s |
| E10 | Por confirmar (III) | Plano general al atardecer | 6° | De 0,90 a 0,62 | Acercamiento en dolly; viewOffset y +15 % | 40 | 5,5 s |
| E11 | Edificio con quiebrasoles (IV) | Rasante de los quiebrasoles | 4° | 0,48 | Azimut a 80°: las lamas se superponen en ritmo | 30 | 4,5 s |
| E12 | Por confirmar (IV) | Picado de cubierta | 38° | 0,70 | Rotación de 10° | 32 | 3,5 s |
| E13 | Por confirmar (IV) | Contrapicado frontal simétrico (cierre) | 3° | 0,50 | Fijo, con empuje de 0,50 a 0,47 | 36 | 6,0 s |

**Reparto de tipos de toma:**

- Contrapicado: E01b, E02, E05, E08, E13.
- Picado: E07, E12.
- Escorzo o macro: E01a, E04, E06, E09, E11.
- Plano general: E03, E10.

**Formato de grabación de los paneles del tríptico (E04 a E06).** Se graban solo en 9:16 y se recortan al centro en ambos formatos. Así se ahorran tres capturas.

---

## 3. Partitura visual (2700 fotogramas a 30 fps)

Los tiempos de abajo marcan dónde empieza cada sección de la canción. Cada entrada se ajusta ±2 fotogramas al tiempo fuerte más cercano, según la detección de golpes sobre la pista ya empalmada.

| Esc. | `data-start` | `data-duration` | Fotogramas | Sección musical | Tratamiento | Contenido |
|---|---|---|---|---|---|---|
| 1 | 0,0 | 8,0 | 240 | Introducción instrumental | A | Apertura |
| 2 | 8,0 | 9,0 | 270 | Paseo | C | Acto I · E01 |
| 3 | 17,0 | 14,0 | 420 | Paseo | B | Acto I · E02 y E03 |
| 4 | 31,0 | 13,0 | 390 | Ascenso | E | Acto II · E04 a E06 |
| 5 | 44,0 | 6,0 | 180 | Clímax | D | Entrada del Acto III |
| 6 | 50,0 | 10,0 | 300 | Clímax | C | E07 y E08 |
| 7 | 60,0 | 11,0 | 330 | Clímax | A | E09 y E10 |
| 8 | 71,0 | 14,0 | 420 | Meseta e impulso | B | Acto IV · E11 a E13 |
| 9 | 85,0 | 5,0 | 150 | Cadencia final Brunswick | D | Cierre |

### Escena 1 · Apertura (A)

**Texto:**
- Antetítulo: «Trece edificios · cuatro actos».
- Título: «Barranquilla».
- Subtítulo: «Arquitectura del tiempo».
- Línea opcional: «Noventa años en noventa segundos». Solo vale si 1871 y 1961 son el primer y el último año de `main.js`, porque 1961 − 1871 = 90. Te la recomiendo si se confirma.

**Composición en 9:16:**
- Campo coral de y 0 a 1180.
- Numeral «18» y debajo «71», a 420 px, sangrado a la derecha, de y 260 a 1020.
- Bloque de tinta de y 1180 a 1920. El texto va entre y 1220 y 1500: antetítulo en oro claro, título en caliza a 96 px y subtítulo en itálica a 64 px.

**Composición en 16:9:**
- Coral de x 0 a 1150, con «1871» en una línea de 420 px sangrado por abajo.
- Tinta de x 1150 a 1920. El texto va entre x 1210 y 1820, y 300 y 780.

**Animación:**
- De 0 a 1,2 s, el coral baja desde arriba (`clip-path: inset`).
- Los dígitos ruedan de 0000 a 1871.
- El título aparece con máscara de línea entre 2,0 y 3,5 s.

**Salida.** Entre 6,6 y 8,0 s, la escena entra por el hueco inferior del «8»: el grupo escala de ×1 a ×38 con el origen en ese hueco. A la vez, un `clip-path: circle()` de la escena 2 crece desde el mismo punto.

### Escena 2 · Acto I (C)

**Tomas:** E01a de 8,0 a 12,5 s; corte en el tiempo fuerte; E01b de 12,5 a 17,0 s.

**Texto:**
- Antetítulo en oro claro: «Acto I · El río y el riel».
- `{E01.nombre}`, Piazzolla 72 px, en caliza.
- `{E01.año}`, Jost 300 a 44 px.
- `{E01.dato}`, en itálica, como máximo dos líneas.

**Composición:**
- **9:16:** banda `#0B1220` de y 1240 a 1920; el texto va entre y 1280 y 1500.
- **16:9:** tercio izquierdo de x 0 a 620; el texto va entre x 100 y 560, y 600 y 960.

**Salida.** La banda sube y se convierte en el papel (fondo de caliza que inunda la pantalla). El video se encoge con técnica FLIP hasta quedar dentro de la ventana de la escena 3: es el mismo plano que continúa.

### Escena 3 · Acto I (B)

**Lámina 1 (17,0 a 24,0 s): E02.**
- **9:16:** filete de cabecera en y 230 y rótulo «Acto I · El río y el riel» en terracota a 30 px. Ventana de x 84 a 984, y 330 a 1050. A su derecha, una cota vertical que mide `{E02.año}`. Nombre a 64 px, odómetro de 120 px y dato en itálica, todo entre y 1090 y 1500.
- **16:9:** dos páginas abiertas: ventana de x 100 a 940 y texto de x 980 a 1820. Un filete de 1 px en x 960 marca el pliegue central.

**Lámina 2 (24,0 a 31,0 s): E03.** La página pasa (x −1080 con una leve inclinación) y la composición se invierte: ventana a la derecha, texto a la izquierda.

**Salida.** Entre 29,5 y 31,0 s, el odómetro crece hasta el centro y rueda de `{E03.año}` a 1919.

### Escena 4 · Acto II (E)

**Texto:**
- Cabecera: «Acto II · La puerta del Estado», Piazzolla 60 px, en tinta sobre oro.
- Bajo cada panel: nombre y año, Jost 30.
- Junto al disco: `{dato}` del panel activo.

**Composición en 9:16:**
- Cabecera de y 230 a 380.
- Tres paneles de 280 px de ancho, de y 420 a 1220, separados por calles de 30 px con filetes.
- Pies de panel debajo de cada uno.
- Disco de 240 px en x 84, y 1260 a 1500.
- A la derecha del disco, el año y el dato del panel activo.

**Composición en 16:9:**
- Columna izquierda de x 100 a 520: título apilado y disco de 300 px entre y 640 y 940.
- Paneles de 386 px de ancho de x 590 a 1808, y 140 a 840.
- Pies de panel entre y 870 y 990.

**Animación:** los paneles entran troquelados en 31,0 s, 34,5 s y 38,0 s. Entre 41 y 44 s el resaltado recorre los tres.

**Salida.** El disco acelera, viaja al centro y sus surcos se convierten en los anillos del compás. Los paneles se abren como contraventanas.

### Escena 5 · Entrada al Acto III (D)

**Texto:**
- Placa «Acto III · Vértigo déco», Piazzolla 64 px, en caliza sobre verde de río.
- Odómetro de `{E07.año}` (1930 según el brief).
- Coordenadas de la chincheta en oro claro, Jost 30, solo si los datos del mapa las traen.

**Animación:**
- Los tramos de los actos I y II aparecen ya trazados en caliza al 40 %.
- El tramo del Acto III se dibuja en vivo, en oro claro, hasta la chincheta de El Prado.
- Entre 44 y 49 s, el mapa hace zoom de ×1 a ×2,6 sobre la chincheta.

**Composición:**
- **9:16:** placa entre y 230 y 360; coordenadas entre y 1400 y 1500.
- **16:9:** placa de x 100 a 900, y 80 a 200; compás de x 1500 a 1820.

**Salida.** En 49,2 s la chincheta late; en 50,0 s se abre el iris `circle(0 at pin)` hasta `circle(2300px)` y entra la piscina.

### Escena 6 · Acto III (C)

**Tomas:**
- **E07, de 50,0 a 55,0 s.** La retícula de la planta, en oro claro de 1,5 px, se dibuja ajustada al rectángulo de la piscina entre 50,4 y 51,9 s y luego se desvanece.
- **Barrido en 55,0 s.** Ocho fotogramas con desenfoque de movimiento; la toma E08 entra con la misma velocidad.
- **E08, de 55,0 a 60,0 s.**

**Composición:**
- **9:16:** banda abajo de y 1300 a 1920.
- **16:9:** tercio derecho de x 1300 a 1920, al lado contrario de la escena 2.

**Texto:** mismo esquema que la escena 2, con el antetítulo «Acto III · Vértigo déco».

**Salida.** Barrido rápido desde la esquina del García hacia el campo coral.

### Escena 7 · Acto III (A)

**El video dentro del número.** La marquesina del Rex (E09) se ve dentro de los dígitos de `{E09.año}` (1935 según el brief) mediante una máscara SVG de texto.

**Cambio a E10.** En 65,5 s cada dígito cambia a E10 uno tras otro, con 0,2 s de separación. Si el año es distinto, el numeral rueda hasta `{E10.año}`.

**Composición:**
- **9:16:** «19» sobre «35», a 520 px, sangrado entre y 240 y 1200; bloque de tinta de y 1240 a 1920.
- **16:9:** numeral de x 0 a 1300; tinta de x 1320 a 1920 con el texto entre x 1370 y 1820.

**Salida.** Los dígitos ruedan hasta 1961 mientras el papel caliza sube desde abajo y el coral se retira. El numeral pasa a tinta y se encoge hasta el odómetro de la escena 8.

### Escena 8 · Acto IV (B, variante «lámina de alzado»)

Se distingue de la escena 3 en tres cosas: una sola lámina grande, retícula de plano en toda la hoja y cotas horizontales.

**Tomas:**
- E11, de 71,0 a 75,5 s.
- E12, de 75,5 a 79,0 s.
- E13, de 79,0 a 85,0 s: cae justo en el impulso modernista.

**Cambio de toma.** En 75,5 s y en 79,0 s, la ventana se parte en 12 lamas verticales que giran 90° (`rotateY`) con 0,02 s de desfase entre una y otra, como quiebrasoles.

**Texto:**
- Cabecera: «Acto IV · La ciudad institucional».
- Odómetro de 1961 a 140 px en terracota.
- Nombre, año y dato de cada edificio.

**Composición:**
- **9:16:** ventana de x 84 a 984, y 370 a 1150; cota en y 1175; texto entre y 1210 y 1500.
- **16:9:** ventana de x 100 a 1240, y 80 a 1000; texto de x 1300 a 1820.

### Escena 9 · Cierre (D)

**Entrada.** Las lamas de la escena 8 revelan el mapa.

**Animación.** Las 13 chinchetas se encienden una tras otra, con 0,12 s de separación, sobre la ruta completa en oro claro. El compás queda centrado.

**Texto:**
- Placa: «Barranquilla · Arquitectura del tiempo».
- Créditos, Jost 30: «Música: «Viva el Carnaval» (1929), de Ángel María Camacho y Cano · Canta Alcides Briceño».
- Logo de Grupo Sentidos.

**Final.** La imagen se mantiene hasta 89,5 s y funde a `#0B1220` en el fotograma 2700.

---

## Para que Claude CLI lo ejecute

1. Reemplazar las variables `{E__.*}` con el texto literal de `main.js` y confirmar el reparto de edificios por acto. Si cambia, solo se mueven los edificios entre escenas; los tratamientos y las transiciones se quedan igual.
2. Volver a grabar las 14 tomas de la tabla de la sección 2 y revisar con una hoja de contacto que ningún primer ni último fotograma muestre el pedestal.
3. Pasar `hyperframes check` con los mínimos de 30 y 29 px de texto. Los numerales, máscaras y retículas decorativas llevan `data-layout-ignore="true"`.

No guardé este documento en el repositorio. Si me confirmas los datos de `main.js`, te devuelvo la versión con el texto definitivo, lista para `video-lanzamiento/`.

# `OPUS_VISUAL_V2_FINAL.md`: *Barranquilla · Arquitectura del tiempo*

**Antes de usar este documento**

- **Archivo:** en esta sesión no tengo herramientas para leer ni escribir en el repositorio, así que te entrego el documento aquí. En `video-lanzamiento/` ya hay un `OPUS_VISUAL_V2_FINAL.md` sin seguimiento en git. Compáralo con este antes de reemplazarlo, para que quede una sola versión vigente.
- **Orden del Acto III:** el Teatro Colón (1937) va en el tríptico y antes viene el Rex (1935), así que la cronología retrocede. Lo resolví con un gesto: en la transición de la escena 6 a la 7 el disco de 78 rpm gira hacia atrás y la etiqueta pasa de 1937 a 1935. Si prefieres que el tiempo solo avance, la otra opción es sacar el Colón del tríptico y ponerlo en la escena 7 en lugar del García. Mi recomendación es dejarlo como está.
- **Años que no son cifras:** San Nicolás tiene «finales del siglo XIX» y Bellas Artes, «mediados del siglo XX». Los muestro como texto y nunca pasan por un odómetro.
- **Arbouin:** `main.js` escribe «Leslie O. Arbouin» en la Aduana y «Leslie Arbouin» en el Dugand. Recomiendo unificar en «Leslie O. Arbouin».
- **Azimutes:** los doy relativos a la fachada principal (0° = frente). Claude CLI tiene que sumarles el azimut base de cada modelo.

---

## 1. Tabla maestra

Secuencia de tratamientos: **A · C · B · D · C · E · A · B · D**. Ningún tratamiento se repite en dos escenas seguidas.

| Esc. | `data-start` | `data-duration` | Fotogramas | Música | Trat. | Edificios | Transición de salida |
|---|---|---|---|---|---|---|---|
| 1 | `0.0` | `8.0` | 240 | Introducción | A | Apertura | Zoom por el hueco del «8» de 1871 e iris hacia la escena 2 |
| 2 | `8.0` | `10.0` | 300 | Paseo | C | Estación Montoya, Iglesia de San Nicolás | La banda sube y se vuelve papel. El video se encoge (FLIP) hasta la ventana y la página pasa. |
| 3 | `18.0` | `13.0` | 390 | Paseo | B | Antigua Aduana, Banco Dugand | La página se dobla y deja ver el mapa en su reverso. La cota se convierte en el primer tramo de la ruta. |
| 4 | `31.0` | `7.0` | 210 | Ascenso | D | Ruta hasta El Prado | La chincheta late e iris sobre la piscina |
| 5 | `38.0` | `11.0` | 330 | Ascenso y clímax (44,0) | C | Hotel El Prado, Estadio Romelio Martínez | Las aletas del estadio se multiplican en franjas de oro solar |
| 6 | `49.0` | `12.0` | 360 | Clímax | E | Edificio Scadta, Intendencia Fluvial, Teatro Colón | El disco gira hacia atrás (1937 a 1935) y se convierte en el ojo del «9» |
| 7 | `61.0` | `10.0` | 300 | Clímax | A | Teatro Rex, Edificio García | El 1939 pasa a tinta y queda como origen de la cota. El papel sube. |
| 8 | `71.0` | `14.0` | 420 | Meseta e impulso | B | Palacio de Bellas Artes, Caja Agraria | Doce lamas giran y revelan el mapa |
| 9 | `85.0` | `5.0` | 150 | Cadencia Brunswick | D | Cierre: las 13 chinchetas | Fundido a `#0B1220` en el fotograma 2700 |

**Comprobación de la suma:**

- Duraciones: 8 + 10 + 13 + 7 + 11 + 12 + 10 + 14 + 5 = **90,0 s**.
- Fotogramas: 240 + 300 + 390 + 210 + 330 + 360 + 300 + 420 + 150 = **2700**.

Cada entrada se ajusta ±2 fotogramas al tiempo fuerte más cercano, detectado en la pista ya empalmada. Con este reparto, el barrido hacia el Romelio Martínez cae justo en 44,0 s, cuando empieza el clímax, y la Caja Agraria entra en el impulso.

---

## 2. Guion definitivo escena por escena

**Reglas que valen para las nueve escenas**

- **Contraste:** solo se usan los pares aprobados, todos de 7:1 o más.
  - Sobre tinta o noche: caliza y oro claro.
  - Sobre oro solar: tinta.
  - Sobre caliza: tinta y terracota profunda.
  - Sobre verde de río: caliza y oro claro.
  - El coral nunca lleva texto.
- **Tamaños mínimos de letra:** 30 px en 9:16 y 29 px en 16:9. Los rótulos y créditos van a 30 px en los dos formatos.
- **Tipografía:**
  - Antetítulo: Jost 500, 32 px, versalitas.
  - Nombre del edificio: Piazzolla 600, de 64 a 72 px.
  - Línea narrativa: Piazzolla 400 itálica, 36 px en 9:16 y 34 px en 16:9.
  - Rótulo: Jost 400, 30 px.
- **Estilo:** `border-radius: 0` en todo y ningún `border-left` enmarcando texto. Los elementos decorativos (numerales, máscaras, retículas, compás) llevan `data-layout-ignore="true"`.
- **Zona segura en 9:16:** ningún texto por debajo de y 1500.

### Escena 1 · Apertura (A) · 0,0–8,0 s

**Texto en pantalla:**
- Antetítulo (oro claro): **Trece edificios · cuatro actos**
- Título (caliza, 96 px): **Barranquilla**
- Subtítulo (caliza, itálica, 64 px): **Arquitectura del tiempo**
- Línea (caliza, 36 px): **Noventa años en noventa segundos.** Se confirma porque 1961 − 1871 = 90.

**Composición:**
- **9:16:** campo coral de y 0 a 1180. El numeral «18» sobre «71», a 420 px, va sangrado a la derecha entre y 260 y 1020. Bloque de tinta de y 1180 a 1920, con el texto entre y 1220 y 1500.
- **16:9:** coral de x 0 a 1150, con «1871» en una sola línea a 420 px. Tinta de x 1150 a 1920, con el texto entre x 1210 y 1820, y 300 y 780.

**Tiempos:**
- 0,0–1,2 s: el coral baja.
- 0,4–2,0 s: los dígitos ruedan de 0000 a 1871.
- 2,0–3,5 s: el título entra con máscara de línea.
- 6,6–8,0 s: zoom de ×1 a ×38 por el hueco inferior del «8», mientras crece el `circle()` de la escena 2.

### Escena 2 · Acto I (C) · 8,0–18,0 s

**Antetítulo** (oro claro): **Acto I · El río y el riel**

**Estación Montoya** (8,0–13,0 s · toma T01)
- Año: **1871**
- Línea: *Por sus puertas entraron máquinas y modas; salió el café del Magdalena Grande.*
- Rótulo: Hierro forjado inglés · Restaurada en 1999

**Iglesia de San Nicolás** (corte en el tiempo fuerte de 13,0 s · 13,0–18,0 s · toma T02)
- Año: **Finales del siglo XIX**
- Línea: *Nave única y dos torres de reloj que ordenan calles, procesiones y Carnaval.*
- Rótulo: Barrio San Nicolás

**Composición:**
- **9:16:** banda `#0B1220` de y 1200 a 1920, con el texto entre y 1230 y 1500.
- **16:9:** tercio izquierdo de x 0 a 620, con el texto entre x 100 y 560, y 560 y 980.

**Salida** (17,2–18,0 s): la banda sube y se vuelve papel caliza. El video de San Nicolás se encoge con FLIP hasta la ventana de la escena 3.

### Escena 3 · Acto II (B, díptico) · 18,0–31,0 s

**Rótulo de cabecera** (terracota, 30 px): **Acto II · La puerta del Estado**

**Lámina 1 · Antigua Aduana** (18,0–24,5 s · toma T03)
- Odómetro (terracota, 120 px): **1919**
- Cota: **1919 – 1921**
- Línea: *Aquí se pesaba, sellaba y tasaba cuanto subía desde Bocas de Ceniza.*
- Rótulo: Leslie O. Arbouin · Monumento nacional 1984

**Pase de página** (24,5 s): la lámina sale hacia x −1080 con una leve inclinación y la composición se invierte.

**Lámina 2 · Edificio Banco Dugand** (24,5–31,0 s · toma T04)
- Odómetro: rueda de **1919** a **1920**
- Cota: **1920 – 1922**
- Línea: *Columnata corintia para hacer visible la confianza. El banco se liquidó en 1925.*
- Rótulo: Leslie O. Arbouin · Monumento nacional 1996 · Restaurado 2016–2020

**Composición:**
- **9:16:** filete de cabecera en y 230. Ventana de x 84 a 984, y 330 a 1050. Cota horizontal en y 1075. Texto entre y 1110 y 1500.
- **16:9:** ventana de x 100 a 940, y 140 a 940. Pliegue de 1 px en x 960. Texto de x 1000 a 1820. En la lámina 2 los lados se invierten.

La retícula de plano va al 8 % de opacidad.

**Salida** (30,0–31,0 s): la página se dobla, el reverso es el mapa y la cota se convierte en el primer tramo de la ruta.

### Escena 4 · Ascenso por las calles (D) · 31,0–38,0 s

**Texto en pantalla:**
- Placa (caliza sobre verde de río, 64 px): **Acto III · Vértigo déco**
- Odómetro (oro claro): rueda de **1920** a **1930**
- Coordenadas en vivo (oro claro, Jost 30): de **10.9952° N, 74.7925° O** a **11.0050° N, 74.8080° O**

**Mapa:** `barranquilla-map.webp` con `grayscale(.6) brightness(.55)`. Los tramos de los actos I y II ya aparecen trazados en caliza al 40 %.

**Tiempos:**
- 31,5–36,0 s: el tramo de `MAP_ROUTE_LEGS` desde el Dugand hasta El Prado se dibuja en oro claro.
- 33,0–37,2 s: zoom de ×1 a ×2,6 sobre la chincheta.
- 37,2 s: la chincheta late.
- 37,5–38,3 s: iris `circle(0 at pin)` hasta `circle(2300px)`.

**Composición:**
- **9:16:** placa entre y 230 y 360. Odómetro y coordenadas entre y 1360 y 1500.
- **16:9:** placa de x 100 a 900, y 80 a 200. Compás de x 1500 a 1820. Coordenadas entre x 100 y 700, y 960 y 1010.

### Escena 5 · Acto III (C) · 38,0–49,0 s

**Antetítulo:** **Acto III · Vértigo déco**

**Hotel El Prado** (38,0–44,0 s · toma T05)
- Año: **1930**
- Línea: *El clima del Caribe no se combate con muros: se gana con sombra, aire y agua.*
- Rótulo: Burdette Higgins · Barrio-jardín El Prado
- Plano dorado: entre 38,4 y 39,9 s, la retícula de planta en oro claro de 1,5 px se dibuja ajustada a la piscina; se desvanece hacia 41,0 s.

**Barrido** (44,0 s, inicio del clímax): ocho fotogramas con `data-motion-blur="on"`.

**Estadio Romelio Martínez** (44,0–49,0 s · toma T06)
- Año: **1934**
- Línea: *Aletas déco y torres como proas para la multitud moderna del domingo.*
- Rótulo: Art déco deportivo

**Composición:**
- **9:16:** banda de y 1200 a 1920, con el texto entre y 1230 y 1500.
- **16:9:** tercio derecho de x 1300 a 1920, con el texto entre x 1360 y 1820, y 560 y 980.

**Salida** (48,4–49,0 s): franjas verticales de oro solar, como aletas, barren el cuadro.

### Escena 6 · Tríptico déco (E) · 49,0–61,0 s

**Cabecera** (tinta sobre oro solar, Piazzolla 60 px): **Vértigo déco · 1935–1937**

Cada panel se troquela en un tiempo fuerte y queda activo hasta que entra el siguiente. El dato del panel activo aparece junto al disco.

| Panel | Entra (s) | Toma | Pie (tinta, Jost 30) | Línea junto al disco |
|---|---|---|---|---|
| 1 | 49,0 | T07 | **Edificio Scadta** · 1935 · Manuel Carrerá | *Esquinas curvas como fuselajes en la primera capital aerocomercial de América.* |
| 2 | 53,0 | T08 | **Intendencia Fluvial** · 1935 | *Galerías sombreadas para vigilar el Magdalena sin quemarse. Hoy vigila memoria.* |
| 3 | 57,0 | T09 | **Teatro Colón** · Diseñado en 1937 · Manuel Carrerá | *Planos que evocan carabelas y una torre-lámpara para ópera, cine y galas.* |

**El disco:** de tinta, gira a 468°/s (78 rpm exactos). La etiqueta es oro claro con texto en tinta y muestra el año del panel activo.

**Composición:**
- **9:16:**
  - Cabecera entre y 230 y 380.
  - Tres paneles de 280 px de ancho, de x 90 a 990, y 420 a 1220, con calles de 30 px y filetes en tinta.
  - Pies de panel entre y 1235 y 1310.
  - Disco de 180 px en x 90, y 1320 a 1500. El dato va de x 300 a 990.
- **16:9:**
  - Columna izquierda de x 100 a 520: cabecera entre y 140 y 420, dato entre y 460 y 620 y disco de 300 px entre y 660 y 960.
  - Paneles de 386 px de ancho, de x 590 a 1808, y 140 a 840.
  - Pies de panel entre y 870 y 990.

**Salida** (60,2–61,0 s): el disco gira hacia atrás, la etiqueta rueda de 1937 a 1935 y el disco viaja hasta ser el ojo del «9» de la escena 7. Los paneles se abren como contraventanas sobre el coral.

### Escena 7 · Paseo Bolívar (A) · 61,0–71,0 s

**Antetítulo** (oro claro sobre tinta): **Acto III · Paseo Bolívar**

**Teatro Rex** (61,0–66,0 s · toma T10, vista dentro de los dígitos de «1935» con máscara SVG)
- Año: **7 de febrero de 1935**
- Línea: *Aletas verticales, refrigeración y cine sonoro en pleno centro.*
- Rótulo: Manuel Carrerá · Mirador curvo esquinero

**Cambio al García** (66,0–66,6 s): cada dígito pasa a la toma T11, uno tras otro, con 0,2 s de separación. Entre 66,0 y 67,0 s solo rueda el último dígito: 5, 6, 7, 8, 9.

**Edificio García** (66,0–71,0 s)
- Año: **c. 1939**
- Línea: *Una silueta escalonada que la ciudad dibuja de memoria, sin fotografía.*

**Composición:**
- **9:16:** «19» sobre «35», a 520 px, sangrado entre y 240 y 1200. Bloque de tinta de y 1240 a 1920, con el texto entre y 1280 y 1500.
- **16:9:** numeral de x 0 a 1300. Tinta de x 1320 a 1920, con el texto entre x 1370 y 1820, y 300 y 800.

**Salida** (70,2–71,0 s): el «1939» pasa a tinta y se encoge hasta quedar como origen izquierdo de la cota de la escena 8. El papel sube y el coral se retira.

### Escena 8 · Acto IV (B, lámina de alzado) · 71,0–85,0 s

**Rótulo de cabecera** (terracota): **Acto IV · La ciudad institucional**

**La cota mide el tiempo.** Es una cota horizontal con «1939» en el extremo izquierdo, «1961» en el derecho y una marca intermedia rotulada «mediados del s. XX». Toda la hoja lleva retícula.

**Palacio de Bellas Artes** (71,0–77,0 s · toma T12)
- Año: **Mediados del siglo XX**
- Línea: *Pórtico, teja y patios abiertos: la cultura pensada como taller.*
- Rótulo: Neocolonial revival
- El odómetro está oculto.

**Las lamas** (77,0 s): la ventana se parte en 12 lamas verticales que giran 90° en `rotateY`, con 0,02 s de desfase entre una y otra. Mientras giran, el odómetro (terracota, 120 px) aparece y rueda de **1939** a **1961**.

**Edificio de la Caja Agraria** (77,0–85,0 s)
- Toma T13 de 77,0 a 81,0 s; corte seco en el tiempo fuerte; toma T14 de 81,0 a 85,0 s.
- Año: **Concurso premiado en 1961**
- Línea: *Quiebrasoles de concreto contra el sol de la tarde. La confianza, construida con losas.*
- Rótulo: Fernando Martínez Sanabria

**Composición:**
- **9:16:** cabecera entre y 230 y 300. Ventana de x 84 a 984, y 330 a 1110. Cota en y 1135. Texto entre y 1170 y 1500.
- **16:9:** ventana de x 100 a 1240, y 80 a 960. Cota en y 990. Texto de x 1300 a 1820, y 120 a 960.

**Salida** (85,0 s): las lamas giran una última vez y revelan el mapa.

### Escena 9 · Cierre (D) · 85,0–90,0 s

**Mapa:** 85,0–85,6 s, las lamas revelan el mapa. A partir de 85,6 s las 13 chinchetas se encienden en orden cronológico, con 0,12 s de separación, y terminan en 87,0 s. La ruta completa queda en oro claro y el compás, centrado.

**Texto en pantalla:**
- Placa (caliza sobre verde de río, 64 px): **Barranquilla · Arquitectura del tiempo**
- Tesis (caliza, itálica, 36 px), desde 86,0 s: *De los muros gruesos a los quiebrasoles: noventa años aprendiendo a hacer sombra.* Sale de los propios datos: San Nicolás, El Prado, la Intendencia y la Caja.
- Créditos (Jost 30, caliza), desde 87,0 s: **Música: «Viva el Carnaval» (1929) · Ángel María Camacho y Cano · Canta Alcides Briceño**
- URL (Jost 30, oro claro): **nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo**
- Logo: `assets/logo-grupo-sentidos.svg`. Va en caliza monocroma si el SVG lo permite; si no, sobre una placa caliza.

**Composición:**
- **9:16:** placa con título y tesis entre y 230 y 460. Placa de créditos, URL y logo entre y 1300 y 1500.
- **16:9:** placa de x 100 a 900, y 80 a 300. Créditos y URL de x 100 a 1100, y 860 a 1000. Logo de x 1640 a 1820, y 860 a 1000.

**Final:** la imagen se mantiene hasta 89,5 s y funde a `#0B1220` en el fotograma 2700.

---

## 3. Tomas WebGL (`capture_3d_footage.mjs`)

**Prohibición absoluta:** ni el borde circular del pedestal ni sus anillos pueden entrar en cuadro, en ningún fotograma.

**Reglas de cámara:**
- Con elevación de 7° o menos, el encuadre se desplaza para que el suelo salga por abajo.
- En los picados, el `fov` se cierra para que el cuadro quede dentro de la huella del edificio.
- En 16:9 con tercio lateral, el edificio se centra en la parte visible del cuadro.

**Cómo leer la columna `viewOffset`:** son porcentajes del cuadro que indican dónde queda el edificio. `x` positivo lo corre a la derecha; `y` positivo lo sube, y así el suelo sale por abajo. Claude CLI traduce estos valores al signo que use `setViewOffset`.

**Margen y control de calidad:** cada toma se graba 1 s más de lo que dura en pantalla (0,5 s antes y 0,5 s después). La hoja de contacto revisa el primer fotograma, el central y el último.

| ID | `slug` | Esc. | Tipo | el0 / el1 | distMul0 / 1 | az0 / az1 (rel.) | fov | viewOffset 9:16 | viewOffset 16:9 | Formato | Pantalla | Grabación |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T01 | `estacion-montoya` | 2 | Contrapicado monumental, travelling lateral | 3° / 5° | 0,52 / 0,48 | −12° / +8° | 36 | x 0, y +16 % | x +16 %, y +14 % | 9:16 + 16:9 | 5,0 s | 6,0 s |
| T02 | `iglesia-san-nicolas` | 2 | Grúa ascendente por las torres | 3° / 16° | 0,52 / 0,52 | 0° / 0° | 34 | x 0, y de +18 % a +8 % | x +16 %, y de +18 % a +8 % | 9:16 + 16:9 | 5,0 s | 6,0 s |
| T03 | `antigua-aduana` | 3 | Frontal simétrico: arcadas y frontón, empuje lento | 4° / 4° | 0,60 / 0,56 | 0° / 0° | 34 | x 0, y +14 % | igual | 1:1 (1600²) | 6,5 s | 7,5 s |
| T04 | `banco-dugand` | 3 | Escorzo rasante de la columnata corintia | 5° / 5° | 0,48 / 0,48 | 70° / 64° | 30 | x 0, y +12 % | igual | 1:1 | 6,5 s | 7,5 s |
| T05 | `hotel-el-prado` | 5 | Picado cenital de la piscina, rotación mientras baja | 40° / 34° | 0,62 / 0,58 | 0° / 15° | 28 | x 0, y +16 % | x −16 %, y 0 | 9:16 + 16:9 | 6,0 s | 7,0 s |
| T06 | `estadio-romelio-martinez` | 5 | Contrapicado de la torre de acceso en proa; entra rápido para empalmar con el barrido | 3° / 7° | 0,50 / 0,46 | 35° / 45° | 34 | x 0, y +16 % | x −16 %, y +14 % | 9:16 + 16:9 | 5,0 s | 6,0 s |
| T07 | `edificio-scadta` | 6 | Macro de la esquina curva, grúa | 6° / 9° | 0,46 / 0,46 | 45° / 52° | 30 | x 0, y +12 % | (recorte) | 9:16, recorte al centro | 12,0 s | 13,0 s |
| T08 | `intendencia-fluvial` | 6 | Rasante de las galerías al río | 4° / 4° | 0,48 / 0,46 | 65° / 60° | 30 | x 0, y +14 % | (recorte) | 9:16, recorte al centro | 8,0 s | 9,0 s |
| T09 | `teatro-colon` | 6 | Contrapicado de la torre-lámpara | 3° / 8° | 0,50 / 0,47 | −30° / −22° (lado de la torre) | 32 | x 0, y +16 % | (recorte) | 9:16, recorte al centro | 4,0 s | 5,0 s |
| T10 | `cine-rex` | 7 | Macro de las aletas y el mirador esquinero, travelling | 6° / 6° | 0,45 / 0,45 | −15° / +15° | 30 | x 0, y +20 % | x −16 %, y +14 % | 9:16 + 16:9 (máscara) | 5,6 s | 6,6 s |
| T11 | `edificio-garcia` | 7 | Contrapicado sobre la esquina escalonada | 3° / 7° | 0,46 / 0,44 | 45° / 45° (bisectriz) | 34 | x 0, y +20 % | x −16 %, y +14 % | 9:16 + 16:9 (máscara) | 5,0 s | 6,0 s |
| T12 | `bellas-artes` | 8 | Frontal del pórtico columnado, empuje | 5° / 8° | 0,55 / 0,50 | 0° / 6° | 34 | x 0, y +14 % | igual | 1:1 | 6,0 s | 7,0 s |
| T13 | `caja-agraria` | 8 | Rasante de los quiebrasoles (las lamas se superponen en ritmo) | 4° / 4° | 0,48 / 0,46 | 80° / 74° | 30 | x 0, y +14 % | igual | 1:1 | 4,0 s | 5,0 s |
| T14 | `caja-agraria` | 8 | Contrapicado frontal simétrico de cierre | 3° / 3° | 0,50 / 0,47 | 0° / 0° | 36 | x 0, y +16 % | igual | 1:1 | 4,0 s | 5,0 s |

**Reparto de tipos de toma:**
- Contrapicado: T01, T02, T06, T09, T11, T14.
- Picado: T05.
- Escorzo o macro: T04, T07, T08, T10, T13.
- Frontal: T03, T12.

En total son 14 tomas y unos 96,6 s de grabación.

---

## Pasos para Claude CLI

1. Ajustar ±2 fotogramas cada `data-start` al tiempo fuerte detectado. La suma tiene que seguir dando 2700 fotogramas.
2. Grabar T01 a T14 y generar la hoja de contacto. Si una toma muestra el pedestal o sus anillos, se descarta y se corrige el ángulo o el `viewOffset`.
3. Pasar `hyperframes check` con los mínimos de 30 px (9:16) y 29 px (16:9).
4. Revisar que ningún texto en pantalla ni ningún comentario del HTML use flechas, que ningún texto lleve `border-left` y que el coral nunca tenga texto encima.

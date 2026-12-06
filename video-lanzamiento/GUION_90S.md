# Parte 2: guion cinematográfico de 90 s

**Barranquilla · Arquitectura del tiempo (1871–1961)**
Duración: 90,0 s, 2700 fotogramas a 30 fps, en 9 escenas. Hay dos composiciones nativas, una vertical 9:16 (1080×1920) y una horizontal 16:9 (1920×1080), y las dos comparten el texto y los tiempos.

---

## 0. Reglas comunes

### Audio
- **De 0,0 a 85,0 s** suena la grabación original de «Viva el Carnaval» (1929), desde su segundo 0,0 hasta el 85,0. Así se conserva la curva de energía que ya está medida.
- **De 85,0 a 90,0 s** suena la cadencia final de la grabación, es decir, los últimos 5 s de los 185 s disponibles. El empalme lleva un fundido de potencia constante de 0,4 s (de 84,8 a 85,2). Antes de cerrar el montaje, hay que correr el punto de unión al tiempo fuerte medido más cercano a 85,0 en las dos piezas.
- No se añade un fundido artificial al final. Si la cola de la grabación tiene soplido, basta con un fundido de 0,3 s en el último ruido.
- Los cortes y las cortinas caen en tiempos fuertes medidos. Los tiempos de este guion son nominales y aceptan un ajuste de ±3 fotogramas para quedar en el pulso.

### Composición

| | 9:16 (1080×1920) | 16:9 (1920×1080) |
|---|---|---|
| Zona segura | x 96–984 · y 260–1540 (abajo quedan libres 380 px para la interfaz de la plataforma) | x 120–1800 · y 90–990 |
| Edificio 3D | Ocupa todo el lienzo y queda anclado en el tercio central (y 300–1150) | Ocupa todo el lienzo y queda anclado en los dos tercios derechos (centro en x ≈ 1180) |
| Bloque de texto | Abajo, y 1180–1540, sobre un velo degradado de 0 a 62 % que arranca en y 1050 | Columna izquierda, x 120–780, alineada abajo (y 640–960), sobre un velo lateral de 0 a 55 % |
| Rótulo de acto | Arriba, en y 260 | Arriba a la izquierda, en (120, 90) |
| FOV de cámara | 52° vertical | 36° vertical |

### Tipografía
Se usan Piazzolla y Jost, con la paleta vigente del sitio.

| Elemento | Familia | 9:16 | 16:9 |
|---|---|---|---|
| Título de apertura | Piazzolla 600 | 148 px | 128 px |
| Nombre del edificio | Piazzolla 600 | 76 px | 60 px |
| Ficha (fecha, autor) | Jost 500, en versalitas | 30 px | 24 px |
| Línea de texto | Jost 400 | 44 px, interlínea 1,25 | 36 px, interlínea 1,3 |
| Rótulo de acto | Jost 600 en mayúsculas, con espaciado de 0,12 em | 26 px | 22 px |
| Créditos | Jost 400 | 24 px | 20 px |

### Animación del texto
- **Entrada:** cada palabra se revela con una máscara ascendente de 18 fotogramas y 2 fotogramas de desfase entre palabras.
- **Salida:** el texto se funde en 10 fotogramas.
- **Velocidad de lectura:** nunca más de 2,6 palabras por segundo de permanencia.

### Prohibiciones
- Ningún marco de teléfono ni ventana flotante.
- Ningún encuadre que deje vacío de fondo.
- Ninguna flecha en el texto en pantalla.

### Cortina editorial
Es una banda sólida del color de acento que atraviesa el cuadro en 0,5 s. En 9:16 baja de arriba abajo; en 16:9 corre de izquierda a derecha. El edificio cambia detrás de la banda.

---

## 1. Mapa de escenas

| # | Clip | data-start | data-duration | Fotogramas | Música | Edificios |
|---|---|---|---|---|---|---|
| 1 | `s1-obertura` | 0 | 8 | 0–239 | Introducción instrumental | Estación Montoya en silueta |
| 2 | `s2-acto-i` | 8 | 11.5 | 240–584 | Paseo elegante | Estación Montoya, San Nicolás |
| 3 | `s3-acto-ii` | 19.5 | 11.5 | 585–929 | Paseo elegante | Aduana, Banco Dugand |
| 4 | `s4-mapa` | 31 | 13 | 930–1319 | Primer ascenso | Mapa de calles a sangre completa |
| 5 | `s5-acto-iii-a` | 44 | 13.5 | 1320–1724 | Clímax | Hotel El Prado, Romelio Martínez, Teatro Rex |
| 6 | `s6-acto-iii-b` | 57.5 | 13.5 | 1725–2129 | Clímax | Scadta, Intendencia Fluvial, Teatro Colón, Edificio García |
| 7 | `s7-interfaz` | 71 | 8 | 2130–2369 | Meseta | Edificio García en macro, con enfoques 3D y dial |
| 8 | `s8-acto-iv` | 79 | 6 | 2370–2549 | Último impulso | Bellas Artes, Caja Agraria |
| 9 | `s9-cierre` | 85 | 5 | 2550–2699 | Cadencia final | Tesis y firma |

Suma: 8 + 11,5 + 11,5 + 13 + 13,5 + 13,5 + 8 + 6 + 5 = **90,0 s**. Aparecen los 13 edificios.

```html
<section class="clip" id="s1-obertura"   data-start="0"    data-duration="8"></section>
<section class="clip" id="s2-acto-i"     data-start="8"    data-duration="11.5"></section>
<section class="clip" id="s3-acto-ii"    data-start="19.5" data-duration="11.5"></section>
<section class="clip" id="s4-mapa"       data-start="31"   data-duration="13"></section>
<section class="clip" id="s5-acto-iii-a" data-start="44"   data-duration="13.5"></section>
<section class="clip" id="s6-acto-iii-b" data-start="57.5" data-duration="13.5"></section>
<section class="clip" id="s7-interfaz"   data-start="71"   data-duration="8"></section>
<section class="clip" id="s8-acto-iv"    data-start="79"   data-duration="6"></section>
<section class="clip" id="s9-cierre"     data-start="85"   data-duration="5"></section>
```

---

## 2. Escenas

### Escena 1 · Obertura (0,0–8,0 s · introducción de danzón)

**Imagen:** cielo de la época de 1871 al amanecer, con la Estación Montoya a contraluz y el río al fondo. La cámara se eleva despacio, con una grúa de +6 m y un acercamiento de 4 %, sin cortes.
- **9:16:** la estación queda pequeña, abajo en y 1000–1150. El cielo llena los dos tercios superiores y el título se lee sobre el cielo, centrado en y 640.
- **16:9:** la estación queda a la derecha, en x 1100–1700. El título va en la columna izquierda.

**Texto en pantalla**

| Entra–sale | Texto | Palabras |
|---|---|---|
| 0,8–7,6 | **Barranquilla** | 1 |
| 1,6–7,6 | ARQUITECTURA DEL TIEMPO · 1871–1961 | 4 |
| 4,0–7,6 | Noventa años contados en fachadas. | 5 |

**Salida:** a los 7,6 s el texto se funde. A los 8,0 s, en el primer tiempo fuerte del paseo, entra la escena 2 con un acercamiento continuo, sin cortina.

---

### Escena 2 · Acto I, el río y el riel (8,0–19,5 s)

**Plano A: Estación Montoya, de 8,0 a 14,6 s.** Es un plano largo y contemplativo. La cámara hace un travelling lateral de 14° de órbita a la altura del andén, con el ladrillo claro y el hierro en primer término.
- **9:16:** encuadre vertical sobre el cuerpo central y el reloj, con la cámara 1,6 m por encima del suelo.
- **16:9:** la fachada larga atraviesa el cuadro y los rieles se fugan a la izquierda, por detrás de la columna de texto.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 8,0–19,2 | ACTO I · EL RÍO Y EL RIEL | 6 |
| 8,4–14,4 | **Estación Montoya** · 1871 | 3 |
| 9,0–14,4 | Por el riel entraron máquinas, tipografías y modas. Salió el café. | 11 |
| 12,2–14,4 | Calló en 1940. | 3 |

**Transición:** a los 14,6 s, corte en un tiempo fuerte.

**Plano B: Iglesia de San Nicolás, de 14,6 a 19,5 s.** La cámara se inclina de abajo arriba hasta las dos torres de reloj. La luz es de media mañana.
- **9:16:** las dos torres llenan el alto del cuadro, que es el encuadre natural de este edificio.
- **16:9:** la iglesia va de frente a la derecha y la calle del barrio se abre hacia la izquierda.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 14,8–19,2 | **Iglesia de San Nicolás** · finales del siglo XIX | 7 |
| 15,4–19,2 | Dos torres de reloj para un barrio de talleres y Carnaval. | 11 |

---

### Escena 3 · Acto II, la puerta del Estado (19,5–31,0 s)

**Plano A: Antigua Aduana, de 19,5 a 26,6 s.** Es un plano largo. La cámara se acerca a ras del agua hacia las arcadas y el frontón, y sube 3 m al final.
- **9:16:** el frontón queda en el tercio superior y las arcadas se repiten hacia abajo.
- **16:9:** la Aduana aparece completa y frontal, con el reflejo del Magdalena en el cuarto inferior.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 19,6–30,8 | ACTO II · LA PUERTA DEL ESTADO | 6 |
| 19,8–26,4 | **Antigua Aduana** · 1919–1921 · Leslie O. Arbouin | 7 |
| 20,4–26,4 | Aquí se pesaba, sellaba y tasaba lo que subía desde Bocas de Ceniza. | 13 |
| 24,4–26,4 | Mostrador del Estado frente al agua. | 6 |

**Transición:** cortina editorial de 26,4 a 26,9 s.

**Plano B: Banco Dugand, de 26,6 a 31,0 s.** La cámara recorre la columnata corintia en un barrido de fuste en fuste, con el foco desplazándose entre las columnas.
- **9:16:** dos columnas en primer plano, en vertical.
- **16:9:** cinco columnas en fuga diagonal.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 27,0–30,8 | **Banco Dugand** · 1920–1922 | 4 |
| 27,4–30,8 | Columnas corintias para construir confianza. | 5 |
| 29,0–30,8 | Se liquidó en 1925. | 4 |

---

### Escena 4 · Vuelo sobre el mapa (31,0–44,0 s · primer ascenso festivo)

**Imagen:** `barranquilla-map.webp` a sangre completa, sin marco ni borde. El norte queda siempre arriba. La ruta `MAP_ROUTE_LEGS` se dibuja con un trazo animado de 6 px en 9:16 y 5 px en 16:9, con un marcador que late en cada tiempo fuerte.

**Cámara**
- El centro de cámara sigue la polilínea con una anticipación de 0,6 s y un suavizado crítico.
- **Zum:**

  | Tiempo | Zum | Momento |
  |---|---|---|
  | 31,0 | 2,0× | Zona Portuaria |
  | 34,5 | 2,4× | Cruce de San Nicolás |
  | 38,0 | 2,2× | Paseo Bolívar |
  | 40,0–43,4 | 2,0× | Subida por la Carrera 54 |
  | 43,4–44,0 | 1,8× | Llegada a El Prado, con respiro |

- **9:16:** el recorrido avanza sobre todo en vertical, de modo que el cuadro alto lo acompaña de forma natural. Los rótulos de calle van a la derecha del trazo.
- **16:9:** se aprovecha el ancho para mostrar la trama a los dos lados. Los rótulos van arriba del trazo.

**Rótulos sobre el mapa** (Jost 600 en mayúsculas, 28 px en 9:16 y 22 px en 16:9, con un halo oscuro de 2 px)

| Entra | Rótulo |
|---|---|
| 31,3 | ZONA PORTUARIA |
| 33,8 | SAN NICOLÁS |
| 37,0 | PASEO BOLÍVAR |
| 39,6 | CARRERA 54 |
| 42,6 | EL PRADO |

Las chinchetas de las paradas por las que se pasa (Montoya, Aduana, San Nicolás, Colón, García, Rex y Hotel El Prado) se encienden durante 0,3 s cuando el trazo las alcanza.

**Texto en pantalla**

| Entra–sale | Texto | Palabras |
|---|---|---|
| 32,0–37,6 | Del río al barrio-jardín, calle por calle. | 7 |
| 38,4–43,6 | Por la Carrera 54, la ciudad subió hacia El Prado. | 10 |

**Transición:** a los 44,0 s, justo sobre la chincheta del Hotel El Prado, la cámara del mapa se funde en la cámara 3D, que baja en picado hasta el hotel. Es un cruce de 12 fotogramas.

---

### Escena 5 · Acto III-a, vértigo déco (44,0–57,5 s · clímax)

**Plano A: Hotel El Prado, de 44,0 a 49,6 s.** Es un plano largo. La cámara baja de una cenital a 40° hasta la piscina y se queda entre las alas.
- **9:16:** el agua llena el primer término y un ala sube por el borde izquierdo.
- **16:9:** las dos alas abrazan la piscina en una simetría completa.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 44,0–46,5 | ACTO III · VÉRTIGO DÉCO, en tamaño grande y centrado | 4 |
| 46,5–57,3 | El mismo rótulo, ya pequeño y fijo en su posición | — |
| 44,6–49,4 | **Hotel El Prado** · 1930 · Burdette Higgins | 6 |
| 45,4–49,4 | Alas alrededor de la piscina. Contra el calor, sombra, aire y agua. | 12 |

**Transición:** cortina editorial de 49,4 a 49,9 s.

**Plano B: Estadio Romelio Martínez, de 49,6 a 52,6 s.** Es un plano de impulso: la cámara sube de golpe por una torre de acceso, como una proa vista desde abajo.
- **9:16:** una sola torre en vertical, de lado a lado.
- **16:9:** dos torres que encuadran el texto.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 49,8–52,4 | **Estadio Romelio Martínez** · 1934 | 4 |
| 50,2–52,4 | Torres como proas para la multitud del domingo. | 8 |

**Transición:** corte en un tiempo fuerte a los 52,6 s.

**Plano C: Teatro Rex, de 52,6 a 57,5 s.** Es un plano largo. La cámara rodea 20° el mirador curvo de la esquina y las aletas verticales cortan la luz.
- **9:16:** la curva de la esquina queda centrada y las aletas se leen como líneas verticales.
- **16:9:** se ven las dos calles que forman la esquina.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 52,8–57,3 | **Teatro Rex** · 7 de febrero de 1935 | 6 |
| 53,4–57,3 | Manuel Carrerá: esquina curva, aire refrigerado, cine sonoro. | 8 |

---

### Escena 6 · Acto III-b, el paseo encendido (57,5–71,0 s · cumbre del clímax)

**Plano A: díptico de Scadta e Intendencia Fluvial, de 57,5 a 63,0 s.** Son dos cámaras simultáneas, cada una en su mitad del cuadro, separadas por un filo de 4 px del color de acento.
- **9:16:** Scadta arriba (y 0–960) e Intendencia abajo (y 960–1920). El texto de cada uno va dentro de su mitad.
- **16:9:** Scadta a la izquierda e Intendencia a la derecha. El texto va abajo en cada mitad.
- **Cámaras:** en Scadta, la cámara rodea la esquina curva como si siguiera un fuselaje. En Intendencia, avanza despacio bajo la galería sombreada, con el río al fondo.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 57,8–62,8 | **Edificio Scadta** · 1935 | 3 |
| 58,2–62,8 | Esquinas curvas como fuselajes. Desde 1919, el río fue pista. | 10 |
| 59,6–62,8 | **Intendencia Fluvial** · 1935 | 3 |
| 60,0–62,8 | Registraba embarcaciones y ordenaba atraques. Hoy es sede de Cultura. | 10 |

**Transición:** cortina editorial de 62,8 a 63,3 s.

**Plano B: Teatro Colón, de 63,0 a 66,0 s.** Es un plano de impulso: la cámara asciende por la torre-lámpara lateral y los planos angulosos.
- **9:16:** la torre-lámpara ocupa todo el alto.
- **16:9:** la fachada en escorzo, con la torre a la derecha.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 63,2–65,8 | **Teatro Colón** · diseñado en 1937 | 5 |
| 63,6–65,8 | Planos de carabela sobre el Paseo Bolívar. | 7 |

**Transición:** corte en un tiempo fuerte a los 66,0 s.

**Plano C: Edificio García, de 66,0 a 71,0 s.** Es un plano largo y marca el punto más alto de luz del video. La cámara sube por la torre escalonada de la esquina, peldaño por peldaño, al pulso de la música.
- **9:16:** la torre en vertical completa, desde la acera hasta la corona.
- **16:9:** la esquina con el Paseo Bolívar extendiéndose a la izquierda.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 66,2–70,8 | **Edificio García** · c. 1939 | 4 |
| 66,6–70,8 | Torre escalonada en la esquina del Paseo Bolívar. | 8 |
| 68,6–70,8 | La ciudad la dibuja de memoria. | 6 |

**Salida:** el Edificio García pasa sin corte a la escena 7, con la cámara metiéndose en su fachada.

---

### Escena 7 · La interfaz en macro (71,0–79,0 s)

**Imagen:** el Edificio García en 3D a sangre completa, con la interfaz real del recorrido superpuesta a escala real y ampliada **1,8×**. Se ven los botones de enfoque 3D y el dial de radio de época, con sus etiquetas y su diseño reales capturados de la versión publicada. No hay marco de dispositivo ni área vacía.

**Coreografía**

| Tiempo | Acción |
|---|---|
| 71,0–71,8 | Acercamiento hasta los controles de enfoque. El edificio sigue vivo detrás, desenfocado al 30 %. |
| 72,0 · 73,6 · 75,2 | Tres pulsaciones, una en cada tiempo fuerte. Cada una muestra un halo de toque de 0,2 s, y el modelo 3D cambia de enfoque al mismo tiempo, con una transición de cámara de 0,6 s. |
| 75,6–78,6 | La cámara baja hasta el dial a 1,8×. La aguja gira con la música y la etiqueta de época cambia. |
| 78,6–79,0 | Corte en un tiempo fuerte a la escena 8. |

- **9:16:** los controles ocupan el ancho útil (x 96–984) y el edificio llena el resto del cuadro.
- **16:9:** los controles quedan a la izquierda, a 1,8×, y el cambio de enfoque se ve a la derecha.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 72,0–75,4 | Cada edificio se mira desde sus enfoques. | 7 |
| 75,8–78,8 | Y cada época suena en el dial. | 7 |

---

### Escena 8 · Acto IV, la ciudad institucional (79,0–85,0 s)

**Plano A: díptico de Bellas Artes y Caja Agraria, de 79,0 a 82,0 s.**
- **9:16:** Bellas Artes arriba y Caja Agraria abajo.
- **16:9:** Bellas Artes a la izquierda y Caja Agraria a la derecha.
- **Cámaras:** en Bellas Artes, la cámara avanza bajo el pórtico columnado hacia el patio. En Caja Agraria, hace un barrido por los quiebrasoles con luz rasante de la tarde.

**Plano B: Caja Agraria a pantalla completa, de 82,0 a 85,0 s.** A los 82,0 s, en un tiempo fuerte, la mitad de Caja Agraria se expande en 0,5 s hasta ocupar todo el cuadro. Luego la cámara sube por la torre desde el zócalo de ventanillas.

| Entra–sale | Texto | Palabras |
|---|---|---|
| 79,0–84,8 | ACTO IV · LA CIUDAD INSTITUCIONAL | 5 |
| 79,2–81,9 | **Palacio de Bellas Artes** · mediados del siglo XX | 8 |
| 79,6–81,9 | Patios y arcadas donde se formaron artistas costeños. | 8 |
| 79,6–81,9 | *Registro parcialmente abierto.* (con el tamaño de los créditos) | 3 |
| 80,2–84,8 | **Caja Agraria** · concurso premiado en 1961 · Fernando Martínez Sanabria | 9 |
| 82,4–84,8 | Quiebrasoles de concreto frente al sol de la tarde. | 9 |

---

### Escena 9 · Cierre (85,0–90,0 s · cadencia final)

**Imagen:** la cámara de la Caja Agraria se aleja y sube, y el cielo de 1961 queda dominando el cuadro. El encuadre se fija a los 87,0 s y desde ahí el último fotograma es estable, útil como cierre y como miniatura.
- **9:16:** la tesis va centrada en y 760 y la firma en el bloque inferior (y 1240–1520).
- **16:9:** la tesis va en la columna izquierda (y 380) y la firma abajo a la izquierda (y 820–960).

| Entra–sale | Texto | Palabras |
|---|---|---|
| 85,2–90,0 | Noventa años: del hierro inglés al quiebrasol de concreto. | 9 |
| 87,0–90,0 | Logo de Grupo Sentidos · Néstor De León | 3 |
| 87,2–90,0 | `{{URL_PUBLICA}}` | 1 |
| 87,4–90,0 | Música: «Viva el Carnaval» (1929), danzón de Ángel María Camacho y Cano. Voz: Alcides Briceño. | 15, como crédito y sin obligación de leerlo completo |

**Salida:** no hay fundido a negro. La imagen se mantiene hasta el fotograma 2699 y la cadencia de la grabación cierra sola.

---

## 3. Antes del render

1. **URL pública:** no la tengo verificada, así que en el guion queda como `{{URL_PUBLICA}}`. Hay que sustituirla por la dirección vigente del recorrido.
2. **Etiquetas de la interfaz:** los textos de los botones de enfoque y del dial deben salir de la captura de la versión publicada. No los inventé en este guion.
3. **Ajuste al pulso:** hay que alinear cada corte y el empalme de audio de los 85,0 s a los tiempos fuertes medidos de la grabación, con un margen de ±3 fotogramas.
4. **Ningún texto en pantalla incluye datos que no estén en `main.js`.** La tesis final contrasta dos materiales que sí figuran en las fichas: el hierro forjado inglés de la Estación Montoya y los quiebrasoles de concreto de la Caja Agraria.

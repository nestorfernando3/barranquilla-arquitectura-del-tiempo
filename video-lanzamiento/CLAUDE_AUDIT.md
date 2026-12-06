# Auditoría y reescritura con Claude Code CLI (`claude -p`)

- **Herramienta ejecutada:** `/Users/nestor/.local/bin/claude -p` (v2.1.319)
- **Fecha:** 2026-12-06
- **Insumos auditados:** `PRODUCT.md`, `recorrido-narrativo/main.js` (`ACTS` y las 13 paradas `STOPS`), `video-lanzamiento/SPEC.md`, `video-lanzamiento/REVIEW.md`, `video-lanzamiento/STORYLINES.md` y las composiciones completas de `video-lanzamiento/vertical-9x16/` y `video-lanzamiento/horizontal-16x9/`.

---

## Salida íntegra de `/Users/nestor/.local/bin/claude -p`

### 1. Auditoría crítica

#### Errores de hecho (P0)

| # | Dónde | Problema | Corrección aplicada |
|---|---|---|---|
| 1 | `headline-hook`, `01-hook` (ambos formatos) | «Barranquilla nació de un muelle» no tiene respaldo en `main.js`. Ninguna de las 13 paradas es un muelle, y la Estación Montoya habla de un ferrocarril que «ató a Barranquilla con el mar». | «El riel ató a Barranquilla con el mar» (casi literal de `main.js`). |
| 2 | `04-climax` (ambos) | «Un siglo» no es exacto: 1871–1961 son 90 años. | «Noventa años de Barranquilla, edificio por edificio». |
| 3 | `02-actos` 16:9 | Las etiquetas de acto inventan nombres: «Puerto y Estado», «El Prado», «Modernidad». | Usar los nombres reales de `ACTS` (`Acto II · La puerta del Estado`, `Acto III · Vértigo déco`, `Acto IV · La ciudad institucional`). |
| 4 | `02-actos` 16:9, Teatro Rex | «1935 · Noche de estreno»: `main.js` da el 7 de febrero de 1935, pero no dice que fuera de noche. | «7 de febrero de 1935 · Manuel Carrerá». |
| 5 | `02-actos` 9:16 | `PUERTO / PRADO / DÉCO / CONCRETO` parecen cuatro actos, pero El Prado y el Rex pertenecen al mismo Acto III. El Acto I solo aparece en el hook. | Etiquetar cada bloque con su acto real (`ACTS`). |
| 6 | Caja Agraria (ambos) | «1961» aparece sin matiz. En `main.js` es «Concurso premiado en 1961», no la fecha de construcción. | Añadir «Concurso premiado en 1961». |
| 7 | `03-prueba` (ambos) | Las placas `ui-tour-map.png` previas mostraban segmentos rectos y no la ruta por calles recién implementada. | Re-capturar en `#parada=hotel-el-prado` tras la actualización del mapa (en M3). |
| 8 | `SPEC.md:19`, `STORYLINES.md` (Opción C) | Quedaban restos editoriales viejos: «solo en palabra clave río», «Cada edificio responde al río», «nació de un muelle», «minimapa SVG del Magdalena», «Cine Rex». | Limpiados y alineados con la versión final. |

#### Narrativa, ritmo y voz

- **Arco:** la ráfaga de cuatro cielos funciona visualmente, pero el argumento previo se fracturaba entre «nació de un muelle» y «Un siglo... edificio por edificio». Con «El riel ató a Barranquilla con el mar» en el inicio y «Noventa años de Barranquilla, edificio por edificio» en el clímax, el arco abre con el primer edificio en pantalla y cierra el período 1871–1961 completo.
- **Clip repetido:** `hotel-el-prado.mp4` aparecía dos veces solapando el mismo tramo de órbita (`0,5–2,5 s` en actos 16:9 y `0–4,0 s` en clímax). Se separa en dos tramos disjuntos: `3,60–4,95 s` (9:16) / `3,50–4,95 s` (16:9) en `02-actos` y `0,00–3,50 s` en `04-climax`.
- **Prueba de producto:** pasa de `4,5 s` a `4,0 s`, adelanta el cierre a `19,0 s` y nombra explícitamente la ruta en el mapa («13 edificios, cuatro actos / Modelos 3D · ruta en el mapa · música de época»).
- **CTA y variables:** se retira «gratis» (tono promocional) por «Haz el recorrido», y `cta-url` queda unificada en ambos `index.html` como `nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo`.
- **Diferencias menores corregidas:** kicker unificado a `Barranquilla · 1871–1961`; en `01-hook` 9:16 se corrige la jerarquía invertida poniendo `Acto I · El río y el riel` arriba en dorado y `Estación Montoya` como título.
- **Crédito musical y aviso de derechos:** se incorpora crédito visible de «Viva el Carnaval» (1929), Ángel María Camacho y Cano · canta Alcides Briceño en `05-cierre`. *(Nota de verificación previa a redes: `PRODUCT.md` indica que la web no aloja audio propio; el video de lanzamiento sí incorpora la grabación de 1929, por lo que conviene confirmar el estado de derechos de autor en Colombia antes de distribuirlo en plataformas con Content ID.)*

---

### 2. Decisión sobre locución en off vs. tipografía cinética + música de época + SFX

**Recomendación de Claude Code CLI: NO añadir locución en off.**

1. **Reproducción automática en silencio:** en redes sociales el video suele iniciar sin audio; cualquier locución obligaría a duplicar o competir con el texto en pantalla.
2. **Voz cantada en la pista de época:** *Viva el Carnaval* (1929) incluye la voz de Alcides Briceño; una locución encima taparía la grabación histórica, que aquí forma parte del argumento.
3. **Economía en 24 s:** en 24 segundos caben 50–55 palabras habladas, suficientes para un eslogan publicitario pero insuficientes para el ritmo de cortes al pulso de la pieza.

El texto en pantalla compensa la ausencia de locución nombrando cada acto real, la precisión cronológica/autoral (`1919–1921`, `7 de febrero de 1935`, `Concurso premiado en 1961`), una tesis de siete palabras y el crédito musical completo en el cierre.

---

### 3. Estructura de escenas y tiempos (24,0 s · 30 fps · pulso de 0,5 s)

| Escena | `data-start` | `data-duration` | Imagen (tiempo local) | `data-media-start` / fin del clip | Intención | SFX (global) |
|---|---|---|---|---|---|---|
| `01-hook` | `0.0` | `3.5` | Placa coral `0–1,5` · corte seco a Estación Montoya `1,5–3,5` | Montoya `0` · dur `2.0` (fin `2,00` de `3,00`) | Primer edificio y primera idea | `impact-bass-1` `0.03` · `whoosh-short` `1.53` |
| `02-actos` | `3.5` | `8.0` | 4 compases de `2,0 s` (ver desglose) | Aduana `0`, Prado `3.6`/`3.5`, Rex `0`, Caja `0` | Actos II, III, III y IV | `3.53` / `5.53` / `7.53` / `9.53` |
| `03-prueba` | `11.5` | `4.0` | Interfaz real `0–1,9` · toque `1,1` · mapa con ruta `1,9–4,0` | Placas PNG (`#parada=hotel-el-prado`) | Demostrar recorrido y mapa real | `click` `12.63` · `pop` `13.43` |
| `04-climax` | `15.5` | `3.5` | Hotel El Prado a cuadro completo; tesis quieta `0,35–3,5` | Prado `0` · dur `3.5` (fin `3,50` de `5,00`) | Tesis de los 90 años | `riser` `17.3` (dur `1.7`) |
| `05-cierre` | `19.0` | `5.0` | Emblema `0,05` · título `0,35` · crédito `0,65` · CTA `0,8` · crédito musical `0,9`, quieto hasta `5,0` | — | Firma, acción y crédito musical | `impact-bass-1` `19.03` |

**Compases de `02-actos` (tiempo local):**

- **9:16:** placa sólida `0–0,65 s`, luego clip `0,65–2,00 s` (`data-duration="1.35"`):
  1. `antigua-aduana.mp4`: `start 0.65`, `dur 1.35`, `media-start 0` (fin `1,35` de `2,67`).
  2. `hotel-el-prado.mp4`: `start 2.65`, `dur 1.35`, `media-start 3.6` (fin `4,95` de `5,00`).
  3. `cine-rex.mp4`: `start 4.65`, `dur 1.35`, `media-start 0` (fin `1,35` de `2,67`).
  4. `caja-agraria.mp4`: `start 6.65`, `dur 1.35`, `media-start 0` (fin `1,35` de `2,67`).
- **16:9:**
  1. `antigua-aduana.mp4`: `start 0`, `dur 2.0`, `media-start 0` (fin `2,00` de `2,67`).
  2. `hotel-el-prado.mp4`: `start 2.55`, `dur 1.45`, `media-start 3.5` (fin `4,95` de `5,00`); cortina ámbar abre en `2.55`.
  3. `cine-rex.mp4`: `start 4.55`, `dur 1.45`, `media-start 0` (fin `1,45` de `2,67`).
  4. `caja-agraria.mp4`: `start 6.0`, `dur 2.0`, `media-start 0` (fin `2,00` de `2,67`).

---

### 4. Copy final aprobado en pantalla

- **Variables compartidas (`index.html` 9:16 y 16:9):**
  - `headline-hook`: `El riel ató a Barranquilla con el mar`
  - `cta-url`: `nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo`
- **`01-hook`:**
  - Kicker: `Barranquilla · 1871–1961` · Año: `1871` · Titular: `El riel ató a Barranquilla con el mar`
  - Banda tras corte: `Acto I · El río y el riel` / `Estación Montoya`
- **`02-actos`:**
  - Compás 1: `Acto II · La puerta del Estado` · `1919` · `1919–1921` / `Antigua Aduana` (16:9 añade `1919–1921 · Leslie O. Arbouin`)
  - Compás 2: `Acto III · Vértigo déco` · `1930` · `1930` / `Hotel El Prado` (16:9 añade `Burdette Higgins`)
  - Compás 3: `Acto III · Vértigo déco` · `1935` · `7 de febrero de 1935` / `Teatro Rex` (16:9 añade `7 de febrero de 1935 · Manuel Carrerá`)
  - Compás 4: `Acto IV · La ciudad institucional` · `1961` · `Concurso premiado en 1961` / `Caja Agraria`
- **`03-prueba`:**
  - 9:16: `13 edificios, cuatro actos` (`13` en `#f0be58`) / `Modelos 3D · ruta en el mapa · música de época`
  - 16:9: `13 edificios · cuatro actos · modelos 3D, ruta por las calles y música de época`
- **`04-climax`:**
  - Ambos formatos: `Noventa años de Barranquilla, edificio por edificio` (`Barranquilla` en `#f0be58`)
- **`05-cierre`:**
  - Lockup: `Barranquilla` / `Arquitectura del tiempo` · `Un proyecto de Grupo Sentidos`
  - CTA 9:16: píldora `Haz el recorrido` + `nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo`
  - CTA 16:9: píldora `Haz el recorrido · nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo`
  - Crédito musical (ambos, `Jost` `30 px`, `#e3d8c3`): `Música: «Viva el Carnaval» (1929), Ángel María Camacho y Cano · canta Alcides Briceño`

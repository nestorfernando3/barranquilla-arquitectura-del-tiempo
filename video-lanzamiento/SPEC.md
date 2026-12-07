# SPEC — Barranquilla · Arquitectura del tiempo (Edición V2 Antimonotonía · 90,0 s · 9:16 y 16:9)

```text
GOAL:    Recorrer en 90,0 segundos (2700 fotogramas a 30 fps) los cuatro actos y los trece edificios de
         Barranquilla entre 1871 y 1961 alternando 5 lenguajes gráficos radicalmente distintos
         (A · C · B · D · C · E · A · B · D) codiseñados con Claude CLI + Opus 5.5 Alto, sin repetir
         jamás el mismo tratamiento en dos escenas consecutivas y eliminando el pedestal circular 3D.

OUTPUT:  HyperFrames — 2 películas nativas recompuestas a medida (CERO recorte automático):
         (1) vertical-9x16:   1080 x 1920 px, 30 fps (zona segura de texto: x 84..990, y 220..1500)
         (2) horizontal-16x9: 1920 x 1080 px, 30 fps (zona segura de texto: x 100..1820, y 80..1000)

TIME:    90.0 s x 30 fps = 2700 fotogramas en 9 escenas:
         8.0 + 10.0 + 13.0 + 7.0 + 11.0 + 12.0 + 10.0 + 14.0 + 5.0 = 90.0 s exactos.

AUDIO:   «Viva el Carnaval» (diciembre de 1929), danzón de Ángel María Camacho y Cano cantado por
         Alcides Briceño (tramo continuo 0.0–85.2 s empalmado en el pulso con la cadencia final original
         Brunswick en 85.0–90.0 s; -14.7 LUFS crudo / -15.4 LUFS mezclado, 0 clipping) + SFX sutiles
         sincronizados a los cambios físicos (zoom por dígito, pase de página, iris, barrido, sellos, lamas).

PALETA Y CONTRASTE WCAG AAA (>= 7:1 verificado, border-radius: 0):
  - Caliza #F2E9D8 sobre Tinta #131C2B (14.2:1) y sobre Noche #0B1220 (15.5:1)
  - Oro claro #F2C46B sobre Noche #0B1220 (11.5:1) y sobre Tinta #131C2B (10.5:1)
  - Tinta #131C2B sobre Oro solar #E5AA3E (8.3:1) y sobre Caliza #F2E9D8 (14.2:1)
  - Terracota profunda #7A2E1E sobre Caliza #F2E9D8 (7.8:1)
  - Caliza #F2E9D8 (10.3:1) y Oro claro #F2C46B (7.6:1) sobre Verde de río #0F3A3C
  - Coral #B84A32: EXCLUSIVO para campos de color y numerales decorativos sangrados (NUNCA texto legible encima).

TIPOGRAFÍA LOCAL (@font-face en assets/fonts/, piso estricto >= 30 px en 9:16 y >= 29 px en 16:9):
  - Display / Edificios / Numerales: Piazzolla (normal e itálica, 400–900)
  - Antetítulos / Cotas / Coordenadas / Créditos: Jost (300–600, tabular-nums en cifras y odómetros)

CINCO TRATAMIENTOS ALTERNADOS (Secuencia A · C · B · D · C · E · A · B · D):
  [A] Afiche cinético bicolor (Escenas 1 y 7):
      Campo coral #B84A32 (con achurado arquitectónico sutil al 6%) + bloque sólido de tinta #131C2B;
      numerales Piazzolla 900 de 420–520 px sangrados al borde (data-layout-ignore="true"), odómetro
      rodante, salida por el ojo del «8» (Escena 1) y video vivo en máscara tipográfica «1935» -> «1939»
      que abre a ventana heroica de Teatro Rex y Edificio García (Escena 7).
  [B] Pliego de catálogo / Lámina de alzado en papel caliza #F2E9D8 (Escenas 3 y 8):
      Superficie cálida #F2E9D8 con retícula de plano al 8%, tinta #131C2B, terracota #7A2E1E, cotas
      de arquitecto de 1.5 px con remates a 45° que miden años, ventana rectangular sin borde, pase de
      página invertido (Escena 3: Aduana -> Dugand) y 12 lamas verticales de quiebrasol que giran para
      revelar la Caja Agraria de 1961 (Escena 8: Bellas Artes -> Caja Agraria).
  [C] Cine monumental sin pedestal (Escenas 2 y 5):
      Video 3D a sangre (contrapicados de 3.5°–7° y picado de piscina de 39°–32°) + banda sólida opaca
      #0B1220 (abajo en 9:16; tercio izquierdo en Escena 2 y tercio derecho en Escena 5 en 16:9);
      plano arquitectónico dorado de 1.5 px dibujándose sobre la piscina del Hotel El Prado y barrido
      rápido con data-motion-blur="on" hacia Estadio Romelio Martínez en t = 44.0 s.
  [D] Dossier cartográfico táctico (Escenas 4 y 9):
      barranquilla-map-dossier.webp + placas opacas en verde de río #0F3A3C + anillos de compás dorados
      de 1.5 px con marcas cada 10° + polilíneas reales MAP_ROUTE_LEGS + coordenadas WGS84 vivas;
      apertura en iris circle() desde la chincheta del Hotel El Prado (Escena 4) y constelación final de
      las 13 paradas con emblema de Grupo Sentidos, tesis, URL y crédito de 1929 (Escena 9).
  [E] Tríptico déco en campo Oro Solar #E5AA3E (Escena 6):
      Campo #E5AA3E + tinta #131C2B + tres paneles verticales troquelados en zigurat escalonado que
      entran como sellos en los tiempos fuertes (Scadta 1935, Intendencia Fluvial 1935, Teatro Colón 1937)
      junto a un disco de 78 rpm girando a 468°/s exactos cuya etiqueta rebobina de 1937 a 1935 al salir.

BANNED:  - Repetir la misma tarjeta oscura en la misma esquina o el mismo plano medio con pedestal circular.
         - Anillos concéntricos o borde de plato giratorio en las tomas 3D.
         - border-radius redondeados tipo SaaS, píldoras genéricas repetidas o border-left / border-right de IA.
         - CSS filter sobre video o mapa (usar barranquilla-map-dossier.webp preprocesado).
         - Texto legible sobre coral #B84A32 o por debajo de 30 px (9:16) / 29 px (16:9).
         - Flechas tipográficas en pantalla o clichés promocionales ajenos a recorrido-narrativo/main.js.
```

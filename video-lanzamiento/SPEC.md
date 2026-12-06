# SPEC — Barranquilla · Arquitectura del tiempo (Opción C: Trece edificios, cuatro cielos)

```text
GOAL:    Que cualquier barranquillero o curioso de la arquitectura urbana sienta en 24 segundos la
         transformación de Barranquilla entre 1871 y 1961 y abra el recorrido interactivo en 3D.
OUTPUT:  HyperFrames — 2 composiciones recompuestas (NO recortadas):
         (1) vertical-9x16:   1080 x 1920 px, 30 fps
         (2) horizontal-16x9: 1920 x 1080 px, 30 fps
TIME:    24.0 s x 30 fps = 720 frames; rejilla rítmica 120 BPM (15 frames/pulso, 60 frames/compás).
LOOK:    Medio: afiche tipográfico editorial caribeño + maquetas 3D WebGL reales (sin mockups).
         Fondos sólidos tomados de recorrido-narrativo/environment.js (cero degradados oscuros
         lineales que bandeen en H.264):
           - Coral alba (1871):     #b84a32 (tinta #fff9ee, contraste 4.9:1+)
           - Turquesa puerto (1919):#12516e (tinta #fff9ee, contraste 8.5:1)
           - Ámbar Prado (1930):    #7a4610 (tinta #fff9ee, contraste 7.3:1)
           - Añil Rex (1935):       #16205c (tinta #fff9ee, contraste 13.8:1)
           - Azul concreto (1961):  #173c61 (tinta #fff9ee, contraste 10.7:1)
           - Noche Caribe (cierre): #0c1b29 (tinta #fff9ee, secundaria #e3d8c3, contraste 15.8:1)
         Acento único racionado: #f0be58 (solo en palabra clave «río», números de acto y borde CTA).
         Tipografía local (@font-face en cada escena):
           - Display: Piazzolla (normal + itálica, pesos 420–600, tracking -0.025em)
             · Años monumentales: 210 px (9:16) / 220 px (16:9)
             · Titulares:         76–96 px (9:16) / 68–84 px (16:9)
           - UI / Datos: Jost (pesos 450–600, tracking +0.06em en etiquetas breves)
             · Piso mínimo absoluto: >= 30 px en ambos formatos (> 2.6% de 1080 px).
         Zonas seguras 9:16 (1080x1920):
           - Todo texto, logotipo y UI crítica dentro de y = 185..1310 px (margen superior >= 185 px,
             zona inferior bajo 1330 px reservada a textura/metraje 3D; margen derecho >= 96 px).
OBJECTS: 5 tomas 3D WebGL reales capturadas de edificio-garcia.html?modelo=<slug> a 30 fps
         (Estación Montoya, Antigua Aduana, Hotel El Prado, Cine Rex, Caja Agraria), 2 placas UI
         reales del recorrido (enfoque 3D + minimapa SVG del Magdalena), emblema vectorial puro de
         9 mosaicos de Grupo Sentidos (logo-grupo-sentidos.svg).
MOTION:  Curvas por rol (nunca el mismo ease en todo):
           - Entradas tipográficas: power4.out (10–14 frames), luego 100% quietas para lectura.
           - Cortes de campo/wipe:  power3.inOut (8–12 frames) o corte seco en pulso (0 frames).
           - Salidas:               power3.in (5–7 frames, 40–50% más cortas que las entradas).
           - Cámara 3D:             órbita continua real grabada en WebGL a 30 fps (sin drift falso).
SHOTS:
  01-hook   (f 0–105,   0.0–3.5s):  Cuadro 0 vivo: bloque coral #b84a32 con «1871» + «Barranquilla
            nació de un muelle» (quieto 1.2s); corte seco al pulso a toma 3D real de Estación
            Montoya en alba coral + etiqueta «ESTACIÓN MONTOYA · ACTO I». SFX: impact-bass-1 + whoosh-short.
  02-actos  (f 105–345, 3.5–11.5s): Cuatro compases con 4 cielos y 4 composiciones distintas:
            · 3.5–5.5s (1919): bloque turquesa #12516e → wipe horizontal a Antigua Aduana 3D.
            · 5.5–7.5s (1930): bloque ámbar #7a4610 → corte vertical dividido a Hotel El Prado 3D.
            · 7.5–9.5s (1935): bloque añil #16205c → flood diagonal a Cine Rex 3D.
            · 9.5–11.5s (1961): bloque acero #173c61 → revelación ascendente a Caja Agraria 3D.
            SFX alternados: whoosh / whoosh-short / whoosh-cinematic / impact-bass-2.
  03-prueba (f 11.5–16.0s, f 345–480): Interfaz real del recorrido (ui-tour-focus.png) con pulso de
            clic real → revelación del mapa cartográfico real de Barranquilla (ui-tour-map.png) +
            datos reales: «13 edificios · 90 años · Mapa de Barranquilla y música de época». SFX: click + pop.
  04-climax (f 16.0–20.0s, f 480–600): Toma 3D real a cuadro completo de Hotel El Prado en hora
            dorada a velocidad natural + frase tesis en Piazzolla: «Un siglo de Barranquilla,
            edificio por edificio» («Barranquilla» en #f0be58), placa limpia sin reborde lateral IA,
            quieta >= 2.8s. SFX: riser hacia el cierre.
  05-cierre (f 20.0–24.0s, f 600–720): Cierre construido sobre #0c1b29: entra el emblema real de
            Grupo Sentidos (logo-grupo-sentidos.svg), se descubre «Barranquilla / Arquitectura del
            tiempo», atribución «Un proyecto de Grupo Sentidos» y píldora URL real
            «nestorfernando3.github.io/barranquilla-arquitectura-del-tiempo», quieta >= 2.6s.
            SFX: impact-bass-1 al aterrizar la marca.
BANNED:  - Cuadro 0 negro o vacío, o abrir solo con un logo.
         - Vacío negro/marino con tarjetas flotantes diminutas o UI inclinada en 3D.
         - Brillos neón, partículas decorativas, tarjetas de vidrio, gradientes púrpura/azul.
         - Títulos que siguen flotando/respirando o desplazándose mientras se leen.
         - Tres tarjetas en fila o listas de viñetas; el logo fijo en una esquina.
         - Texto por debajo de 30 px o fuera de la banda segura 185–1310 px en 9:16.
         - Rebordes laterales de acento (`border-left` / `border-right` gruesos de estilo IA).
         - Reutilizar la misma entrada fade+slide-up en cada escena.
QA:      hyperframes check --json (0 errores en 9:16 y 16:9); hyperframes snapshot --review
         (inspeccionar hojas beats, cuts y phone en ambos formatos); ffprobe + hyperframes audio
         + 4 fotogramas decodificados de cada MP4 final (0.2s, 6.2s, 13.5s, 22.2s).
```

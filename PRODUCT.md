# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Audiencia principal (confirmada):** lectores y curiosos urbanos —habitantes de Barranquilla y visitantes— que llegan desde enlaces compartidos o redes sociales para hacer una lectura guiada de unos 10 a 15 minutos sobre la historia arquitectónica de la ciudad.
- **Audiencias secundarias aún sin confirmar:** estudiantes, docentes, mediadores culturales, caminantes en terreno e investigadores patrimoniales aparecen como hipótesis en `docs/ESTANDAR-DE-PRODUCCION-V2.md`, pero no han sido priorizadas como núcleo del producto.

## Product Purpose

**Barranquilla · Arquitectura del tiempo** es un recorrido narrativo y tridimensional en trece edificios y cuatro actos (de 1871 a 1961) que cuenta cómo Barranquilla se construyó mirando al río Magdalena.

- **Superficie principal (confirmada):** el recorrido narrativo guiado en `recorrido-narrativo/` (servido como destino principal en GitHub Pages y en `vowful-tangle-28qe.here.now`).
- **Superficie secundaria (confirmada):** el atlas interactivo en React (`interactive-3d-temporal-map/`) se conserva como archivo y referencia secundaria, no como frente principal de evolución.
- **Éxito:** que una persona que llega desde un enlace pueda completar el recorrido con atención sostenida —leyendo el relato, explorando cada volumen 3D y acompañándose de la atmósfera y la música de época— sin fricción técnica ni ruido institucional.

## Positioning

En lugar de un catálogo turístico o un repositorio enciclopédico plano, la obra articula ensayo histórico breve, modelos 3D interpretativos manipulables, cambios de atmósfera por época y una banda sonora barranquillera y caribeña sincronizada con el año de cada edificio, en una secuencia cronológica de una sola sesión (~12 minutos).

## Operating Context

- **Entrada y distribución:** enlaces compartidos en web y redes sociales (con tarjeta Open Graph en `recorrido-narrativo/og.jpg`), enlaces directos a paradas específicas (`#parada=<slug>`) y compatibilidad con la ruta heredada `#/recorrido`.
- **Lectura y exploración:** sesiones individuales desde computador o teléfono móvil; navegación secuencial (flechas, línea de tiempo, teclado `←` / `→`, recorrido automático con `Espacio`) e inspección libre del modelo 3D (arrastre y zoom).
- **Audio de época:** pieza por parada reproducida opcionalmente mediante el reproductor embebido de YouTube (`youtube-nocookie`), activada únicamente tras un gesto del visitante y silenciable en cualquier momento (control del dial o tecla `M`).
- **Publicación:** sitio estático alojado en GitHub Pages (`main`) y en el slug permanente `vowful-tangle-28qe` de here.now.

## Capabilities and Constraints

- **Arquitectura estática:** `recorrido-narrativo/` funciona sin paso de compilación ni backend; sirve HTML, CSS y JavaScript modular, con dependencias centrales (Three.js r170, decodificador Meshopt) alojadas localmente en `recorrido-narrativo/vendor/`.
- **Degradación ante fallos:** si WebGL o un modelo GLB fallan, el relato permanece legible y se informa el estado; si la API de YouTube o una pista fallan (pese a contar con respaldo por parada), el recorrido continúa en silencio.
- **Modelos 3D y procedencia:** los trece activos GLB (`models/` y copias comprimidas `models/web/`) son reconstrucciones interpretativas procedurales L2 informadas por fotografía pública y texturas PBR CC0, no levantamientos métricos. El modal metodológico y el epílogo lo declaran explícitamente.
- **Incertidumbres históricas abiertas:** el Palacio de Bellas Artes conserva año exacto y autoría abiertos; algunas fechas de grabación de la banda sonora son aproximadas (`c.`) y la grabación exacta de ciertas subidas en YouTube no está certificada por sello.
- **Derechos de audio:** no se aloja audio musical propio en el repositorio; la reproducción depende de videos públicos embebibles en YouTube cuyos derechos pertenecen a sus autores, intérpretes y sellos.
- **Decisiones pendientes:** no se ha confirmado un plan de evolución para `interactive-3d-temporal-map/` ni un estándar formal externo de certificación histórica o de accesibilidad más allá del comportamiento actual.

## Brand Commitments

- **Nombre:** *Barranquilla · Arquitectura del tiempo* (y subtítulo del recorrido: *El recorrido*).
- **Identidad visual situada en Barranquilla (confirmada):** tipografía **Piazzolla** (serif editorial latinoamericana de Huerta Tipográfica para ensayo y títulos) + **Jost** (geométrica inspirada en la Futura de 1927, contemporánea del Art Déco del Paseo Bolívar y Hotel El Prado), alojadas en local en `recorrido-narrativo/vendor/fonts/`; atmósferas cromáticas de **Caribe vivo por hora del día** (cielos luminosos y saturados del Magdalena, nubes alisias, horizonte costero ilustrado y pedestal de piedra coralina/terrazo generados en `tools/envgen/` y `recorrido-narrativo/assets/`), con velos tintados por época que preservan contraste `≥ 4,5:1`.
- **Voz editorial (confirmada y obligatoria):** español colombiano (`es-CO`), tono de ensayo narrativo sobrio, preciso y riguroso, sin lenguaje promocional, ampulosidad ni cliché turístico genérico.
- **Rigor frente al lector:** no inventar datos arquitectónicos, fechas ni afirmaciones históricas sin respaldo; cuando un dato está abierto o es interpretativo, decirlo con claridad.

## Evidence on Hand

- **Relato y estructura:** trece paradas cronológicas en cuatro actos en `recorrido-narrativo/main.js`, respaldadas por investigación documental resumida frente a fuentes del Banco de la República, Ministerio de Cultura, Alcaldía de Barranquilla y referencias enciclopédicas.
- **Modelos 3D y trazabilidad:** trece modelos GLB canónicos y trece copias web Meshopt en `recorrido-narrativo/models/`, escenas fuente y generadores en `tools/modelgen/`, fotografías de referencia con créditos en `assets/reference-images/` y registro de fuentes en `docs/MODELOS-3D-FUENTES.md`.
- **Atmósferas y banda sonora:** trece configuraciones de entorno por época en `recorrido-narrativo/environment.js` y trece pares de videos embebibles verificados en YouTube (principal y respaldo) con notas curatoriales en `recorrido-narrativo/soundtrack.js`.
- **Estándar interno y pruebas:** auditoría y estándar de trabajo en `docs/AUDITORIA-GENERAL-2026-07-29.md` y `docs/ESTANDAR-DE-PRODUCCION-V2.md`; pruebas automatizadas en `recorrido-narrativo/tests/` y `tools/modelgen/`.
- **Ausencias que el trabajo futuro no debe fabricar:** no existen testimonios de lectores, métricas de audiencia publicadas, levantamientos arquitectónicos métricos (L3), ni aval institucional oficial de entidades externas.

## Product Principles

1. **La lectura y la obra llevan el ritmo:** cada pantalla sirve al encuentro entre el texto, el volumen 3D, el ambiente y la música de época; la interfaz acompaña sin competir por atención.
2. **Voz de ensayo sobrio en español (`es-CO`):** toda copia nueva —relatos, microcopy, notas musicales o avisos— mantiene precisión, economía verbal y cero tono comercial o turístico genérico.
3. **Honestidad sobre lo documentado y lo interpretativo:** los modelos 3D, las fechas abiertas y las grabaciones históricas declaran sus límites con transparencia.
4. **Continuidad ante la fricción:** un enlace directo, un clic rápido, la ausencia de sonido o una falla de red/WebGL no deben romper la experiencia de lectura.

## Accessibility & Inclusion

- **Prácticas presentes en el producto:** portada modal con bloqueo `inert` del resto de la interfaz y foco inicial gestionado; navegación completa por teclado (`←`, `→`, `Espacio`, `M`, `Esc`); regiones `aria-live="polite"` para cambios de parada, estado de carga y ficha musical; respeto a `prefers-reduced-motion` en transiciones, cámara y partículas; y modo móvil con alternancia entre lectura y vista despejada del modelo 3D.
- **Estándar formal:** no se ha establecido un nivel de certificación formal específico más allá de preservar estas capacidades y la legibilidad general.

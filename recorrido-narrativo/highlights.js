/* ============================================================
   Enfoques arquitectónicos 3D y geografía real de paradas
   Coordenadas aproximadas (WGS84) proyectadas en Web Mercator
   (EPSG:3857) sobre viewBox 560×360 (recorrido-narrativo/assets/barranquilla-map.webp)
   y puntos de cámara en espacio normalizado Three.js (TARGET_SIZE = 3.2).
   ============================================================ */

export const STOPS_GEO = Object.freeze({
  "estacion-montoya": {
    lat: 10.9875,
    lon: -74.8010,
    zone: "Zona Portuaria",
    x: 151.4,
    y: 291.7,
  },
  "iglesia-san-nicolas": {
    lat: 10.9918,
    lon: -74.7935,
    zone: "San Nicolás",
    x: 252.9,
    y: 232.4,
  },
  "antigua-aduana": {
    lat: 10.9921,
    lon: -74.7969,
    zone: "Zona Portuaria",
    x: 206.9,
    y: 228.3,
  },
  "banco-dugand": {
    lat: 10.9952,
    lon: -74.7925,
    zone: "Centro Histórico",
    x: 266.5,
    y: 185.5,
  },
  "hotel-el-prado": {
    lat: 11.0050,
    lon: -74.8080,
    zone: "El Prado",
    x: 56.6,
    y: 50.4,
  },
  "estadio-romelio-martinez": {
    lat: 11.0010,
    lon: -74.7995,
    zone: "El Prado",
    x: 171.7,
    y: 105.5,
  },
  "cine-rex": {
    lat: 10.9968,
    lon: -74.7920,
    zone: "Paseo Bolívar",
    x: 272.0,
    y: 164.9,
  },
  "edificio-scadta": {
    lat: 10.9960,
    lon: -74.7895,
    zone: "Centro Histórico",
    x: 307.4,
    y: 174.5,
  },
  "intendencia-fluvial": {
    lat: 10.9945,
    lon: -74.7985,
    zone: "Zona Portuaria",
    x: 185.2,
    y: 195.2,
  },
  "teatro-colon": {
    lat: 10.9962,
    lon: -74.7908,
    zone: "Paseo Bolívar",
    x: 289.2,
    y: 171.7,
  },
  "edificio-garcia": {
    lat: 10.9976,
    lon: -74.7913,
    zone: "Paseo Bolívar",
    x: 283.9,
    y: 151.0,
  },
  "bellas-artes": {
    lat: 11.0000,
    lon: -74.7940,
    zone: "El Prado",
    x: 244.7,
    y: 120.0,
  },
  "caja-agraria": {
    lat: 11.0005,
    lon: -74.7930,
    zone: "Paseo Bolívar",
    x: 261.1,
    y: 111.7,
  },
});

export const FOCUSES = Object.freeze({
  "estacion-montoya": [
    {
      id: "portico-ladrillo",
      label: "Fachada y andén",
      note: "Ladrillo claro y acceso principal donde el Ferrocarril de Bolívar ataba la ciudad con el mar.",
      pos: [2.6, 1.35, 3.6],
      target: [0.0, 0.72, 0.35],
    },
    {
      id: "cubierta-hierro",
      label: "Cubierta inglesa",
      note: "Volumen alargado y cubierta en hierro forjado inglés sobre la antigua nave de trenes.",
      pos: [-3.4, 3.2, 3.1],
      target: [0.0, 0.85, 0.0],
    },
  ],
  "iglesia-san-nicolas": [
    {
      id: "torres-reloj",
      label: "Torres de reloj",
      note: "Las dos torres neogóticas organizaron la silueta y el calendario cívico de San Nicolás.",
      pos: [2.4, 2.65, 3.8],
      target: [0.0, 1.85, 0.4],
    },
    {
      id: "nave-unica",
      label: "Nave y muros",
      note: "Nave única y muros gruesos proyectados para resistir el sol en el corazón del barrio.",
      pos: [-4.1, 2.35, 2.4],
      target: [0.0, 1.15, 0.0],
    },
  ],
  "antigua-aduana": [
    {
      id: "arcadas-fronton",
      label: "Arcadas y frontón",
      note: "Simetría neoclásica, arcadas y frontón con que Leslie O. Arbouin plantó al Estado frente al agua.",
      pos: [1.9, 1.1, 3.6],
      target: [0.0, 0.42, 0.15],
    },
    {
      id: "frente-fluvial",
      label: "Frente portuario",
      note: "Cuerpo horizontal pensado como umbral para pesar, sellar y tasar lo que subía del Magdalena.",
      pos: [-3.5, 2.45, 3.2],
      target: [0.0, 0.4, 0.0],
    },
  ],
  "banco-dugand": [
    {
      id: "columnata-corintia",
      label: "Columnata clásica",
      note: "Columnata monumental de capiteles corintios dibujada por Leslie Arbouin sobre la calle.",
      pos: [2.1, 1.4, 3.6],
      target: [0.0, 0.88, 0.4],
    },
    {
      id: "volumen-esquina",
      label: "Volumen sobre calle",
      note: "Masa neoclásica restaurada entre 2016 y 2020 que traducía confianza financiera en piedra y orden.",
      pos: [-3.6, 2.95, 3.1],
      target: [0.0, 0.85, 0.0],
    },
  ],
  "hotel-el-prado": [
    {
      id: "marquesina-acceso",
      label: "Marquesina y frente",
      note: "Acceso pensado para automóviles, sombra honda y ventilación cruzada frente al trópico.",
      pos: [2.3, 1.25, 3.7],
      target: [0.0, 0.62, 0.35],
    },
    {
      id: "alas-patio",
      label: "Alas y patio",
      note: "Alas extendidas alrededor del patio y la piscina que volvieron vitrina al barrio-jardín El Prado.",
      pos: [-3.2, 3.55, 3.3],
      target: [0.0, 0.65, 0.0],
    },
  ],
  "estadio-romelio-martinez": [
    {
      id: "proa-deco",
      label: "Torres y aletas",
      note: "Torres de acceso como proas y aletas déco que convirtieron la tribuna en arquitectura cívica.",
      pos: [2.5, 1.25, 3.3],
      target: [0.2, 0.55, 0.25],
    },
    {
      id: "graderias",
      label: "Conjunto de tribunas",
      note: "Graderías abiertas en 1934 donde Barranquilla ensayó la multitud moderna del domingo.",
      pos: [-3.4, 3.25, 3.1],
      target: [0.0, 0.5, 0.0],
    },
  ],
  "cine-rex": [
    {
      id: "mirador-curvo",
      label: "Mirador y aletas",
      note: "Torre-fachada de aletas verticales y mirador curvo esquinero firmados por Manuel Carrerá.",
      pos: [2.6, 1.4, 3.4],
      target: [0.15, 0.72, 0.3],
    },
    {
      id: "caja-sala",
      label: "Volumen de la sala",
      note: "Caja acústica y refrigerada que llevó el cine sonoro al centro desde febrero de 1935.",
      pos: [-3.6, 2.8, 3.0],
      target: [0.0, 0.65, 0.0],
    },
  ],
  "edificio-scadta": [
    {
      id: "esquina-fuselaje",
      label: "Esquinas en fuselaje",
      note: "Esquinas curvas y lenguaje streamline déco que retratan la promesa aerocomercial de SCADTA.",
      pos: [2.8, 1.25, 3.1],
      target: [0.0, 0.62, 0.35],
    },
    {
      id: "bandas-streamline",
      label: "Bandas horizontales",
      note: "Líneas corridas como estelas sobre el cuerpo alargado diseñado por Manuel Carrerá.",
      pos: [-3.6, 2.75, 2.9],
      target: [0.0, 0.6, 0.0],
    },
  ],
  "intendencia-fluvial": [
    {
      id: "galerias-sombra",
      label: "Galerías al río",
      note: "Galerías sombreadas para vigilar embarcaciones y atraques sin quemarse bajo el sol portuario.",
      pos: [2.4, 1.3, 3.6],
      target: [0.0, 0.68, 0.3],
    },
    {
      id: "orilla-puerto",
      label: "Cuerpo portuario",
      note: "Antiguo cerebro operativo del tráfico fluvial, hoy sede de Cultura, Patrimonio y Turismo.",
      pos: [-3.5, 2.9, 3.1],
      target: [0.0, 0.7, 0.0],
    },
  ],
  "teatro-colon": [
    {
      id: "planos-carabela",
      label: "Fachada y torre",
      note: "Planos angulosos que evocan carabelas junto a la torre-lámpara lateral de Manuel Carrerá.",
      pos: [2.4, 1.6, 3.7],
      target: [0.0, 0.9, 0.4],
    },
    {
      id: "cuerpo-teatro",
      label: "Volumen de la sala",
      note: "Sala proyectada en 1937 sobre el Paseo Bolívar para ópera, cine y galas urbanas.",
      pos: [-3.7, 2.9, 3.0],
      target: [0.0, 0.8, 0.0],
    },
  ],
  "edificio-garcia": [
    {
      id: "torre-escalonada",
      label: "Torre escalonada",
      note: "Torre esquinera escalonada y aletas verticales que aceleran la mirada sobre el Paseo Bolívar.",
      pos: [2.5, 2.25, 3.5],
      target: [0.0, 1.45, 0.2],
    },
    {
      id: "marquesina-paseo",
      label: "Marquesina y esquina",
      note: "Marquesina comercial y geometría déco en una de las siluetas más recordadas de la ciudad.",
      pos: [-3.4, 1.6, 3.2],
      target: [0.0, 0.82, 0.25],
    },
  ],
  "bellas-artes": [
    {
      id: "portico-arquerias",
      label: "Pórtico y arquerías",
      note: "Pórtico columnado y arquerías que filtran la luz en el lenguaje académico de El Prado.",
      pos: [2.2, 1.2, 3.6],
      target: [0.0, 0.58, 0.25],
    },
    {
      id: "patios-teja",
      label: "Patios y cubiertas",
      note: "Teja contra el sol y patios abiertos concebidos como taller vivo para artistas costeños.",
      pos: [-3.3, 3.3, 3.2],
      target: [0.0, 0.6, 0.0],
    },
  ],
  "caja-agraria": [
    {
      id: "quiebrasoles-torre",
      label: "Torre y quiebrasoles",
      note: "Torre de oficinas con quiebrasoles diseñados para tamizar el sol de la tarde.",
      pos: [2.7, 2.75, 3.8],
      target: [0.0, 1.85, 0.2],
    },
    {
      id: "zocalo-vertical",
      label: "Zócalo y verticalidad",
      note: "Zócalo público de ventanillas bajo la torre en concreto premiada en concurso en 1961.",
      pos: [-3.9, 1.85, 3.4],
      target: [0.0, 1.2, 0.0],
    },
  ],
});

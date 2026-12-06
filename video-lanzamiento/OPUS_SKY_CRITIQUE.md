Te dejo el bloque GLSL listo para pegar, los cambios en JS y los tres prompts. No pude abrir ni modificar `recorrido-narrativo/environment.js` porque en esta sesión no tengo acceso al sistema de archivos local, así que tampoco corrí `environment.test.mjs`. El código supone algunos nombres que tendrás que ajustar al shader real; los indico en el punto 3.

## 1. La fórmula sin deformación

Si una imagen W×H ocupa una altura angular Δe, su ancho angular tiene que ser (W/H)·Δe. En fracción de vuelta queda:

**Δu = (W/H)·Δe / 2π**

Esa fórmula vale justo en el horizonte (e = 0). Más arriba los meridianos se juntan, así que el ancho visible de un tramo de azimut Δaz es Δaz·cos(e). Si la coordenada local se calcula como `Δaz·cos(e) / (1.5·Δe)`, la proporción en pantalla es exactamente 1536/1024 a cualquier altura, o sea estiramiento 1.00×. En el horizonte da tu fórmula; en las nubes altas la corrige (cos 0.5 = 0.88).

Comprobación del problema actual: 41.89 / 8 = 5.24×, como dijiste.

| Capa | Δe por lámina (rad) | Δu en e = 0 | Cantidad alrededor del azimut |
|---|---|---|---|
| Palmas | 0.093–0.1425 | 0.0222–0.0340 | 18 posiciones, encendidas por grupos según `uPalms` |
| Horizonte | 0.106–0.150 | 0.0253–0.0358 | 48 copias que se solapan, altura según `uCity` |
| Nubes lejanas | 0.12–0.18 | 0.0286–0.0430 | 22 posiciones, deriva de 0.0012 rad/s |
| Nubes cercanas | 0.22–0.34 | 0.0525–0.0812 | 12 posiciones, deriva de 0.0028 rad/s |

Cada píxel lee solo su posición y las dos vecinas (3 lecturas por capa). Comprobé que con estos márgenes de variación ninguna lámina más lejana alcanza ese píxel.

## 2. GLSL para SKY_FRAG (va antes de `main`)

```glsl
// ══ Paisaje atmosférico sin deformación · Barranquilla 1871–1961 ══
#ifndef PI
#define PI 3.14159265359
#endif
#ifndef TAU
#define TAU 6.28318530718
#endif
#define LS_ASPECT      1.5     // 1536 / 1024
#define LS_E0         -0.008   // base de la franja del horizonte (rad)
#define LS_DE          0.150   // alto angular de la franja (rad)
#define LS_AZ_CITY     0.0     // azimut de la ciudad (rad); alinear con #city-map
#define LS_CLOUD_COVER 0.74    // fracción de posiciones de nube encendidas
#define LS_RIM         0.0011  // grosor angular del contraluz (rad)

uniform sampler2D uPalmsTex;
uniform float uPalmsReady;

float lsHash(float n){ return fract(sin(n * 127.1 + 311.7) * 43758.5453123); }
float lsWrap(float a){ return mod(a + PI, TAU) - PI; }
float lsLuma(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }

// Lámina 3:2 sobre la esfera. azC: azimut del centro; eB: elevación de la base; hE: alto angular.
// Ancho angular = LS_ASPECT·hE  ⇒  Δu = 1.5·Δe/2π. cos(el) hace que sea exacto a cualquier elevación.
// La textura se lee siempre (las derivadas para el mip quedan bien) y fuera de la lámina se anula.
vec4 lsCard(sampler2D tex, float az, float el, float azC, float eB, float hE, float flip, out vec2 uv){
  float x = lsWrap(az - azC) * cos(el) / (LS_ASPECT * hE) + 0.5;
  uv = vec2(mix(x, 1.0 - x, flip), (el - eB) / hE);
  vec2 inside = step(vec2(0.0), uv) * step(uv, vec2(1.0));
  return texture2D(tex, clamp(uv, 0.0, 1.0)) * (inside.x * inside.y);   // RGB premultiplicado
}

// lt = (toSun, day, golden, night)
vec3 lsCloudShade(vec4 c, vec2 uv, vec4 lt, vec3 sunC, vec3 haze, float far){
  float a  = c.a;
  vec3 alb = c.rgb / max(a, 1e-3);
  float L  = smoothstep(0.35, 0.95, lsLuma(alb));               // cara iluminada / vientre pintados
  vec3 lit = mix(mix(vec3(0.36, 0.42, 0.58), vec3(1.00, 0.985, 0.955), lt.y),
                 mix(vec3(1.00, 0.80, 0.56), sunC, 0.5) * 1.08, lt.z);
  vec3 shd = mix(mix(vec3(0.07, 0.09, 0.15), vec3(0.60, 0.66, 0.77), lt.y),
                 vec3(0.64, 0.41, 0.47), lt.z);                 // vientre coral-malva al sol bajo
  float under = lt.z * (1.0 - smoothstep(0.0, 0.55, uv.y)) * (0.35 + 0.65 * lt.x);
  vec3 cc = mix(shd, lit, clamp(L + 0.6 * under, 0.0, 1.0)) + sunC * under * 0.22;
  float edge = clamp(4.0 * a * (1.0 - a), 0.0, 1.0);            // ribete plateado o dorado
  cc += sunC * edge * pow(lt.x, 5.0) * (0.25 * lt.y + 0.90 * lt.z);
  return mix(cc, haze, 0.32 * far);
}

vec3 lsCloudPlane(vec3 col, float az, float el, float N, float speed,
                  float eB0, float eBJ, float h0, float hJ, float far, float seed,
                  vec4 lt, vec3 sunC, vec3 haze){
  float P  = TAU / N;
  float aL = lsWrap(az - uTime * speed);                         // deriva azimutal de los alisios
  float k0 = floor((aL + PI) / P);
  for (int i = -1; i <= 1; i++){
    float k  = k0 + float(i);
    float id = mod(k, N) + seed;                                 // índice cíclico: sin costura en ±π
    float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0);
    float r4 = lsHash(id + 73.0), r5 = lsHash(id + 97.0);
    float azC = -PI + (k + 0.5) * P + (r1 - 0.5) * 0.5 * P;      // ±0.25 P
    float hE  = h0 + hJ * r2;
    float eB  = eB0 + eBJ * r3;
    float on  = smoothstep(r4 - 0.10, r4 + 0.10, LS_CLOUD_COVER);
    vec2 uv;
    vec4 c = lsCard(uCloudTex, aL, el, azC, eB, hE, step(0.5, r5), uv);
    float a = c.a * on * mix(0.94, 0.70, far) * uCloudReady;
    col = mix(col, lsCloudShade(c, uv, lt, sunC, haze, far), a);
  }
  return col;
}

vec3 lsHorizon(vec3 col, float az, float el, vec4 lt, vec3 sunC, vec3 haze){
  const float N = 48.0;                                          // P = 0.1309 rad < ancho mínimo 0.159 rad
  float P     = TAU / N;
  float k0    = floor((az + PI) / P);
  float city  = clamp(uCity, 0.0, 1.0);
  float water = clamp(uWater, 0.0, 1.0);
  float base  = smoothstep(LS_E0, LS_E0 + 0.012, el);           // se funde con la bruma del suelo
  for (int i = -1; i <= 1; i++){
    float k  = k0 + float(i);
    float id = mod(k, N) + 211.0;
    float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0), r4 = lsHash(id + 73.0);
    float azC  = -PI + (k + 0.5) * P + (r1 - 0.5) * 0.12 * P;    // ±0.06 P: solape garantizado
    float sec  = smoothstep(1.25, 0.45, abs(lsWrap(azC - LS_AZ_CITY)));
    float hE   = LS_DE * mix(0.75, 1.0, city * sec) * mix(0.94, 1.0, r2);   // la ciudad crece con las épocas
    float land = mix(1.0 - 0.55 * water, 1.0, sec);              // lejos de la ciudad: agua abierta
    float on   = smoothstep(r3 - 0.12, r3 + 0.12, land);
    vec2 uv;
    vec4 c = lsCard(uHorizonTex, az, el, azC, LS_E0, hE, step(0.5, r4), uv);
    vec3 alb  = c.rgb / max(c.a, 1e-3);
    float L   = smoothstep(0.15, 0.85, lsLuma(alb));
    vec3 tint = mix(mix(vec3(0.50, 0.55, 0.70), vec3(0.74, 0.78, 0.88), lt.y),
                    mix(vec3(0.80, 0.62, 0.52), vec3(0.56, 0.44, 0.47), lt.x), lt.z);
    vec3 hc = haze * tint * mix(0.86, 1.05, L);                  // perspectiva aérea: apenas más hondo que la bruma
    hc = mix(hc, alb, 0.10 * lt.y);
    hc += sunC * clamp(4.0 * c.a * (1.0 - c.a), 0.0, 1.0) * pow(lt.x, 6.0) * lt.z * 0.25;
    float a = c.a * on * mix(0.34, 0.62, sec * mix(0.6, 1.0, city)) * base * uHorizonReady;
    col = mix(col, hc, a);
  }
  // Destello solar sobre el río o el mar, solo en el sector de agua
  float line = exp(-pow((el - 0.0015) / 0.0035, 2.0));
  float wsec = 1.0 - smoothstep(1.25, 0.45, abs(lsWrap(az - LS_AZ_CITY)));
  col += sunC * line * water * wsec * pow(lt.x, 12.0) * (lt.z + 0.25 * lt.y) * 0.55 * uHorizonReady;
  return col;
}

vec3 lsPalms(vec3 col, float az, float el, vec4 lt, vec3 sunC, float sunAz, vec3 haze){
  const float N = 18.0;                                          // P = 0.349 rad
  float P    = TAU / N;
  float k0   = floor((az + PI) / P);
  float dens = clamp(uPalms, 0.0, 1.0);
  float base = smoothstep(LS_E0 - 0.002, LS_E0 + 0.010, el);
  for (int i = -1; i <= 1; i++){
    float k   = k0 + float(i);
    float idx = mod(k, N);
    float id  = idx + 503.0;
    float grp = lsHash(floor(idx / 3.0) + 919.0);                // grupos orgánicos de 3 posiciones
    float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0);
    float r4 = lsHash(id + 73.0), r5 = lsHash(id + 97.0);
    float azC  = -PI + (k + 0.5) * P + (r1 - 0.5) * 0.6 * P;     // ±0.30 P
    float hE   = LS_DE * mix(0.62, 0.95, r2);                    // Δe por instancia (0.093–0.1425)
    float eB   = LS_E0 - 0.004 * r3;
    float flip = step(0.5, r4);                                  // espejo entre instancias
    float th   = 0.12 + 0.76 * (0.65 * grp + 0.35 * r5);
    float on   = smoothstep(th - 0.08, th + 0.08, dens);         // aparecen sin saltos al cambiar de época
    vec2 uv;
    vec4 c = lsCard(uPalmsTex, az, el, azC, eB, hE, flip, uv);
    // Contraluz: alfa desplazado hacia el sol, en unidades angulares (no depende de la escala)
    float sx  = sign(lsWrap(sunAz - azC)) * (1.0 - 2.0 * flip);
    vec2 dUV  = vec2(sx * LS_RIM / (LS_ASPECT * hE), 0.5 * LS_RIM / hE);
    float aS  = texture2D(uPalmsTex, clamp(uv + dUV, 0.0, 1.0)).a;
    float rim = clamp(c.a - aS, 0.0, 1.0);
    vec3 alb  = c.rgb / max(c.a, 1e-3);
    vec3 silDay   = mix(vec3(0.070, 0.092, 0.058), alb, 0.62);   // conserva el gouache de día
    vec3 silGold  = mix(vec3(0.085, 0.058, 0.042), alb * 0.35, 0.25);   // tostado profundo a contraluz
    vec3 silNight = vec3(0.018, 0.026, 0.044);
    vec3 sil = mix(mix(silNight, silDay, lt.y), silGold, lt.z * (0.35 + 0.65 * lt.x));
    sil = mix(sil, alb * sunC * 0.95, lt.z * (1.0 - lt.x) * 0.55);      // de espaldas al sol: luz rasante cálida
    sil += sunC * rim * pow(lt.x, 3.0) * (1.6 * lt.z + 0.35 * lt.y);
    sil += vec3(0.30, 0.38, 0.55) * rim * lt.w * 0.18;                  // filo lunar
    sil = mix(sil, haze, (0.06 + 0.20 * (1.0 - r2)) * (1.0 - 0.5 * lt.z));
    col = mix(col, sil, c.a * on * base * uPalmsReady);           // opacidad plena: nada de ×0.62
  }
  return col;
}

vec3 lsLandscape(vec3 col, vec3 dir, vec3 haze){
  vec3 d   = normalize(dir);
  float az = atan(d.z, d.x);
  float el = asin(clamp(d.y, -1.0, 1.0));
  if (el < -0.03 || el > 0.62) return col;                       // fuera de toda lámina (ahí el alfa ya es 0)
  vec3 s      = normalize(uSunDir);
  float sunAz = atan(s.z, s.x);
  float sunEl = asin(clamp(s.y, -1.0, 1.0));
  float night  = clamp(uStars, 0.0, 1.0);
  float day    = smoothstep(-0.10, 0.30, sunEl) * (1.0 - night);
  float golden = smoothstep(-0.14, 0.02, sunEl) * (1.0 - smoothstep(0.06, 0.42, sunEl)) * (1.0 - night);
  float toSun  = 0.5 + 0.5 * cos(lsWrap(az - sunAz));
  vec4 lt   = vec4(toSun, day, golden, night);
  vec3 sunC = uSunColor / max(max(uSunColor.r, max(uSunColor.g, uSunColor.b)), 1e-3);

  col = lsCloudPlane(col, az, el, 22.0, 0.0012, 0.015, 0.050, 0.12, 0.06, 1.0,  7.0, lt, sunC, haze); // plano lejano
  col = lsCloudPlane(col, az, el, 12.0, 0.0028, 0.050, 0.120, 0.22, 0.12, 0.0, 61.0, lt, sunC, haze); // plano cercano
  col = lsHorizon(col, az, el, lt, sunC, haze);
  col = lsPalms(col, az, el, lt, sunC, sunAz, haze);
  return col;
}
```

En `main`, después de pintar el gradiente y el sol y antes de la salida:

```glsl
col = lsLandscape(col, vWorldDirection, hazeCol);
```

Ese paso reemplaza el muestreo viejo de `uHorizonTex` en 4096×512 y la mezcla `mix(baseSil * 0.80, …, hLuma) * 0.62`.

## 3. Lo que hay que ajustar al shader real

- **Nombres supuestos:** `vWorldDirection` (dirección de vista), `hazeCol` (color de la bruma en el horizonte), `uTime`, `uSunColor`, `uSunDir`, `uStars`, `uCity`, `uWater` y `uPalms`. Si alguno se llama distinto, se renombra en el código.
- **Azimut:** el del sol y el de las láminas salen del mismo `atan(z, x)`, así que el contraluz cae en el lado correcto aunque el shader use otra convención para u. `LS_AZ_CITY` hay que alinearlo con la orientación de `#city-map`.
- **Uniformes en JS:** en el objeto de uniformes solo se agregan `uPalmsTex: { value: null }` y `uPalmsReady: { value: 0 }`. No se agregan mallas: la escena sigue con 3 hijos y los cuatro uniformes exigidos quedan intactos.
- **Carga de texturas, sin `import`:**

```js
function loadCard(url, texKey, readyKey) {
  new THREE.TextureLoader().load(url, (t) => {
    t.premultiplyAlpha = true;            // evita el borde negro o blanco del PNG al filtrar
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.anisotropy = 8;
    t.colorSpace = THREE.SRGBColorSpace;  // dejar el mismo espacio de color que tenía uCloudTex antes
    uniforms[texKey].value = t;
    uniforms[readyKey].value = 1;
  });
}
loadCard('assets/sky/caribbean-clouds.png',     'uCloudTex',   'uCloudReady');
loadCard('assets/sky/barranquilla-horizon.png', 'uHorizonTex', 'uHorizonReady');
loadCard('assets/sky/barranquilla-palms.png',   'uPalmsTex',   'uPalmsReady');
```

Las rutas son de ejemplo; usa las del proyecto. Si el test de Node simula `TextureLoader`, este código no cambia nada de lo que el test revisa.

## 4. Prompts para Codex image_gen

Parámetros para los tres: `size: 1536x1024`, `background: transparent`, `quality: high`, salida PNG.

**caribbean-clouds.png**
```
Isolated cluster of Caribbean trade-wind cumulus clouds (cumulus humilis and mediocris) over the sea near Barranquilla, Colombia, painted in refined editorial gouache with soft watercolor passages, naturalistic and airy. Neutral lighting from directly above: bright clean white tops, soft cool blue-grey shaded undersides, flat horizontal cloud bases typical of trade-wind cumulus, gently billowing crowns. No warm color cast and no sunset tones, because color grading is applied later in a shader. Composition: one wide, low, horizontally balanced cloud group with two or three smaller satellite puffs, centered, occupying roughly the central 70% of the width and the middle 60% of the height. Fully transparent background with a real alpha channel: no sky, no blue backdrop, no sun, no horizon, no sea, no birds, no text, no frame, no border. All edges dissolve gradually into full transparency: alpha reaches exactly 0 at least 12% before the left edge, the right edge and the bottom edge, and within the top 10%. Soft feathered wispy margins, no hard cutout outline, no halo, no dark or white fringe along the alpha edge. High detail, clean, 1536x1024.
```

**barranquilla-horizon.png**
```
Very distant, low panoramic silhouette of a Caribbean river-port coastline seen from many kilometres away across the water: the low flat shore of the Magdalena River delta near Barranquilla, Colombia, with mangrove and dry-forest treelines, a few scattered low tiled roofs, warehouse sheds, slender ship masts and one or two small distant towers, all generic and non-identifiable, with no recognizable landmark, because the image will be repeated around a 360-degree panorama. Painted in architectural gouache and watercolor with strong aerial perspective: low contrast, desaturated blue-grey and pale ochre, soft edges, no fine detail, no people, no foreground boats. Composition: one long continuous horizontal band whose silhouette occupies only the bottom 45% of the canvas, with a gently irregular top contour of similar height across the whole width, so that copies placed side by side read as one continuous coastline; the upper 55% of the canvas is completely empty. Fully transparent background with a real alpha channel: no sky, no water surface, no gradient backdrop, no text, no frame. The left and right 10% of the band fade smoothly to alpha 0, and the bottom 8% fades softly to alpha 0. No hard cut lines, no halo, no fringe. 1536x1024.
```

**barranquilla-palms.png**
```
Elegant, botanically accurate group of four Caribbean palms standing together: two Cuban royal palms (Roystonea regia) with smooth pale grey, slightly swollen columnar trunks, a glossy green crownshaft and a full rounded crown of arching feathery fronds, and two slender coconut palms (Cocos nucifera) with gently curved leaning trunks, drooping pinnate fronds and small coconut clusters. Four different heights: the tallest royal palm reaches about 78% of the canvas height, the others about 70%, 58% and 48%. The trunks rise from a shared base line near the bottom with slight spacing, and the crowns overlap a little. Editorial architectural illustration in warm gouache with fine sepia ink linework: rich deep greens, olive and warm umber, crisp frond silhouettes that stay legible at small size, soft even neutral daylight from above, no strong cast shadows, no sunset glow. Composition: the group is centered and occupies only the central 45% of the width, with wide fully transparent margins of about 27% on the left and right and at least 18% above the tallest crown. Fully transparent background with a real alpha channel: no sky, no ground, no grass, no ground shadow, no buildings, no people, no text, no frame. The bottom 10% of the trunks dissolves gradually into full transparency, as if fading into low mist. Clean anti-aliased alpha edges with no white or dark halo. 1536x1024.
```

## 5. Antes de dar esto por cerrado

1. **Confirmar el alfa de cada PNG:** `sips -g hasAlpha caribbean-clouds.png` tiene que devolver `yes`. Revísalo además sobre un fondo oscuro, para ver que no quede un halo en el borde.
2. **Correr los tests:** `node recorrido-narrativo/environment.test.mjs` (o el comando que use el repo). Deben pasar sin cambios, porque no se tocan los hijos de la escena ni se quitan uniformes.
3. **Revisión visual por época:** comparar 1871 y 1961 a mediodía, al atardecer y de noche. Sobre todo, mirar si se nota que el horizonte es la misma imagen repetida 48 veces. Si se nota, generar una segunda variante de `barranquilla-horizon` y alternarlas con `r4` es un cambio de dos líneas.

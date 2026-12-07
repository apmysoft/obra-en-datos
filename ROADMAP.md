# Hoja de ruta — Obra en datos

Observatorio de precios de la construcción con datos oficiales del INE: una web
estática que muestra la evolución de los índices de precios de materiales
(madera, acero, cemento, cerámica, energía) y del precio de la vivienda en
Cantabria y España. La primera versión está terminada y subida a GitHub, pero
todavía no está publicada: el repositorio es privado y GitHub Pages no está
activado. La auditoría del 7 de diciembre de 2026 dejó una lista de
correcciones antes de difundirla.

<!-- nexus:indice -->
## Base

- [x] R-1 Web interactiva del observatorio
  Página estática con gráficos de materiales y vivienda, comparativa de volatilidad y picos, y copia de los datos embebida como respaldo.
- [x] R-2 Descarga de series desde la API del INE
  Script sin dependencias que baja los índices de materiales (tabla 8381) y de vivienda (tabla 80271) y genera el fichero de datos de la web.
- [x] R-3 Actualización semanal automática de los datos
  Tarea de GitHub Actions que cada lunes ejecuta la descarga y guarda los datos nuevos si los hay.

## Publicación

- [ ] R-4 Web publicada y accesible en su dirección pública
  Activar GitHub Pages para que la dirección del README funcione. Ahora devuelve un error 404 porque el repositorio es privado y Pages no está activado.
- [x] R-5 Actualización semanal solo con datos nuevos y con controles
  La tarea semanal solo guarda cambios cuando el INE publica datos nuevos, falla y avisa si las series llegan incompletas o descuadradas, mantiene al día la copia de respaldo de la web y se reactiva sola para que GitHub no la apague.
- [ ] R-6 Vista previa al compartir la web en redes
  Añadir imagen, título y descripción para LinkedIn, WhatsApp y X, además de la dirección canónica y el icono de la pestaña, para que los botones de compartir den un resultado presentable.

## Calidad

- [ ] R-7 Accesibilidad de los controles y los gráficos
  Que el foco del teclado no se pierda al pulsar un botón, que los textos en ocre tengan contraste suficiente y que los gráficos tengan una alternativa en texto o en tabla.
- [ ] R-8 Tipografías servidas desde la propia web
  Alojar las fuentes Barlow junto a la web para no enviar la IP de cada visitante a Google, y que la promesa de "sin cookies ni analítica" sea completa.

## Datos

- [ ] R-9 Confirmar que el INE sigue publicando los índices de materiales
  Los índices de materiales llegan solo hasta marzo de 2026, un retraso inusual. Averiguar si se han retrasado, han cambiado de base o se han dejado de publicar, y cambiar las series si hace falta.
<!-- /nexus:indice -->

## Detalle de lo pendiente

### R-4 Web publicada y accesible en su dirección pública

- **Situación**: `apmysoft/obra-en-datos` es privado y la API de Pages
  responde 404. `https://apmysoft.github.io/obra-en-datos/` devuelve 404.
- **Decisión del usuario**: hacer público el repositorio (Pages gratis) o
  mantenerlo privado con un plan de pago, o desplegarlo en Cloudflare Pages.
- **Hecho cuando**: la dirección del README carga la web y `data.json`.
- Comprobar también que el workflow semanal se ejecuta: aún no tiene ninguna
  ejecución registrada. Lanzarlo una vez a mano con `workflow_dispatch`.

### R-6 Vista previa al compartir la web en redes

- Etiquetas `og:title`, `og:description`, `og:image` (1200×630), `og:url`,
  `twitter:card`, `<link rel="canonical">` y favicon.
- La imagen puede ser una captura estática del gráfico principal.

### R-7 Accesibilidad de los controles y los gráficos

- `render()` rehace con `innerHTML` los botones de `#kpis`, `#bases` y
  `#vivSel` en cada clic, así que el foco del teclado se pierde. Actualizar
  solo `aria-pressed` y los textos, o devolver el foco al botón equivalente.
- Ocre `#b8701f` sobre blanco: contraste 3,9:1, por debajo de 4,5:1 en el
  kicker y el sello de fecha (texto de 14–15 px). Oscurecerlo en modo claro.
- KPI desactivado con `opacity:.42`: texto ilegible. Usar otro indicador de
  estado.
- Los SVG solo tienen un `aria-label` genérico y el tooltip no funciona con el
  teclado. Añadir una tabla de datos (por ejemplo, plegable) o un resumen
  textual.
- `<div>` dentro de `<button class="kpi">` no es HTML válido: cambiarlo por
  `<span>`.

### R-8 Tipografías servidas desde la propia web

- Descargar los woff2 de Barlow y Barlow Condensed (licencia OFL) y declararlos
  con `@font-face` y `font-display:swap`.
- Cambiar el texto del pie, que hoy dice "Tipografías servidas por Google
  Fonts".

### R-9 Confirmar que el INE sigue publicando los índices de materiales

- A 7/12/2026 la API devuelve IMM26, IMM54, IMM30, IMM27 e IMM29 (base 2011)
  solo hasta marzo de 2026. Lo normal es un retraso de unos dos meses.
- Revisar en la tabla 8381 y en las operaciones del INE (con el MCP del INE) si
  existe una base nueva o una serie sustituta.
- Si cambian los códigos, actualizar `MATERIALES` en `actualizar_datos.py`. Si
  cambia la base, revisar los textos de la web que hablan de "base".
- El workflow no avisa de este caso: los datos no retroceden, simplemente no
  avanzan. Si se quiere aviso, añadir un control de antigüedad máxima del último
  dato.

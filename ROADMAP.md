# Hoja de ruta — Obra en datos

Observatorio de precios de la construcción con datos oficiales del INE: una web
estática que muestra la evolución de los índices de precios de materiales
(madera, acero, cemento, cerámica, energía) y del precio de la vivienda en
Cantabria y España. La web está publicada en GitHub Pages, los datos se
actualizan solos cada semana y las mejoras de la auditoría del 7 de diciembre
de 2026 están hechas. Lo siguiente es medir el impacto de la difusión en
LinkedIn y ampliar el contenido.

<!-- nexus:indice -->
## Base

- [x] R-1 Web interactiva del observatorio
  Página estática con gráficos de materiales y vivienda, comparativa de volatilidad y picos, y copia de los datos embebida como respaldo.
- [x] R-2 Descarga de series desde la API del INE
  Script sin dependencias que baja los índices de materiales (tabla 8381) y de vivienda (tabla 80271) y genera el fichero de datos de la web.
- [x] R-3 Actualización semanal automática de los datos
  Tarea de GitHub Actions que cada lunes ejecuta la descarga y guarda los datos nuevos si los hay.

## Publicación

- [x] R-4 Web publicada y accesible en su dirección pública
  Repositorio público y GitHub Pages activado: la web y sus datos cargan en la dirección del README, y la tarea semanal ya se ha ejecutado con éxito.
- [x] R-5 Actualización semanal solo con datos nuevos y con controles
  La tarea semanal solo guarda cambios cuando el INE publica datos nuevos, falla y avisa si las series llegan incompletas o descuadradas, mantiene al día la copia de respaldo de la web y se reactiva sola para que GitHub no la apague.
- [x] R-6 Vista previa al compartir la web en redes
  Al compartir la web en LinkedIn, WhatsApp, X o Telegram aparece una tarjeta con imagen del gráfico, título y descripción. La web tiene además dirección canónica e icono propio en la pestaña y en iOS.

## Calidad

- [x] R-7 Accesibilidad de los controles y los gráficos
  El foco del teclado se mantiene al pulsar los botones, el ocre tiene contraste suficiente, los materiales ocultos se leen bien y cada gráfico tiene una descripción y una tabla desplegable con sus datos.
- [x] R-8 Tipografías servidas desde la propia web
  Las fuentes Barlow se sirven desde la propia web, así que la página ya no hace ninguna petición a Google ni a otros servicios de terceros.
- [x] R-15 Favicon nuevo diseñado por el propietario
  El favicon y el icono para iOS se sustituyen por el diseño de la grúa y el gráfico que el propietario generó con Gemini, vectorizado en SVG. El mismo icono la representa en APMYSoft.
- [ ] R-14 Tests automáticos del script de actualización
  Convertir las pruebas de validación hechas a mano en tests del repositorio que se ejecuten en GitHub, para no romper la actualización de datos al cambiar el script.

## Datos

- [x] R-9 Confirmar que el INE sigue publicando los índices de materiales
  La serie sigue viva y sin cambio de base: el INE la publica con varios meses de retraso y no cada mes. La web lo explica y la tarea semanal avisa si pasan más de 12 meses sin datos nuevos.

## Difusión

- [ ] R-11 Medir las visitas que llegan a la web
  Contar las visitas con Cloudflare Web Analytics, sin cookies y sin el ruido de bots del panel de tráfico, y dar de alta la web en Search Console para ver las búsquedas en Google.

## Contenido

- [ ] R-12 Avance de precios con el IPRI
  Mostrar junto a los índices de materiales una línea de avance con el Índice de Precios Industriales, que el INE publica con menos retraso, marcada claramente como provisional.
- [ ] R-13 Más materiales y más comunidades autónomas
  Ampliar la web con otros materiales de la tabla del INE, que tiene 16, y con el precio de la vivienda de otras comunidades además de Cantabria.

## Descartadas

- [x] R-10 Dirección propia para la web
  Descartada el 7 de diciembre de 2026 por decisión del usuario: la web se queda en la dirección de GitHub Pages.
<!-- /nexus:indice -->

## Detalle de lo pendiente

### R-14 Tests automáticos del script de actualización

- **Objetivo**: que un cambio en `actualizar_datos.py` no rompa la
  actualización semanal sin que nadie se entere.
- **Alcance**: tests con `unittest` (biblioteca estándar, sin dependencias)
  y sin red:
  - `combinar()`: series completas, cortas, retrasadas, vacías y con valores
    no válidos;
  - `comprobar_no_retrocede()` y `comprobar_antiguedad()`;
  - `incrustar_en_html()`: sustituye la copia de datos y los textos fijos,
    falla si falta un id y no cambia nada en una segunda pasada;
  - que sin datos nuevos no se reescriba `data.json`.
- **Integración**: un workflow que ejecute los tests en cada push y pull
  request.
- **Hecho cuando**: los tests pasan en local y en GitHub Actions.
- **Notas**: las pruebas manuales de R-5 y R-9 sirven de punto de partida.
  Un JSON de muestra en `tests/` evita depender de la API del INE.

### R-11 Medir las visitas que llegan a la web

Decidido el 7 de diciembre de 2026:

- **Cloudflare Web Analytics** (script en la web, sin cookies): cuenta
  páginas vistas de navegadores reales, incluidas las que llegan desde
  LinkedIn. Se descartan Google Analytics (usa cookies y exigiría banner de
  consentimiento) y el enlace corto con contador.
- **Google Search Console**: propiedad de tipo prefijo de URL
  `https://apmysoft.github.io/obra-en-datos/`, verificada con etiqueta HTML.
  Se consulta después con el MCP de Search Console (solo lectura).
- **Pie de la web**: cambiar «Sin cookies, sin analítica y sin servicios de
  terceros» por «Sin cookies · Visitas contadas de forma anónima con
  Cloudflare Web Analytics».

Pasos:

- [x] El usuario da de alta `apmysoft.github.io` en Cloudflare Web Analytics
  (*Analytics & Logs → Web Analytics → Add a site*) y pasa el token del
  script. Otras webs en `apmysoft.github.io` compartirían ese dominio y se
  distinguen por la ruta.
- [x] El usuario crea la propiedad en Search Console y pasa el valor
  `content` de la etiqueta de verificación.
- [x] Añadir a `index.html` el script de Web Analytics
  (`static.cloudflareinsights.com/beacon.min.js` con `data-cf-beacon`) y
  cambiar el texto del pie.
- [x] Añadir la meta `google-site-verification` (también puesta en Informe
  PISA, que comparte dominio y el sitio de Web Analytics).
- [x] Publicar el script y la etiqueta.
- [ ] Comprobar desde una red sin el bloqueo de Tailscale (por ejemplo, el
  móvil con datos) que las visitas aparecen en Web Analytics.
- [x] El usuario pulsa «Verificar» en Search Console.
- [x] Enviar `sitemap.xml` en Search Console (enviado el 7/12/2026; Informe
  PISA también tiene el suyo).
- [x] Actualizar el README: la web deja de ser «sin servicios de terceros».

**Nota**: la red Tailscale del usuario bloquea `static.cloudflareinsights.com`
por DNS (resuelve a 0.0.0.0), así que sus propias visitas desde esa red no se
cuentan y la comprobación hay que hacerla desde otra red. Los bloqueadores de
anuncios de los visitantes también pueden impedir que se cuenten algunas
visitas.

**Hecho cuando**: el panel de Web Analytics muestra visitas de la web y la
propiedad de Search Console está verificada.

**Prisa**: para medir el artículo del miércoles 9 de diciembre de 2026, el
script tiene que estar publicado antes.

### R-12 Avance de precios con el IPRI

- **Contexto**: los IMM (tabla 8381) se calculan a partir del IPRI y llegan
  con varios meses de retraso. El IPRI (base 2021) se actualizó el
  24/11/2026.
- **Por hacer**:
  - buscar con el MCP del INE las clases del IPRI equivalentes a madera,
    acero, cemento, cerámica y energía; las candidatas son las tablas de
    clases y grupos, como 61525 o 61524;
  - decidir cómo enlazarlas con los IMM: rebasar en el último mes común y
    dibujar la parte de avance con línea discontinua.
- **Riesgos**: la equivalencia no es exacta (los IMM son ponderaciones
  propias), así que hay que dejar claro que es una estimación. Además, el
  IPRI publica datos provisionales que luego se revisan.
- **Decisión del usuario**: si merece la pena mostrar datos no oficiales para
  revisión de precios en una web pensada para profesionales.

### R-13 Más materiales y más comunidades autónomas

- **Materiales**: la tabla 8381 tiene 16 materiales generales y la 8382 los
  específicos. Decidir cuáles interesan al público del artículo. Si se
  muestran muchos, el diseño de las cifras y del gráfico necesita un selector.
- **Vivienda**: la tabla 80271 tiene todas las comunidades autónomas.
  Posible selector de comunidad, con Cantabria por defecto.
- **Textos**: los titulares de la web están escritos para madera frente a
  acero y para Cantabria. Revisarlos si cambia la selección.
- **Script**: `MATERIALES` y `VIVIENDA` en `actualizar_datos.py`; la
  validación ya admite más series.

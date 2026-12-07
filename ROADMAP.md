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
- [ ] R-14 Tests automáticos del script de actualización
  Convertir las pruebas de validación hechas a mano en tests del repositorio que se ejecuten en GitHub, para no romper la actualización de datos al cambiar el script.

## Datos

- [x] R-9 Confirmar que el INE sigue publicando los índices de materiales
  La serie sigue viva y sin cambio de base: el INE la publica con varios meses de retraso y no cada mes. La web lo explica y la tarea semanal avisa si pasan más de 12 meses sin datos nuevos.

## Difusión

- [ ] R-10 Dirección propia para la web
  Servir la web en un subdominio propio, por ejemplo obra.apmy.es, en lugar de la dirección de GitHub. Los enlaces antiguos seguirán funcionando porque GitHub redirige.
- [ ] R-11 Medir las visitas que llegan a la web
  Decidir cómo saber si el artículo de LinkedIn trae visitas: Google Search Console, que no toca la web pero solo ve el tráfico de Google, o una analítica sin cookies, que obliga a cambiar el texto del pie.

## Contenido

- [ ] R-12 Avance de precios con el IPRI
  Mostrar junto a los índices de materiales una línea de avance con el Índice de Precios Industriales, que el INE publica con menos retraso, marcada claramente como provisional.
- [ ] R-13 Más materiales y más comunidades autónomas
  Ampliar la web con otros materiales de la tabla del INE, que tiene 16, y con el precio de la vivienda de otras comunidades además de Cantabria.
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

### R-10 Dirección propia para la web

- **Decisión del usuario**: el subdominio (por ejemplo `obra.apmy.es`) y
  dónde se gestiona el DNS de `apmy.es`.
- **Pasos**:
  - registro CNAME del subdominio a `apmysoft.github.io`;
  - fichero `CNAME` en el repositorio y dominio en la configuración de Pages;
  - activar «Enforce HTTPS» cuando GitHub emita el certificado.
- **Cambios en el código**: la canónica, `og:url` y `og:image` de
  `index.html` y la dirección del README.
- **Hecho cuando**: el subdominio carga por HTTPS y la dirección de GitHub
  redirige a él.
- **Riesgo**: tras cambiar `og:url`, LinkedIn puede tardar en refrescar la
  tarjeta de los enlaces ya compartidos.

### R-11 Medir las visitas que llegan a la web

- **Decisión del usuario** antes de implementar:
  - **Google Search Console**: verificar la propiedad (con un fichero o meta
    en la web, o por DNS si se hace R-10) y enviar un sitemap. No cuenta las
    visitas desde LinkedIn. Se puede consultar después con el MCP de Search
    Console.
  - **Analítica sin cookies** (Cloudflare Web Analytics, GoatCounter u otra):
    cuenta todas las visitas, también las de LinkedIn. Obliga a cambiar
    «Sin cookies, sin analítica y sin servicios de terceros» del pie y
    a revisar si hace falta mencionarla en un aviso legal.
  - Pueden combinarse.
- **Prisa**: si se quiere medir el pico del artículo del miércoles 9 de
  diciembre de 2026, hay que decidirlo antes.
- **Hecho cuando**: hay al menos una fuente de datos de visitas funcionando
  y el pie de la web describe con exactitud lo que se mide.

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

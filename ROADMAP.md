# Hoja de ruta — Obra en datos

Observatorio de precios de la construcción con datos oficiales del INE: una web
estática que muestra la evolución de los índices de precios de materiales
(madera, acero, cemento, cerámica, energía) y del precio de la vivienda en
Cantabria y España. La primera versión está publicada en GitHub Pages y los
datos se actualizan solos cada semana. La auditoría del 7 de diciembre de 2026
dejó una lista de mejoras antes de difundirla.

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
- [ ] R-8 Tipografías servidas desde la propia web
  Alojar las fuentes Barlow junto a la web para no enviar la IP de cada visitante a Google, y que la promesa de "sin cookies ni analítica" sea completa.

## Datos

- [ ] R-9 Confirmar que el INE sigue publicando los índices de materiales
  Los índices de materiales llegan solo hasta marzo de 2026, un retraso inusual. Averiguar si se han retrasado, han cambiado de base o se han dejado de publicar, y cambiar las series si hace falta.
<!-- /nexus:indice -->

## Detalle de lo pendiente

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

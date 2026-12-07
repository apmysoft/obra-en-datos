# Hoja de ruta — Obra en datos

Observatorio de precios de la construcción con datos oficiales del INE: una web
estática que muestra la evolución de los índices de precios de materiales
(madera, acero, cemento, cerámica, energía) y del precio de la vivienda en
Cantabria y España. La web está publicada en GitHub Pages, los datos se
actualizan solos cada semana y las mejoras de la auditoría del 7 de diciembre
de 2026 están hechas. Quedan por definir los siguientes pasos.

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

## Datos

- [x] R-9 Confirmar que el INE sigue publicando los índices de materiales
  La serie sigue viva y sin cambio de base: el INE la publica con varios meses de retraso y no cada mes. La web lo explica y la tarea semanal avisa si pasan más de 12 meses sin datos nuevos.
<!-- /nexus:indice -->

## Detalle de lo pendiente

Sin tareas pendientes definidas todavía.

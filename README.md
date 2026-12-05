# Obra en datos

Observatorio de la construcción: https://apmysoft.github.io/obra-en-datos/

Web interactiva con datos oficiales del INE sobre precios de materiales de construcción (madera, acero, cemento, cerámica, energía) y precio de la vivienda en Cantabria y España.

- `index.html`: la web (estática, sin dependencias de build). Lee `data.json` al cargar y lleva una copia embebida como respaldo.
- `actualizar_datos.py`: descarga las series de la API JSON del INE y regenera `data.json` (solo biblioteca estándar).
- `.github/workflows/actualizar.yml`: ejecuta el script cada lunes y hace commit si hay datos nuevos.

## Fuentes
- Índices de precios de materiales (IMM), INE tabla 8381: series IMM26, IMM54, IMM30, IMM27, IMM29.
- Índice de Precios de Vivienda (IPV), INE tabla 80271: series IPV1276, IPV1312, IPV1313, IPV1314.

Datos: © INE. Autor: [apmy.es](https://apmy.es)

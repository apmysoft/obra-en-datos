# Obra en datos

Observatorio de la construcción: https://apmysoft.github.io/obra-en-datos/

Web interactiva con datos oficiales del INE sobre precios de materiales de construcción (madera, acero, cemento, cerámica y energía, más aluminio, vidrio, cobre, áridos y rocas y productos plásticos tras el botón «Ver más materiales») y precio de la vivienda por trimestres en cada comunidad y ciudad autónoma frente a España (Cantabria por defecto). El titular compara solo los materiales estructurales: madera, acero, cemento y cerámica.

- `index.html`: la web (estática, sin dependencias de build). Lee `data.json` al cargar y lleva una copia embebida como respaldo.
- `actualizar_datos.py`: descarga las series de la API JSON del INE y regenera `data.json`, la copia embebida en `index.html` y la fecha de los datos escrita en el HTML fijo, para buscadores y lectores de enlaces sin JavaScript (solo biblioteca estándar). Solo escribe si los datos han cambiado; `actualizado` es la fecha del último cambio real. Si una serie llega incompleta, con valores no válidos, descuadrada respecto a las demás o más antigua que lo ya publicado, termina con error sin escribir nada.
- `tests/`: tests del script, sin red ni dependencias (`python -m unittest discover -s tests -t . -v`). Se ejecutan en cada push (`.github/workflows/tests.yml`) y antes de cada actualización semanal.
- `fonts/`: Barlow y Barlow Condensed (SIL Open Font License 1.1, ver `fonts/OFL.txt`), subconjunto latino en woff2.
- Analítica: Cloudflare Web Analytics (script al final de `index.html`, sin cookies), con el sitio `apmysoft.github.io` de la cuenta de Cloudflare. Es el único servicio de terceros que carga la web.
- `sitemap.xml`: para Google Search Console.
- `.github/workflows/actualizar.yml`: ejecuta el script cada lunes y hace commit solo si hay datos nuevos. Si la validación falla, la ejecución falla y GitHub avisa por correo. También falla si el último dato de materiales tiene más de 12 meses: los IMM se publican con varios meses de retraso (son los índices oficiales para la revisión de precios de los contratos públicos), pero un hueco tan largo indicaría que el INE ha dejado de publicarlos o ha cambiado de base. En cada ejecución programada reactiva el propio workflow para que GitHub no lo desactive tras 60 días sin commits.

## Fuentes
- Índices de precios de materiales (IMM), INE tabla 8381: series IMM26, IMM54, IMM30, IMM27, IMM29, IMM32, IMM19, IMM20, IMM23, IMM25.
- Índice de Precios de Vivienda (IPV), INE tabla 80270 (trimestral): índice general, vivienda nueva y de segunda mano de España y de cada comunidad autónoma (en Ceuta y Melilla, solo el general). Los códigos de serie están en `REGIONES` de `actualizar_datos.py`. Los trimestres provisionales se marcan en la web.

Datos: © INE. Autor: [apmy.es](https://apmy.es)

# licitaciones-tic-placsp

Localiza las licitaciones españolas publicadas el **24/11/2026** sobre desarrollo web, software o IA con importe inferior a **70.000 €**, a partir de los datos abiertos de PLACSP, y extrae de sus pliegos (PCAP/PPT) qué piden, cuánto pagan, el baremo y el cierre.

## Ejecución
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.main --fase 1     # localización y filtrado (output/candidatas.csv)
.venv/bin/python -m src.main --fase 2     # descarga/extracción de pliegos y cómputo de plazos
.venv/bin/python -m src.main --fase 3     # entregables (informe.html, xlsx, json)
.venv/bin/python -m src.capturas          # capturas del informe (requiere: playwright install chromium)
```
`--fase all` ejecuta las fases en orden y se detiene tras la 1 (checkpoint). El análisis de pliegos de la fase 2 lo hacen subagentes de Claude (ver `docs/fases/fase2_subagente_prompt.md`); `--fase 2` prepara los textos y calcula la coherencia del cierre. Las descargas se cachean en `data/` (no versionado).

## Entregables (`output/`)
| Archivo | Contenido |
|---|---|
| [informe.html](output/informe.html) | Página única y autocontenida (sin CDN): resumen con gráficos SVG, filtros (texto, categoría, rango de importe, abiertas/cerradas, licencia/frontera/incidencias), una tarjeta plegable por licitación (datos básicos, los 4 bloques, baremo en tabla con fórmula del precio y baja temeraria resaltadas, citas en gris, observaciones), anexo de descartadas y metodología. Modo claro/oscuro según el sistema y apto para imprimir (tarjetas desplegadas). |
| [licitaciones.xlsx](output/licitaciones.xlsx) | Hojas **Incluidas** (datos básicos, importes, duración, cierre, estado, etiquetas, enlace), **Baremos** (una fila por criterio, más fórmula del precio y baja temeraria) y **Descartadas** (con motivo). Cabeceras fijas, filtros y formato de moneda. |
| [licitaciones.json](output/licitaciones.json) | Todos los datos de las 13 incluidas con sus citas {documento, página}. |
| [metodologia.md](output/metodologia.md) | Fuentes, criterios, decisiones, incidencias y la sección «Robots.txt y acceso a fuentes». |
| [candidatas.csv](output/candidatas.csv) | Las 28 candidatas con su clasificación y motivo. |
| `fase2/*.json`, [fase2_resumen.md](output/fase2_resumen.md) | JSON por licitación analizada y tabla resumen. |

El informe se genera con `src/build_report.py` a partir de `output/candidatas.csv` y `output/fase2/*.json`; no contiene datos escritos a mano.

## Capturas
Resumen (claro y oscuro):

![Resumen claro](docs/img/informe-light-resumen.png)
![Resumen oscuro](docs/img/informe-dark-resumen.png)

Tarjeta de licitación desplegada (claro y oscuro) y vista móvil:

![Tarjeta clara](docs/img/informe-light-tarjeta.png)
![Tarjeta oscura](docs/img/informe-dark-tarjeta.png)
![Móvil](docs/img/informe-movil.png)

## Documentación
- [CLAUDE.md](CLAUDE.md): reglas, criterios y estado del proyecto.
- [docs/fases/](docs/fases/): instrucciones de cada fase.
- [docs/especification.md](docs/especification.md): especificación original.

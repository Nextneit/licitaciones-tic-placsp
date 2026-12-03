# licitaciones-tic-placsp

Localiza las licitaciones españolas publicadas el **24/11/2026** sobre desarrollo web, software o IA con importe inferior a **70.000 €**, a partir de los datos abiertos de PLACSP, y extrae de sus pliegos (PCAP/PPT) qué piden, cuánto pagan, el baremo y el cierre.

## Ejecución
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.main --fase 1     # localización y filtrado (output/candidatas.csv)
.venv/bin/python -m src.main --fase 2     # descarga/extracción de pliegos y cómputo de plazos
.venv/bin/python -m src.main --fase 3     # entregables (informe.html, xlsx, json)
.venv/bin/python -m src.main --fase 4     # verificación (output/verificacion.md)
.venv/bin/python -m src.capturas          # capturas del informe (requiere: playwright install chromium)
```
`--fase all` ejecuta las fases en orden y se detiene tras la 1 (checkpoint). El análisis de pliegos de la fase 2 lo hacen subagentes de Claude (ver `docs/fases/fase2_subagente_prompt.md`); `--fase 2` prepara los textos y calcula la coherencia del cierre. Las descargas se cachean en `data/` (no versionado).

## Resultado
- **13 licitaciones** TIC publicadas el 24/11/2026 con importe inferior a 70.000 € (12 abiertas y 1 cerrada a 03/12/2026): 12 de software y 1 de IA; web = 0 tras comprobarlo expresamente. Otras 15 candidatas quedaron descartadas con su motivo.
- **Importe total: 379.041,81 € sin IVA y 458.640,60 € con IVA**, suma de 12 de 13 (Invox sin importe en pliegos).
- **Cómo abrir el informe:** es un único HTML autocontenido, sin servidor ni conexión: abre [output/informe.html](output/informe.html) con cualquier navegador (por ejemplo `xdg-open output/informe.html`). Los datos están también en [licitaciones.xlsx](output/licitaciones.xlsx) y [licitaciones.json](output/licitaciones.json).
- **Verificación:** [output/verificacion.md](output/verificacion.md) (101 comprobaciones correctas, 9 avisos explicados y 0 errores; revisión independiente de 3 licitaciones con semilla 42: 0 contradicciones). Metodología: [output/metodologia.md](output/metodologia.md).

### Limitaciones conocidas
- **Invox (`PcPG/2026/829652`):** el XML no enlaza pliegos y su ficha (contratosdegalicia.gal) está vedada por su robots.txt, así que no tiene baremo, importe en pliegos ni regla de cierre; sus importes del XML son incoherentes (24.000 estimado y 29.040 «sin IVA»).
- **Fuentes:** solo las sindicaciones 643 y 1044 de PLACSP (sin contratos menores ni otros portales); no se ha contrastado con la búsqueda manual en PLACSP.
- **Criterio de fecha:** se usa el primer anuncio de licitación (DOC_CN). Las 201 licitaciones republicadas el 24/11 que ya se habían publicado antes no están en la lista principal; las 7 candidatas TIC < 70.000 € de ese grupo (3 TIC y 4 descartadas) se documentan en un anexo («Republicadas el 24/11»), una hoja del xlsx y `output/republicadas.csv`.
- **Temática:** clasificación revisada a mano sobre candidatas por CPV 72*/48* y palabras clave; los títulos de las no candidatas se revisaron una vez. El XML de los feeds no trae la descripción del objeto.
- **Pliegos:** sin OCR automático (fórmulas en imagen transcritas a mano y marcadas); el análisis lo hacen subagentes y se contrastó una muestra de 3, no todas; plazos de cierre calculados sin festivos locales.

## Entregables (`output/`)
| Archivo | Contenido |
|---|---|
| [informe.html](output/informe.html) | Página única y autocontenida (sin CDN): resumen con gráficos SVG, filtros (texto, categoría, rango de importe, abiertas/cerradas, licencia/frontera/incidencias), una tarjeta plegable por licitación (datos básicos, los 4 bloques, baremo en tabla con fórmula del precio y baja temeraria resaltadas, citas en gris, observaciones), anexo de descartadas y metodología. Modo claro/oscuro según el sistema y apto para imprimir (tarjetas desplegadas). |
| [licitaciones.xlsx](output/licitaciones.xlsx) | Hojas **Incluidas** (datos básicos, importes, duración, cierre, estado, etiquetas, enlace), **Baremos** (una fila por criterio, más fórmula del precio y baja temeraria), **Descartadas** (con motivo) y **Republicadas** (las del 24/11 con primer anuncio anterior). Cabeceras fijas, filtros y formato de moneda. |
| [licitaciones.json](output/licitaciones.json) | Todos los datos de las 13 incluidas con sus citas {documento, página}. |
| [metodologia.md](output/metodologia.md) | Fuentes, criterios, decisiones, incidencias y la sección «Robots.txt y acceso a fuentes». |
| [verificacion.md](output/verificacion.md) | Comprobaciones automáticas, revisión independiente y lista final de expedientes. |
| [candidatas.csv](output/candidatas.csv), [republicadas.csv](output/republicadas.csv) | Las 28 candidatas con su clasificación y motivo; las republicadas el 24/11 con motivo del nuevo anuncio, evidencia y fuente. |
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

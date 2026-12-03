# licitaciones-tic-placsp

Localiza las licitaciones españolas publicadas el 24/11/2026 sobre desarrollo web, software o IA con importe inferior a 70.000 €, a partir de los datos abiertos de PLACSP, y extrae de sus pliegos (PCAP/PPT) qué piden, cuánto pagan, el baremo y el cierre.

## Ejecución
```bash
python -m src.main --fase all   # o --fase 1..4
```
Las descargas se cachean en `data/` (no versionado), así que repetir la ejecución no vuelve a descargar.

## Output
En `output/`: `informe.html`, `licitaciones.xlsx`, `licitaciones.json`, `metodologia.md` y `candidatas.csv`.

## Documentación
- [CLAUDE.md](CLAUDE.md): reglas, criterios y estado del proyecto.
- [docs/fases/](docs/fases/): instrucciones de cada fase.
- [docs/especification.md](docs/especification.md): especificación original.

# Fase 2 – Pliegos (un subagente por licitación, en paralelo)

Reglas de referencia (no inventar, "no consta", citas, 1 petición/s, caché): ver `CLAUDE.md`.

Para cada licitación INCLUIDA o DUDOSA (`output/candidatas.csv`):

## Pasos
1. Descargar el PCAP y el PPT (y los anexos si el baremo o la fórmula del precio están en ellos), con caché en `data/raw/` y con limitador compartido de 1 petición/s por dominio (entre todos los subagentes).
2. Extraer el texto con pdfplumber o PyMuPDF; con OCR si el PDF es escaneado.
3. Devolver un JSON con estos bloques:
   1. `que_piden`: objeto y trabajos en 3-4 líneas.
   2. `cuanto_pagan`: importe sin IVA, importe con IVA, duración, prórrogas (número y duración) y forma de pago.
   3. `baremo`: lista de `{criterio, puntos, como_se_calcula}`, separando criterios automáticos y de juicio de valor. Copiar LITERALMENTE la fórmula del precio y el criterio de anormalidad/baja temeraria (umbral y método).
   4. `cierre`: fecha y hora exactas, y lugar o medio de presentación (p. ej. electrónica vía PLACSP o plataforma autonómica). Incluir si está abierta/cerrada a 03/12/2026 y si la fecha es anómala (< 29/11/2026 o > 3 meses).
4. Cada dato incluye su cita `{documento, página}` (o `{XML, ruta del campo}` si viene del XML).
5. Si el pliego contradice al XML, registrar ambos valores y marcarlo.
6. Si un pliego no se puede descargar o leer, indicarlo; no rellenar a partir de suposiciones.

## Clasificación
Con el objeto del PCAP/PPT, confirmar o corregir la clasificación de todas las incluidas y dudosas (INCLUIDA/DESCARTADA/DUDOSA y etiquetas). Registrar cada cambio con su motivo en `output/metodologia.md`.

## Ejecución
- Parte determinista: `src/extract_pliegos.py` (descarga con caché y extrae texto por página a `data/raw/pliegos/<id>/`; sin OCR disponible, se avisa si un PDF parece escaneado).
- Un subagente por licitación (instrucciones en `docs/fases/fase2_subagente_prompt.md`) escribe `output/fase2/<id>.json`.
- Primero 3 licitaciones de prueba; mostrar el JSON al usuario y esperar su visto bueno antes de procesar el resto.

## Al terminar
Actualizar "Estado del proyecto" en `CLAUDE.md` e informar de licitaciones con pliegos no disponibles o con discrepancias.

# Fase 1 – Localización (Python determinista)

Reglas y criterios de referencia: ver `CLAUDE.md`.

## Pasos
1. Comprobar que las descargas (ZIP nov/dic y feeds de 643 y 1044) responden y que hay entradas con fecha 24/11/2026. Si no, PARAR y avisar. Confirmar la URL del feed en vivo de 1044 (`sindicacion_1044/PlataformasAgregadasSinMenores.atom`).
2. Descargar y cachear (`src/download.py`) con limitador de 1 petición/s por dominio y User-Agent identificable. Si el ZIP de diciembre no existe, usar el ATOM en vivo siguiendo `rel="next"` hasta enlazar con el ZIP de noviembre; comprobar que no hay huecos.
3. Parsear CODICE (`src/parse_codice.py`). Agrupar por `ContractFolderID` + órgano de contratación, recorrer TODAS las versiones y quedarse con los datos de la más reciente.
4. **Fecha**: publicación = `IssueDate` del PRIMER `DOC_CN` encontrado en cualquier versión; debe ser 2026-11-24. No usar `<updated>`. Excluir `DOC_PIN`. Registrar `ContractFolderStatusCode`. Comprobar con datos reales que las correcciones/republicaciones no alteran esa fecha y explicarlo en el checkpoint.
5. **Importe**: `BudgetAmount/TaxExclusiveAmount` < 70.000; guardar también `EstimatedOverallContractAmount` y `TotalAmount`. Frontera → se incluye con etiqueta `frontera` y motivo. Lotes: un mismo lote debe cumplir a la vez importe y temática; si ninguno lo hace, se descarta (se indican los lotes que cumplen). Sin `TaxExclusiveAmount`: usar el del pliego; si tampoco consta → anexo de dudosas con motivo.
6. **Temática**: candidatas por CPV (`72*`, `48*`) o palabras clave amplias (ver CLAUDE.md). Registrar en `candidatas.csv` qué CPV/palabra clave activó cada candidata. Clasificar INCLUIDA/DESCARTADA con justificación de una línea según las reglas de CLAUDE.md (entran software/web/apps, implantación de plataformas y SaaS, IA/datos; fuera hardware, telecomunicaciones, CAU, ciberseguridad sin desarrollo, consultoría sin entregable de software). Etiquetas múltiples (web/software/IA, y `licencia` para licencias/suscripciones) + categoría principal (IA > web > software). Estados: INCLUIDA, DESCARTADA, DUDOSA (esta pasa a fase 2).
6b. **Revisión de exhaustividad**: revisar los títulos de las no candidatas que cumplen fecha e importe y añadir las TIC con CPV distinto de 72/48 (79*, 30*...).
7. Extraer del XML: expediente, órgano, título, enlace PLACSP (`<link>`), CPV, procedimiento, importes, duración, fecha y hora de fin de presentación (`TenderSubmissionDeadlinePeriod`: `EndDate`, `EndTime`), URLs de PCAP (`LegalDocumentReference`), PPT (`TechnicalDocumentReference`) y adicionales. Indicar abierta/cerrada a 03/12/2026 y marcar cierres anómalos (< 29/11/2026 o > 3 meses).
8. Guardar `output/candidatas.csv` con todas las candidatas y su clasificación.
9. Anotar decisiones en `output/metodologia.md` ("Decisiones de criterio").

## CHECKPOINT (obligatorio)
Mostrar al usuario: nº de candidatas, incluidas, descartadas, fronterizas, dudosas; verificación de la regla del primer `DOC_CN`; estado de huecos entre ZIP/feeds; incidencias.

**Esperar confirmación explícita antes de pasar a la fase 2.** Al terminar, actualizar "Estado del proyecto" en `CLAUDE.md`.

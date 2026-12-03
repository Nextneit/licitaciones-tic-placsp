# licitaciones-tic-placsp

## Objetivo
- Obtener TODAS las licitaciones publicadas en España el **24/11/2026** sobre desarrollo web, software o IA, con importe **< 70.000 €**.
- Por cada una: datos básicos (XML CODICE) + 4 bloques de los pliegos PCAP/PPT (que_piden, cuanto_pagan, baremo, cierre).
- Evaluación: el resultado se compara con la lista real de ese día → prioriza exhaustividad (no dejarse ninguna) y documenta los descartes.
- Cada decisión de criterio queda documentada en `output/metodologia.md`.
- Trabajo por fases: instrucciones detalladas en `docs/fases/`. Especificación original: `docs/especification.md`.

## Fuentes (solo datos abiertos PLACSP; NO scrapear el buscador)
- Base: `https://contrataciondelsectorpublico.gob.es/sindicacion/`
- 643 (perfiles del contratante), ZIP mensuales nov y dic 2026:
  - `sindicacion_643/licitacionesPerfilesContratanteCompleto3_202611.zip`
  - `sindicacion_643/licitacionesPerfilesContratanteCompleto3_202612.zip`
- 1044 (plataformas autonómicas agregadas), ZIP mensuales nov y dic 2026:
  - `sindicacion_1044/PlataformasAgregadasSinMenores_202611.zip`
  - `sindicacion_1044/PlataformasAgregadasSinMenores_202612.zip`
- Feeds en vivo (versiones más recientes):
  - `sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom`
  - `sindicacion_1044/PlataformasAgregadasSinMenores.atom` (patrón a confirmar en fase 1)
- Si el ZIP de diciembre aún no existe: usar el ATOM en vivo y seguir `rel="next"` hasta enlazar con el ZIP de noviembre. Comprobar que no quedan huecos (solape de fechas `<updated>` entre ZIP y feed).
- Dominio alternativo si el principal falla: misma ruta en `contrataciondelestado.es`.
- Antes de seguir: comprobar que las descargas responden y que hay entradas con fecha 24/11/2026. Si no las hay, **PARAR y avisar**; nunca devolver una lista vacía o incompleta.

## Lectura de ZIP/ATOM
- Empezar por el `.atom` principal del ZIP y seguir los `atom:link rel="next"` (máx. 500 entradas por fichero).
- Cada entrada es una actualización: agrupar por `ContractFolderID` + órgano de contratación y recorrer TODAS las versiones; los datos vigentes son los de la versión más reciente (incluidas las del feed en vivo).
- Parsear CODICE.

## Criterios (decisiones del usuario)
- **Fecha**: la fecha de publicación es la `IssueDate` del PRIMER `DOC_CN` (`ValidNoticeInfo`, `NoticeTypeCode`) encontrado en cualquier versión del expediente; correcciones/republicaciones no la cambian. Debe ser 2026-11-24. NO usar `<updated>`. Excluir previos (`DOC_PIN`). Registrar `ContractFolderStatusCode`. Verificar con datos reales y explicarlo en el checkpoint.
- **Importe**: principal = presupuesto base sin IVA (`BudgetAmount/TaxExclusiveAmount`) < 70.000. Guardar también valor estimado (`EstimatedOverallContractAmount`) y con IVA (`TotalAmount`).
  - "Frontera" (pasa con un criterio y no con otro): se INCLUYE en la lista final con etiqueta `frontera` y motivo.
  - Lotes (`ProcurementProjectLot`): UN MISMO lote debe cumplir a la vez importe y temática. Con lotes solo se evalúan los lotes (un lote sin importe propio hereda el del contrato como cota). Si ningún lote cumple ambos, la licitación se DESCARTA. Se indican los lotes que cumplen.
  - Si falta `TaxExclusiveAmount`: usar el importe del pliego. Si tampoco consta: al anexo de "dudosas" con motivo.
- **Temática**: candidata si CPV `72*` o `48*` (incl. `72413000`) O palabras clave amplias (se mantienen) en título/objeto: web, portal, sede electrónica, software, aplicación, app, plataforma, desarrollo, programación, inteligencia artificial, IA, chatbot, asistente virtual, machine learning, análisis de datos, digitalización. `candidatas.csv` indica qué CPV/palabra clave activó cada candidata.
  - ENTRAN: desarrollo y mantenimiento evolutivo/correctivo de software, webs y apps; implantación y configuración de plataformas o licencias de software (incl. SaaS); IA, datos y analítica.
  - FUERA (DESCARTADA con motivo): hardware, telecomunicaciones, soporte microinformático/CAU, ciberseguridad sin desarrollo, consultoría sin entregable de software.
  - Varias etiquetas por licitación (web/software/IA) + una categoría principal para la portada con prioridad IA > web > software.
  - Licencias/suscripciones de software: INCLUIDAS con etiqueta adicional `licencia`.
  - Clasificación en 3 estados: INCLUIDA, DESCARTADA, DUDOSA. Las DUDOSAS pasan a la fase 2, donde el objeto del PCAP/PPT confirma o corrige la clasificación de TODAS las incluidas y dudosas; todo cambio se registra con su motivo en `output/metodologia.md`.
  - Revisión de exhaustividad: se revisan los títulos de las no candidatas que cumplen fecha e importe para detectar TIC con CPV distinto de 72/48 (79*, 30*...).
- **Fecha de cierre**: marcar como anómala si es anterior a 29/11/2026 o posterior a 3 meses desde la publicación. Indicar si cada licitación está abierta o cerrada a fecha 03/12/2026.

## Reglas fijas
- No inventar ni inferir datos. Si falta algo: `"no consta"`.
- Cada dato lleva cita `{documento, página}`; si viene del XML, `{XML, ruta del campo}`.
- Si el pliego contradice al XML: registrar ambos valores y marcarlo.
- Si un pliego no se puede descargar o leer: indicarlo; no rellenar por suposición.
- User-Agent identificable (sin datos personales del usuario).
- Limitador compartido de **1 petición/s por dominio** (también con subagentes en paralelo) y caché en disco.
- Fuera de los feeds oficiales de PLACSP, comprobar SIEMPRE el robots.txt antes de cualquier petición (`src/download.py` lo hace); si lo prohíbe, no se accede y el dato queda "no consta".
- Cachear en disco todo lo descargado; no volver a descargar lo cacheado.

## Estructura y ejecución
- Código en `src/`: `download.py`, `parse_codice.py`, `filter.py`, `extract_pliegos.py`, `build_report.py`, `main.py`.
- Datos descargados: `data/raw/` (ZIP/PDF) y `data/cache/` — ambos fuera de git.
- Output en `output/`: `informe.html`, `licitaciones.xlsx`, `licitaciones.json`, `metodologia.md` (+ `candidatas.csv` de la fase 1).
- Ejecución: `python -m src.main --fase N` (1-4) o `--fase all`.
- Muestras aleatorias (verificación): semilla fija **42**.

## Estado del proyecto: COMPLETADO
(Actualizar al terminar cada fase.)
- [x] Fase 1 – Localización (`docs/fases/fase1_localizacion.md`): `output/candidatas.csv` listo (revisado con el usuario; reglas de lotes y exhaustividad aplicadas).
  - Republicadas: los 201 expedientes con primer anuncio anterior y un DOC_CN del 24/11 quedan fuera de la lista principal; 9 candidatas TIC < 70.000 € (3 TIC, 4 descartadas, 2 falsos positivos) se documentan en `output/republicadas.csv` (`src/republicadas.py`, veredictos en `src/republicadas_manual.json`) y en el anexo del informe; ninguna es nueva licitación, por eso no pasan por la fase 2.
  - Resultado: 55.742 expedientes → 570 publicados el 24/11 → 294 cumplen importe → 28 candidatas (13 INCLUIDAS, 3 DUDOSAS, 12 DESCARTADAS; ver `output/candidatas.csv` y `output/fase1_resumen.json`).
  - Datos: el XML de los feeds NO trae descripción del objeto (solo título y títulos de lote), así que las palabras clave se buscan ahí.
  - Clasificación: reglas + revisión manual en `src/clasificacion_manual.json` (campo `confianza`).
  - Regla de fecha ampliada: primer DOC_CN en cualquier medio; si difiere del de Perfil del contratante se incluye como `frontera_fecha`.
- [x] Fase 2 – Pliegos (`docs/fases/fase2_pliegos.md`): 16 licitaciones analizadas en `output/fase2/` (resumen en `output/fase2_resumen.md`). Estado final: 13 INCLUIDAS, 0 DUDOSAS, 15 DESCARTADAS.
  - Código: `src/extract_pliegos.py` (descarga/extracción pdf, docx, xlsx, doc, html; sin OCR: tesseract no instalable sin sudo), `src/calendario.py` (festivos y plazos), `python -m src.main --fase 2` (preparación + cálculo de `cierre.coherente`). El análisis lo hacen subagentes (prompt en `docs/fases/fase2_subagente_prompt.md`).
  - Campos de cada JSON: 4 bloques + `clasificacion`, `cierre` (`fecha_hora` del XML, `regla_pliego`, `coherente`), `discrepancias_xml_pliego`, `observaciones`.
  - Fórmulas en imagen transcritas a mano (PNG, `render_page_png`) con `"fuente": "transcrito de imagen, p. X"`; duraciones distintas PCAP/PPT en `cuanto_pagan.duraciones_pcap_ppt`.
  - Limitaciones: `PcPG/2026/829652` sin pliegos (robots.txt de contratosdegalicia.gal lo prohíbe; importes XML incoherentes 24.000/29.040). Sin OCR automático.
- [x] Fase 3 – Entregables (`docs/fases/fase3_entregables.md`): `python -m src.main --fase 3` genera `output/informe.html`, `licitaciones.xlsx` y `licitaciones.json` con `src/build_report.py` (sin datos a mano). Capturas y comprobaciones de maqueta con `python -m src.capturas` (Playwright) en `docs/img/`. **Pendiente de revisión del usuario.**
- [x] Fase 4 – Verificación (`docs/fases/fase4_verificacion.md`): `python -m src.main --fase 4` (o `python -m src.verificar`) escribe `output/verificacion.md` y `output/verificacion_auto.json`. 101 comprobaciones correctas, 9 avisos explicados, 0 errores. Revisión independiente (semilla 42: CONMIX-0310/2026, 2026/CO_SSUM/0046, 2026-065) con subagente nuevo: 33 campos, 0 contradicciones, 5 omisiones/abreviaturas corregidas. Resultado final: **13 licitaciones**, 379.041,81 € sin IVA (12 de 13; Invox sin importe en pliegos).

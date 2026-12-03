## Objetivo
Obtener TODAS las licitaciones publicadas en España el 24/11/2026
relacionadas con desarrollo web, software o inteligencia artificial,
con importe inferior a 70.000 €. Para cada una, extraer sus datos básicos
y 4 bloques de información sacados de los pliegos (PCAP/PPT).
El resultado se comparará con la lista real de ese día, así que:
- Prioriza la exhaustividad (no dejarse ninguna) y documenta los descartes.
- No inventes ni infieras ningún dato. Si algo no consta, escribe "no consta".
- Cada decisión de criterio debe quedar documentada en la metodología.

## Fuentes (solo datos abiertos oficiales de PLACSP, sin scrapear el buscador)
1. Perfiles del contratante alojados en PLACSP:
   https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_202611.zip
2. Plataformas autonómicas agregadas:
   https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_1044/PlataformasAgregadasSinMenores_202611.zip
3. Feeds en vivo, para obtener las versiones más recientes (modificaciones
   de diciembre):
   https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom
   y el .atom equivalente de sindicacion_1044.
Si el dominio contrataciondelsectorpublico.gob.es falla, prueba la misma
ruta en contrataciondelestado.es. Antes de seguir, comprueba que las
descargas responden y que hay entradas con fecha 24/11/2026. Si no las
hay, PARA y avísame; no devuelvas una lista vacía o incompleta.

Lectura de los ZIP: empieza por el fichero .atom principal y sigue los
enlaces atom:link rel="next" (como máximo 500 entradas por fichero).
Cachea en disco todo lo descargado. Usa un User-Agent identificable y
haz como máximo 1 petición por segundo a PLACSP.

## Fase 1 – Localización (Python determinista)
- Parsea CODICE. Cada entrada de los ZIP es una actualización, así que
  una misma licitación puede aparecer varias veces: deduplica por
  ContractFolderID + órgano de contratación y quédate con la versión más
  reciente (incluidas las del feed en vivo).
- FECHA: la licitación debe tener un anuncio de licitación (ValidNoticeInfo,
  NoticeTypeCode = DOC_CN) con fecha de publicación (IssueDate) igual a
  2026-11-24. NO uses el campo <updated>. Excluye los anuncios previos
  (DOC_PIN) y las licitaciones cuyo único anuncio de ese día sea de
  adjudicación o formalización. Registra el estado (ContractFolderStatusCode).
- IMPORTE: el criterio principal es el presupuesto base sin IVA
  (BudgetAmount/TaxExclusiveAmount) < 70.000. Guarda también el valor
  estimado (EstimatedOverallContractAmount) y el importe con IVA
  (TotalAmount). Marca como "frontera" las licitaciones que pasan el filtro
  con un criterio y no con otro. Si hay lotes (ProcurementProjectLot),
  evalúa cada lote e indica cuáles cumplen.
- TEMÁTICA: candidatas por CPV (72*, 48*, incluido 72413000 de diseño web)
  O por palabras clave en el título o el objeto: web, portal, sede
  electrónica, software, aplicación, app, plataforma, desarrollo,
  programación, inteligencia artificial, IA, chatbot, asistente virtual,
  machine learning, análisis de datos, digitalización.
  Después, clasifica cada candidata como INCLUIDA o DESCARTADA con una
  justificación de una línea. Por ejemplo, se descarta el mantenimiento de
  hardware o el suministro de equipos sin componente de software.
- Extrae del XML: expediente, órgano de contratación, título, enlace
  directo a PLACSP (el <link> de la entrada), CPV, tipo de procedimiento,
  importes, duración, fecha y hora de fin de presentación
  (TenderSubmissionDeadlinePeriod: EndDate y EndTime) y las URLs del PCAP
  (LegalDocumentReference), del PPT (TechnicalDocumentReference) y de los
  documentos adicionales.
- Guarda candidatas.csv con todas las candidatas y su clasificación.
- CHECKPOINT: enséñame un resumen (candidatas, incluidas, descartadas,
  casos frontera) y espera mi confirmación antes de pasar a la fase 2.

## Fase 2 – Pliegos (un subagente por licitación, en paralelo)
Para cada licitación INCLUIDA:
- Descarga el PCAP y el PPT (y los anexos si el baremo o la fórmula del
  precio están en ellos). Extrae el texto con pdfplumber o PyMuPDF, y con
  OCR si el PDF es escaneado.
- Devuelve un JSON con estos bloques:
  1. que_piden: objeto y trabajos en 3-4 líneas.
  2. cuanto_pagan: importe sin IVA, importe con IVA, duración, prórrogas
     (número y duración) y forma de pago.
  3. baremo: lista de {criterio, puntos, como_se_calcula}, separando los
     criterios automáticos de los de juicio de valor. Copia LITERALMENTE la
     fórmula del precio y el criterio de anormalidad/baja temeraria
     (umbral y método).
  4. cierre: fecha y hora exactas, y lugar o medio de presentación
     (p. ej. electrónica a través de PLACSP o la plataforma autonómica).
- Cada dato debe incluir su cita {documento, página}. Si el pliego
  contradice al XML, registra ambos valores y márcalo.
- Si un pliego no se puede descargar o leer, indícalo; no rellenes datos
  a partir de suposiciones.

## Fase 3 – Entregables (carpeta /output)
- informe.html: una página autocontenida y con buen diseño:
  · Portada: fecha, número total de licitaciones, importe agregado y
    reparto por tipo (web / software / IA) y por órgano.
  · Una tarjeta por licitación: datos básicos con enlace, los 4 bloques,
    el baremo como tabla `criterio | puntos | cómo se calcula`, las citas
    de página y avisos si hay discrepancias.
  · Filtros o buscador por texto, importe y tipo.
  · Anexo con las descartadas y los casos frontera, con su motivo.
  · Metodología resumida.
- licitaciones.xlsx: una fila por licitación con los datos básicos,
  importes, fecha de cierre y enlace.
- licitaciones.json: todos los datos, con sus citas.
- metodologia.md: fuentes y URLs usadas, criterios de fecha, importe y
  temática, decisiones tomadas, incidencias y limitaciones.

## Fase 4 – Verificación
- Comprueba que cada licitación tiene todos los campos (o "no consta").
- Comprueba que el importe con IVA cuadra con el importe sin IVA (21 %, o
  el tipo que indique el pliego) y que las fechas de cierre son
  posteriores al 24/11/2026.
- Elige 3 licitaciones al azar, contrasta sus datos con el pliego original
  e informa del resultado.
- Dame el número final de licitaciones para que lo compare con una
  búsqueda manual en el buscador de PLACSP (fecha de publicación 24/11/2026).

## Estructura del código
/src: download.py, parse_codice.py, filter.py, extract_pliegos.py,
build_report.py. Hazlo reproducible con un único comando
(python -m src.main) y añade un README breve.
# Metodología

## Decisiones de criterio
1. **Cobertura temporal de fuentes**: ZIP de noviembre y diciembre de 2026 para 643 y 1044; si falta el de diciembre, feed ATOM en vivo siguiendo `rel="next"` hasta enlazar con noviembre, comprobando que no hay huecos.
2. **Feed en vivo de 1044**: patrón `sindicacion_1044/PlataformasAgregadasSinMenores.atom`, confirmado en fase 1.
3. **Fecha de publicación**: `IssueDate` del primer `DOC_CN` en cualquiera de las versiones del expediente; correcciones o republicaciones no la cambian. No se usa `<updated>`.
4. **Regla redundante eliminada**: no se aplica una exclusión adicional de "solo adjudicación/formalización"; ya la cubre el requisito de `DOC_CN`.
5. **Casos frontera**: se incluyen en la lista final con etiqueta `frontera` y motivo.
6. **Lotes e importe ausente**: se incluye la licitación si algún lote cumple (indicando cuáles). Sin `TaxExclusiveAmount` se usa el importe del pliego; si tampoco consta, va al anexo de dudosas con motivo.
7. **Palabras clave amplias**: se mantienen; `candidatas.csv` registra el CPV/palabra clave que activó cada candidata.
8. **Alcance temático**: entran desarrollo y mantenimiento evolutivo/correctivo de software, webs y apps; implantación/configuración de plataformas o licencias (incl. SaaS); IA, datos y analítica. Se descartan, con motivo, hardware, telecomunicaciones, soporte microinformático/CAU, ciberseguridad sin desarrollo y consultoría sin entregable de software. Varias etiquetas por licitación y categoría principal con prioridad IA > web > software.
9. **Peticiones**: limitador compartido de 1 petición/s por dominio, con caché en disco.
10. **Citas**: `{documento, página}`; para datos del XML, `{XML, ruta del campo}`.
11. **Fecha de cierre**: anómala si < 29/11/2026 o > 3 meses; se indica abierta/cerrada a 03/12/2026.
12. **Muestreo de verificación**: semilla fija 42.
13. **Ejecución**: `python -m src.main --fase N` o `--fase all`.

## Fase 1: implementación y hallazgos
- **Fuentes leídas** (descarga del 03/12/2026): ZIP 202611 y 202612 de 643 y 1044 y feeds en vivo. Todos responden en el dominio principal (no hizo falta `contrataciondelestado.es`). Cadena `rel="next"` completa en los 4 ZIP (sin ficheros huérfanos) y los feeds en vivo enlazan con ficheros presentes en los ZIP: sin huecos.
- **Total leído**: 88.767 versiones → 55.742 expedientes (clave `ContractFolderID` + identificador del órgano).
- **Fecha**: 45.586 expedientes tienen DOC_CN; 771 tienen una fecha 24/11 en algún DOC_CN, pero solo 568 la tienen como PRIMERA fecha; 203 se excluyen por haberse publicado antes (republicaciones, correcciones, o publicación posterior en BOE/DOUE). 2.087 expedientes cambian sus fechas de DOC_CN entre versiones, lo que confirma que no vale mirar solo la última versión.
- **Medios**: si el primer DOC_CN en cualquier medio (p. ej. DOUE) y el primero en Perfil del contratante difieren y uno de ellos es 24/11, se incluye con aviso `frontera_fecha` (4 casos).
- **Entradas con primera versión el 24/11 sin DOC_CN** (410): son casi todas adjudicaciones/formalizaciones (contratos basados) y quedan fuera, conforme al criterio.
- **Objeto**: los feeds no incluyen descripción del objeto; las palabras clave se buscan en título y títulos de lote.
- **Palabra clave "IA"**: solo en mayúsculas y como palabra completa, para no casar con sílabas.
- **Importe**: `frontera` = pasa con alguno de {base sin IVA, valor estimado, con IVA} pero no con todos. Un contrato que solo cumple por algún lote se marca con aviso. No hubo expedientes sin ningún importe.
- **Clasificación**: reglas por defecto (CPV TIC → incluida; solo palabra clave → descartada) sobrescritas por revisión manual de las 27 candidatas (`src/clasificacion_manual.json`). Se incluyen las licencias/suscripciones de software (criterio "licencias de software"), con `confianza` media.
- **Limitación**: las fuentes (643 y 1044 sin menores) no incluyen todo PLACSP; no se han consultado otros feeds (p. ej. contratos menores).

## Cambios de criterio tras el checkpoint de la fase 1
- **Lotes**: un mismo lote debe cumplir a la vez importe y temática. Con lotes solo se evalúan los lotes; un lote sin importe propio hereda el del contrato como cota superior; un lote sin CPV ni palabra clave propios hereda los del contrato. Si ningún lote cumple ambos, la licitación se descarta. Efecto: `P4103400J-2026/000463-PCA` queda DESCARTADA (cumple importe solo el lote 3, que no es TIC; el lote 5, de plataforma, supera 70.000 €).
- **Licencias**: INCLUIDAS con etiqueta `licencia` (Autodesk, ChemDraw, DocuWare, CA-PLEX, Invox, BIMcollab, Red Hat y el lote 4 de `LIC_000014/2026`). `LIC_000014/2026` entra solo por el lote 4 (1.500 € sin IVA).
- **Estado DUDOSA** (pasa a fase 2): `PR-2027-50`, `006_26001719` y `2026-02` (Mobility Lab Vitoria-Gasteiz, añadida en la revisión de exhaustividad).
- **Etiquetas por palabra clave poco fiables**: el tipo `web` de `PR-2027-50` (palabra "portal") y de `006_26001719` procede de palabras clave del título; se revisan con el pliego en la fase 2.

## Revisión de exhaustividad (títulos de las 267 no candidatas que cumplen fecha e importe)
- **Añadida como DUDOSA**: `2026-02` (servicio integral de comunicación y gestión del entorno digital, CPV 79340000).
- **Revisadas y NO añadidas** (con motivo):
  - Hardware / equipamiento informático (CPV 30*, 32*): material informático y electrónico (`55`), equipos informáticos por acuerdo marco, portátiles, conmutadores de red, cableado estructurado, impresoras de tiquets, cabina de almacenamiento, soporte de servidores HP, reparación de equipos, logística de material informático.
  - Telecomunicaciones: telefonía fija/móvil e Internet de El Viso, transporte punto a punto sobre infraestructura de telecomunicaciones, streaming de plenos.
  - Auditoría/consultoría sin entregable de software: auditoría ISO 9001 y ENS, asistencia técnica SIRBEC (CPV 73200000/79311000), soporte técnico de calidad.
  - Videovigilancia, alarmas y control de accesos físico.
- El resto de títulos (obras, suministros, servicios de limpieza, transporte, sanitarios, etc.) no guardan relación con TIC.

## Fase 2: cambios de clasificación y criterios
- **Estado tras fase 2 de prueba**: 13 INCLUIDAS, 2 DUDOSAS (`006_26001719`, `2026-02`) y 13 DESCARTADAS (28 candidatas).
- **`PR-2027-50`: DUDOSA → DESCARTADA.** Motivo: el PCAP/PPT describen anonimización manual de documentos con pago por unidad (2,12 €); no hay desarrollo de software, web, plataforma ni IA y la herramienta corporativa ya existe (PPT p. 2).
- **Etiqueta `licencia` añadida** a `2026-065` (SaaS A3Innuva) y `2026000129/SERV/HAC` (mantenimiento de licencias VIDsigner y Evalos 8). La categoría principal sigue la regla IA > web > software (los subagentes proponían `licencia` como principal; no es una categoría de reparto).
- **Lectores de adjuntos**: añadidos `.xlsx` (openpyxl) y `.doc` (lector propio con olefile; no hay soffice ni antiword). No hay tesseract ni permisos para instalarlo (sudo pide contraseña): un PDF sin capa de texto se marca "escaneado, no leído".
- **Cierre**: `fecha_hora` se toma del XML; `regla_pliego` es el texto literal del pliego; `coherente` lo calcula el código aplicando la regla desde la fecha de publicación (24/11/2026), con día siguiente como inicio, sábados, domingos y festivos inhábiles en los plazos de días hábiles, y prórroga al siguiente día hábil si el último día es inhábil (Ley 39/2015, art. 30). Festivos: nacionales (8/12, 25/12, 1/1, 6/1) y autonómicos según la CCAA del código NUTS del contrato (traslado del 6/12 al lunes 7/12 en Andalucía, Aragón, Asturias, Cantabria, Castilla y León, Extremadura, Madrid, Murcia, La Rioja y Melilla; 3/12 en Navarra). No se contemplan festivos locales. Fuente: resolución de la Dirección General de Trabajo (BOE 28/10/2025) y su traslado del Día de la Constitución.
- **Baja temeraria**: si el pliego solo remite al reglamento se guarda el texto literal y la nota "remite al art. 85 RGLCAP".
- **Observaciones**: incidencias y avisos van en el campo `observaciones`, separado de los 4 bloques.
- **`PcPG/2026/829652` (Invox, Galicia)**: el XML no incluye URL de pliegos (están en la plataforma autonómica). No se han descargado; sus datos de pliego quedan como "no consta".

## Fase 2: resultado de los 16 pliegos analizados (13 incluidas + 2 dudosas + 1 de prueba descartada)
Resumen por licitación en `output/fase2_resumen.md`; JSON completos en `output/fase2/`.

### Cambios de clasificación tras leer el PCAP/PPT
| Expediente | Antes | Después | Motivo |
|---|---|---|---|
| `PR-2027-50` | DUDOSA | DESCARTADA | Anonimización manual de documentos con pago por unidad; sin software, web, plataforma ni IA (PPT p. 2) |
| `2026-02` | DUDOSA | DESCARTADA | Servicio integral de comunicación; la gestión web es 1 de 9 áreas, a cargo de perfil de marketing, y el CRM es solo consultoría funcional. Queda una parte accesoria de mantenimiento web no cuantificada |
| `006_26001719` | DUDOSA | DESCARTADA | Oficina técnica de coordinación de proyectos web; el PPT (p. 5) excluye "la realització directa de desenvolupaments" |
| `CONMIX-0310/2026` | INCLUIDA (IA, software, web) | INCLUIDA (IA, software) | Se retira `web`: es un producto de IA integrado en un portal existente; "web" solo aparece como adjetivo y en los CPV. Decisión marginal, revertible |
| `2026-065`, `2026000129/SERV/HAC`, `8004330008-2026-0011604`, `300/2026/00590` | software | software + licencia | Suscripciones/licencias o mantenimiento de licencias |

Sin cambios de decisión en el resto de incluidas. Estado final: 13 INCLUIDAS, 0 DUDOSAS, 15 DESCARTADAS.

### Incidencias y limitaciones de la fase 2
- `PcPG/2026/829652` (Invox, Galicia): el XML no incluye URL de pliegos. La ficha está en contratosdegalicia.gal, cuyo robots.txt (user-agent `*`) tiene `disallow: /` y solo permite `/portada.jsp`, `/inicio.jsp`, `/preguntas.jsp`, `/subscricion` e `/instrucciones.jsp`; `/licitacion?N=…` no está permitida, así que los pliegos no se descargan y baremo, fórmula, forma de pago, prórrogas y duración constan como "no consta". Importes del XML incoherentes: valor estimado 24.000 € y "sin IVA" 29.040 € (= 24.000 × 1,21; sugiere un importe con IVA mal etiquetado, pero no se infiere). Ambos se guardan en `cuanto_pagan.importes_xml`; cumple el límite con cualquiera de los dos.
- Fórmulas del precio en imagen: `914787/26` (p. 8, y tablas 5.3/5.4 en p. 6), `300/2026/00590` (p. 41) y `006_26001719` (p. 21) se transcribieron renderizando las páginas a PNG y leyéndolas visualmente (sin OCR automático); en los JSON llevan `"fuente": "transcrito de imagen, p. X"`.
- Adjunto `LIC_000014_2026.xml` leído con BeautifulSoup: es una plantilla DEUC/ESPD (cuestionario de exclusión), no el anuncio; no contiene plazos, importes ni baremo.
- `8004330008-2026-0011604`: el cierre del XML (02/12/2026) es anterior a la fecha de referencia 03/12/2026 (cerrada).
- `2026-02`: el Cuadro de Características al que remite el PCAP no está en el texto, por lo que baremo, anormalidad y plazo constan como "no consta".
- Coherencia del cierre: 6 licitaciones con regla calculable y coherentes con el XML (`2026-065`, `2026000129/SERV/HAC`, `2026CONTRA000112`, `310/26`, `CONMIX-0310/2026`, `2611MS04` con fecha expresa); ninguna incoherente. En las demás el pliego remite al anuncio o a una base distinta, por lo que no se puede comprobar (`n/d`).

### Cierre de la fase 2 (revisión posterior)
- **Duraciones distintas entre PCAP y PPT** (campo `cuanto_pagan.duraciones_pcap_ppt`, con cita de cada documento): `2026CONTRA000112` (PCAP p. 5: 36 meses desde la formalización; PPT p. 4: 1/2/2027-31/1/2030), `2026000129/SERV/HAC` (misma duración de 3 años; el PPT p. 6 fija inicios el 1 y 15/11/2026, anteriores a la publicación) y `310/26` (PPT p. 1: 1/1/2027-31/12/2029; Cuadro de características p. 5: 36 meses desde la aceptación de la adjudicación). Se comprobó con una búsqueda de duraciones en los PPT de las otras incluidas: no hay más contradicciones entre PCAP y PPT; en `26/ANT/59252` el PPT habla de la licencia vigente (11/11/25-10/11/26), no del contrato nuevo.
- **Robots.txt**: ver la sección "Robots.txt y acceso a fuentes".

## Robots.txt y acceso a fuentes
- **PLACSP.** Su `robots.txt` tiene `Disallow: /` para todos los agentes. Los ZIP y feeds de sindicación son un servicio oficial de datos abiertos del Ministerio de Hacienda, documentado para descarga automatizada, y por eso se utilizan como vía autorizada (reutilización de información del sector público amparada por la Ley 37/2007). No se ha consultado ni rastreado el buscador web.
- **Pliegos.** Se descargaron solo desde las URLs que enlaza ese feed oficial: documentos públicos por la LCSP, únicamente los de las licitaciones analizadas (15 con documentos enlazados; Invox no enlaza ninguno), a 1 petición/s por dominio y con User-Agent identificable.
- **contratosdegalicia.gal.** La ficha de la licitación de Invox (`PcPG/2026/829652`) no forma parte de ningún servicio de datos abiertos y su `robots.txt` (`user-agent: *`, `disallow: /`, con solo `/portada.jsp`, `/inicio.jsp`, `/preguntas.jsp`, `/subscricion` e `/instrucciones.jsp` permitidas) la prohíbe, así que no se usó. Por eso Invox queda sin pliegos.
- **Incidencia.** Se hizo una única petición a esa ficha antes de comprobar el `robots.txt`. No se utilizó su contenido en ningún dato. El proceso se corrigió: `src/download.py` comprueba ahora siempre el `robots.txt` del host antes de cualquier petición a un dominio distinto de los feeds oficiales (y no accede si no puede leerlo).

## Comprobaciones previas a la entrega (fase 3)
- **Web = 0 (exhaustividad sobre las 570 publicadas el 24/11):** buscados los CPV 72413000, 72212224, 72415000 y 72420000 y los términos web, portal, sede electrónica, página, WordPress, Drupal, accesibilidad web, app, internet y sitio web en títulos de contrato y de lote. Solo 8 coincidencias: 5 ya son candidatas (S-04790-2026, 8004330008-2026-0011604, CONMIX-0310/2026, PR-2027-50, 006_26001719); 3 no lo son: `14470-327/2026` (telefonía e Internet: telecomunicaciones), `445/2024-2` (obra civil en polígonos industriales) y `Serv.-2026/006` (CPV 72413000, 215.356,85 € sin IVA: no cumple el importe). Web = 0 es, por tanto, el resultado real con la regla aplicada.
- **Fuera por la regla del primer DOC_CN:** entre los 201 expedientes con un DOC_CN fechado el 24/11 pero publicados antes, hay TIC por debajo de 70.000 € que no están en la lista (p. ej. `10/2026` Autodesk 66.115,70 €, `1952` mantenimiento y desarrollos evolutivos 25.200 €, `50/2026-8044F` licencia de software 5.418,90 €). Quedan fuera por el criterio de fecha acordado (primera publicación anterior); si el buscador de PLACSP lista por la fecha de la última publicación podrían aparecer en la comparación manual.
- **Etiqueta `licencia`:** se aplica cuando el objeto principal es el suministro, renovación o suscripción de licencias de software (incl. SaaS). Quedan 10 de 13: `LIC_000014/2026` (lote 4), `2026-065`, `2026CONTRA000112`, `26/ANT/59252`, `310/26`, `2026/CO_SSUM/0046`, `PcPG/2026/829652`, `8004330008-2026-0011604`, `914787/26` y `2611MS04`. Se retira de `2026000129/SERV/HAC` (servicio de mantenimiento) y `300/2026/00590` (plataforma SaaS con licencias de contenidos/ebooks). `CONMIX-0310/2026` no la lleva.
- **Frontera:** solo es frontera de importe `2026-065` (60.450 € sin IVA y 73.144,50 € con IVA). `300/2026/00590` era un caso límite de clasificación (SaaS de una plataforma existente), no de importe; se pasa o no el umbral con los tres criterios (28.820,96 sin IVA, 57.641,92 de valor estimado, 34.873,36 con IVA).

## Verificación final (fase 4)
Resultados completos en [verificacion.md](verificacion.md). Resumen: comprobaciones automáticas sobre las 13 incluidas (campos, IVA, cierre y estado, suma del baremo, coherencia JSON/xlsx/HTML) sin errores; revisión independiente de 3 licitaciones (semilla 42) con 0 contradicciones y 5 omisiones/abreviaturas del JSON original corregidas con texto literal del pliego (`2026/CO_SSUM/0046` y `2026-065`).

## Criterio de fecha del primer anuncio y republicadas el 24/11
- **Criterio.** La fecha de publicación de una licitación es la del **primer** anuncio de licitación (DOC_CN) de cualquiera de sus versiones y medios; los anuncios posteriores (correcciones, ampliaciones de plazo, republicaciones, publicaciones en otros medios como BOE o DOUE) no cambian esa fecha. Así, un expediente publicado el 2 de noviembre y vuelto a anunciar el 24/11 no es una licitación «publicada el 24/11». 771 expedientes tienen algún DOC_CN fechado el 24/11; 570 cumplen el criterio (incluidos 4 con fecha distinta según el medio, con aviso `frontera_fecha`) y 201 no.
- **Por qué un anexo separado.** Esos 201 quedan fuera de la lista principal (que se mantiene en 13), pero una búsqueda manual en PLACSP por fecha de publicación podría listarlos si usa la fecha del último anuncio. Para que la comparación sea posible se documentan aparte las que serían relevantes: las candidatas TIC (CPV 72*/48* o palabras clave) con importe < 70.000 € dentro de ese grupo. Van al anexo «Republicadas el 24/11» del informe, a la hoja «Republicadas» del xlsx, a `licitaciones.json` (`republicadas_24_11`) y a `output/republicadas.csv`.
- **Resultado.** 9 candidatas por el embudo de temática e importe: **3 son TIC** (`10/2026` licencias Autodesk, con valor estimado 132.231,40 € que la hace frontera de importe; `1952` mantenimiento y desarrollos evolutivos de Dynamics 365 Business Central; `50/2026-8044F` licencia de software de copias de seguridad), 4 se descartan con motivo (`33/2026` soporte de hardware de seguridad, `1223/2026` asistencia técnica informática genérica, `CP00155/2026` servicio de publicación de ofertas de empleo, `80/26` programa juvenil gamificado) y 2 son falsos positivos de palabra clave (`2026-060521`, `26/085`) que no se listan en el anexo.
- **Motivo del nuevo anuncio.** El XML no declara el motivo. Se aporta la evidencia comparando la versión anterior y la que incorpora el anuncio del 24/11 (hash de documentos, importes, plazo, estado y tipos de aviso). Resultado: en ninguno hay avisos de anulación, desistimiento o desierta (no es nueva licitación); en ninguno cambian los documentos ni los importes (no es corrección de pliegos); solo `CP00155/2026` amplía el plazo (de 26/11 a 03/12, con publicación en el DOUE el 24/11). Para los otros 6 el motivo figura como «sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo». Fuente de cada caso: entrada ATOM (id, fecha de actualización y fichero) citada en el anexo.
- **Fase 2.** Como ninguna es una nueva licitación tras desierta o anulada, ninguna pasa por la fase 2; van al anexo con sus datos básicos y el motivo.

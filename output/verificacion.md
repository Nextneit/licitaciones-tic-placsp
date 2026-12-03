# Verificación final (fase 4)

Generada con `python -m src.verificar` · 13 licitaciones incluidas · 15 descartadas.

**Resultado global de las comprobaciones automáticas:** 101 correctas, 9 avisos, 0 errores.

## 1. Comprobaciones pendientes

### 1a. Web = 0: exhaustividad sobre las 570 publicadas el 24/11
Resuelta. Buscados los CPV 72413000, 72212224, 72415000 y 72420000 y los términos web, portal, sede electrónica, página, WordPress, Drupal, accesibilidad web, app, internet y sitio web en títulos de contrato y de lote: **8 coincidencias**. 5 ya son candidatas (S-04790-2026, 8004330008-2026-0011604, CONMIX-0310/2026, PR-2027-50, 006_26001719). Las otras 3 quedan fuera: `14470-327/2026` (telefonía e Internet: temática), `445/2024-2` (obra civil: temática) y `Serv.-2026/006` (CPV 72413000, 215.356,85 € sin IVA: importe). Ninguna debe entrar; Web = 0 es el resultado real. Aviso aparte: 201 expedientes con un DOC_CN del 24/11 quedan fuera por haberse publicado antes (regla del primer DOC_CN); entre ellos hay **3 TIC < 70.000 €** (`10/2026`, `1952`, `50/2026-8044F`). Se revisaron todos (ver sección 1e) y se documentan en el anexo «Republicadas el 24/11».

### 1e. Republicadas el 24/11 (TIC < 70.000 € entre los 201 excluidos)
Resueltas con `src/republicadas.py` (`output/republicadas.csv`). Del grupo de 201, **7 candidatas TIC** por CPV o palabra clave con importe < 70.000 €; **3 son TIC** según las reglas de temática. Ninguna es una nueva licitación tras anulación o desistimiento (no hay avisos ANUL_CN/DESISTIMIENTO/DOC_DESC), ninguna cambia de documentos (mismo hash) ni de importes; solo una (`CP00155/2026`) amplía el plazo, y no es TIC. Por eso ninguna pasa por la fase 2 y todas van a un anexo con sus datos básicos y el motivo.

| Expediente | Primer anuncio | Clasificación | Motivo del nuevo anuncio | Cierre | A 03/12 |
|---|---|---|---|---|---|
| 10/2026 | 2026-11-02 | TIC | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-11-17 | cerrada |
| 1952 | 2026-11-02 | TIC | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-11-16 | cerrada |
| 50/2026-8044F | 2026-11-10 | TIC | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-11-24 | cerrada |
| 1223/2026 | 2026-11-20 | DESCARTADA | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-12-07 | abierta |
| 33/2026 | 2026-11-11 | DESCARTADA | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-11-26 | cerrada |
| 80/26 | 2026-10-16 | DESCARTADA | Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo | 2026-11-02 | cerrada |
| CP00155/2026 | 2026-10-27 | DESCARTADA | Ampliación de plazo (cierre 2026-11-26 → 2026-12-03) con publicación en DOUE el 24/11 | 2026-12-03 | abierta |

### 1b. Etiqueta licencia
Resuelta: `build_report.py` no la calcula, la toma de `candidatas.csv`. La llevan **10 de 13** (2026-065, 8004330008-2026-0011604, 2026/CO_SSUM/0046, 2026CONTRA000112, 914787/26, 310/26, 2611MS04, 26/ANT/59252, LIC_000014/2026, PcPG/2026/829652): objeto principal = suministro, renovación o suscripción de licencias de software (incl. SaaS). Se retiró de `2026000129/SERV/HAC` (servicio de mantenimiento) y `300/2026/00590` (plataforma con licencias de contenidos/ebooks).

### 1c. Frontera
Resuelta: solo `2026-065` es frontera de importe (60.450 € sin IVA; 73.144,50 € con IVA). `300/2026/00590` pasa con los tres criterios; era un caso límite de clasificación, no de importe.

### 1d. Portada
Resuelta: los dos importes totales llevan la nota «suma de 12 de 13; Invox sin importe en pliegos».

## 2. Comprobaciones automáticas sobre las 13 incluidas

| Comprobación | Correctas | Avisos | Errores |
|---|---|---|---|
| Campos completos (o «no consta» con motivo) | 13 | 0 | 0 |
| IVA: con IVA cuadra con sin IVA | 12 | 1 | 0 |
| Fecha de cierre = XML | 13 | 0 | 0 |
| Estado abierta/cerrada a 03/12/2026 | 13 | 0 | 0 |
| Cierre no anómalo (≥ 29/11 y ≤ 3 meses) | 13 | 0 | 0 |
| Cierre coincide con la regla del pliego | 6 | 7 | 0 |
| Suma de puntos del baremo = 100 | 12 | 1 | 0 |
| JSON, xlsx y HTML con las mismas cifras | 13 | 0 | 0 |
| Totales de portada = suma de licitaciones = hoja xlsx | 2 | 0 | 0 |
| Anexo de republicadas coherente (CSV = xlsx = JSON = HTML; fuera de la lista principal) | 4 | 0 | 0 |


### Avisos (ninguna comprobación falla)

| Comprobación | Expediente | Detalle |
|---|---|---|
| cierre_regla | 8004330008-2026-0011604 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| cierre_regla | 2026/CO_SSUM/0046 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| cierre_regla | 914787/26 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| cierre_regla | 300/2026/00590 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| cierre_regla | 26/ANT/59252 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| cierre_regla | LIC_000014/2026 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| iva | PcPG/2026/829652 | importe no disponible (no consta): no se puede comprobar |
| cierre_regla | PcPG/2026/829652 | el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta) |
| baremo_suma | PcPG/2026/829652 | sin baremo (pliegos no disponibles) |


Lectura de los avisos: 7 licitaciones no tienen regla de cierre comprobable porque el pliego remite a la fecha del anuncio (o no hay pliegos), por lo que su cierre solo se contrasta con el XML; Invox no tiene importe ni baremo en pliegos. Los demás avisos tienen explicación en `observaciones` del JSON.

Nota: la suma de puntos del baremo de `8004330008-2026-0011604` salió 90 en la primera pasada por un criterio expresado como rango («0 a 10»); corregida la lectura del rango, suma 100. No hubo errores de datos.

## 3. Revisión independiente (semilla 42)

Muestra: con `random.Random(42).sample` sobre las 13 incluidas ordenadas por expediente: **CONMIX-0310/2026, 2026/CO_SSUM/0046, 2026-065**. Un subagente nuevo, sin acceso a los JSON de la fase 2, extrajo desde cero los 4 bloques de cada una a partir del texto de los pliegos (instrucciones en `docs/fases/fase4_subagente_prompt.md`, resultados en `output/verificacion/`). Se comparó campo a campo.

**Resultado:** 33 campos comparados, **0 contradicciones**, 5 diferencias de completitud (omisiones o abreviaturas del JSON original, todas corregidas con texto literal del pliego).

### CONMIX-0310/2026

| Campo | JSON (fase 2) | Independiente | Resultado | Nota |
|---|---|---|---|---|
| Qué piden | Contrato mixto de suministros y servicios (se rige por suministros, art. 18 LCSP) para: (1) suministrar e inst | Contracte mixt (subministraments i serveis; règim de subministraments per a l'adjudicació) de l'Ajuntament de  | coincide |  |
| Importe sin IVA | 28.181,76 € | 28.181,76 € | coincide | El pliego no da una cifra única sin IVA: el independiente la deriva como suma de los tres precios máximos (18.798,50 + 3.759,70 + 5.623,56 = 28.181,76 €), la misma que recoge el JSON. |
| Importe con IVA | 34.099,93 € | 34.099,93 € | coincide |  |
| Duración | 1 año y 6 meses desde el día siguiente a la formalización; plazo de entrega 6 meses para los sistemas y 1 año  | 1 any i 6 mesos, a comptar des de l'endemà de la formalització del contracte; termini de lliurament 6 mesos pe | coincide |  |
| Prórrogas | no consta | no consta (la clàusula quarta remet a l'apartat D del quadre, que no preveu cap pròrroga; només preveu modific | coincide | Ambos: no consta (solo modificaciones hasta el 20 %). |
| Forma de pago | Facturación de cada sistema tras el acta de recepción conforme (funcionando e implantado); el soporte y manten | PCAP 27.1-27.2: abonament del preu dels subministraments efectivament lliurats i formalment rebuts, contra fac | coincide | Mismo contenido; el independiente cita además cláusulas 27.1-27.2 del PCAP. |
| Baremo (puntos) | 67, 13, 20 | 67, 13, 20 | coincide |  |
| Fórmula del precio | Pi = Pmax * (IMax – Ov ) / (IMax – Om) Essent: Pmax = Puntuació màxima del criteri Pi = Puntuació obtinguda pe | Pi = Pmax * (IMax – Ov ) / (IMax – Om)  Essent: Pmax = Puntuació màxima del criteri; Pi = Puntuació obtinguda  | coincide |  |
| Baja temeraria | Es consideraran, en principi, com a anormals o desproporcionades quan el preu global ofert resultant de la sum | Es consideraran, en principi, com a anormals o desproporcionades quan el preu global ofert resultant de la sum | coincide |  |
| Cierre (regla) | Data límit de presentació: 10 dies hàbils a comptar des de l'endemà de la publicació de l'anunci de licitació  | Data límit de presentació: 10 dies hàbils a comptar des de l'endemà de la publicació de l'anunci de licitació  | coincide |  |
| Lugar / medio | Presentación telemática de ofertas (eina «presentació telemàtica d'ofertes») en el Perfil del Contractant del  | Telemàticament, mitjançant l'eina «presentació telemàtica d'ofertes» disponible al Perfil del Contractant de l | coincide |  |


### 2026/CO_SSUM/0046

| Campo | JSON (fase 2) | Independiente | Resultado | Nota |
|---|---|---|---|---|
| Qué piden | Soporte y mantenimiento de primer nivel, en castellano, de 10 licencias perpetuas CA-Plex 7.x propiedad del Ay | Soporte y mantenimiento de primer nivel, en castellano, de 10 licencias perpetuas CA-Plex 7.x propiedad del Ay | coincide |  |
| Importe sin IVA | 44.628,09 € | 44.628,09 € | coincide |  |
| Importe con IVA | 54.000,00 € | 54.000,00 € | coincide |  |
| Duración | 36 meses desde el 1 de enero de 2027 al 31 de diciembre de 2029 | 36 meses, desde el 1 de enero de 2027 al 31 de diciembre de 2029 | coincide |  |
| Prórrogas | 0 | No (Prórrogas: No.) | coincide | JSON «0 / No»; independiente «No». |
| Forma de pago | Pago anual; abonos a cuenta: NO. Anualidades IVA incluido: 18.000 € en 2027, 2028 y 2029. Facturación electrón | Pago anual; abonos a cuenta: NO. Facturación electrónica al Registro de facturas (www.vitoria-gasteiz.org/fact | diferencia → corregido | El JSON omitía la facturación electrónica obligatoria y el plazo de treinta días con intereses de demora (PCAP p. 40-42). Añadido. |
| Baremo (puntos) | 75, 10, 15 | 75, 10, 15 | coincide |  |
| Fórmula del precio | Puntuación oferta = puntuación máxima x (Baja oferta / Baja máxima). Siendo: Puntuación oferta = Puntuación de | Puntuación oferta = puntuación máxima x (Baja oferta / Baja máxima) Siendo: Puntuación oferta = Puntuación de  | diferencia → corregido | El JSON abreviaba con «…» la definición de variables; se copió el texto literal íntegro (PCAP p. 42). |
| Baja temeraria | El Departamento gestor, de acuerdo con lo dispuesto con el artículo 149 de la LCSP 2017, podrá apreciar que la | El Departamento gestor, de acuerdo con lo dispuesto con el artículo 149 de la LCSP 2017, podrá apreciar que la | coincide |  |
| Cierre (regla) | Las ofertas deberán ser presentadas única y exclusivamente, con carácter obligatorio, de forma electrónica a t | Las ofertas deberán ser presentadas única y exclusivamente, con carácter obligatorio, de forma electrónica a t | diferencia → corregido | El JSON ponía «no consta»; el pliego trae el texto literal que remite a la fecha y hora del anuncio (PCAP p. 5). Añadido; sigue sin regla comprobable. |
| Lugar / medio | Electrónico, obligatoriamente, a través de la Plataforma de contratación de Euskadi (https://www.contratacion. | Electrónico, exclusivamente, a través de la Plataforma de contratación de Euskadi (https://www.contratacion.eu | coincide |  |


### 2026-065

| Campo | JSON (fase 2) | Independiente | Resultado | Nota |
|---|---|---|---|---|
| Qué piden | Suministro en modalidad SaaS (suscripción) de la aplicación A3Innuva Laboral-Nóminas (hasta 800 trabajadores)  | Contrato mixto de suministro en modalidad SaaS de la aplicación de gestión de RR.HH. y nóminas A3INNUVA (Labor | coincide |  |
| Importe sin IVA | 60.450,00 € | 60.450,00 € | coincide |  |
| Importe con IVA | 73.144,50 € | 73.144,50 € | coincide |  |
| Duración | 3 años desde la formalización del contrato | 3 años desde la formalización del contrato (PCAP). PPT: 'El contrato tendrá una duración de 3 años'. Plazo de  | coincide | El independiente añade el plazo de migración de 30 días (no contradictorio). |
| Prórrogas | No admite prórroga (casilla NO marcada) | No se admite prórroga (casilla NO marcada; número máximo en blanco) | coincide |  |
| Forma de pago | Pago en un máximo de 30 días desde la aprobación de la conformidad (conformidad en 30 días desde la entrega ef | Calvià 2000 abonará en 30 días siguientes a la aprobación de los documentos de conformidad (que se aprueban/re | coincide | El JSON añade las anualidades; sin contradicción. |
| Baremo (puntos) | 80, 4, 5, 3, 5, 3 | 80, 4, 5, 3, 5, 3 | coincide |  |
| Fórmula del precio | (OfM / OfP) x PUN. PUN: Puntos que se reparten por el criterio PRECIO. OfM: Importe de la Oferta MENOR valida. | (OfM / OfP) x PUN  -- PUN: Puntos que se reparten por el criterio PRECIO; OfM: Importe de la Oferta MENOR vali | diferencia → corregido | El JSON solo traía «(OfM / OfP) x PUN»; se añadió la definición de variables del pliego (PCAP p. 12). |
| Baja temeraria | Los indicados reglamentariamente | K. PARÁMETROS OBJETIVOS PARA IDENTIFICAR OFERTAS ANORMALMENTE BAJAS (art. 149 LCSP): Los indicados reglamentar | coincide | Mismo texto; el independiente incluye el encabezado «K. Parámetros objetivos…». |
| Cierre (regla) | Si NO están sujetos a regulación armonizada, 15 días naturales a contar desde el día siguiente en que aparezca | Si NO están sujetos a regulación armonizada, 15 días naturales a contar desde el día siguiente en que aparezca | diferencia → corregido | La regla del JSON omitía «Hora límite: 23:59 h» (PCAP p. 7). Añadida. |
| Lugar / medio | Licitación electrónica (herramienta de presentación electrónica de ofertas); sobre mixto (documentación admini | Licitación electrónica, mediante la herramienta de presentación electrónica de ofertas (sobre mixto de documen | coincide |  |


## 4. Correcciones aplicadas durante la verificación

- `2026/CO_SSUM/0046`: forma de pago ampliada, fórmula del precio completa y texto literal sobre el plazo de presentación.
- `2026-065`: definición de variables de la fórmula y hora límite 23:59 h en la regla de cierre.
- Entregables regenerados (`python -m src.main --fase 3`) y comprobaciones repetidas: sin errores.

## 5. Resultado final

**Número final de licitaciones: 13** (importe total sin IVA 379.041,81 € sobre 12 de 13; Invox sin importe en pliegos).

| Expediente | Categoría | Órgano | Título | Importe sin IVA | Cierre | A 03/12 |
|---|---|---|---|---|---|---|
| CONMIX-0310/2026 | IA | Ajuntament de Reus | L’objecte del contracte és el subministrament d’un sistema de digitalització i classificac | 28.181,76 € | 2026-12-09 | abierta |
| 2026-065 | Software | Gerencia Calviá 2000 | Contrato mixto de suministro en modalidad SAAS de la aplicación de gestión de recursos hum | 60.450,00 € | 2026-12-09 | abierta |
| 8004330008-2026-0011604 | Software | Diputació de Tarragona | L’objecte d’aquest contracte és el subministrament de la plataforma GLPI en modalitat SaaS | 57.600,00 € | 2026-12-02 | cerrada |
| 2026/CO_SSUM/0046 | Software | Ayuntamiento de Vitoria-Gasteiz-Concejala Delegada del Departamento de Modernización de la Administración | Renovación soporte y mantenimiento de 10 licencias perpetuas CA-PLEX | 44.628,09 € | 2026-12-16 | abierta |
| 2026CONTRA000112 | Software | Teniente de Alcalde de Contratación del Ayuntamiento de Antequera | La  adquisición de tres licencias de Autodesk Architecture, Engineering and Construcction  | 33.600,00 € | 2026-12-09 | abierta |
| 914787/26 | Software | Àrea Metropolitana de Barcelona | Contracte administratiu de subministrament consistent en la subscripció de llicencies del  | 32.793,00 € | 2026-12-09 | abierta |
| 300/2026/00590 | Software | Área de Gobierno de Cultura, Turismo y Deporte | Contrato de suministro de una plataforma para la gestión de clubs de lectura virtuales y l | 28.820,96 € | 2026-12-11 | abierta |
| 2026000129/SERV/HAC | Software | Concejalía Delegada de Modernización Administrativa y Digitalización del Ayuntamiento de Burgos | Servicio de mantenimiento del sistema de control de presencia y de las tabletas de firma e | 25.200,00 € | 2026-12-10 | abierta |
| 310/26 | Software | Junta de Gobierno del Ayuntamiento de Santander | Suministro de Licencias DocuWare y bolsa de horas para actuaciones técnicas de la platafor | 23.170,00 € | 2026-12-10 | abierta |
| 2611MS04 | Software | Corporació Catalana de Mitjans Audiovisuals, SA (CCMA, SA) | Renovar per un any més la subscripció de les llicències de RedHat actuals. * 17 Red Hat En | 22.000,00 € | 2026-12-09 | abierta |
| 26/ANT/59252 | Software | Rectorado de la Universidad de Sevilla | Suministro final de la licencia Signals ChemDraw University Edition Medium 151 a 300 usuar | 21.098,00 € | 2026-12-10 | abierta |
| LIC_000014/2026 | Software | Consejería Delegada de Servicios Informáticos Local de Menorca, S.A. | Subministrament d´equipament informàtic i llicència d´Autocad LT. | 1.500,00 € | 2026-12-09 | abierta |
| PcPG/2026/829652 | Software | Axencia para a Modernización Tecnolóxica de Galicia (AMTEGA) | AMT-2027-0009: Contratación del suministro de las suscripciones del software comercial par | no consta | 2026-12-11 | abierta |


Para comparar con la búsqueda manual en PLACSP (fecha de publicación 24/11/2026): recuerda que el criterio aplicado es el **primer** anuncio de licitación; las licitaciones republicadas el 24/11 que ya se habían publicado antes no están incluidas (ver 1a).

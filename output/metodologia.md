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

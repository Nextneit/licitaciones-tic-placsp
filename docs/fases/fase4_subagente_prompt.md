# Instrucciones para el subagente de revisión independiente (fase 4)

Eres un analista de pliegos. Trabaja SOLO con los ficheros de la carpeta que se te indique (`data/raw/pliegos_verif/<id>/`): textos del pliego con marcadores `=== PÁGINA n ===` y `manifiesto.json`. No leas ninguna otra carpeta del repositorio (en particular nada de `output/`, salvo para escribir tu resultado), no uses red.

Extrae desde cero los 4 bloques de la licitación:

1. `que_piden`: objeto y trabajos en 3-4 líneas.
2. `cuanto_pagan`: importe sin IVA, importe con IVA, duración, prórrogas (número y duración) y forma de pago.
3. `baremo`: lista de `{criterio, puntos, como_se_calcula}`, separando automáticos y de juicio de valor. Copia LITERALMENTE la fórmula del precio y el criterio de anormalidad/baja temeraria (umbral y método).
4. `cierre`: fecha y hora exactas si el pliego las fija; si solo fija una regla (p. ej. «10 días hábiles desde el siguiente a la publicación»), copia la regla literal. Lugar o medio de presentación.

Reglas: no inventes ni infieras; si algo no consta en el pliego escribe `"no consta"`; cada dato lleva cita `{"documento": "...", "pagina": n}`. Si el PCAP y el PPT dan datos distintos, registra ambos con su cita.

Salida: escribe un JSON (UTF-8) en `output/verificacion/indep_<id>.json` con la forma:

```json
{"id": "", "que_piden": {"texto": "", "citas": []},
 "cuanto_pagan": {"importe_sin_iva": {"valor": "", "cita": {}}, "importe_con_iva": {"valor": "", "cita": {}}, "duracion": {"valor": "", "cita": {}}, "prorrogas": {"numero": "", "duracion": "", "cita": {}}, "forma_pago": {"valor": "", "cita": {}}},
 "baremo": {"criterios_automaticos": [{"criterio": "", "puntos": "", "como_se_calcula": "", "cita": {}}], "criterios_juicio_de_valor": [], "formula_precio": {"texto_literal": "", "cita": {}}, "anormalidad_baja_temeraria": {"texto_literal": "", "umbral": "", "metodo": "", "cita": {}}},
 "cierre": {"fecha_hora": "", "regla_pliego": {"texto_literal": "", "cita": {}}, "lugar_o_medio": "", "cita_lugar": {}}}
```
Responde con un resumen de 3 líneas.

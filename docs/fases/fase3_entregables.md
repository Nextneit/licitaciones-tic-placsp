# Fase 3 – Entregables (carpeta `output/`)

Generados por `src/build_report.py`.

## informe.html
Página autocontenida y con buen diseño:
- **Portada**: fecha, número total de licitaciones, importe agregado y reparto por tipo (web / software / IA) y por órgano.
- **Una tarjeta por licitación**: datos básicos con enlace, los 4 bloques, baremo como tabla `criterio | puntos | cómo se calcula`, citas de página y avisos si hay discrepancias.
- **Filtros o buscador** por texto, importe y tipo.
- **Anexo** con las descartadas, las dudosas (sin importe) y los casos frontera, con su motivo. Las fronterizas también aparecen en la lista principal con etiqueta `frontera`.
- **Metodología** resumida.

## licitaciones.xlsx
Una fila por licitación: datos básicos, importes, fecha de cierre y enlace.

## licitaciones.json
Todos los datos, con sus citas.

## metodologia.md
Fuentes y URLs usadas, criterios de fecha, importe y temática, sección "Decisiones de criterio" (ver `output/metodologia.md`), incidencias y limitaciones.

## Al terminar
Actualizar "Estado del proyecto" en `CLAUDE.md`.

"""Genera output/fase2_resumen.md a partir de output/fase2/*.json."""
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTAS = {
    "2026-065": "PPT pide ISO 27001/ENS y PCAP no; solvencia \"anual\" = 1,5x. xlsx de precios leído",
    "2026/CO_SSUM/0046": "PPT exige >2 años de experiencia y el baremo puntúa >5; sin regla de cierre",
    "2026000129/SERV/HAC": "Duración PCAP/PPT con distintas fechas de inicio (ver cuanto_pagan); errata 30.942 € en PCAP",
    "2026CONTRA000112": "Duración PCAP 36 meses vs PPT 1/2/2027-31/1/2030; errata \"tres meses\"",
    "2611MS04": "Annex 4 inexistente; remisión errónea J/K",
    "26/ANT/59252": "Duración y procedimiento distintos del XML; sin regla de cierre",
    "300/2026/00590": "Fórmula transcrita de imagen (p. 41); \"Incluye mantenimiento: NO\" vs PPT; caso frontera",
    "310/26": "Duración: PPT 1/1/2027-31/12/2029 vs Cuadro 36 meses desde adjudicación",
    "8004330008-2026-0011604": "Cierre XML 02/12: ya cerrada a 03/12; PPT \"On-Premise\" vs SaaS",
    "914787/26": "Fórmula y tablas transcritas de imagen (p. 6 y 8); expediente del PPT distinto (914778); sin regla de cierre",
    "CONMIX-0310/2026": "Etiqueta web retirada",
    "LIC_000014/2026": "Adjunto XML leído: plantilla DEUC, sin plazos; CPV 30237270 del PCAP no está en el XML",
    "PcPG/2026/829652": "Sin pliegos (robots.txt de la plataforma gallega lo impide); importes XML incoherentes: estimado 24.000 y \"sin IVA\" 29.040",
    "006_26001719": "Descartada: oficina técnica; fórmula transcrita de imagen (p. 21); plazo desde envío DOUE",
    "2026-02": "Descartada: comunicación; falta el Cuadro de Características",
    "PR-2027-50": "Descartada: anonimización manual",
}


def main():
    rows = []
    for f in sorted(glob.glob(str(ROOT / "output/fase2/*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        c, b = d["cierre"], d["baremo"]
        nb = len(b.get("criterios_automaticos", [])) + len(b.get("criterios_juicio_de_valor", []))
        v = str(d["cuanto_pagan"]["importe_sin_iva"]["valor"])
        m = re.search(r"[\d.]+,\d+|[\d.]{4,}", v)
        ex = d["expediente"].split(" ")[0]
        imp = m.group(0) if m else "no consta"
        if ex == "PcPG/2026/829652":
            imp = "no consta (XML: 24.000 est. / 29.040 \"sin IVA\")"
        if ex == "LIC_000014/2026":
            imp = "15.185,56 (lote 4: 1.500,00)"
        coh = {True: "sí", False: "no", None: "n/d"}[c["coherente"]]
        dur = "sí" if d["cuanto_pagan"].get("duraciones_pcap_ppt") else ""
        rows.append((ex, d["clasificacion"]["decision"], imp, nb, c["fecha_hora"][:16], coh, dur, NOTAS.get(ex, "")))
    rows.sort(key=lambda r: ({"INCLUIDA": 0, "DESCARTADA": 1}.get(r[1], 2), r[0]))
    head = ("| Expediente | Clasificación final | Importe sin IVA (€) | Criterios baremo | Cierre (XML) | Coherente | "
            "Duración PCAP≠PPT | Incidencias principales |\n|---|---|---|---|---|---|---|---|\n")
    body = "\n".join("| " + " | ".join(map(str, r)) + " |" for r in rows)
    (ROOT / "output/fase2_resumen.md").write_text(
        "# Fase 2: resumen\n\n" + head + body + "\n\n`n/d` = el pliego no fija una regla de cierre comprobable.\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()

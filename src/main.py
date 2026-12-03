"""Punto de entrada: python -m src.main --fase {1,2,3,4,all}"""
import argparse
import collections
import json
import sys
from pathlib import Path

from . import filter as flt
from . import parse_codice as pc

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
CACHE = ROOT / "data" / "cache"


def fase1():
    OUT.mkdir(exist_ok=True)
    jsonl = CACHE / "versiones.jsonl"
    cov = pc.load_all(jsonl)  # descarga (con caché) y parsea ZIP + feeds en vivo
    groups = flt.group_versions(jsonl)

    # Comprobaciones previas: ¿hay entradas con fecha 24/11/2026? ¿hay huecos?
    huecos = [z for z in cov["zips"] if z.get("fuera_de_cadena") or "error" in z]
    sin_enlace = [k for k, v in cov["live"].items() if not v.get("enlaza_con")]
    recs_24 = [1 for vs in groups.values() for v in vs if (v["updated"] or "").startswith(flt.PUB_DATE)]
    if not recs_24:
        sys.exit("PARADA: no hay entradas con fecha 24/11/2026 en las fuentes. No se genera lista.")

    expedientes, stats = flt.stage1(jsonl)
    cands = flt.classify(flt.stage2(expedientes))
    flt.write_csv(cands, OUT / "candidatas.csv")
    from . import republicadas
    rep = republicadas.build(jsonl, OUT / "republicadas.csv")  # republicadas el 24/11 (anexo, fuera de la lista principal)

    # Verificación de la regla "primer DOC_CN"
    reglas = collections.Counter()
    for vs in groups.values():
        cn = [(a["fecha"], a["medio"]) for v in vs for n in v["avisos"] if n["tipo"] == "DOC_CN" for a in n["fechas"]
              if a["fecha"]]
        if not cn or flt.PUB_DATE not in {d for d, _ in cn}:
            continue
        reglas["DOC_CN con fecha 24/11 en alguna versión/medio"] += 1
        if min(d for d, _ in cn) == flt.PUB_DATE:
            reglas["  de ellos, 24/11 es la primera fecha"] += 1
        else:
            reglas["  de ellos, ya publicados antes (republicación/corrección/otro medio) -> excluidos"] += 1
    cambian = sum(1 for vs in groups.values()
                  if len({tuple(sorted((a["medio"], a["fecha"]) for n in v["avisos"] if n["tipo"] == "DOC_CN"
                                       for a in n["fechas"])) for v in vs}) > 1)

    inc = [r for r in cands if r["clasificacion"] == "INCLUIDA"]
    resumen = {
        "cobertura": cov, "huecos": huecos, "feeds_sin_enlace": sin_enlace,
        "expedientes_total": stats["expedientes_total"], "publicados_24_11": stats["publicadas_24_11"],
        "cumplen_importe": sum(1 for r in expedientes if r["importe_eval"]["estado"] == "incluible"),
        "dudosas_sin_importe": [r["folder_id"] for r in expedientes if r["importe_eval"]["estado"] == "dudosa"],
        "republicadas_tic_o_candidatas": len(rep),
        "candidatas": len(cands), "incluidas": len(inc),
        "dudosas": sum(1 for r in cands if r["clasificacion"] == "DUDOSA"),
        "descartadas": sum(1 for r in cands if r["clasificacion"] == "DESCARTADA"),
        "fronterizas": [flt.to_row(r)["expediente"] for r in cands if flt.to_row(r)["frontera"] == "sí"],
        "verificacion_primer_DOC_CN": dict(reglas), "expedientes_con_DOC_CN_cambiante_entre_versiones": cambian,
    }
    (OUT / "fase1_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    (CACHE / "expedientes_24_11.json").write_text(json.dumps(expedientes, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in resumen.items() if k != "cobertura"}, ensure_ascii=False, indent=1))


def fase2():
    """Parte determinista: descarga/extrae pliegos de INCLUIDAS y DUDOSAS, escribe contextos y calcula `cierre`
    en los JSON que ya hayan producido los subagentes (el análisis de los pliegos lo hacen los subagentes)."""
    from . import extract_pliegos as ep
    expedientes = json.loads((CACHE / "expedientes_24_11.json").read_text(encoding="utf-8"))
    cands = flt.classify(flt.stage2(expedientes))
    sel = [r for r in cands if r["clasificacion"] in ("INCLUIDA", "DUDOSA")]
    (OUT / "fase2").mkdir(parents=True, exist_ok=True)
    for r in sel:
        m = ep.prepare(r)  # secuencial: respeta 1 petición/s por dominio
        ctx = ep.write_context(r, flt.to_row(r))
        out = OUT / "fase2" / f"{ep.safe_id(r)}.json"
        estado = "JSON existente" if out.exists() else "pendiente de subagente"
        if out.exists():
            ep.finalize(out, ctx)
        print(f"{r['folder_id']}: {len(m['documentos'])} documentos, {estado}")
    # Descartadas tras leer el pliego (JSON existente): se recalcula también el cierre
    for r in cands:
        if r["clasificacion"] == "DESCARTADA":
            out = OUT / "fase2" / f"{ep.safe_id(r)}.json"
            ctx = ep.DOCS / ep.safe_id(r) / "contexto_xml.json"
            if out.exists() and ctx.exists():
                ep.finalize(out, ctx)
                print(f"{r['folder_id']}: descartada, JSON existente (cierre recalculado)")


def main():
    ap = argparse.ArgumentParser(prog="python -m src.main")
    ap.add_argument("--fase", required=True, choices=["1", "2", "3", "4", "all"])
    a = ap.parse_args()
    fases = ["1", "2", "3", "4"] if a.fase == "all" else [a.fase]
    for f in fases:
        if f == "1":
            fase1()
            if a.fase == "all":
                print("\nCHECKPOINT de la fase 1: revisa output/candidatas.csv antes de continuar (fase 2 no implementada aún).")
                break
        elif f == "2":
            fase2()
        elif f == "4":
            from . import verificar
            verificar.main_all()
        elif f == "3":
            from . import build_report
            build_report.main()
        else:
            sys.exit(f"Fase {f} aún no implementada.")


if __name__ == "__main__":
    main()

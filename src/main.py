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
        "candidatas": len(cands), "incluidas": len(inc), "descartadas": len(cands) - len(inc),
        "fronterizas": [flt.to_row(r)["expediente"] for r in cands if flt.to_row(r)["frontera"] == "sí"],
        "verificacion_primer_DOC_CN": dict(reglas), "expedientes_con_DOC_CN_cambiante_entre_versiones": cambian,
    }
    (OUT / "fase1_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    (CACHE / "expedientes_24_11.json").write_text(json.dumps(expedientes, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in resumen.items() if k != "cobertura"}, ensure_ascii=False, indent=1))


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
        else:
            sys.exit(f"Fase {f} aún no implementada.")


if __name__ == "__main__":
    main()

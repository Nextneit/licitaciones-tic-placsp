"""Republicadas el 24/11: expedientes cuyo primer anuncio de licitación (DOC_CN) es anterior al 24/11 pero que
tienen un DOC_CN fechado el 24/11. Quedan fuera de la lista principal (criterio: fecha del primer anuncio) y se
documentan aparte. Para las TIC < 70.000 € se determina, con la evidencia del XML, el motivo del nuevo anuncio."""
import csv
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from . import filter as flt

ROOT = Path(__file__).resolve().parent.parent
MANUAL = Path(__file__).with_name("republicadas_manual.json")
L = "{*}"
ATOM = "{http://www.w3.org/2005/Atom}"
MEDIOS_NUEVOS = ("DOUE", "BOE")

COLS = ["expediente", "organo", "titulo", "enlace_placsp", "cpv", "base_sin_iva", "valor_estimado", "con_iva",
        "primer_anuncio", "fechas_DOC_CN", "estado_xml", "cierre_fecha", "cierre_hora", "abierta_03_12_2026",
        "clasificacion_tic", "motivo_clasificacion", "motivo_nuevo_anuncio", "evidencia", "fuente", "en_anexo"]


def _hashes(origen, folder_id):
    """Hash de documentos (PCAP/PPT/adicionales) de la entrada en el fichero ATOM de origen."""
    if ":" not in origen:
        return None
    z, fn = origen.split(":", 1)
    data = zipfile.ZipFile(ROOT / "data" / "raw" / z).read(fn)
    res = None
    for _, el in ET.iterparse(io.BytesIO(data), events=("end",)):
        if el.tag == f"{ATOM}entry":
            cfs = el.find(f"{L}ContractFolderStatus")
            if cfs is not None and cfs.findtext(f"{L}ContractFolderID") == folder_id:
                res = {}
                for tag in ("LegalDocumentReference", "TechnicalDocumentReference", "AdditionalDocumentReference"):
                    for d in cfs.findall(f"{L}{tag}"):
                        res[(tag[:5], d.findtext(f"{L}ID"))] = d.findtext(f".//{L}DocumentHash")
            el.clear()
    return res


def _money(v):
    return "no consta" if v is None else f"{v:.2f}"


def build(jsonl: Path, out_csv: Path):
    groups = flt.group_versions(jsonl)
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    rows = []
    for key, versions in groups.items():
        cn = sorted({(a["fecha"], a["medio"]) for v in versions for n in v["avisos"] if n["tipo"] == "DOC_CN"
                     for a in n["fechas"] if a["fecha"]})
        ds = [d for d, _ in cn]
        if flt.PUB_DATE not in ds or min(ds) == flt.PUB_DATE:
            continue
        perfil = [d for d, m in cn if flt.is_perfil(m)]
        if perfil and min(perfil) == flt.PUB_DATE:
            continue  # ya está en la lista principal (frontera de fecha)
        last, vs = flt.latest(versions)
        p = last["proyecto"]
        ev = flt.evaluate_amounts(p, last["lotes"])
        cpvs = sorted(set(p["cpv"] + [c for l in last["lotes"] for c in l["cpv"]]))
        texto = " ".join(filter(None, [p["titulo"]] + [l.get("titulo") for l in last["lotes"]]))
        if ev["estado"] not in ("incluible", "dudosa") or not (flt.keyword_hits(texto) or any(c.startswith(("72", "48")) for c in cpvs)):
            continue
        # --- evidencia sobre el motivo del anuncio del 24/11
        vs = sorted(vs, key=lambda v: v["updated"] or "")
        tiene = lambda v: any(a["fecha"] == flt.PUB_DATE for n in v["avisos"] if n["tipo"] == "DOC_CN" for a in n["fechas"])
        i24 = next(i for i, v in enumerate(vs) if tiene(v))
        despues, antes = vs[i24], (vs[i24 - 1] if i24 > 0 else None)
        medios24 = sorted({a["medio"] for n in despues["avisos"] if n["tipo"] == "DOC_CN" for a in n["fechas"] if a["fecha"] == flt.PUB_DATE})
        tipos = sorted({n["tipo"] for v in vs for n in v["avisos"]})
        anul = [t for t in tipos if t in ("ANUL_CN", "DESISTIMIENTO", "RENUNCIA", "DOC_DESC")]
        imp_igual = antes is None or antes["proyecto"]["importes"] == despues["proyecto"]["importes"]
        cierre_antes = (antes or despues)["cierre"].get("fecha")
        cierre_ahora = despues["cierre"].get("fecha")
        h_antes = _hashes(antes["origen"], key[0]) if antes else None
        h_desp = _hashes(despues["origen"], key[0])
        docs_igual = None if (antes is None or h_antes is None or h_desp is None) else h_antes == h_desp
        nuevo_medio = any(m.upper().startswith(MEDIOS_NUEVOS) for m in medios24) and not any(flt.is_perfil(m) for m in medios24)
        if anul:
            motivo = f"Nueva licitación tras anulación/desistimiento ({', '.join(anul)})"
        elif nuevo_medio and cierre_ahora != cierre_antes:
            motivo = f"Ampliación de plazo (cierre {cierre_antes} → {cierre_ahora}) con publicación en {', '.join(medios24)} el 24/11"
        elif docs_igual is False:
            motivo = "Corrección o cambio de documentos (hash de PCAP/PPT distinto)"
        else:
            motivo = "Sin motivo expreso en el XML: nuevo anuncio en el Perfil sin cambios en documentos, importes ni plazo"
        evid = (f"Documentos {'idénticos (mismo hash)' if docs_igual else 'no comparables' if docs_igual is None else 'distintos'}; "
                f"importes {'idénticos' if imp_igual else 'distintos'}; cierre {cierre_antes}" +
                (f" → {cierre_ahora}" if cierre_ahora != cierre_antes else " (sin cambios)") +
                f"; estado {antes['estado'] + ' → ' if antes else ''}{despues['estado']}; "
                f"tipos de aviso en el expediente: {', '.join(tipos)} (sin anulación ni desistimiento)" if not anul else
                f"tipos de aviso: {', '.join(tipos)}")
        m = manual.get(f"{key[0]}|{key[1]}", {})
        link = despues["link"]
        fuente = (f"Entrada ATOM {despues['entry_id']} (enlace de la entrada: {link}), actualizada {despues['updated']}, "
                  f"fichero {despues['origen'].split(':')[-1]}")
        imp = p["importes"] or {}
        rows.append({
            "expediente": key[0], "organo": last["organo"], "titulo": p["titulo"], "enlace_placsp": link,
            "cpv": "|".join(cpvs), "base_sin_iva": _money(imp.get("sin_iva")), "valor_estimado": _money(imp.get("estimado")),
            "con_iva": _money(imp.get("con_iva")), "primer_anuncio": min(ds),
            "fechas_DOC_CN": " | ".join(f"{d} ({mm})" for d, mm in cn), "estado_xml": last["estado"],
            "cierre_fecha": last["cierre"].get("fecha") or "no consta", "cierre_hora": last["cierre"].get("hora") or "no consta",
            "abierta_03_12_2026": flt.closing_flags(last["cierre"])[0],
            "clasificacion_tic": m.get("clasificacion", "SIN REVISAR"), "motivo_clasificacion": m.get("motivo", ""),
            "motivo_nuevo_anuncio": motivo, "evidencia": evid, "fuente": fuente,
            "en_anexo": "no" if m.get("clasificacion") == "FALSO POSITIVO" else "sí",
        })
    rows.sort(key=lambda r: (r["en_anexo"] != "sí", r["clasificacion_tic"] != "TIC", r["expediente"]))
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    return rows

"""Lectura de ZIP/ATOM de PLACSP (CODICE) a registros compactos (una fila por entrada/versión)."""
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from . import download as dl

NS_ATOM = "{http://www.w3.org/2005/Atom}"
L = "{*}"


def _t(el, path):
    """Texto del primer elemento que casa con `path` (con comodín de espacio de nombres)."""
    if el is None:
        return None
    x = el.find(path)
    return x.text.strip() if x is not None and x.text else None


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _amounts(budget):
    if budget is None:
        return {"estimado": None, "con_iva": None, "sin_iva": None}
    return {
        "estimado": _num(_t(budget, f"{L}EstimatedOverallContractAmount")),
        "con_iva": _num(_t(budget, f"{L}TotalAmount")),
        "sin_iva": _num(_t(budget, f"{L}TaxExclusiveAmount")),
    }


def _project(pp):
    """Datos de un ProcurementProject (contrato o lote)."""
    if pp is None:
        return {}
    dur = pp.find(f"{L}PlannedPeriod/{L}DurationMeasure")
    return {
        "titulo": _t(pp, f"{L}Name"),
        "objeto": _t(pp, f"{L}Description"),
        "tipo_contrato": _t(pp, f"{L}TypeCode"),
        "cpv": [c.text.strip() for c in pp.findall(f".//{L}ItemClassificationCode") if c.text],
        "importes": _amounts(pp.find(f"{L}BudgetAmount")),
        "nuts": _t(pp, f"{L}RealizedLocation/{L}CountrySubentityCode"),
        "duracion": (f"{dur.text.strip()} {dur.get('unitCode', '')}".strip() if dur is not None and dur.text else None),
    }


def _docs(cfs, tag):
    out = []
    for d in cfs.findall(f"{L}{tag}"):
        uri = d.find(f".//{L}URI")
        out.append({"id": _t(d, f"{L}ID"), "uri": uri.text.strip() if uri is not None and uri.text else None})
    return out


def parse_entry(e):
    cfs = e.find(f"{L}ContractFolderStatus")
    if cfs is None:  # tombstone u otra cosa
        return None
    link = e.find(f"{NS_ATOM}link")
    notices = []
    for vni in cfs.findall(f"{L}ValidNoticeInfo"):
        notices.append({
            "tipo": _t(vni, f"{L}NoticeTypeCode"),
            "fechas": [
                {"medio": _t(a, f"{L}PublicationMediaName"), "fecha": _t(a, f".//{L}IssueDate")}
                for a in vni.findall(f"{L}AdditionalPublicationStatus")
            ],
        })
    party = cfs.find(f"{L}LocatedContractingParty/{L}Party")
    deadline = cfs.find(f"{L}TenderingProcess/{L}TenderSubmissionDeadlinePeriod")
    lots = []
    for lot in cfs.findall(f"{L}ProcurementProjectLot"):
        p = _project(lot.find(f"{L}ProcurementProject"))
        p["lote_id"] = _t(lot, f"{L}ID")
        lots.append(p)
    return {
        "entry_id": _t(e, f"{NS_ATOM}id"),
        "updated": _t(e, f"{NS_ATOM}updated"),
        "link": link.get("href") if link is not None else None,
        "folder_id": _t(cfs, f"{L}ContractFolderID"),
        "estado": _t(cfs, f"{L}ContractFolderStatusCode"),
        "organo": _t(party, f"{L}PartyName/{L}Name"),
        "organo_id": next((i.text.strip() for i in (party.findall(f"{L}PartyIdentification/{L}ID") if party is not None else []) if i.text), None),
        "proyecto": _project(cfs.find(f"{L}ProcurementProject")),
        "lotes": lots,
        "procedimiento": _t(cfs, f"{L}TenderingProcess/{L}ProcedureCode"),
        "cierre": {"fecha": _t(deadline, f"{L}EndDate"), "hora": _t(deadline, f"{L}EndTime")},
        "avisos": notices,
        "pcap": _docs(cfs, "LegalDocumentReference"),
        "ppt": _docs(cfs, "TechnicalDocumentReference"),
        "adicionales": _docs(cfs, "AdditionalDocumentReference"),
    }


def parse_atom_bytes(data: bytes):
    """Devuelve (registros, href_next)."""
    recs, nxt = [], None
    for ev, el in ET.iterparse(io.BytesIO(data), events=("end",)):
        if el.tag == f"{NS_ATOM}entry":
            r = parse_entry(el)
            if r:
                recs.append(r)
            el.clear()
        elif el.tag == f"{NS_ATOM}link" and el.get("rel") == "next" and nxt is None:
            nxt = el.get("href")
    return recs, nxt


def _base(href):
    return Path(href).name if href else None


def read_zip(path: Path):
    """Lee un ZIP completo. Devuelve (registros_por_fichero, cobertura) siguiendo la cadena rel=next
    desde el .atom principal y comprobando que alcanza todos los ficheros del ZIP."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    main = next(n for n in names if re.fullmatch(r"[A-Za-z0-9]+\.atom", n))
    per_file, nexts = {}, {}
    for n in names:
        recs, nxt = parse_atom_bytes(z.read(n))
        per_file[n] = recs
        nexts[n] = _base(nxt)
    chain, cur = [], main
    while cur and cur in nexts and cur not in chain:
        chain.append(cur)
        cur = nexts[cur]
    return per_file, {"zip": path.name, "ficheros": len(names), "en_cadena": len(chain),
                      "fuera_de_cadena": sorted(set(names) - set(chain)), "fin_cadena": cur}


def read_live(head_url, known_names, max_pages=60):
    """Sigue el feed en vivo (rel=next, hacia atrás en el tiempo) hasta enlazar con un fichero ya
    presente en los ZIP (`known_names`). Devuelve (registros, info)."""
    recs, url, pages, linked = [], head_url, [], None
    while url and len(pages) < max_pages:
        name = _base(url)
        if pages and name in known_names:
            linked = name
            break
        p = dl.fetch(url)
        if p is None:
            return recs, {"paginas": pages, "enlaza_con": None, "error": f"no descargable: {url}"}
        r, nxt = parse_atom_bytes(p.read_bytes())
        recs.extend(r)
        pages.append(name)
        url = nxt
    return recs, {"paginas": pages, "enlaza_con": linked}


def load_all(out_jsonl: Path):
    """Carga ZIP + feeds en vivo y escribe un JSONL con todas las versiones. Devuelve informe de cobertura."""
    report = {"zips": [], "live": {}}
    n = 0
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for key, src in dl.SOURCES.items():
            known = set()
            for z in src["zips"]:
                p = dl.fetch(z, raw=True)
                if p is None:
                    report["zips"].append({"zip": z, "error": "no disponible"})
                    continue
                per_file, cov = read_zip(p)
                cov["fuente"] = key
                report["zips"].append(cov)
                known |= set(per_file)
                for fn, recs in per_file.items():
                    for r in recs:
                        r["origen"] = f"{p.name}:{fn}"
                        r["fuente"] = key
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        n += 1
            recs, info = read_live(src["live"], known)
            report["live"][key] = info
            for r in recs:
                r["origen"] = "live"
                r["fuente"] = key
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
    report["total_registros"] = n
    return report
